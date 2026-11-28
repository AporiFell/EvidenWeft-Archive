# 复现入口

在 `D:/codex/p1-transition` 的独立工作副本运行。保留 `freeze.json`、两份说明、题本及旧源。下列运行会独占各自输出路径，先保证工作副本对应输出目录为空。真实 DSH 运行会计费。研究运行依赖冻结的 Round 6 A3、Node SQLite、项目 Python 及 DSH SDK。`overviewInSystem` 使用 `false`，总览通过现有 `observer_guide` 取得。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m dacf_round7.run baseline
.venv/Scripts/python.exe -B -X utf8 -m dacf_round7.run audit
.venv/Scripts/python.exe -B -X utf8 -m dacf_round7.transfer
node dacf_round7/accept.mjs dacf_round7/engineering-retry
.venv/Scripts/python.exe -B -X utf8 -m dacf_round7.operate
.venv/Scripts/python.exe -B -X utf8 -m dacf_round7.observe
```

`retry_transfer` 仅读首轮失败项并校验说明 SHA。评分只在预测结束后运行。`compact_review` 和 `adjudicate` 分别为条件隐藏的场景评分和重点能力复核。`results` 核验冻结、完整注册面和请求契约，汇总条件与原始回答。`complete_review` 将审查者的人工案例判断附到缺失独立评分的条目。`receipts` 按实际 SDK 和 provider 记录核验图像与计时。入口所写路径及失败见 [产物索引](run_manifest.json)。
