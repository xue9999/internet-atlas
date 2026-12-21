#!/usr/bin/env python3
"""Check the frozen link receipts or repeat HTTPS GETs into a separate cache.

Only the opt-in --fetch mode reaches the network. A successful response proves
retrievability at a time, never the truth or scope of a diagram claim.
"""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import time
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
FROZEN=ROOT/'src/source-audit.json'

def library():
    text=(ROOT/'Internet-Atlas.html').read_text(encoding='utf-8')
    return json.loads(text.split('<script id="data" type="application/json">')[1].split('</script>')[0])['lib']

def addresses(lib):
    result=[]
    for record in lib:
        url=record['url'].partition('#')[0]
        u=urlsplit(url)
        if (u.scheme!='https' or u.username or u.password or u.port or not u.hostname
            or not re.fullmatch(r'[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',u.hostname)):
            raise ValueError(url)
        if url not in result:result.append(url)
    return result

def paths(cache,url):
    name=sha256(url.encode()).hexdigest()[:20]
    return cache/name,cache/(name+'.json')

def receipt(cache,url):
    path,meta=paths(cache,url)
    record=json.loads(meta.read_bytes())
    if record['url']!=url:raise ValueError(meta)
    content=path.read_bytes() if path.exists() else b''
    digest=sha256(content).hexdigest()
    if digest!=record['sha256'] or len(content)!=record['bytes']:raise ValueError('Body drift '+url)
    status=record['status']
    valid=status==200 and bool(content) and not record.get('error')
    if valid and urlsplit(url).path.endswith('.pdf') and b'%PDF-' not in content[:1024]:valid=False
    if valid and record['content_type']=='text/html':
        title=re.search(rb'(?is)<title[^>]*>(.*?)</title>',content[:220000])
        if title and re.search(rb'(?i)just a moment|404|access denied|page not found|captcha|attention required',title[1]):
            valid=False
    d=dict(status=status,ok=valid,at=record['at'],mime=record['content_type'],size=len(content),sha256=digest)
    if record['final']!=url and record['final'].startswith('https://'):d['final']=record['final']
    return d

def fetch_group(host_urls,cache,repeat):
    for url in host_urls:
        path,meta=paths(cache,url)
        if meta.exists() and (not repeat or receipt(cache,url)['ok']):continue
        start=time.monotonic()
        tmp=path.with_suffix('.part')
        tmp.unlink(missing_ok=True)
        cmd=['curl','-q','--globoff','--proto','=https','--proto-redir','=https','-sSL',
             '--max-redirs','5','--connect-timeout','10','--max-time','38','--max-filesize','45000000',
             '-o',str(tmp),'-w','%{http_code}\n%{content_type}\n%{url_effective}',url]
        r=subprocess.run(cmd,capture_output=True,text=True)
        if r.returncode in (16,18,28,52,56,92):
            tmp.unlink(missing_ok=True)
            time.sleep(1.3)
            r=subprocess.run([*cmd[:2],'--http1.1',*cmd[2:]],capture_output=True,text=True)
        code,mime,link=r.stdout.split('\n')if r.stdout.count('\n')==2 else ('0','','')
        content=tmp.read_bytes() if tmp.exists()else b''
        obj=dict(url=url,status=int(code),content_type=mime.split(';')[0],bytes=len(content),
                 sha256=sha256(content).hexdigest(),final=link,at=datetime.now(timezone.utc).isoformat(),
                 error=str(r.returncode) if r.returncode else '')
        if tmp.exists():tmp.replace(path)
        else:path.unlink(missing_ok=True)
        meta.write_text(json.dumps(obj))
        time.sleep(max(.1,1.3-(time.monotonic()-start)))

def check(urls,book):
    if set(urls)!=set(book):raise ValueError('URL inventory drift '+str(set(urls)^set(book)))
    for u,r in book.items():
        if (not re.fullmatch('[a-f0-9]{64}',r['sha256']) or r['size']<0
            or not datetime.fromisoformat(r['at']).tzinfo or type(r['ok']) is not bool
            or (r['ok'] and (r['status']!=200 or r['size']==0))):
            raise ValueError(u)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,help='Local response bodies and metadata')
    parser.add_argument('--output',type=Path,help='Write the derived receipts here')
    parser.add_argument('--fetch',action='store_true',help='Use HTTPS to fetch missing entries')
    parser.add_argument('--retry',action='store_true',help='With --fetch, retry unresolved entries')
    args=parser.parse_args()
    lib=library()
    urls=addresses(lib)
    if args.retry and not args.fetch:parser.error('--retry requires --fetch')
    if args.fetch:
        if not args.cache or not args.output:parser.error('Use --cache and --output for a new check')
        if args.output.resolve()==FROZEN.resolve():parser.error('Write a fresh online check outside the frozen data')
        args.cache.mkdir(parents=True,exist_ok=True)
        groups=defaultdict(list)
        for u in urls:groups[urlsplit(u).netloc].append(u)
        with ThreadPoolExecutor(7)as pool:
            jobs=[pool.submit(fetch_group,g,args.cache,args.retry) for g in sorted(groups.values(),key=len,reverse=True)]
            for job in jobs:job.result()
    if args.output and not args.cache:parser.error('Select --cache to derive a new manifest')
    if args.cache:
        book={u:receipt(args.cache,u)for u in urls}
        check(urls,book)
        if args.output:
            args.output.write_text(json.dumps(book,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n')
        elif book!=json.loads(FROZEN.read_bytes()):raise ValueError('Cached responses differ from archived receipts')
    else:
        book=json.loads(FROZEN.read_bytes())
        check(urls,book)
    checks=[book[l['url'].partition('#')[0]]for l in lib]
    if not args.output and any(rec.get('check')!=check for rec,check in zip(lib,checks)):
        raise ValueError('Rebuild HTML to include the archived checks')
    print(len(checks),'references to',len(urls),'unique request URLs.')
    print('References by HTTP response',dict(sorted(Counter(r['status']for r in checks).items())))
    print(sum(r['ok']for r in checks),'retrieved,',sum(not r['ok']for r in checks),'unconfirmed.')

if __name__=='__main__':main()
