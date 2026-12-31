"""Reproducible retrieval checks. COCO labels are only opened here."""
import json
import zipfile
from pathlib import Path

from src.config import DATA, STORAGE
from src.core.library import catalog, connect, search, stats

# Simple one-object queries. A hit means >=1 photo with that class in the first k.
QUERIES = [
    (1,"自行车"),(2,"汽车"),(3,"摩托车"),(4,"飞机"),(5,"一辆公交车"),(6,"火车"),(7,"卡车"),
    (8,"船"),(9,"红绿灯"),(14,"一只鸟"),(15,"一只猫"),(16,"一只狗"),(17,"马"),(18,"绵羊"),
    (19,"牛"),(20,"大象"),(21,"熊"),(22,"一群斑马"),(23,"长颈鹿"),(25,"雨伞"),
    (1,"a bicycle"),(2,"a car"),(3,"a motorcycle"),(4,"an airplane"),(5,"a bus"),
    (6,"a train"),(7,"a truck"),(8,"a boat"),(9,"a traffic light"),(14,"a bird"),
    (15,"a cat"),(16,"a dog"),(17,"a horse"),(18,"a sheep"),(19,"a cow"),
    (20,"an elephant"),(21,"a bear"),(22,"a zebra"),(23,"a giraffe"),(25,"an umbrella")
]
PAPERS = [
    ("Transformer 的核心架构是什么？","1706.03762"),
    ("如何用残差学习训练更深的神经网络？","1512.03385"),
    ("如何从自然语言监督中学习图像表示？","2103.00020"),
    ("如何通过扩散过程去噪生成图片？","2006.11239"),
    ("How does proximal policy optimization work?","1707.06347"),
    ("How can a robot learn a vision-language-action model?","2406.09246"),
]


def evaluate(db):
    if any(Path(r["path"]).parent != DATA/(k+"s") for k in ("paper","image") for r in catalog(db,k)):
        raise ValueError("请用 --db-dir 指定的独立库执行评测，库内只应有课程数据。")
    if len(catalog(db,"paper"))!=50 or len(catalog(db,"image"))!=128:
        raise ValueError("请先完整索引课程数据")
    report = {"library":stats(db)}
    labels = {}
    with zipfile.ZipFile(DATA/"coco128.zip") as z:
        for name in z.namelist():
            if name.startswith("coco128/labels/train2017/") and name.endswith(".txt"):
                labels[Path(name).stem] = {int(line.split()[0]) for line in z.read(name).decode().splitlines() if line.strip()}
    for lang, queries in (("zh",QUERIES[:20]),("en",QUERIES[20:])):
        ranks = {}
        for cat,q in queries:
            if not any(cat in s for s in labels.values()):
                continue
            ids = [Path(x["path"]).stem for x in search(db,"image",q,5)]
            ranks[q] = next((n for n,i in enumerate(ids,1) if cat in labels.get(i,set())),None)
        report[lang] = {"n":len(ranks),"hit1":sum(v==1 for v in ranks.values()),
                        "hit5":sum(bool(v) for v in ranks.values()),"rank":ranks}
    report["paper"] = []
    for q,key in PAPERS:
        rows = search(db,"paper",q,5)
        ids = [Path(x["path"]).name.split()[0] for x in rows]
        report["paper"].append(dict(query=q,target=key,rank=ids.index(key)+1 if key in ids else None,
                                    first=ids[0],page=rows[0]["page"]))
    return report


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--db-dir",type=Path,default=STORAGE)
    print(json.dumps(evaluate(connect(parser.parse_args().db_dir)),ensure_ascii=False,indent=2))
