# 知屿 · 本地多模态文献与图像助手

**Literature-and-Image-Assitant**

用中文提问，找到英文论文中的相关段落，直接打开对应页。输入“一只猫”或 “a giraffe”，从本地照片中检索相似画面。指定研究主题后，还可以预览并整理 PDF 所在的目录。

本项目是多模态课程实验二的实现。命令行和网页共用检索、分类和存储代码。模型下载完成后，搜索和分类均在本地 CPU 上运行，无需 API 密钥、训练或独立数据库服务。

**导航**　[快速运行](#快速运行) · [六个评测命令](#六个评测命令) · [方法](#方法) · [实验报告与运行截图](#实验报告与运行截图) · [测试与限制](#测试与限制)

## 快速运行

在项目根目录打开终端。实测环境为 Windows、Python 3.11.9、Intel Core i5-1240P、16 GB 内存。建议使用 Python 3.11 的 64 位版本，预留约 3 GB 空间。模型与数据首次下载需要网络，建库时间取决于 PDF 的页数和 CPU 性能。

### Windows PowerShell

把仓库放在 D 盘，在仓库根目录创建独立环境。直接调用解释器可以绕过激活脚本的执行策略问题。

~~~powershell
py -3.11 -m venv .venv
$env:PYTHONUTF8 = "1"
$env:PIP_CACHE_DIR = "$PWD\.cache\pip"
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -i https://pypi.org/simple -r requirements.txt
& $python main.py prepare all
& $python main.py index_papers .\data\papers
& $python main.py index_images .\data\images
& $python main.py serve
~~~

已有环境、模型和索引时，直接双击 **start.bat**，或运行以下命令。网页地址为 [http://127.0.0.1:8765](http://127.0.0.1:8765)，关闭服务按 Ctrl+C。

~~~powershell
.\.venv\Scripts\python.exe main.py serve
~~~

下文的 python 指项目虚拟环境中的解释器。未激活时可以把 python 替换为 .\.venv\Scripts\python.exe 。

### Linux 或租用服务器

~~~bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py prepare all
python main.py index_papers data/papers
python main.py index_images data/images
python main.py serve
~~~

服务器上运行时，在自己电脑的另一个终端执行以下命令，将 user 和 host 替换为登录账户和主机名，然后访问同一个本地网址。服务只监听回环地址，避免公开资料库。

~~~bash
ssh -N -L 8765:127.0.0.1:8765 user@host
~~~

默认推理后端为 ONNX Runtime CPU。租用 GPU 不会自动加速此版本。远程运行只需上传仓库代码，在服务器上重新下载公开资源和建立索引。不要跨机器复制虚拟环境或包含本机绝对路径的数据库。

### 数据选择

- 只使用自己的文件时，先执行 `python main.py prepare models`，再对自己的目录运行索引命令。索引不会移动原文件。
- `prepare all` 下载三个量化模型，以及课程清单中的 [50 篇 arXiv 论文](papers.json) 和 [COCO128](https://github.com/ultralytics/assets/releases/download/v0.0.0/coco128.zip)。也可用 prepare papers 或 prepare images 单独下载。图片从压缩包中的 coco128/images/train2017 提取到 data/images。
- 权重和分词器存在 models，下载时按 [模型清单](models.json) 校验。支持通过环境变量 HF_ENDPOINT 指向可访问的兼容模型源。中断后重复运行准备命令，会跳过已通过校验的资源。
- 模型、原始数据、历史记录和本地数据库均由 .gitignore 排除。课程示例只用于实验，原始文件的权利归各自作者。仓库只附复现所需清单、代码、截图和评测记录。

## 六个评测命令

在项目根目录调用 main.py。以下分类示例先运行 demo 创建副本，避免改变原始论文库。

~~~bash
python main.py index_papers "data/papers"
python main.py index_images "data/images"
python main.py search_paper "Transformer 的核心架构是什么？" -k 3
python main.py search_image "一只猫" --top-k 6

python main.py demo
python main.py --db-dir library/demo add_paper "demo/1706.03762 Attention Is All You Need.pdf" --topics "CV,NLP,RL"
python main.py --db-dir library/demo organize_papers demo --topics "CV,NLP,多模态,生成模型,RL,具身智能" --dry-run
python main.py --db-dir library/demo organize_papers demo --topics "CV,NLP,多模态,生成模型,RL,具身智能"
~~~

| 命令 | 行为 |
| --- | --- |
| index_papers | 递归读取 PDF。返回新增、跳过和错误明细。 |
| index_images | 递归读取 JPG、JPEG、PNG、WebP、BMP、TIFF。 |
| search_paper | 按论文去重，输出路径、匹配分、页码和段落。 |
| search_image | 中文自动使用 Chinese CLIP，英文使用 CLIP。返回匹配图像的路径。 |
| add_paper | 使用第一页有效正文分类，加入索引并移动到主题目录。 |
| organize_papers | 递归扫描 PDF 并归档到指定目录下的主题子目录。已在目标目录的文件不会重复移动。 |

**移动前建议先预演。** 两个分类命令都支持 --dry-run，省略此参数会实际移动文件。--topics 支持中英文逗号，也能指定自己的主题。重名自动添加序号。移动使用同一文件系统的硬链接再删除旧路径，适用于 NTFS、ext4 等支持硬链接的磁盘。

~~~bash
python main.py --db-dir library/demo undo
python main.py --db-dir library/demo undo
python main.py stats
python main.py list paper
python main.py search_paper "如何从自然语言监督中学习图像表示？" --files-only
python main.py search_image "a giraffe" -k 4 --json
python main.py --help
~~~

上面两次 undo 按逆序撤销批量和单篇操作，也可在 undo 后填写具体的 batch 编号。文件内容改变或原路径被占用时会跳过并报错。--db-dir 是全局参数，放在子命令前，操作同一个库时需要保持一致。默认数据库位于 library/index.sqlite3。

**网页操作**

1. 在“文献检索”输入问题，点击“打开原文”查看 PDF 对应页。PDF 阅读器需支持页码跳转。
2. 在“图像探索”输入场景描述，点击缩略图打开原图。“找相似”在两套图像向量中综合查找，排除当前图。
3. 点击星标保存或取消收藏，在“我的收藏”中按类型搜索。将新文件放进 data/papers 或 data/images 后，在相应页面点击“更新索引”。其他目录使用命令行导入。
4. 在“智能归档”点击“预览分类”，确认后点击“移动副本”，可再点击“撤销上次移动”。网页只对 demo 目录执行归档，主库保持不变。请将 demo 目录保留给演示使用。

## 方法

| 模块 | 实现和选择理由 |
| --- | --- |
| 文本 | [多语言 MiniLM](https://huggingface.co/Xenova/paraphrase-multilingual-MiniLM-L12-v2) 输出 384 维语义向量，便于中文问题检索英文段落。 |
| 图文 | [Chinese CLIP ViT-B/16](https://huggingface.co/Xenova/chinese-clip-vit-base-patch16) 与 [CLIP ViT-B/32](https://huggingface.co/Xenova/clip-vit-base-patch32) 各产生 512 维特征。按查询语言在对应空间匹配。 |
| 推理 | ONNX Runtime 执行量化模型。只需 CPU，可通过环境变量 LOCAL_THREADS 调整单模型线程数，默认 4。 |
| 存储 | SQLite 保存文件元数据、片段、向量、收藏和归档日志。NumPy 对归一化向量做精确点积计算。课程规模下不需要外部向量服务。 |
| 交互 | PyMuPDF 提取文字和渲染封面，Pillow 处理图像方向与缩放，Flask 和原生 JavaScript 提供本地界面。 |

**论文检索**　先按 PDF 物理页提取文本，再在页内切分。英文窗口约 415 字符，中文密集段约 110 字符，相邻窗口约重叠六分之一。MiniLM 最长输入为 128 个 token，去除填充影响后池化并归一化。每个片段与查询计算余弦相似度，英文术语在片段或文件标题中出现时另加少量分数。每篇只保留分数最高的片段。因此页面中的匹配分用于排序，不能解释为概率。

**分类**　从第一页含文字的页面提取标题和摘要附近内容，将候选主题和片段送入同一个文本模型。首段相似度权重为 55%，各段平均相似度权重为 45%，再加主题短语匹配分。常见缩写会展开成研究方向及相关术语。自定义主题直接使用输入的描述。取最高分主题，跨领域论文建议先查看预演。

**图像检索**　图片按两个模型各自的配置缩放、裁剪和归一化。用图像编码器建立离线特征库，搜索时把输入文字投影到对应图文空间，再按余弦相似度降序排列。输入包含汉字时选择中文模型。以图搜图取两套模型相似度的平均。图像文件名和 COCO 标注均不参与检索。

**增量更新**　用路径、大小和修改时间判断文件是否变化，内容哈希相同的副本可复用已有向量。每个文件单独提交数据库事务，单个损坏文件不会使之前的结果丢失。改变模型或预处理逻辑后应给索引命令加 --force 重算。

## 实验报告与运行截图

### 1. 数据与指标

在上述 Windows 笔记本上用 CPU 完成建库。50 篇 PDF 共生成 **16,825 个片段**，128 张图片均完成双模型编码。重复导入跳过全部 178 个文件，未出现索引错误。以下为本次运行的实测结果，详细查询、参考论文和排名见 [results.json](docs/results.json)。

| 任务 | 查询数 | 首位命中 | 前五命中 |
| --- | ---: | ---: | ---: |
| 论文检索 | 6 | 3/6 | 5/6 |
| 中文搜图 | 18 | 12/18 | 18/18 |
| 英文搜图 | 18 | 11/18 | 18/18 |

论文检索用 6 个自拟问题，每个只指定一篇参考论文。搜图选取 20 个物体类别，剔除 COCO128 中没有对应标注的类别后，保留 18 组中英文查询。只在评测时使用压缩包内的标签。前五命中指前五个结果中至少有一个满足条件。样本量小，且部分查询也用于开发检查，结果只说明本次演示数据上的表现。

### 2. 跨语言文献检索

查询“Transformer 的核心架构是什么？”，首条命中 *Attention Is All You Need* 第 2 页。片段提到模型依靠自注意力计算输入输出的表示，点击即可查看上下文。问题“如何通过扩散过程去噪生成图片？”未在前五条找到指定的 DDPM 论文，说明语义相关性不一定能定位到预期的原始工作。

![文献检索结果及命中页码](docs/papers.png)

### 3. 以文搜图

输入“一只猫”，前四张为猫，第五、六张为狗。输入“大象”时首条误匹配，第二条才命中。这类例子也说明查看多个候选结果的价值。

![输入一只猫后的前六张图片](docs/images.png)

### 4. 自动归档与撤销

对六篇示例副本执行真实移动，得到下图的目录结构，随后撤销。ResNet 进入 CV，Transformer 进入 NLP，PPO 进入 RL，OpenVLA 进入具身智能，CLIP 进入多模态，DDPM 进入生成模型。另用重命名后的三个副本验证了单文件添加、批量归档和恢复原路径。演示样例的分类结果不能代表所有论文的分类准确率。

![分类移动之后的 demo 目录](docs/archive.png)

## 测试与限制

~~~bash
python -m unittest -v
python evaluate.py
~~~

自动化测试需要提前准备好模型。评测脚本要求使用仅含课程数据的索引和原始 coco128.zip。若主库已加入个人资料，可用以下命令创建独立评测库，前提是 data 下仍只包含课程数据。

~~~bash
python main.py --db-dir library/eval index_papers data/papers
python main.py --db-dir library/eval index_images data/images
python evaluate.py --db-dir library/eval
~~~

- 检索返回论文原文和出处，不自动生成问答结论。扫描件需先 OCR，密码保护的 PDF 需先解密。
- 网页查询会跳过已从磁盘删除的文件。统计数字来自索引表，手动移除文件后可能仍包含旧记录。需要完全重建时可换用新的 --db-dir。
- 精确搜索需要读取向量矩阵。面对更大规模的个人库，可考虑分批计算或接入近似最近邻索引。
- 本地数据库含绝对路径与论文内容，应保持私有。服务用于个人电脑或 SSH 隧道访问，请勿直接暴露到公网。
