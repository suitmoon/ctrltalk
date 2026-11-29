import os
import sys
import urllib.request

MODEL_REPO = "csukuangfj/sherpa-onnx-paraformer-zh-2023-09-14"
MIRRORS = [
    "https://hf-mirror.com",
    "https://huggingface.co",
]
FILES = ["model.int8.onnx", "tokens.txt"]

dest_dir = os.path.dirname(os.path.abspath(__file__))

for name in FILES:
    dest = os.path.join(dest_dir, name)
    if os.path.exists(dest) and os.path.getsize(dest) > 1024:
        print(f"[skip] {name} 已存在 ({os.path.getsize(dest)//1024//1024}MB)")
        continue
    ok = False
    for mirror in MIRRORS:
        url = f"{mirror}/{MODEL_REPO}/resolve/main/{name}"
        print(f"[down] {url}")
        try:
            urllib.request.urlretrieve(url, dest)
            print(f"[done] {name}: {os.path.getsize(dest)/1024/1024:.1f}MB")
            ok = True
            break
        except Exception as e:
            print(f"[fail] {e}")
    if not ok:
        print(f"全部源下载失败，请手动下载 {FILES} 放到 {dest_dir}")
        sys.exit(1)

print("模型就绪，运行 python voice_input.py 开始使用")
