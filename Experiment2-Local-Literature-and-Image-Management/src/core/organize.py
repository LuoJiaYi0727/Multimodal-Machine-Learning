"""Topic matching and reversible moves inside the chosen directory."""
import os
import re
import uuid
from pathlib import Path

import numpy as np

from .encoders import embed
from .library import fingerprint, index_one, read_pdf, scan

DEFAULT = "CV,NLP,多模态,生成模型,RL,具身智能"
GROUPS = [
    ("cv|计算机视觉|视觉|computer vision", "computer vision, image classification, image recognition, object detection, image segmentation, visual features, visual representation, residual learning"),
    ("nlp|自然语言处理|语言模型", "natural language processing, language model, machine translation, text generation, sentence embeddings, question answering, information retrieval, transformers"),
    ("多模态|multimodal|vlm|视觉语言", "vision language, vision-language, image-text, language-image, multimodal, visual instruction, image caption, natural language supervision, text-image"),
    ("生成模型|生成式模型|生成式ai|generative|aigc", "generative model, generative modeling, image synthesis, diffusion model, flow matching, rectified flow, image generation, video generation, generative adversarial, variational bayes"),
    ("rl|强化学习|reinforcement learning", "reinforcement learning, policy optimization, policy gradient, reward, actor-critic, playing atari, world models"),
    ("具身智能|机器人|embodied ai|robotics", "robot control, robotic, robot manipulation, vision-language-action, robot learning, embodied, action model, video prediction and planning")
]


def topics(raw):
    names = list(dict.fromkeys(x.strip() for x in re.split("[,，]", raw) if x.strip()))
    if not names:
        raise ValueError("至少指定一个主题")
    for name in names:
        if (len(name) > 80 or re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
                or name.startswith(".") or name.endswith(".")
                or re.match(r"(?i)^(con|prn|aux|nul|com\d|lpt\d)(\.|$)", name)):
            raise ValueError(f"不安全的主题目录名 {name}")
    return names


def describe(name):
    return next((v for keys,v in GROUPS if name.lower() in keys.split("|")), name)


def abstract(p):
    page = read_pdf(p, 1)[0][1]
    parts = re.split(r"(?i)\babstract\b|摘要", page, maxsplit=1)
    return (parts[0][:135] + " " + parts[1][:1200]) if len(parts)>1 else page[:1300]


def predict(paths, names):
    descriptions = [describe(n) for n in names]
    centers = embed(descriptions)
    for p in paths:
        try:
            body = abstract(p)
        except Exception as exc:
            yield p, None, str(exc)
            continue
        sections = [body[i:i+370] for i in range(0,len(body),370)]
        semantic = centers @ embed(sections).T
        scores = .55*semantic[:,0] + .45*semantic.mean(axis=1)
        for i,desc in enumerate(descriptions):
            hits = sum(1 + int(w in body[:160].lower()) for w in desc.lower().split(", ") if w in body.lower())
            scores[i] += .09 * min(hits, 4)
        best = int(np.argmax(scores))
        yield p, names[best], round(float(scores[best]), 4)


def move(db, source, dest, digest, batch=None, undo_id=None):
    dest.parent.mkdir(exist_ok=True, parents=True)
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    # Hard link then unlink: never replace a competing destination, even in a race.
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("DELETE FROM files WHERE path=?", (str(dest),))
        db.execute("UPDATE files SET path=? WHERE path=?", (str(dest),str(source)))
        if undo_id is None:
            db.execute("INSERT INTO moves(batch,source,dest,digest) VALUES(?,?,?,?)",
                       (batch,str(source),str(dest),digest))
        else:
            db.execute("UPDATE moves SET undone=1 WHERE id=?", (undo_id,))
        os.link(source, dest)
        try:
            source.unlink()
        except OSError:
            dest.unlink()
            raise


def organize(db, target, raw=DEFAULT, dry=False, single=False, add_to_index=True):
    if target.is_symlink():
        raise ValueError("不支持符号链接")
    target = target.resolve()
    names = topics(raw)
    root = target.parent if single else target
    if single and (not target.is_file() or target.suffix.lower() != ".pdf"):
        raise ValueError("请提供有效的 PDF 文件")
    paths = [target] if single else scan(root, "paper")
    if single and root.name in names:
        root = root.parent
    batch = uuid.uuid4().hex[:12]
    result = {"batch":None, "files":[], "errors":[]}
    reserved = set()
    for p,name,score in predict(paths, names):
        if not name:
            result["errors"].append(f"{p.name} · {score}")
            continue
        try:
            folder = root / name
            if folder.is_symlink() or folder.resolve().parent != root:
                raise ValueError("目录超出整理范围")
            dest = folder / p.name
            n = 1
            while dest != p and (dest.exists() or dest in reserved or dest.is_symlink()):
                dest = folder / f"{p.stem} ({n}){p.suffix}"
                n += 1
            reserved.add(dest)
            if not dry:
                if add_to_index:
                    index_one(db,p,"paper")
                if dest != p:
                    move(db,p,dest,fingerprint(p),batch)
                    result["batch"] = batch
            result["files"].append(dict(source=str(p), dest=str(dest), topic=name, score=score,
                                        state="已在目标目录" if dest == p else "预演" if dry else "已移动"))
        except Exception as exc:
            result["errors"].append(f"{p.name} · {exc}")
    return result


def undo(db, batch=None):
    if not batch:
        row = db.execute("SELECT batch FROM moves WHERE undone=0 ORDER BY id DESC LIMIT 1").fetchone()
        if not row:
            raise ValueError("没有可撤销的操作")
        batch = row[0]
    result = {"restored":0, "errors":[]}
    for r in db.execute("SELECT * FROM moves WHERE batch=? AND undone=0 ORDER BY id DESC",(batch,)).fetchall():
        src,dst = Path(r["dest"]),Path(r["source"])
        try:
            if src.is_symlink() or src.resolve()!=src or dst.resolve()!=dst or fingerprint(src)!=r["digest"]:
                raise ValueError("文件或路径已变化")
            move(db,src,dst,r["digest"],undo_id=r["id"])
            result["restored"] += 1
        except Exception as exc:
            result["errors"].append(f"{src} · {exc}")
    return result
