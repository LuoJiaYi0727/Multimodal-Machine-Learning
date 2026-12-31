# 实验一 · 基于 CLIP 的图像噪声标签检测与纠正

[课程首页](../README.md) · [实验报告](docs/实验一_基于CLIP的图像噪声标签检测与纠正_实验报告.pdf) · [模型筛选清单](outputs/noisy_50.json) · [完整排名](outputs/ranking.csv) · [实验二](../Experiment2-Local-Literature-and-Image-Management/)

本实验使用预训练 CLIP 匹配图像与类别描述。给定 441 张图像、97 个类别以及题目指定的 50 个错标名额，程序为所有样本计算可疑度，再为排名前 50 的图像建议替代标签。推理无需训练。候选数量由题目给定，不能据此推断准确率。

## 文件导航

| 文件或目录 | 用途 |
| --- | --- |
| [detect_noise.py](detect_noise.py) | 检查数据、编码图文、计算可疑度并保存结果。 |
| [requirements.txt](requirements.txt) | PyTorch、Transformers 和 Pillow 的依赖版本。 |
| [Experiment1_Image/](Experiment1_Image/) | 441 张原始 JPEG 图像，文件名与标注对应。 |
| [experiment_1_infos.json](experiment_1_infos.json) | `filename` 是图片文件名，`annotation_cls` 是给定类别。 |
| [outputs/noisy_50.json](outputs/noisy_50.json) | 50 条模型预测，`image_name` 是图片文件名，`label` 是建议的纠正类别。 |
| [outputs/ranking.csv](outputs/ranking.csv) | 441 条完整排名，含原标签、建议类别、相似度、原标签排名和前三个预测类别。`selected=1` 表示入选。 |
| [reviewed_50.json](reviewed_50.json) | 人工看图复核并结合文件名前缀核对类别的记录。未用于推理，不能作为官方真值。 |
| [docs/](docs/) | PDF 实验报告。 |

## 环境与数据检查

进入实验一目录后，用 Python 3.11 创建环境。以下为 Windows 命令提示符示例。

```bat
py -3.11 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python detect_noise.py --check-only
```

检查程序会核对文件名、类别数量并逐张解码。预期看到 441 张图片、97 类和“全部图片解码成功”。只做数据检查时可仅安装 Pillow。若已有合适的 PyTorch 环境，可直接安装依赖并检查数据。

## 推理与复核

```bat
python detect_noise.py --output-dir runs/new
```

默认使用 `openai/clip-vit-large-patch14`，批大小为 16。首次运行会下载模型，默认优先使用 CUDA，无可用 GPU 时使用 CPU。以下命令展示不同运行方式，可按需选择。

```bat
python detect_noise.py --device cpu --batch-size 4 --output-dir runs/cpu
python detect_noise.py --model openai/clip-vit-base-patch32 --batch-size 4 --output-dir runs/base
python detect_noise.py --model "models/clip" --output-dir runs/local
```

最后一条命令需要先在 `models/clip/` 放入完整的本地模型、配置、预处理器和分词器。可用 `--data-dir` 指向另一份相同结构的数据。省略 `--output-dir` 时会覆盖 `outputs/` 中的同名结果。

打开新输出的 `ranking.csv`，按 `noise_score` 降序查看样本。将 `image_name` 与图片目录中的文件对应，比较 `original_label` 和 `suggested_label`，重点查看第 50 名附近的样本。

## 方法

1. 从标注中提取 97 个完整类别名。为每类构造五条英文提示，包含简短描述和完整标签。对每条 CLIP 文本向量做 L2 归一化，取平均后再次归一化。
2. 对每张图片分别编码默认中心裁剪视图和补边保留全图的视图。将两个归一化图像向量相加并归一化，计算与每类文本的余弦相似度。文件名只用于定位图片和记录结果。程序不读取复核清单。
3. 设原标签相似度为 s，其他类别中最高相似度为 b，原标签在全部类别中的排名为 r（第一名为 1），该图 97 个相似度的标准差为 σ。可疑度为 `(b - s) / max(σ, 1e-8) + ln(r)`。原标签排名越靠后、替代类别领先越多，图像越可疑。这个分数用于排序，不代表错标概率。
4. 按题目给出的数量取前 50 张，用最佳替代类别作预测纠正标签。建议结合原图查看排名第 50 名附近的样本，以及模型与复核清单有分歧的样本。没有官方答案时，不能仅由输出条数判断准确率。
