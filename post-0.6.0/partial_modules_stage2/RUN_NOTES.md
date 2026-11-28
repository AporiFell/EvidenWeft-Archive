# 阶段二复现及开关

从 `D:/codex/p1-transition` 运行。保留阶段一，运行目录和输出用新的工作副本。锁文件、两个新的原视频、真实 PTS、口径及评价材料见清单。依赖冻结 Python、OpenCV/Pillow、FFmpeg、局部 ONNX CLIP 资产、Node SQLite 与 DSH SDK。

~~~powershell
.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage2.scoped
.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage2.discovery
.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage2.prepare_plan
.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage2.sampling
node partial_modules_stage2/engineering.mjs
.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage2.evaluate
.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage2.roi_jitter_retry
.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage2.verify_transport
.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage2.holdout_time
.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage2.report_plot
.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage2.scoped --out replay_verification
~~~

保持 `inputs` 原件。冻结 SHA 会拒绝重新编码的副本。以上入口为研究脚本。A0/A1/A2/A3 通过阶段一冻结结果回放。局部门开关在 `scopes(use_gate=...)`，节点上的独立关系查询开关在 `amr_evidence.mjs` 的 `enabled`，关系/视觉采样条件在 `sampling.py` 的 ROUTES。研究账本按同一源 SHA 连接；它只是此次离线验证的单写者实现。正式止点、首提名及自由回源由原插件处理。

`agent_check` 和 `agent_scope_retry` 是两个独立原生 DSH 小测，会计费。第二次只复核来源边界，未做说明矩阵。两次原始记录及作用域复跑保存后，用 `.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage2.finalize` 比较决定字段并汇总实际成本。所有文件链接见 [产物清单](run_manifest.json)。
