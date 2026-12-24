"""Fetch pinned models or public coursework data. No user files are transmitted."""
import hashlib
import http.client
import json
import os
import re
import shutil
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / "models"
DATA = ROOT / "data"
TEXT = "paraphrase-multilingual-MiniLM-L12-v2"
CN = "chinese-clip-vit-base-patch16"
EN = "clip-vit-base-patch32"
MANIFEST = json.loads((ROOT / "models.json").read_text())


def valid(path, digest):
    if not path.is_file():
        return False
    if digest == "pdf":
        with path.open("rb") as f:
            header = f.read(1024)
            f.seek(max(0, path.stat().st_size - 4096))
            return b"%PDF" in header and b"%%EOF" in f.read()
    if digest == "zip":
        return zipfile.is_zipfile(path)
    if len(digest) == 40:
        return hashlib.sha1(f"blob {path.stat().st_size}\0".encode() + path.read_bytes()).hexdigest() == digest
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == digest


def ranged(url, part, total):
    """Retry interrupted transfers using verified HTTP ranges."""
    block = 2 * 1024 * 1024

    def read(start):
        end = min(start + block, total) - 1
        for attempt in range(4):
            try:
                req = urllib.request.Request(url, headers={"Range": f"bytes={start}-{end}"})
                with urllib.request.urlopen(req, timeout=50) as src:
                    if src.status != 206 or src.headers.get("Content-Range") != f"bytes {start}-{end}/{total}":
                        raise ValueError("服务器未返回所请求的分段")
                    data = src.read()
                    if len(data) == end - start + 1:
                        return data
            except (OSError, http.client.HTTPException):
                pass
            time.sleep(attempt+1)
        raise ValueError("分段不完整")

    with ThreadPoolExecutor(3) as pool, part.open("wb") as f:
        for data in pool.map(read, range(0,total,block)):
            f.write(data)


def fetch(path, urls, digest):
    if valid(path, digest):
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(path.suffix + f".{os.getpid()}.part")
    for i in range(5):
        try:
            print("↓", path.name, "尝试", i + 1, flush=True)
            req = urllib.request.Request(urls[i % len(urls)], headers={"User-Agent":"LocalPaperLibrary/1.0"})
            with urllib.request.urlopen(req, timeout=60) as src, part.open("wb") as f:
                shutil.copyfileobj(src, f, 1024 * 256)
                expected = src.headers.get("Content-Length")
            if expected and part.stat().st_size != int(expected):
                ranged(req.full_url, part, int(expected))
            if not valid(part, digest):
                raise ValueError("文件校验失败")
            part.replace(path)
            return
        except Exception as exc:
            part.unlink(missing_ok=True)
            print(path.name, str(exc)[:160], flush=True)
            time.sleep(1+i)
    raise RuntimeError(f"下载失败，请重试或手动放入 {path}")


def model(name):
    info = MANIFEST[name]
    endpoint = os.getenv("HF_ENDPOINT", "https://huggingface.co").rstrip("/")
    for file, digest in info["files"].items():
        urls = [f"{endpoint}/Xenova/{name}/resolve/{rev}/{file}" for rev in (info["revision"], "main")]
        fetch(MODELS / name / file, urls, digest)


def images():
    z = DATA / "coco128.zip"
    fetch(z, ["https://github.com/ultralytics/assets/releases/download/v0.0.0/coco128.zip"], "zip")
    with zipfile.ZipFile(z) as src:
        files = [n for n in src.namelist() if re.fullmatch(r"coco128/images/train2017/\d+\.jpg", n)]
        if len(files) != 128:
            raise ValueError("COCO128 内容不完整")
        for n in files:
            dst = DATA / "images" / Path(n).name
            dst.parent.mkdir(exist_ok=True)
            if not dst.exists():
                dst.write_bytes(src.read(n))
    print("COCO128 已就绪")


def papers():
    items = json.loads((ROOT / "papers.json").read_text(encoding="utf8"))
    failures = []
    for key, title in items.items():
        name = re.sub(r'[<>:"/\\|?*]', ' ', title)
        dest = DATA / "papers" / (key + " " + " ".join(name.split())[:95].strip() + ".pdf")
        if valid(dest, "pdf"):
            continue
        try:
            fetch(dest, [f"https://arxiv.org/pdf/{key}", f"https://arxiv.org/pdf/{key}.pdf"], "pdf")
        except RuntimeError:
            failures.append(key)
        time.sleep(3)
    if failures:
        raise RuntimeError("以下论文下载失败，可重新运行补齐 " + ", ".join(failures))


def prepare(target):
    jobs = []
    if target in ("models", "all"):
        jobs += [lambda n=n: model(n) for n in MANIFEST]
    if target in ("data", "all", "images"):
        jobs.append(images)
    if target in ("data", "all", "papers"):
        jobs.append(papers)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(lambda f: f(), jobs))


if __name__ == "__main__":
    prepare("all")
