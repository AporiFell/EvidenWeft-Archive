# 阶段六复现

工程入口为 `D:/codex/p1-transition`。使用原 Python、OpenCV、FFmpeg/FFprobe、Node、模型资产和原始源文件。建议隔离运行。多数结果使用独占创建，避免改写真实失败记录。历史及本轮代码、原片、评分由 `freeze.json` 和 `downstream_lock.json` 记录。

保留 `inputs`、`assessment` 和 `canonical_predictions.json` 的真实锁定工件。在新的运行副本中先保留原始归档锁，给本次下游生成独立锁。自动阶段不读评阅，引用旧 R2 证据的源均校验冻结正式目录。运行次序如下。

```powershell
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage6.predict
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage6.lock_downstream
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage6.pre_release --out release-check
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage6.downstream --stage automatic
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage6.downstream --stage reference
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage6.evaluate
node partial_modules_stage6/amr_probe.mjs
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage6.verify_artifacts
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage6.wrong_scope_diagnostics
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage6.figures
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage6.pre_release --out release-full --include-scopes
```

下游预测锁对七段实际自动工件的完整摘要负责。锁定工具先按保存的规范结果确认源、粗池和首次提名、包络和弃权均一致，允许运行耗时变化。复查原始运行用 `lock_downstream --verify`。阶段六用 `material.py` 生成新的受控源，`assessment.py` 生成完整人工评阅工件；复现直接带上冻结原片及评价数据以避免容器元数据变化。R2、AMR 与晚期分支仍使用既有入口。

逐条核对应先取 `automatic/<源>/auto.json` 的 SHA、原型根、局部点及路径。共同真实原图在该源的 `frame_receipts.json`。下游 `observations/<阶段>/<源>/<臂>.json` 引用相同源帧，并记录实际新增上下文根和输入帧集。局部身份和原始关系各在 <臂>-local 的真实重跑记录里。图与冻结评分分别为 `envelope_timeline.png` 和 `evaluation.json`。

[入口、独立回归及失败](RELEASE_REGRESSION.md) · [阶段六结论](STAGE6_REPORT.md)
