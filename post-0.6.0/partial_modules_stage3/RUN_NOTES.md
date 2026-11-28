# 阶段三运行与复现

从工程根目录 `D:/codex/p1-transition` 运行。实测为 Python 3.12.14、OpenCV 5.0.0、NumPy 2.5.5、Pillow 13.0.0、Node 24.19.0、FFmpeg 9.0.2。DSH 沿用 Round 7 真实 harness 入口及本机 `deepseek-account`。`lock.json` 使用项目相对路径和文件字节摘要。原始输入、评估和运行输出按读写顺序留存。安装包和现有插件配置无本轮写入。

## 独立运行顺序

复现全流程时在隔离工程副本中运行，带上 `lock.json` 所列历史及预测文件、`references/sealed.json`、`inputs/`、`external/` 与正式插件、Python 环境。下面的默认命令会创建新的输出目录，已有历史结果的目录保留。直接在当前工程复查预测时可用 `run --out predictions_repro` 和再核验用的 `ledger_check --out ledger_check_repro`。默认评分器读取 `predictions/` 与 `diagnostic_manual/`，并以独立解码逐像素核对。

```powershell
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage3.run --mode predict
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage3.run --mode manual
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage3.evaluate
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage3.diagnostics
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage3.roi_replay
node partial_modules_stage3/engineering.mjs engineering 0
node partial_modules_stage3/engineering.mjs engineering-near 2
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage3.ledger_check --out ledger_check_verified
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage3.native
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage3.native_scope_retry
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage3.transport
./.venv/Scripts/python.exe -B -X utf8 -m partial_modules_stage3.compare_images
```

原片生成及评价资料准备曾用 `python -B -X utf8 -m partial_modules_stage3.material`。复现实验直接使用封存原视频和 ROI。不同 FFmpeg 编码环境下重做合成容器可能得到不同 SHA，须视为新素材另立清单。新公开片的固定提交和地址见来源说明。 [外部输入来源](EXTERNAL_SOURCES.md) · [已封存样本地址](inputs/source_inventory.json)

## 如何核对单条记录

1. 从 `evaluation/result.json` 找材料和条件，从对应的 `predictions/<材料>/A*.json` 取 `region.id`、`native_xywh`、真实 `pts` 或由相应手供条件读取 `diagnostic_manual/`。
2. 将 `source_root` 或 `source_roots` 对照各材料 `base_receipts.json` 的 PTS、time base、解码帧号与源 SHA。需要核对区域像素时在该原图坐标系按 XYWH 裁切。`evaluation/transport.json` 对应正式工具验收中的附件及原父帧。
3. 局部支持 `calculation_root` 在 `identity.pair_audit` 保留输入框、适用性及 SIFT/LK 证据。背景 `geometry_calculation_root` 在同一批次的 `base_receipts.json` 中。原始 M5 与依赖局部身份的解释可凭 `measurement_ref` 与 `identity_dependency` 分开查询。用 `ledger_check_verified` 下的两个 journal 和 `result.json` 复核依赖、撤销与恢复。
4. 查 `native/events.json` 可追溯工具请求、工具完成、附件和后继模型回复。`native_scope_retry/independent/events.json` 是另一个独立的无工具理解会话，保留原答和实际用量。

## 判读边界

评分中 `null` 指该项没有可评数据，未标注匹配保留为未评。演示中的角色和身份复核属于定向工程验收。A4 原始 no-flow 配对的错误保留在 `diagnostic_manual`，等条件复测读取 `diagnostics/paired_A4_ablation.json`。AMR 门使用封存的自动 A3 输出；本批次无 AMR 补采运行目录。
