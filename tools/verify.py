#!/usr/bin/env python3
"""Offline verification of the released graph, wiki and supporting measurements."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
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

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rebuild',action='store_true',help='Rebuild the standalone HTML and compare its bytes')
    parser.add_argument('--cache',action='store_true',help='Also replay the privately held raw response caches')
    parser.add_argument('--browser-exports',action='store_true',help='Compare the downloads after running browser tests')
    args=parser.parse_args()
    if args.rebuild:
        path='Internet-Atlas.html'
        expected=digest(path)
        run('src/package.py')
        if digest(path)!=expected:raise ValueError(f'{path} changed on rebuild')
        print(path,'byte match',expected)
    for script in ['content','regressions','grouping','trace_packets','geometry','metro']:run('tests/'+script+'.py')
    run('tools/wiki_check.py')
    run('tools/observations.py')
    run('tools/check_sources.py')
    run('tools/story_routes.py', *(['--cache'] if args.cache else []))
    if args.cache:
        run('tools/check_sources.py','--cache',CACHE/'source-cache')
        with tempfile.TemporaryDirectory()as work:
            fresh=Path(work)/'observations.json'
            run('tools/observations.py','--cache',CACHE/'ripe-inputs','--output',fresh)
            if fresh.read_bytes()!=(ROOT/'src/observations.json').read_bytes():raise ValueError('RIPE byte mismatch')
            print('RIPE extract byte match',digest(fresh))
    run('tests/exports.py','--release')
    if args.browser_exports:run('tests/exports.py')
    print('\nAll selected offline checks passed.')

if __name__=='__main__':main()
