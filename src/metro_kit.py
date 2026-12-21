"""Bundle only the exercise tree, its replay data, and the original IPv4 inputs."""
from pathlib import Path
import base64
import io
import json
import zipfile
import hashlib
from metro_lab.verify import compile_results

def kit(root,legacy):
    base=root/'metro_lab'
    experiment=compile_results(base/'results')
    if experiment!=json.loads((base/'results/verified.json').read_bytes()):
        raise ValueError('Run the verifier to reconcile results')
    selected={}
    allowed={'.json','.py','.md','.txt','.in','.conf','.set','.csv','.sh'}
    for path in sorted(base.rglob('*')):
        name=path.relative_to(base)
        if path.suffix not in allowed or not path.is_file() or any(v.startswith('.') or v=='__pycache__' for v in name.parts):continue
        if path.is_symlink()or len(name.parts)>2 or len(name.parts)==2 and name.parts[0]not in ['frr','results','junos','operations']:
            raise ValueError(name)
        selected[name.as_posix()]=path.read_bytes()
    blob=io.BytesIO()
    all_files={'metro_lab/'+k:v for k,v in selected.items()}
    all_files.update({'lab/'+k:v.encode() for k,v in legacy.items()})
    all_files['README.md']=b'# Internet Atlas lab bundle\n\nStart with [the pinned guest guide](metro_lab/README.md). Keep the two sibling directories together.\n'
    all_files['SHA256SUMS']=''.join(hashlib.sha256(v).hexdigest()+'  '+k+'\n'for k,v in sorted(all_files.items())).encode()
    with zipfile.ZipFile(blob,'w')as archive:
        for name,value in sorted(all_files.items()):
            item=zipfile.ZipInfo('Internet-Atlas-Metro/'+name,(2026,12,20,0,0,0))
            item.create_system=3
            item.external_attr=0o100644<<16
            archive.writestr(item,value,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    files={k:v.decode()for k,v in selected.items()if k!='results/verified.json'}
    return dict(experiment=experiment,metroFiles=files,metroZip=base64.b64encode(blob.getvalue()).decode())
