"""Persistent local index. Each file update is a single SQLite transaction."""
import hashlib
import re
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pymupdf

from download import ROOT, CN, EN
from encoders import embed, encode_image, run

SUFFIXES = {"paper": {".pdf"}, "image": {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}}


def connect(home=ROOT / "library"):
    home.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(home / "index.sqlite3", timeout=30)
    db.row_factory = sqlite3.Row
    db.executescript("""
        PRAGMA journal_mode=WAL;
        PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS files(
          id INTEGER PRIMARY KEY AUTOINCREMENT, path TEXT UNIQUE, kind TEXT,
          size INTEGER, mtime INTEGER, digest TEXT, title TEXT, favorite INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS chunks(
          fid INTEGER REFERENCES files(id) ON DELETE CASCADE, page INTEGER, body TEXT, vec BLOB);
        CREATE INDEX IF NOT EXISTS by_file ON chunks(fid);
        CREATE INDEX IF NOT EXISTS by_hash ON files(digest);
        CREATE TABLE IF NOT EXISTS moves(
          id INTEGER PRIMARY KEY, batch TEXT, source TEXT, dest TEXT, digest TEXT, undone INTEGER DEFAULT 0);
    """)
    return db


def fingerprint(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def clean(s):
    s = re.sub(r"([a-z])-\s*\n([a-z])", r"\1\2", s)
    return " ".join(s.replace("\x00", "").split())


def read_pdf(p, limit=None):
    pages = []
    with pymupdf.open(p) as doc:
        if doc.needs_pass:
            raise ValueError("加密 PDF")
        for page in doc:
            text = clean(page.get_text())
            if text:
                pages.append((page.number + 1, text))
                if limit and len(pages) >= limit:
                    break
    if not pages:
        raise ValueError("未发现文字层，请先做 OCR")
    return pages


def chunks(pages):
    for page, body in pages:
        # Shorter windows for CJK. Keep overlap across boundaries within each page.
        width = 110 if len(re.findall(r"[\u3400-\u9fff]", body[:300])) > 40 else 415
        pos = 0
        while pos < len(body):
            end = min(pos + width, len(body))
            if end < len(body):
                cut = max(body.rfind(ch, pos + width * 3 // 4, end) for ch in (" ", "。", "，"))
                if cut > pos:
                    end = cut + 1
            yield page, body[pos:end].strip()
            if end == len(body):
                break
            pos = end - width // 6


def scan(folder, kind):
    if not folder.is_dir():
        raise ValueError(f"目录不存在 {folder}")
    return sorted(p for p in folder.rglob("*") if p.suffix.lower() in SUFFIXES[kind]
                  and p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(folder))


def index_one(db, p, kind, force=False):
    p = p.resolve()
    st = p.stat()
    old = db.execute("SELECT * FROM files WHERE path=?", (str(p),)).fetchone()
    if not force and old and (old["size"], old["mtime"]) == (st.st_size, st.st_mtime_ns):
        return "skipped"
    digest = fingerprint(p)
    twin = None if force else db.execute("SELECT * FROM files WHERE digest=? AND kind=? AND path!=?",
                                         (digest, kind, str(p))).fetchone()
    title = re.sub(r"^\d{4}\.\d{4,5} ", "", p.stem)
    if twin:
        rows = db.execute("SELECT page,body,vec FROM chunks WHERE fid=?", (twin["id"],)).fetchall()
    elif kind == "paper":
        sections = list(chunks(read_pdf(p)))
        vectors = embed([text for _, text in sections])
        rows = [(page, text, v.tobytes()) for (page, text), v in zip(sections, vectors)]
    else:
        rows = [(0, "", encode_image(p).tobytes())]
    if p.stat().st_mtime_ns != st.st_mtime_ns:
        raise ValueError("索引期间文件已变化，请重试")
    with db:
        db.execute("""INSERT INTO files(path,kind,size,mtime,digest,title) VALUES(?,?,?,?,?,?)
            ON CONFLICT(path) DO UPDATE SET size=excluded.size,mtime=excluded.mtime,digest=excluded.digest,
            title=excluded.title,kind=excluded.kind""", (str(p), kind, st.st_size, st.st_mtime_ns, digest, title))
        fid = db.execute("SELECT id FROM files WHERE path=?", (str(p),)).fetchone()[0]
        db.execute("DELETE FROM chunks WHERE fid=?", (fid,))
        db.executemany("INSERT INTO chunks VALUES(?,?,?,?)", ((fid,*row) for row in rows))
    return "indexed"


def index(db, folder, kind, force=False):
    paths = scan(folder.resolve(), kind)
    counts = dict(indexed=0, skipped=0, errors=[])
    for n,p in enumerate(paths, 1):
        try:
            state = index_one(db, p, kind, force)
            counts[state] += 1
            if state == "indexed":
                print(f"[{n}/{len(paths)}] {p.name}", file=sys.stderr, flush=True)
        except Exception as exc:
            counts["errors"].append(f"{p.name} · {exc}")
    return counts


def item(r):
    return {key:r[key] for key in ("id", "kind", "path", "title", "favorite")}


def catalog(db, kind, favorites=False):
    return [item(r) for r in db.execute("SELECT * FROM files WHERE kind=? ORDER BY title", (kind,))
            if (not favorites or r["favorite"]) and Path(r["path"]).is_file()]


def search(db, kind, q, k=5, favorites=False, similar=None):
    if not q.strip() and similar is None:
        raise ValueError("请输入查询")
    files = {x["id"]: x for x in catalog(db, kind, favorites)}
    if not files:
        return []
    rows = [r for r in db.execute("SELECT c.* FROM chunks c JOIN files f ON f.id=c.fid WHERE f.kind=?", (kind,))
            if r["fid"] in files and r["fid"] != similar]
    if not rows:
        return []
    mat = np.stack([np.frombuffer(r["vec"], dtype=np.float32) for r in rows])
    if kind == "image":
        if similar is not None:
            ref = db.execute("SELECT vec FROM chunks JOIN files ON fid=id WHERE id=? AND kind='image'",
                             (similar,)).fetchone()
            if not ref:
                raise ValueError("图片未索引")
            scores = mat @ np.frombuffer(ref[0], np.float32) / 2
        else:
            cn = bool(re.search(r"[\u3400-\u9fff]", q))
            scores = np.split(mat, 2, axis=1)[0 if cn else 1] @ run(CN if cn else EN, [q])[0]
    else:
        scores = mat @ embed([q])[0]
        terms = set(re.findall(r"[a-z][a-z0-9-]{2,}", q.lower())) - set("what the how with are for does can from and this that using".split())
        if terms:
            for i,r in enumerate(rows):
                text = r["body"].lower()
                title = files[r["fid"]]["title"].lower()
                scores[i] += sum(.075*(w in text) + .055*(w in title) for w in terms)/len(terms)
    best = {}
    for i in np.argsort(-scores):
        r = rows[i]
        if r["fid"] not in best:
            best[r["fid"]] = dict(files[r["fid"]], page=r["page"], snippet=r["body"], score=round(float(scores[i]),4))
            if len(best) >= k:
                break
    return list(best.values())


def stats(db):
    return {**{kind: db.execute("SELECT COUNT(*) FROM files WHERE kind=?", (kind,)).fetchone()[0]
               for kind in SUFFIXES},
            "chunks": db.execute("SELECT COUNT(*) FROM chunks WHERE page>0").fetchone()[0],
            "favorites": db.execute("SELECT SUM(favorite) FROM files").fetchone()[0] or 0}
