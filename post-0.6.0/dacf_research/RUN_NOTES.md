# DACF 复现与数据位置

从 `D:/codex/p1-transition` 执行。依赖本项目 Python 环境的 OpenCV、NumPy、Pillow、Matplotlib 及 FFmpeg、FFprobe。CLIP 采用已安装的 ONNX Runtime CPU 和模型文件，模型哈希在冻结清单。已有场次直接复核证据，重跑使用新工作副本和空输出目录。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m dacf_research.prepare_inputs
.venv/Scripts/python.exe -B -X utf8 -m dacf_research.audit_phase1
.venv/Scripts/python.exe -B -X utf8 -m dacf_research.freeze
.venv/Scripts/python.exe -B -X utf8 -m dacf_research.run manual
.venv/Scripts/python.exe -B -X utf8 -m dacf_research.run automatic
.venv/Scripts/python.exe -B -X utf8 -m dacf_research.evaluate
.venv/Scripts/python.exe -B -X utf8 -m dacf_research.verify_outputs
```

冻结基线沿用 PHASE1 中的 EvidenWeft main、IF‑30 及 VisuReach 0.6.0 安装包。自动过程不解析人工锚点、评分角色或原图评阅记录。评分在两臂之后。两个已有 PHASE1 案例复用原粗池，其余案例由同一个冻结的 5 FPS 导入器生成目录。人工锚点清单来自原图评阅，完整命令使用它作为受控输入。

| 数据 | 位置与说明 |
|---|---|
| 锁、规则与已知锚点 | `lock.json`、`protocol.json`、`manual_anchors.json` |
| 独立原图与正证据角色 | `evaluation_only`。源画面总览、PTS 索引和已登记角色范围。 |
| 两臂逐个源样本 | `run_manual/<case>/pair_results.json` 与 `run_automatic/<case>/pair_results.json`。各点保留 A/B、适用性、交汇端点、路径、卷积、局部支持及候选取舍。 |
| 逐对、完整坐标与留出 | 各案例的 `pair_evidence.json.gz` 及 `local_holdout.json.gz`。可用 Python gzip/json 读取，根可回查到源序列。 |
| 原图与来源哈希 | 各臂的 `frame_receipts.json`、`originals` 和独立的 `source_verification.json`。 |
| 自动弃权和比较 | `run_automatic/<case>/automatic_groups.json`。保留无合格窗口、组内分歧和组间直接差异。 |
| 等量和控制 | `evaluation`。等量对照、CSV 统计、原图叠图与曲线。 |

`P_path` 使用从 A 最后原型到 B 最早原型的实际相邻样本。各通道分开计量。卷积沿真实秒数平滑距离率，主候选在各尺度峰值位置的中位秒数附近选取实际帧。
