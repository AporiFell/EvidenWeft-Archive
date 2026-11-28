# 阶段五复现

实测工作目录为 `D:/codex/p1-transition`。使用工程现有 Python、FFmpeg、FFprobe、Node、VisuReach worker 及旧研究入口。在独立副本用已冻结的两段合成源、相机控制、实拍素材与正式锁复现。源准备命令会重新建立同一固定地址的观察包，不使用已经产出的模型主张。已经运行的输出目录要求新建，避免覆盖原始报告和缓存。

```powershell
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage5.review_sources
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage5.reuse_round2
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage5.isolation
node partial_modules_stage5/host_regression.mjs host-verified
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage5.scopes
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage5.local_replay
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage5.archive_audit
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage5.verify
```

`freeze.json` 先检查逐源及历史源码。 `reviewed_bounds.json` 已在新实拍预测前按原图窗口封存，复现使用相同记录。 `scene_scope.json` 的时间是源 tick，秒级标签可通过源 receipts 与 clock 核对。新实拍起始目录从正式入口生成一次。之后 R2 和 M2/M5 都读同一个粗池，散列保存在各自回执。

主动 AMR 回归使用现有节点和真实帧，但只作为单次工具工程验收。新自动补采计划没有执行，没有新模型、语义评分或新跟踪算法。首次错误调用日志在 `host/calls.jsonl`，修正调用在 `host-verified/calls.jsonl`。

[首次提名及源核验](verified.json) · [阶段五结论](STAGE5_REPORT.md)
