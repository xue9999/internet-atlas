#!/usr/bin/env python3
"""Offline verification of the released graph, cached measurements and lab files."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('output/verification-2026-12-20')
CACHE=Path('output/reproduction')

def run(*parts):
    cmd=[sys.executable,'-B',*map(str,parts)]
    print('\nRunning',' '.join(cmd[2:]),flush=True)
    subprocess.run(cmd,cwd=ROOT,check=True)

def digest(path):
    h=sha256()
    with (ROOT/path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def verify_zip():
    with zipfile.ZipFile(ROOT/'Internet-Atlas-Metro.zip') as archive:
        prefix='Internet-Atlas-Metro/'
        manifest=archive.read(prefix+'SHA256SUMS').decode().splitlines()
        members={prefix+'SHA256SUMS'}
        for row in manifest:
            expected,name=row.split('  ',1)
            raw=archive.read(prefix+name)
            if sha256(raw).hexdigest()!=expected:raise ValueError(name)
            if name!='README.md' and (ROOT/'src'/name).read_bytes()!=raw:raise ValueError(name)
            members.add(prefix+name)
        if sorted(members)!=sorted(archive.namelist()):raise ValueError('ZIP inventory')
        print(len(manifest),'lab files match their hashes and source tree.')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rebuild',action='store_true',help='Rebuild the HTML and compare its bytes')
    parser.add_argument('--cache',action='store_true',help='Also replay the privately held raw response caches')
    parser.add_argument('--browser-exports',action='store_true',help='Compare the downloads after running browser tests')
    args=parser.parse_args()
    if args.rebuild:
        previous=digest('Internet-Atlas.html')
        run('src/package.py')
        if digest('Internet-Atlas.html')!=previous:raise ValueError('HTML changed on rebuild')
        print('HTML byte match',previous)
    for script in ['content','regressions','grouping','trace_packets','geometry','metro']:run('tests/'+script+'.py')
    run('tools/observations.py')
    run('tools/check_sources.py')
    run('src/lab/lab.py','check')
    run('src/metro_lab/design_v6.py')
    run('src/metro_lab/verify.py')
    run('src/metro_lab/verify.py','--results',OUT/'rerun')
    run('src/metro_lab/junos_candidate.py')
    verify_zip()
    if args.cache:
        run('tools/check_sources.py','--cache',CACHE/'source-cache')
        with tempfile.TemporaryDirectory()as work:
            fresh=Path(work)/'observations.json'
            run('tools/observations.py','--cache',CACHE/'ripe-inputs','--output',fresh)
            if fresh.read_bytes()!=(ROOT/'src/observations.json').read_bytes():raise ValueError('RIPE byte mismatch')
            print('RIPE extract byte match',digest(fresh))
        import json
        packages=json.loads((ROOT/'src/metro_lab/packages.json').read_bytes())
        for _,_,expected,size in packages.values():
            p=CACHE/'package-cache'/(expected+'.deb')
            if (ROOT/p).stat().st_size!=size or digest(p)!=expected:raise ValueError(p)
        print(len(packages),'offline packages match the lock.')
    run('tests/exports.py','--release')
    if args.browser_exports:run('tests/exports.py')
    print('\nAll selected offline checks passed.')

if __name__=='__main__':main()
