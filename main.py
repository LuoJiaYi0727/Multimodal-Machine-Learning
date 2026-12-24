"""Unified CLI for the course and local web viewer."""
import argparse
import json
import shutil
import sys
from pathlib import Path

from download import DATA, ROOT, prepare
from library import catalog, connect, index, search, stats
from organize import DEFAULT, organize, undo


def demo_files():
    folder = ROOT / "demo"
    folder.mkdir(exist_ok=True)
    keys = ("1512.03385", "1706.03762", "1707.06347", "2103.00020", "2006.11239", "2406.09246")
    for key in keys:
        p = next((DATA / "papers").glob(key+" *.pdf"), None)
        if p and not any(folder.rglob(p.name)):
            shutil.copy2(p,folder / p.name)
    return folder


def cli():
    parser = argparse.ArgumentParser(description="知屿 · 本地文献与图像助手")
    parser.add_argument("--db-dir", type=Path, default=ROOT/"library", help="独立索引和归档记录目录")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prepare", help="准备模型或课程数据").add_argument("target", nargs="?", default="all",
                    choices=("all","models","data","papers","images"))
    for kind in ("paper","image"):
        p = sub.add_parser(f"index_{kind}s", help="递归导入，默认增量更新")
        p.add_argument("path", type=Path)
        p.add_argument("--force", action="store_true", help="重新编码")
        p = sub.add_parser(f"search_{kind}", help="自然语言检索")
        p.add_argument("query")
        p.add_argument("-k","--top-k", type=int, default=5)
        p.add_argument("--files-only", action="store_true")
        p.add_argument("--json", action="store_true")
    for cmd in ("add_paper","organize_papers"):
        p = sub.add_parser(cmd, help="分类并移动 PDF")
        p.add_argument("path",type=Path)
        p.add_argument("--topics",default=DEFAULT)
        p.add_argument("--dry-run", action="store_true",help="预演，不移动文件")
    sub.add_parser("undo",help="撤销上次或指定批次的移动").add_argument("batch",nargs="?")
    sub.add_parser("stats",help="查看库统计")
    sub.add_parser("demo",help="复制最多六篇课程样例到 demo 文件夹")
    sub.add_parser("list",help="列出已索引文件").add_argument("kind", choices=("paper","image"))
    sub.add_parser("serve",help="启动本地网页").add_argument("--port",type=int,default=8765)
    args = parser.parse_args()
    cmd = args.cmd
    if cmd == "prepare":
        prepare(args.target)
        print("资源已就绪")
        return
    if cmd == "demo":
        print(demo_files())
        return
    if cmd == "serve":
        from webapp import create_app
        create_app(args.db_dir).run(host="127.0.0.1", port=args.port, threaded=True, debug=False)
        return
    db = connect(args.db_dir)
    if cmd.startswith("index_"):
        result = index(db,args.path,cmd[6:-1],args.force)
    elif cmd.startswith("search_"):
        if args.top_k < 1:
            parser.error("top-k 必须为正整数")
        result = search(db,cmd[7:],args.query,args.top_k)
        if not args.json:
            for n,row in enumerate(result,1):
                if args.files_only:
                    print(row["path"])
                else:
                    page = f' · 第 {row["page"]} 页' if row["page"] else ""
                    print(f'{n}. [{row["score"]:.4f}]{page} {row["path"]}')
                    if row["snippet"]:
                        print("   "+row["snippet"])
            if not result:
                print("没有可用文件，请先建立索引。",file=sys.stderr)
            return
    elif cmd in ("add_paper","organize_papers"):
        result = organize(db,args.path,args.topics,args.dry_run,cmd=="add_paper")
    elif cmd=="undo":
        result = undo(db,args.batch)
    elif cmd=="list":
        for row in catalog(db,args.kind):
            print(row["path"])
        return
    else:
        result = stats(db)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if isinstance(result,dict) and result.get("errors"):
        return 1


if __name__ == "__main__":
    try:
        sys.exit(cli())
    except Exception as exc:
        print("操作失败",exc,file=sys.stderr)
        sys.exit(1)
