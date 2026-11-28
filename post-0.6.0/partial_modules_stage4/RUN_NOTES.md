# 阶段四复现

实际运行目录为 `D:/codex/p1-transition`。沿用工程的 Python、OpenCV、FFmpeg、Node 与 Round 7 的真实 DSH harness。全流程在隔离工程副本中复现时，保留 `freeze.json` 中所有历史和预测文件、`inputs` 下的原片、共同 PTS 和 `sealed_assessment.json`。各命令创建新结果，现有原始输出用于复核。已有工程中可用 `run --out predictions_recheck` 生成单独对照；核验程序也支持独立 `--out`。

```powershell
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage4.audit_roles
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage4.run
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage4.evaluate
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage4.diagnostic
node partial_modules_stage4/engineering.mjs
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage4.verify --out verified
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage4.visuals
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage4.native
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage4.native --direct-only
```

`prepare.py` 和 `labels.py` 是封存前准备记录。正式复现使用已经封存的 `inputs`，避免把新素材或别的端点混进现有评分。DSH 会话依赖已登录的 `deepseek-account`，脚本配置模型 `deepseek-flash` 和推理等级 `max`。两条命令各自产生独立会话与原答。第一次留下 `visual_compare` 的真实运行失败，第二次验证另一已存在的 ROI 比较工具。

## 从测量回源

1. 从 `evaluation.json` 选择素材、实验臂和实际端点。完整框、内部点组、线段落位、投影关系差的分母各自独立。
2. 查 `predictions/<素材>/region_features.json` 的计算根与 `R0-ledger.json` 或 `R1-ledger.json`。从 `base_receipts.json` 取得对应源 SHA、PTS、原视频时间基和真实原图路径。候选账本的 `frozen_tuple_by_pts` 可逐点检查 P0 与 P1 使用的共同候选空间。
3. `phase3_role_audit.json` 保存合格旧框、同 ID 是否留存、最相近的 A3 框、补偿后的可评状态与身份处理资格。`manual/first_failure.json` 保存映射到旧连通组件流程的首个失败。
4. `native/events.json`、`native-recovery/events.json` 区分请求、宿主工具结果、实际附件和后继回复。`host` 下的三个 PNG 经 `verified/integrity.json` 逐像素核对。研究输出以精确 PTS 与 ROI 复用既有工具，研究实现未注册至正式插件。

阶段四不包含新 AMR 运行。新增平移实拍和完整对象/关系验收未通过。 [阶段报告](STAGE4_REPORT.md) · [实验指标](evaluation.json)
