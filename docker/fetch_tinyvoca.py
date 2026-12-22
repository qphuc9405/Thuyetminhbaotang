"""Tải TinyVoca (Apache-2.0) khi build image: 2 mô hình ONNX và bộ G2P, cố định phiên bản, kiểm SHA-256."""
import hashlib
import sys
from pathlib import Path
from urllib.request import urlopen

HF = "https://huggingface.co/datmt24/pocket-voices/resolve/b42bb3d1bd2a88185d1d06e3476966f345a56619/onnx/"
GIT = "https://raw.githubusercontent.com/datmt/tiny-voca-vi/5a9bbbcf3f1a3d95ec1f4c81804df6ff3b61fa88/"
SRC = "src/tiny_voca_vi/"
FILES = [
    (HF + "tiny-voca-vi-v0.2.2-hnvocos-fp16.onnx", "models/tiny-voca-v0.2.2.onnx",
     "5364cbf35cd55d7546dce91d6d48b93a67c2bd2426bd952ab267362c07b8915c"),
    (HF + "tiny-voca-vi-v0.2.4-hnvocos-fp16.onnx", "models/tiny-voca-vi-v0.2.4-hnvocos-fp16.onnx",
     "b55f879d98662d55e85c77b93d9bf642b4ba534c0d419aac045ebeb24190161b"),
    (GIT + SRC + "__init__.py", SRC + "__init__.py", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
    (GIT + SRC + "g2p.py", SRC + "g2p.py", "bfc5e3d0afd3de264be0e2994e409a6cd0a33beff4c59096ef3f99236bc50072"),
    (GIT + SRC + "lexicon.py", SRC + "lexicon.py", "9cd5e6d167b0f3147d35ddef0c334c4850bac96f2b754f5e744124bfa93be7a5"),
    (GIT + SRC + "en_lexicon.txt", SRC + "en_lexicon.txt", "91031b4b6513ab1d1746e001528bf8103c1f772eb009c01d1395039cef52ccf6"),
    (GIT + "LICENSE", "LICENSE", "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"),
    (GIT + "THIRD_PARTY_LICENSES.md", "THIRD_PARTY_LICENSES.md",
     "9bf2321da3d62eb451e8c5a88c62543e92a9ea32c44f714ef4f6be43872d9baf"),
]

root = Path(sys.argv[1])
for url, name, expected in FILES:
    data = urlopen(url, timeout=120).read()
    if hashlib.sha256(data).hexdigest() != expected:
        raise SystemExit(f"Sai mã băm: {name}")
    target = root / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    print("Đã tải", name, len(data))
