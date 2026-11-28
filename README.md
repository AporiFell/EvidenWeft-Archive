# EvidenWeft Archive

[![MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Research archive](https://img.shields.io/badge/artifacts-experiment%20archive-2b7a4b)](post-0.6.0/)
[![Citation](https://img.shields.io/badge/citation-CITATION.cff-5865F2)](CITATION.cff)

EvidenWeft Archive 保存离线视频观察研究的协议、数据、诊断和结果。它用于追踪一次实验用过什么输入、生成了什么证据、哪些结论获得支持，以及失败发生在哪一环。可执行源码分别发布在 [EvidenWeft](https://github.com/duahciM/EvidenWeft) 和 [dsh-VisuReach](https://github.com/duahciM/dsh-visureach)。

## 从哪里开始

| 想找什么 | 入口 |
|---|---|
| 0.6.0、DACF-AMR 和阶段一至八 | [0.6.0 以来的研究索引](post-0.6.0/) |
| DSH 插件迁出的实验源码及对应数据 | [DSH 插件研究归档](dsh-plugin/) |
| 更早的项目与版本 | [历史索引](INDEX.md) · [原有记录清单](reproducibility/inventory.json) |
| 最新实测以及结果边界 | [阶段八报告](post-0.6.0/partial_modules_stage8/STAGE8_REPORT.md) · [评分数据](post-0.6.0/partial_modules_stage8/evaluation.json) |
| 公开素材与工件校验 | [生成式合成素材](post-0.6.0/SYNTHETIC_FIXTURES.json) · [公开归档清单](post-0.6.0/PUBLICATION_MANIFEST.json) |

## 数据如何组织

一个研究快照通常从封存协议与源标识开始，分别保留预测、实际操作收据、独立评分、失败与复现核验。原视频、派生图片、计算结果和文字线索有不同的证据范围。哈希用于验证来源或导出文件，语义结论仍需检查现场图像和对应证据。标签描述的是本次所见结果，未观测或无法判定的情况单独保留。

| 目录 | 内容 |
|---|---|
| [post-0.6.0/](post-0.6.0/) | 0.6.0 以来的协议、评分、日志和合成素材 |
| [dsh-plugin/](dsh-plugin/) | DSH 插件相关实验源码、快照清单及数据索引 |
| [experiments/](experiments/) · [integration/](integration/) | 研究报告与插件工程验收 |
| [observations/](observations/) · [failure-cases/](failure-cases/) | 工具记录、证据收据与失败归因 |
| [evaluations/](evaluations/) · [protocols/](protocols/) | 对照、消融和封存协议 |
| [datasets/](datasets/) · [reproducibility/](reproducibility/) | 来源记录、实验清单和核验 |

## 测试与复现

### 1. 校验公开归档

用 Git、Python 3.12 和 Python 标准库即可校验归档，无需模型或账号。将下列代码保存为 `verify_archive.py`，从 Archive 仓库根运行 `python verify_archive.py`。校验按文件字节进行，初次检出可使用 `git -c core.autocrlf=false clone https://github.com/duahciM/EvidenWeft-Archive.git` 保留原换行符。

~~~python
import hashlib
import json
from pathlib import Path

base = Path("post-0.6.0")
published = json.loads((base / "PUBLICATION_MANIFEST.json").read_text(encoding="utf-8"))
synthetic = json.loads((base / "SYNTHETIC_FIXTURES.json").read_text(encoding="utf-8"))
rows = [(row["file"], row) for group in published.values() for row in group["copied"]]
rows.extend(synthetic.items())

for relative, row in rows:
    data = (base / relative).read_bytes()
    if len(data) != row["bytes"] or hashlib.sha256(data).hexdigest() != row["sha256"]:
        raise SystemExit(f"Archive mismatch: {relative}")
print(f"Verified {len(rows)} archive files")
~~~

这些哈希对应公开导出的副本。原实验 `freeze.json` 和原图收据里的哈希用于核对原工作区或原片。

### 2. 用公开素材验证实际索引

把 Archive 与 [dsh-VisuReach](https://github.com/duahciM/dsh-visureach) 克隆到同一父目录。从插件仓库的 `main` 根目录运行。环境使用 Python 3.12、NumPy、OpenCV、Pillow、FFmpeg 和 FFprobe，安装说明见 [VisuReach 快速开始](https://github.com/duahciM/dsh-visureach#快速开始)。

~~~powershell
$video = '../EvidenWeft-Archive/post-0.6.0/partial_modules_stage8/inputs/shared_structure.mkv'
ffprobe -v error -select_streams v:0 -show_entries stream=time_base,width,height -of json $video
python video_observer_offline060/python/index_video.py --video $video --out ./smoke-index --fps 5
python -c "import json; from pathlib import Path; p=Path('smoke-index'); m=json.loads((p/'manifest.json').read_text(encoding='utf8')); assert m['sampled_frame_count'] > 0 and m['catalog_frame_count'] > 0; print(m['time_base'], m['nomination_counts'])"
~~~

生成的 `manifest.json`、`catalog.json` 和 `wave.json` 可以用于检查索引、提名及导航。核对某条证据时，请同时检查整数 PTS、时基、来源和比较适用域。这个公开控制片检查可验证索引链。

### 3. 审阅回归与完整复跑

1. 阅读 [阶段八协议](post-0.6.0/partial_modules_stage8/PROTOCOL.md) 和 [封存清单](post-0.6.0/partial_modules_stage8/freeze.json)，确认输入、条件、评估阈值和依赖。
2. 对照 [评分记录](post-0.6.0/partial_modules_stage8/evaluation.json)、[原片回查收据](post-0.6.0/partial_modules_stage8/refinement/result.json)、[工程回归](post-0.6.0/partial_modules_stage8/regression/result.json) 和 [复跑核验](post-0.6.0/partial_modules_stage8/replay_verification.json)。分析局部证据时分别看是否可比较、是否实际交付和是否支持观察。
3. 若有匹配的原始研究工作区、冻结源码、媒体、特征模型和历史缓存，在该工作区从项目根执行 `pwsh -File .\partial_modules_stage8\reproduce.ps1`。入口位于 [阶段八插件源码快照](https://github.com/duahciM/dsh-visureach/tree/modules-stage8/partial_modules_stage8)。历史路径和哈希可从报告与封存清单核对。本入口创建独立运行目录。

公开归档包含精选记录与合成控制。真实源媒体、部分缓存和模型权重需本地提供，旧记录可能指向未分发的路径。真实 DSH 试验还需要匹配的插件、图像模型与独立授权素材。公开合成索引测试、宿主操作验收和真实 Agent 理解各有不同的验证范围。

## 引用、许可证与参考

引用时使用 [CITATION.cff](CITATION.cff)，并列明源码 Release tag、归档提交及实验报告。归档的原创部分适用 [MIT](LICENSE)，外部素材沿用其原许可。

[离线 Phase 1 报告](post-0.6.0/evidenweft_phase1/PHASE1_REPORT.md) · [DACF 第一轮](post-0.6.0/dacf_research/DACF_REPORT.md) · [阶段八架构](post-0.6.0/partial_modules_stage8/ARCHITECTURE_CURRENT.md)
