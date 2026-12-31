"""实验一：用 CLIP 在候选类别中检测错标，并给出建议类别。"""

import argparse
import csv
import json
import math
from pathlib import Path

from PIL import Image, ImageOps


ROOT = Path(__file__).resolve().parent
TEMPLATES = (
    "a photo of a {}.",
    "a close-up photo of a {}.",
    "a photo of the {}.",
    "a photo of a small {}.",
)
# 为容易歧义的类别补充视觉描述。输出时保留原始完整类别名。
DESCRIPTIONS = {
    "amphibian": "vehicle that travels on land and water",
    "black widow": "black widow spider",
    "chow": "chow chow dog",
    "collie": "collie dog",
    "consomme": "bowl of clear soup",
    "harvestman": "daddy longlegs arachnid",
    "jacamar": "jacamar bird",
    "Madagascar cat": "ring-tailed lemur",
    "Newfoundland": "Newfoundland dog",
    "notebook": "laptop computer",
    "organ": "pipe organ in a church",
    "patas": "patas monkey",
    "pickup": "pickup truck",
    "scale": "weighing scale",
    "shoji": "Japanese sliding paper screen",
    "studio couch": "daybed or sofa bed",
    "switch": "electrical switch",
    "tub": "bathtub",
}


def load_data(root):
    records = json.loads((root / "experiment_1_infos.json").read_text(encoding="utf-8-sig"))
    samples = []
    seen = set()
    for i, row in enumerate(records):
        name = row.get("filename", row.get("image_name"))
        label = row.get("annotation_cls", row.get("label"))
        if not all(isinstance(v, str) and v.strip() for v in (name, label)):
            raise ValueError(f"第 {i + 1} 条标注缺少文件名或类别")
        if name in seen or Path(name).name != name:
            raise ValueError(f"重复或无效的文件名 {name}")
        seen.add(name)
        samples.append((name, label.strip()))

    labels = sorted({label for _, label in samples})
    if len(samples) != 441 or len(labels) != 97:
        raise ValueError(f"预期 441 张图、97 类，实际 {len(samples)} 张、{len(labels)} 类")
    folder = root / "Experiment1_Image"
    if (folder / "Experiment1_Image").is_dir():
        folder = folder / "Experiment1_Image"
    missing = [name for name, _ in samples if not (folder / name).is_file()]
    if missing:
        raise FileNotFoundError(f"{folder} 缺少 {len(missing)} 张图，首张为 {missing[0]}")
    return folder, samples, labels


def read_image(path):
    with Image.open(path) as image:
        return ImageOps.exif_transpose(image).convert("RGB")


def prompts_for(label):
    short = label.split(",")[0]
    description = DESCRIPTIONS.get(short, short)
    return [t.format(description) for t in TEMPLATES] + [f"a photo of {label}."]


def predict(folder, samples, labels, args):
    import torch
    from torch.nn.functional import normalize
    from transformers import CLIPModel, CLIPProcessor

    device = args.device or ("cuda" if torch.cuda.is_available() else "cpu")
    print(f"加载 {args.model}，设备 {device}", flush=True)
    processor = CLIPProcessor.from_pretrained(args.model)
    model = CLIPModel.from_pretrained(args.model).to(device).eval()
    prompts = [p for label in labels for p in prompts_for(label)]
    with torch.inference_mode():
        text_batches = []
        for i in range(0, len(prompts), 64):
            tokens = processor(text=prompts[i:i + 64], padding=True, return_tensors="pt")
            features = model.get_text_features(**tokens.to(device))
            text_batches.append(normalize(features.float()))
        text = torch.cat(text_batches).reshape(len(labels), len(TEMPLATES) + 1, -1)
        text = normalize(text.mean(dim=1))

        similarities = []
        for i in range(0, len(samples), args.batch_size):
            batch = samples[i:i + args.batch_size]
            images = [read_image(folder / name) for name, _ in batch]
            # 中心裁剪有时会丢失边缘的小物体，再编码一份补成正方形的完整图。
            padded = [ImageOps.pad(im, (max(im.size),) * 2, color=(123, 117, 104))
                      for im in images]
            views = []
            for view in (images, padded):
                pixels = processor(images=view, return_tensors="pt").pixel_values
                features = model.get_image_features(pixel_values=pixels.to(device))
                views.append(normalize(features.float()))
            image_features = normalize(views[0] + views[1])
            similarities.append((image_features @ text.T).cpu())
            print(f"已处理 {i + len(batch)}/{len(samples)}", flush=True)
        return torch.cat(similarities).tolist()


def rank_samples(samples, labels, similarities):
    """结合原标签的排名和相似度差距，对所有图片降序排列。"""
    indices = {label: i for i, label in enumerate(labels)}
    ranking = []
    for (name, original), scores in zip(samples, similarities, strict=True):
        if len(scores) != len(labels) or not all(map(math.isfinite, scores)):
            raise ValueError(f"{name} 的相似度异常")
        given = indices[original]
        order = sorted(range(len(labels)), key=scores.__getitem__, reverse=True)
        best_other = next(j for j in order if j != given)
        rank = 1 + sum(s > scores[given] for s in scores)
        mean = sum(scores) / len(scores)
        std = math.sqrt(sum((s - mean) ** 2 for s in scores) / len(scores))
        margin = scores[best_other] - scores[given]
        score = margin / max(std, 1e-8) + math.log(rank)
        ranking.append({
            "image_name": name,
            "original_label": original,
            "suggested_label": labels[best_other],
            "noise_score": score,
            "original_rank": rank,
            "original_similarity": scores[given],
            "suggested_similarity": scores[best_other],
            "top_3": " | ".join(labels[j] for j in order[:3]),
        })
    return sorted(ranking, key=lambda row: row["noise_score"], reverse=True)


def save_results(ranking, output):
    output.mkdir(parents=True, exist_ok=True)
    chosen = ranking[:50]
    result = [{"image_name": r["image_name"], "label": r["suggested_label"]} for r in chosen]
    (output / "noisy_50.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with (output / "ranking.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["selected", *ranking[0]])
        writer.writeheader()
        for i, row in enumerate(ranking):
            writer.writerow({"selected": int(i < 50), **row})
    if chosen[-1]["original_rank"] == 1:
        print("注意：与原标签不符的首选预测不足 50 个，请复核排名靠后的候选。")
    print(f"已保存 {len(result)} 条候选和 {len(ranking)} 条排序明细至 {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT, help="标注文件所在目录")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs")
    parser.add_argument("--model", default="openai/clip-vit-large-patch14",
                        help="Hugging Face 模型名或本地模型目录")
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--device", help="例如 cuda:0 或 cpu，默认优先使用 CUDA")
    parser.add_argument("--check-only", action="store_true", help="只检查数据并解码所有图片")
    args = parser.parse_args()
    if args.batch_size < 1:
        parser.error("--batch-size 必须为正数")
    folder, samples, labels = load_data(args.data_dir)
    print(f"数据目录 {folder}，{len(samples)} 张图片，{len(labels)} 类", flush=True)
    if args.check_only:
        for name, _ in samples:
            read_image(folder / name)
        print("全部图片解码成功")
        return
    scores = predict(folder, samples, labels, args)
    save_results(rank_samples(samples, labels, scores), args.output_dir)


if __name__ == "__main__":
    main()
