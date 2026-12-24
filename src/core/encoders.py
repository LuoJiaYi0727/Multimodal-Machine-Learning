"""Local, CPU-only text and vision encoders."""
import json
import os
from functools import lru_cache

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps
from tokenizers import Tokenizer

from src.config import CN, EN, MODELS, TEXT
from src.utils.download import MANIFEST, model


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-9)


@lru_cache(maxsize=3)
def load(name):
    base = MODELS / name
    if any(not (base / p).is_file() for p in MANIFEST[name]["files"]):
        model(name)
    opt = ort.SessionOptions()
    opt.intra_op_num_threads = max(1, int(os.getenv("LOCAL_THREADS", "4")))
    opt.inter_op_num_threads = 1
    session = ort.InferenceSession(str(base / "onnx/model_quantized.onnx"), opt,
                                   providers=["CPUExecutionProvider"])
    tok = Tokenizer.from_file(str(base / "tokenizer.json"))
    tok.enable_truncation(max_length={CN: 52, EN: 77, TEXT: 128}[name])
    tok.enable_padding(pad_id={CN: 0, EN: 49407, TEXT: 1}[name])
    return session, tok


def run(name, words, pixels=None):
    session, tok = load(name)
    seqs = tok.encode_batch(words)
    values = {"input_ids": np.array([s.ids for s in seqs], dtype=np.int64),
              "attention_mask": np.array([s.attention_mask for s in seqs], dtype=np.int64),
              "token_type_ids": np.array([s.type_ids for s in seqs], dtype=np.int64)}
    if name != TEXT:
        values["pixel_values"] = pixels if pixels is not None else np.zeros((1, 3, 224, 224), np.float32)
    out = "last_hidden_state" if name == TEXT else ("image_embeds" if pixels is not None else "text_embeds")
    x, = session.run([out], {arg.name: values[arg.name] for arg in session.get_inputs()})
    if name == TEXT:
        x = (x * values["attention_mask"][:, :, None].astype(np.float32)).sum(axis=1)
    return unit(x)


def embed(words):
    return np.concatenate([run(TEXT, words[i:i+12]) for i in range(0, len(words), 12)])


@lru_cache(maxsize=2)
def config(name):
    return json.loads((MODELS / name / "preprocessor_config.json").read_text())


def encode_image(path):
    with Image.open(path) as source:
        im = ImageOps.exif_transpose(source).convert("RGB")

    vectors = []
    for name in (CN, EN):
        load(name)
        cfg = config(name)
        resized = (ImageOps.fit(im, (224, 224), method=Image.Resampling.BICUBIC)
                   if cfg.get("do_center_crop") else im.resize((224,224),Image.Resampling.BICUBIC))
        arr = np.array(resized, dtype=np.float32) / 255.0
        normalized = (arr - np.float32(cfg["image_mean"])) / np.float32(cfg["image_std"])
        vectors.append(run(name, ["photo"], normalized.transpose(2, 0, 1)[None])[0])
    return np.concatenate(vectors)
