# 复现与模块选择

从 `D:/codex/p1-transition` 运行，使用现有项目 Python、FFmpeg、FFprobe、OpenCV、Pillow、Node SQLite 和已安装的 DSH SDK。保留归档文件，在独立工作副本复现时为新输出使用空目录。已封存实验用 `[source SHA, PTS, time_base, RGB SHA, PNG SHA]` 对齐。FFV1 重编码的容器字节可能因封装器版本而异，因此重跑冻结实验应复用本轮保存的两段 `.mkv`。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage1.study --output reproduction
.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage1.prepare_amr --output amr_plan_reproduction
node partial_modules_stage1/engineering.mjs engineering-reproduction
```

第一条按同一现实输入生成 A0 至 A3 和逐帧收据。工程命令使用本轮已验证计划 `amr_plan_retry/plan.json`，另一个计划用来核对是否能再生成。`evaluate`、`photometric_control` 和 `diagnostic` 在本轮产物上清点失误。`query.mjs` 的 `m2` 与 `m5` 是互相独立、默认关闭的本地研究开关，源哈希不同拒绝联合读。两开关同时启用时列出跨段假设及其出处。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage1.round7_retest
.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage1.review_round7
.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage1.agent_check
```

以上真实 DSH 命令会计费。第二条在存在独立评分原答时只做收据核验，不重启模型。为复现评分保持同一研究 GUIDE 的 SHA。架构修改使用保留的原始 v8 与增量文件，现场已更新的 v9 不需要再次运行 `update_architecture`。
