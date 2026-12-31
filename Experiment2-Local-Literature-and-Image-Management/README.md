# 实验二 · 基于多模态模型的本地文献与图像管理

[课程首页](../README.md) · [实验一](../Experiment1-CLIP-Noisy-Label-Detection-and-Correction/)

**知屿 · 本地文献与图像管理助手**

知屿支持用中文或英文检索本地 PDF 和图片。输入研究问题，可以找到论文中的相关段落并跳转到对应页。输入画面描述，可以从图片库中查找匹配的照片。下载模型后，检索和分类均在本机运行，无需 API 密钥。

**查看演示**　[PDF 报告](docs/report/实验二_基于多模态模型的本地文献与图像管理_实验报告.pdf) · [Word 报告](docs/report/实验二_基于多模态模型的本地文献与图像管理_实验报告.docx) · [演示视频](docs/video/演示视频.mp4) · [文献检索截图](docs/screenshots/papers.png) · [图像检索截图](docs/screenshots/images.png) · [分类目录截图](docs/screenshots/archive.png)

**运行项目**　[环境配置](#环境配置与依赖安装) · [六个核心命令](#六个核心命令) · [使用说明](#使用说明) · [常见问题](#常见问题)

**阅读代码**　[项目结构](#项目结构) · [技术选型](#技术选型)

## 核心功能

| 功能 | 用法 |
| --- | --- |
| 文献检索 | 用自然语言或关键词搜索，按论文去重，查看匹配段落、页码和文件路径。 |
| 文件定位 | 按相关性只输出文件路径，或列出已索引的全部论文和图片。 |
| 自动归档 | 按自定义主题分类单篇论文或批量整理目录，支持移动前预览、同名保护和撤销。 |
| 图像检索 | 用中英文描述搜图，也可选中一张图片查找相似画面。 |
| 资料库管理 | 递归导入文件，跳过未修改的内容，支持收藏和收藏内搜索。 |

## 项目结构

### 实验二目录中的文件

本页命令均在实验二子目录运行。仓库根目录的 [统一入口](../main.py) 也可调用本实验，传入文件路径时请以当前工作目录为准。

所有命令都从 [main.py](main.py) 进入。想了解检索结果怎么得到，可以从 [library.py](src/core/library.py) 的 `search()` 开始读。想修改归档规则，请查看 [organize.py](src/core/organize.py) 的 `GROUPS` 和 `predict()`。

```text
.
├── main.py                     命令行参数、子命令分派和结果输出
├── start.bat                   Windows 双击启动网页
├── requirements.txt            Python 依赖及版本
├── README.md                   安装、使用和维护说明
├── configs/
│   ├── models.json             模型版本、文件清单与校验值
│   └── papers.json             样例论文的 arXiv 编号及标题
├── src/
│   ├── config.py               数据、模型、索引路径和模型名称
│   ├── core/
│   │   ├── encoders.py         文本和图片预处理、模型推理、向量归一化
│   │   ├── library.py          PDF 分页分段、增量索引、相似度检索
│   │   └── organize.py         主题分类、重名保护、批次移动与撤销
│   ├── utils/
│   │   ├── download.py         下载模型、论文及 COCO128 样例
│   │   └── demo.py             从论文库复制归档演示用的 PDF
│   └── web/
│       ├── launch.py           检查本地端口并打开浏览器
│       ├── webapp.py           Flask 接口、收藏、文件预览和归档操作
│       ├── templates/
│       │   └── index.html      页面结构及交互控件
│       └── static/
│           ├── app.js          搜索请求、结果展示和按钮交互
│           └── style.css       页面布局与样式
├── tests/
│   ├── test_library.py         索引、检索、归档、撤销及网页测试
│   └── evaluate.py             样例检索评测，读取 COCO128 标签核对结果
└── docs/
    ├── report/                 PDF 和 Word 报告
    ├── video/                  演示视频.mp4
    ├── screenshots/            papers.png、images.png 和 archive.png
    └── results/                results.json，保存检索排名与命中统计
```

各 Python 包中的 `__init__.py` 用于标识包，目录树中已省略。点击 [配置清单](configs/)、[网页源码](src/web/)、[测试脚本](tests/) 或 [评测结果](docs/results/results.json) 可直接查看。

### 本地运行时生成的目录

刚克隆的仓库中没有以下目录。创建环境、准备资源和建立索引时，程序会按需创建它们。默认路径统一定义在 [src/config.py](src/config.py) 中。

| 目录 | 用途 |
| --- | --- |
| `.venv/`、`.cache/` | Python 虚拟环境和测试临时文件。 |
| `data/papers/`、`data/images/` | 样例 PDF 和解压后的图片。原始图片压缩包 `data/coco128.zip` 还用于评测。 |
| `data/demo/` | 网页与命令行演示使用的论文副本，分类后可在这里看到各主题子目录。 |
| `models/` | 下载到本机的模型权重、分词器和预处理配置。 |
| `storage/index.sqlite3` | 默认资料库，保存路径、正文片段、向量、收藏与移动记录。 |
| `storage/demo/index.sqlite3` | 演示库，单独记录样例副本的归档操作。 |

## 环境配置与依赖安装

建议使用 64 位 Python 3.11、8 GB 及以上内存。可直接用 CPU 运行。首次下载模型和样例需要网络，建议预留 3 GB 可用空间。

### 获取项目

以下为 Windows 命令提示符（CMD）示例。如果已下载整个仓库，直接进入 `Experiment2-Local-Literature-and-Image-Management` 目录，从“创建虚拟环境”开始。

```bat
git clone https://github.com/LuoJiaYi0727/Multimodal-Machine-Learning.git
cd Multimodal-Machine-Learning
cd Experiment2-Local-Literature-and-Image-Management
```

演示视频使用 Git LFS 存储，运行程序无需视频。若本地 MP4 只有几行文本，可直接打开 [视频文件页](docs/video/演示视频.mp4) 下载原文件。通过 Git 克隆的用户也可以安装 Git LFS 后在仓库内运行 `git lfs install --local` 和 `git lfs pull`。

### 创建虚拟环境

以下命令均在实验二子目录运行。

```bat
py -3.11 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

看到提示符前的 `(.venv)` 即可继续。在 PowerShell 中可使用 `.\.venv\Scripts\Activate.ps1` 激活环境，也可将下文的 `python` 替换为 `.\.venv\Scripts\python.exe` 直接运行。

### 准备模型与数据

**使用样例库**时，执行以下命令下载模型、[论文清单](configs/papers.json)中的 50 篇 PDF 和 [COCO128](https://github.com/ultralytics/assets/releases/download/v0.0.0/coco128.zip) 的 128 张图片。然后分别建立索引。

```bat
python main.py prepare all
python main.py index_papers "data/papers"
python main.py index_images "data/images"
python main.py stats
```

初次建立样例库时，`stats` 输出中的 `paper` 应为 50、`image` 应为 128。`chunks` 表示可检索的论文片段数，`favorites` 表示收藏数。再次导入相同目录时，未变化的文件会计入 `skipped`。若 `errors` 非空，可根据其中的文件名和原因逐项处理。

只需要部分样例时，可以用 `python main.py prepare papers` 或 `python main.py prepare images` 单独下载。模型可用 `python main.py prepare models` 单独准备。

**使用自己的资料**时，只需准备模型，再把下面的示例目录换成实际目录。路径包含空格时请保留引号。

```bat
python main.py prepare models
python main.py index_papers "my files/papers"
python main.py index_images "my files/photos"
```

索引命令只读取原文件。论文需要有可提取的文字层，扫描件需先做 OCR。图片支持 JPG、JPEG、PNG、WebP、BMP 和 TIFF。下载中断时可重新执行准备命令，程序会校验并跳过已完成的资源。

## 六个核心命令

下表使用样例目录。先完成资源准备，再按需执行命令。两条归档命令默认只做预览，实际移动与撤销见下文。

| 操作 | 可直接运行的示例 |
| --- | --- |
| 导入论文 | `python main.py index_papers "data/papers"` |
| 导入图片 | `python main.py index_images "data/images"` |
| 搜索论文 | `python main.py search_paper "Transformer 的核心架构是什么？" -k 3` |
| 以文搜图 | `python main.py search_image "一只猫" -k 6` |
| 单篇分类预览 | `python main.py add_paper "data/papers/1706.03762 Attention Is All You Need.pdf" --topics "CV,NLP,RL" --dry-run` |
| 批量分类预览 | `python main.py organize_papers "data/papers" --topics "CV,NLP,多模态,生成模型,RL,具身智能" --dry-run` |

**保留原件时请勿删除表格中的 `--dry-run`。** 想体验实际移动，请使用下面的 `data/demo/` 副本示例。

## 使用说明

### 1. 打开本地网页

```bat
python main.py serve
```

访问 [http://127.0.0.1:8765](http://127.0.0.1:8765)。环境和索引准备好后，也可以双击 `start.bat`。若端口已被占用，可运行 `python main.py serve --port 8766`，打开终端显示的地址。按 Ctrl+C 停止运行。

- **文献检索**　输入问题，选择返回数量，点击“打开原文”查看命中页。跳转页码需要 PDF 阅读器支持。
- **图像探索**　输入画面描述，点击缩略图查看原图，或点击“找相似”继续检索。
- **我的收藏**　点击结果旁的星标保存或取消收藏，在收藏页切换论文和图片。
- **智能归档**　使用样例库时，点击“预览分类”会将最多六篇论文复制到 `data/demo/`。核对主题后点击“移动副本”，需要恢复时点击“撤销上次移动”。请将该目录保留给演示使用。
- **更新索引**　网页按钮扫描 `data/papers/` 或 `data/images/`。其他目录可再次运行对应的命令行导入命令。

### 2. 检索论文与图片

```bat
python main.py search_paper "Transformer 的核心架构是什么？" -k 3
python main.py search_paper "如何从自然语言监督中学习图像表示？" --files-only
python main.py search_image "一只猫" --top-k 6
python main.py search_image "a giraffe" -k 4 --json
```

默认返回最相关的 5 个文件。`-k` 和 `--top-k` 指定数量，`--files-only` 只打印路径，`--json` 输出结构化结果。匹配分用于排序，不能解释为正确概率。

以第一条命令为例，在完整样例库中可以找到 *Attention Is All You Need* 第 2 页的自注意力描述。输出中的路径用于打开 PDF，页码用于定位原文。图片结果则给出相似度和图片路径。需要将结果交给其他程序处理时，可使用 `--json` 输出的 `score`、`path`、`page` 和 `snippet` 字段。

### 3. 添加单篇论文

以下命令使用样例副本和独立索引。第一条命令准备副本，第二条只预览，第三条实际分类并移动文件。

```bat
python main.py demo
python main.py --db-dir storage/demo add_paper "data/demo/1706.03762 Attention Is All You Need.pdf" --topics "CV,NLP,RL" --dry-run
python main.py --db-dir storage/demo add_paper "data/demo/1706.03762 Attention Is All You Need.pdf" --topics "CV,NLP,RL"
```

上述示例会将副本移动到 `data/demo/NLP/` 并更新演示库。再次运行同一条命令前，请先用 `python main.py --db-dir storage/demo undo` 将副本恢复到原位置。处理自己的论文时，将示例路径换成目标 PDF，去掉 `--db-dir storage/demo` 即可使用默认资料库。`--topics` 支持中英文逗号分隔的自定义主题。

### 4. 批量整理与撤销

可独立运行本节。先创建演示副本，预览每份 PDF 的目标目录，确认无误后再执行移动。最后一条命令恢复本次移动的文件。

```bat
python main.py demo
python main.py --db-dir storage/demo organize_papers "data/demo" --topics "CV,NLP,多模态,生成模型,RL,具身智能" --dry-run
python main.py --db-dir storage/demo organize_papers "data/demo" --topics "CV,NLP,多模态,生成模型,RL,具身智能"
python main.py --db-dir storage/demo undo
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

日常更新只需再次运行 `index_papers` 或 `index_images`，未修改的文件会自动跳过。更换模型或修改预处理逻辑后，可在索引命令末尾添加 `--force` 重新编码。默认数据库为 `storage/index.sqlite3`，其中包含文件路径和正文片段，请妥善保管。

### 6. 运行测试与检索评测

准备好模型后，在实验二子目录运行自动化测试。测试会使用临时文件和独立数据库。

```bat
python -m unittest discover -s tests -v
```

如需评测检索效果，先按“准备模型与数据”建立完整的样例库，再运行以下命令。若默认库混有个人文件，请使用 `--db-dir` 指定只收录样例的索引目录。

```bat
python -m tests.evaluate
```

如需让个人资料和评测数据完全分开，可按下列步骤单独建库。评测脚本读取 `data/coco128.zip` 中的标注，请保留该文件。

```bat
python main.py --db-dir storage/eval index_papers "data/papers"
python main.py --db-dir storage/eval index_images "data/images"
python -m tests.evaluate --db-dir storage/eval
```

## 常见问题

| 现象 | 处理方法 |
| --- | --- |
| 找不到 `main.py` 或 `tests.evaluate` | 回到与 `README.md` 同级的实验二子目录。评测使用 `python -m tests.evaluate`。 |
| 提示缺少 Python 包 | 激活项目虚拟环境后执行 `python -m pip install -r requirements.txt`，再执行 `python -m pip check`。 |
| 下载完成但搜索为空 | 先执行 `python main.py stats`。若对应数量为 0，运行导入命令。若移动过项目或原件，重新索引当前目录，并确认查询与导入使用了相同的 `--db-dir`。 |
| PDF 导入提示缺少文字层 | 先用 OCR 工具生成可选择文字的 PDF，再重新导入。加密 PDF 需先取得可读取的副本。 |
| 网页看不到独立库的内容 | 例如要查看评测库，可执行 `python main.py --db-dir storage/eval serve --port 8766`，再访问 [对应端口](http://127.0.0.1:8766)。 |
| 撤销提示文件占用或已修改 | 核对原路径、分类后的文件和本次操作所用的数据库。程序会保留冲突文件，避免覆盖已有内容。 |

## 技术选型

| 模块 | 技术与用途 |
| --- | --- |
| 文本语义检索 | [多语言 MiniLM](https://huggingface.co/Xenova/paraphrase-multilingual-MiniLM-L12-v2) 将问题和论文片段编码为 384 维向量，支持跨语言匹配。 |
| 图文匹配 | [Chinese CLIP ViT-B/16](https://huggingface.co/Xenova/chinese-clip-vit-base-patch16) 处理含汉字的查询，[CLIP ViT-B/32](https://huggingface.co/Xenova/clip-vit-base-patch32) 处理英文查询。图片分别保存两套 512 维特征。 |
| 论文分类 | 从首个有文字的页面提取标题和摘要线索。MiniLM 比较文本片段与主题描述的语义相似度，结合首段权重和短语匹配选择目录。 |
| 本地推理 | ONNX Runtime 在 CPU 上执行量化模型，Tokenizers 负责分词。模型版本及校验信息见 [models.json](configs/models.json)。 |
| 存储与检索 | SQLite 持久化文件记录、向量、收藏与移动日志。NumPy 计算归一化向量的点积，并结合英文术语匹配对文献排序。 |
| 文件解析与界面 | PyMuPDF 按页提取文字并生成封面，Pillow 负责图像预处理，Flask 与原生 JavaScript 提供本地网页。 |
