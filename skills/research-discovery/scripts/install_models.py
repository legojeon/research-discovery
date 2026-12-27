"""Download only the requested fixed revisions, verify them, then install locally."""
import argparse
import hashlib
import os
from pathlib import Path
import tempfile
from urllib.request import urlopen

from semantic import ASSETS, model_dir


def install(kind, dest):
    repo, revision, onnx_digest, tok_digest=ASSETS[kind]
    dest.mkdir(parents=True,exist_ok=True)
    for remote,suffix,digest in (('onnx/model_quint8_avx2.onnx','.onnx',onnx_digest),
                                 ('tokenizer.json','.json',tok_digest)):
        name=dest/(kind+suffix)
        if name.exists():
            if hashlib.sha256(name.read_bytes()).hexdigest()==digest:
                continue
            raise ValueError(f"Unexpected existing asset at {name}. Inspect it before installing.")
        url=f'https://huggingface.co/{repo}/resolve/{revision}/{remote}'
        with urlopen(url,timeout=90) as response:
            content=response.read(32_000_000)
        if hashlib.sha256(content).hexdigest()!=digest:
            raise ValueError(f"Model hash mismatch for {remote}")
        with tempfile.NamedTemporaryFile(dir=dest,delete=False) as f:
            f.write(content)
        os.replace(f.name,name)
    print(f"Verified {repo} in {dest}")


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--dest',type=Path,default=model_dir())
    args=p.parse_args()
    install('dense',args.dest)
