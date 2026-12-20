"""Download and verify data and model assets at build time, never from request URLs."""
import hashlib
import os
from pathlib import Path
import time
from urllib.request import urlopen

ASSETS = Path(os.environ.get("ASSET_DIR", Path(__file__).parent/"assets"))
FILES = {'model.onnx': ('https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/751bff37182d3f1213fa05d7196b954e230abad9/onnx/model_quantized.onnx',
                'afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1'),
 'squad.json': ('https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v1.1.json',
                '95aa6a52d5d6a735563366753ca50492a658031da74f301ac5238b03966972c9'),
 'tokenizer.json': ('https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/751bff37182d3f1213fa05d7196b954e230abad9/tokenizer.json',
                    'da0e79933b9ed51798a3ae27893d3c5fa4a201126cef75586296df9b4d2c62a0')}


def verify(path, expected):
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==expected


def fetch():
    ASSETS.mkdir(exist_ok=True,parents=True)
    for name,(url,digest) in FILES.items():
        target=ASSETS/name
        if verify(target,digest):
            continue
        tmp=target.with_suffix(".part")
        for attempt in range(3):
            try:
                with urlopen(url,timeout=180) as stream:
                    if not stream.geturl().startswith("https://"):
                        raise ValueError("HTTPS required")
                    tmp.write_bytes(stream.read(32*1024*1024))
                if not verify(tmp,digest):
                    raise ValueError(f"Asset verification failed for {name}")
                tmp.replace(target)
                break
            except OSError:
                if attempt==2:
                    raise
                time.sleep(2**attempt)
            finally:
                tmp.unlink(missing_ok=True)
        print("Verified",name)


if __name__=="__main__":
    fetch()
