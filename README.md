# 知屿｜本地文献与图像管理助手

知屿支持用中文或英文检索本地 PDF 和图片。输入研究问题，可以找到论文中的相关段落并跳转到对应页。输入画面描述，可以从图片库中查找匹配的照片。下载模型后，检索和分类均在本机运行，无需 API 密钥。

## 核心功能

| 功能 | 用法 |
| --- | --- |
| 文献检索 | 用自然语言或关键词搜索，按论文去重，查看匹配段落、页码和文件路径。 |
| 文件定位 | 按相关性只输出文件路径，或列出已索引的全部论文和图片。 |
| 自动归档 | 按自定义主题分类单篇论文或批量整理目录，支持移动前预览、同名保护和撤销。 |
| 图像检索 | 用中英文描述搜图，也可选中一张图片查找相似画面。 |
| 资料库管理 | 递归导入文件，跳过未修改的内容，支持收藏和收藏内搜索。 |

## 环境配置与依赖安装

建议使用 64 位 Python 3.11、8 GB 及以上内存。可直接用 CPU 运行。首次下载模型和样例需要网络，建议预留 3 GB 可用空间。

下载或克隆项目后，在包含 `main.py` 的项目根目录打开终端。以下示例使用 Windows 命令提示符（CMD）。

```bat
py -3.11 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

看到提示符前的 `(.venv)` 即可继续。在 PowerShell 中可使用 `.\.venv\Scripts\Activate.ps1` 激活环境，也可将下文的 `python` 替换为 `.\.venv\Scripts\python.exe` 直接运行。

### 准备模型与数据

**使用样例库**时，执行以下命令下载模型、[论文清单](papers.json)中的 50 篇 PDF 和 [COCO128](https://github.com/ultralytics/assets/releases/download/v0.0.0/coco128.zip) 的 128 张图片。然后分别建立索引。

```bat
python main.py prepare all
python main.py index_papers "data/papers"
python main.py index_images "data/images"
python main.py stats
```

**使用自己的资料**时，只需准备模型，再把下面的示例目录换成实际目录。路径包含空格时请保留引号。

```bat
python main.py prepare models
python main.py index_papers "my files/papers"
python main.py index_images "my files/photos"
```

索引命令只读取原文件。论文需要有可提取的文字层，扫描件需先做 OCR。图片支持 JPG、JPEG、PNG、WebP、BMP 和 TIFF。下载中断时可重新执行准备命令，程序会校验并跳过已完成的资源。

## 使用说明

### 1. 打开本地网页

```bat
python main.py serve
```

访问 [http://127.0.0.1:8765](http://127.0.0.1:8765)。环境和索引准备好后，也可以双击 `start.bat`。若端口已被占用，可运行 `python main.py serve --port 8766`，打开终端显示的地址。按 Ctrl+C 停止运行。

- **文献检索**　输入问题，选择返回数量，点击“打开原文”查看命中页。跳转页码需要 PDF 阅读器支持。
- **图像探索**　输入画面描述，点击缩略图查看原图，或点击“找相似”继续检索。
- **我的收藏**　点击结果旁的星标保存或取消收藏，在收藏页切换论文和图片。
- **智能归档**　使用样例库时，点击“预览分类”会将最多六篇论文复制到 `demo/`。核对主题后点击“移动副本”，需要恢复时点击“撤销上次移动”。请将该目录保留给演示使用。
- **更新索引**　网页按钮扫描 `data/papers/` 或 `data/images/`。其他目录可再次运行对应的命令行导入命令。

### 2. 检索论文与图片

```bat
python main.py search_paper "Transformer 的核心架构是什么？" -k 3
python main.py search_paper "如何从自然语言监督中学习图像表示？" --files-only
python main.py search_image "一只猫" --top-k 6
python main.py search_image "a giraffe" -k 4 --json
```

默认返回最相关的 5 个文件。`-k` 和 `--top-k` 指定数量，`--files-only` 只打印路径，`--json` 输出结构化结果。匹配分用于排序，不能解释为正确概率。

### 3. 添加单篇论文

以下命令使用样例副本和独立索引。第一条命令准备副本，第二条只预览，第三条实际分类并移动文件。

```bat
python main.py demo
python main.py --db-dir library/demo add_paper "demo/1706.03762 Attention Is All You Need.pdf" --topics "CV,NLP,RL" --dry-run
python main.py --db-dir library/demo add_paper "demo/1706.03762 Attention Is All You Need.pdf" --topics "CV,NLP,RL"
```

处理自己的论文时，将示例路径换成目标 PDF，去掉 `--db-dir library/demo` 即可使用默认资料库。`--topics` 支持中英文逗号分隔的自定义主题。

### 4. 批量整理与撤销

```bat
python main.py --db-dir library/demo organize_papers "demo" --topics "CV,NLP,多模态,生成模型,RL,具身智能" --dry-run
python main.py --db-dir library/demo organize_papers "demo" --topics "CV,NLP,多模态,生成模型,RL,具身智能"
python main.py --db-dir library/demo undo
```

**省略 `--dry-run` 会移动文件。** 批量整理会递归扫描 PDF，并在指定目录下按主题建立子目录。遇到同名文件会添加序号。移动操作需要文件系统支持硬链接。

`undo` 撤销最近一次移动，连续执行可按逆序撤销多个批次。也可在 `undo` 后追加返回的 `batch` 编号。文件已被修改或原路径被占用时会跳过并提示原因。`--db-dir` 必须放在子命令前，整理和撤销时应使用同一个索引目录。

### 5. 查看文件与维护索引

```bat
python main.py list paper
python main.py list image
python main.py stats
python main.py --help
python main.py organize_papers --help
```

日常更新只需再次运行 `index_papers` 或 `index_images`，未修改的文件会自动跳过。更换模型或修改预处理逻辑后，可在索引命令末尾添加 `--force` 重新编码。默认数据库为 `library/index.sqlite3`，其中包含文件路径和正文片段，请妥善保管。

## 技术选型

| 模块 | 技术与用途 |
| --- | --- |
| 文本语义检索 | [多语言 MiniLM](https://huggingface.co/Xenova/paraphrase-multilingual-MiniLM-L12-v2) 将问题和论文片段编码为 384 维向量，支持跨语言匹配。 |
| 图文匹配 | [Chinese CLIP ViT-B/16](https://huggingface.co/Xenova/chinese-clip-vit-base-patch16) 处理含汉字的查询，[CLIP ViT-B/32](https://huggingface.co/Xenova/clip-vit-base-patch32) 处理英文查询。图片分别保存两套 512 维特征。 |
| 论文分类 | MiniLM 比较正文与主题描述的语义相似度，结合首段权重和主题短语匹配选择目录。 |
| 本地推理 | ONNX Runtime 在 CPU 上执行量化模型，Tokenizers 负责分词。模型版本及校验信息见 [models.json](models.json)。 |
| 存储与检索 | SQLite 持久化文件记录、向量、收藏与移动日志。NumPy 计算归一化向量的点积，并结合英文术语匹配对文献排序。 |
| 文件解析与界面 | PyMuPDF 按页提取文字并生成封面，Pillow 负责图像预处理，Flask 与原生 JavaScript 提供本地网页。 |
