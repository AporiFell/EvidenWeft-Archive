# 阶段七复现

工程根目录为 `D:/codex/p1-transition`。使用既有 Python、Node、FFmpeg/FFprobe、OpenCV、CLIP 资产及 AMR worker。输出目录和诊断以独占创建，需在同路径结构的新研究副本中执行。保留封存原片、旧计算、`freeze.json`、`inputs/cases.json` 和 `assessment_extra.json`。阶段七没有网络模型调用。

```powershell
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage7.predict
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage7.bind_windows
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage7.window_run --stage blind
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage7.window_run --stage reference
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage7.evaluate
node partial_modules_stage7/amr_probe.mjs
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage7.revise
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage7.regression
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage7.figures
```

自动工件摘要作为下游绑定。独立重跑用 `bind_windows` 核对稳定决策及源 PTS 后写新锁，允许运行耗时差；复核旧运行用 `bind_windows --verify`。新的录像资料是 OpenCV 固定提交中原始 Dudek WebM，Git blob 已核对。13 的迁移窗来自已有原片，条件外时间和全片均未在该臂自动评价。使用 `inputs.py` 可重建原片尺度的真图窗与回执；现有副本可直接使用。 [固定视频](https://github.com/opencv/opencv_extra/blob/94e6473e1344d99855678ea531aedaa49eea16ff/testdata/cv/tracking/dudek/data/dudek.webm)

对具体候选，先从 `automatic/<素材>/results.json` 找真 PTS、旧与新组、原因和测量根。对应的 `layout_fit.json.gz` 保存双向留出坐标，每源保留已有或新算光度/相位记录。每个窗实际参照和二维残差见 `windows/<阶段>/<素材>/<臂>.json`。出错或弃权的原件与正常产物相邻。 [报告](STAGE7_REPORT.md) · [指定补证及失败](REFINEMENT_REPORT.md)
