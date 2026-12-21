#!/usr/bin/env python3
"""Bundle this reviewed edition. Public response bodies and package caches stay local."""
from pathlib import Path
from hashlib import sha256
import zipfile

ROOT=Path(__file__).resolve().parents[1]
NAME='Internet-Atlas-2026-12-20'
FILES=['Internet-Atlas.html','Internet-Atlas.svg','Internet-Atlas-A0.pdf','Internet-Atlas-Metro.zip','README.md']
FOLDERS=['docs','src','tests','tools','output/verification-2026-12-20','output/assessment-2026-12-20']

def build():
    files=[ROOT/f for f in FILES]
    for folder in FOLDERS:
        for path in (ROOT/folder).rglob('*'):
            if not path.is_file()or any(p.startswith('.')or p=='__pycache__'for p in path.relative_to(ROOT).parts):continue
            if path.is_symlink()or path.suffix=='.pyc':raise ValueError(path)
            files.append(path)
    entries={p.relative_to(ROOT).as_posix():p.read_bytes()for p in sorted(files)}
    entries['SHA256SUMS']=''.join(sha256(data).hexdigest()+'  '+name+'\n'for name,data in entries.items()).encode()
    target=ROOT/(NAME+'.zip')
    with zipfile.ZipFile(target,'w')as archive:
        for path,raw in entries.items():
            info=zipfile.ZipInfo(NAME+'/'+path,(2026,12,20,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            archive.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(target)as archive:
        if archive.testzip() is not None:raise ValueError('ZIP checksum error')
    # A checkout and the extracted ZIP can use the same self-contained manifest.
    (ROOT/'SHA256SUMS').write_bytes(entries['SHA256SUMS'])
    release=ROOT/'output'/'release'
    release.mkdir(parents=True,exist_ok=True)
    assets=[ROOT/name for name in FILES if name!='README.md']+[target]
    (release/'SHA256SUMS.txt').write_bytes(''.join(
        sha256(path.read_bytes()).hexdigest()+'  '+path.name+'\n' for path in sorted(assets)
    ).encode())
    print(target.name,len(entries)-1,'files plus manifest,',target.stat().st_size,'bytes')

if __name__=='__main__':build()
