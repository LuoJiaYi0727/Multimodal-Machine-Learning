# 多模态机器学习 · Multimodal Machine Learning

两个实验分别研究图文匹配的两种用途。实验一用图像和类别名称的相似度查找疑似错标。实验二把论文和图像建立成可检索的本地资料库，支持中英文查询与按主题归档。

| 实验与代码 | 使用说明 | 报告与演示 |
| --- | --- | --- |
| [实验一 · 基于 CLIP 的图像噪声标签检测与纠正](Experiment1-CLIP-Noisy-Label-Detection-and-Correction/) | [数据检查与模型推理](Experiment1-CLIP-Noisy-Label-Detection-and-Correction/README.md) | [PDF 报告](Experiment1-CLIP-Noisy-Label-Detection-and-Correction/docs/实验一_基于CLIP的图像噪声标签检测与纠正_实验报告.pdf) · [50 条候选](Experiment1-CLIP-Noisy-Label-Detection-and-Correction/outputs/noisy_50.json) · [完整排名](Experiment1-CLIP-Noisy-Label-Detection-and-Correction/outputs/ranking.csv) |
| [实验二 · 基于多模态模型的本地文献与图像管理](Experiment2-Local-Literature-and-Image-Management/) | [安装、六个核心命令与网页操作](Experiment2-Local-Literature-and-Image-Management/README.md) | [PDF 报告](Experiment2-Local-Literature-and-Image-Management/docs/report/实验二_基于多模态模型的本地文献与图像管理_实验报告.pdf) · [Word 报告](Experiment2-Local-Literature-and-Image-Management/docs/report/实验二_基于多模态模型的本地文献与图像管理_实验报告.docx) · [运行截图](Experiment2-Local-Literature-and-Image-Management/docs/screenshots/) · [演示视频](Experiment2-Local-Literature-and-Image-Management/docs/video/演示视频.mp4) |

## 获取项目

以下示例使用 Python 3.11 和 Windows 命令提示符。仓库已包含实验一的 441 张图片和标注。实验二的模型及样例数据由准备命令下载。演示视频由 Git LFS 管理，运行代码不依赖视频。

```bat
git clone https://github.com/LuoJiaYi0727/Multimodal-Machine-Learning.git
cd Multimodal-Machine-Learning
```

两个实验分别使用 PyTorch 和 ONNX Runtime。以下两组命令都从仓库根目录开始，各自创建独立环境。

## 实验一 · 图像噪声标签检测与纠正

[detect_noise.py](Experiment1-CLIP-Noisy-Label-Detection-and-Correction/detect_noise.py) 将每张图片与 97 个类别的描述匹配，综合原标签排名和相似度差距，选出 50 个疑似错标样本，并给出建议类别。

```bat
cd Experiment1-CLIP-Noisy-Label-Detection-and-Correction
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe detect_noise.py --check-only
.venv\Scripts\python.exe detect_noise.py --output-dir runs\new
cd ..
```

只核对数据时，运行到 `--check-only` 即可。完整推理会在首次运行时下载 CLIP 权重。新结果写入 `runs/new/`，已提交的 [outputs/](Experiment1-CLIP-Noisy-Label-Detection-and-Correction/outputs/) 保持不变。

## 实验二 · 本地文献与图像管理

[main.py](main.py) 在仓库根目录提供实验二的统一命令行入口。下列示例在根目录直接运行。进入实验二子目录时，请使用[该目录下的命令和相对路径](Experiment2-Local-Literature-and-Image-Management/README.md#六个核心命令)。

```bat
set "LAB2=Experiment2-Local-Literature-and-Image-Management"
py -3.11 -m venv "%LAB2%\.venv"
call "%LAB2%\.venv\Scripts\activate.bat"
python -m pip install -r "%LAB2%\requirements.txt"
python main.py prepare all
python main.py index_papers "%LAB2%\data\papers"
python main.py index_images "%LAB2%\data\images"
python main.py search_paper "Transformer 的核心架构是什么？" -k 3
python main.py search_image "一只猫" -k 6
python main.py demo
python main.py --db-dir "%LAB2%\storage\demo" add_paper "%LAB2%\data\demo\1706.03762 Attention Is All You Need.pdf" --topics "CV,NLP,RL" --dry-run
python main.py --db-dir "%LAB2%\storage\demo" organize_papers "%LAB2%\data\demo" --topics "CV,NLP,多模态,生成模型,RL,具身智能" --dry-run
python main.py serve
```

访问 [本地网页](http://127.0.0.1:8765) 体验检索、图片预览、收藏和归档。分类示例使用 `--dry-run` 预览，实际移动副本和撤销的步骤见[实验二操作说明](Experiment2-Local-Literature-and-Image-Management/README.md#使用说明)。日后也可双击实验二目录下的 [start.bat](Experiment2-Local-Literature-and-Image-Management/start.bat)。

## 文件与数据

- 实验一的 [experiment_1_infos.json](Experiment1-CLIP-Noisy-Label-Detection-and-Correction/experiment_1_infos.json) 是原始标注。[reviewed_50.json](Experiment1-CLIP-Noisy-Label-Detection-and-Correction/reviewed_50.json) 是单独的人工复核记录，不参与模型推理。
- 实验二的 [src/](Experiment2-Local-Literature-and-Image-Management/src/) 存放算法和网页源码，[configs/](Experiment2-Local-Literature-and-Image-Management/configs/) 存放下载清单，[tests/](Experiment2-Local-Literature-and-Image-Management/tests/) 包含测试与评测脚本，[docs/](Experiment2-Local-Literature-and-Image-Management/docs/) 存放展示材料与评测结果。
- 虚拟环境、下载的模型和个人索引均在本机生成。若演示视频显示为文本指针，可打开上方视频链接下载原件，或安装 Git LFS 后在仓库根目录运行 `git lfs pull`。
