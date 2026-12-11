# VR-ENG-010 · T11 首图与原帧交付

**T11 原问题为 `INCONCLUSIVE`。** 三次正式 C 轨迹的首批图已经由原帧工具交付。公开收据没有附件到独立 PTS 匹配的连接键，也没有各工具调用或最终回答的时间戳。无法从这些收据确认首个可用图之后还有一段可归因的工具等待。**替代工程机制为 `VERIFIED_IMPROVEMENT`。** 在同为 8 个确切帧 ID 的 T12 历史原入口冷重放上，复用既有批解码把首批交付前的工具墙钟缩短 **49.8% 与 45.5%**，保留全部证据。 [历史重建](results/T11-history.json) · [工程对照](results/summary.json)

## 冻结与历史时间

05:41–10:41 UTC 窗口第 3 轮。研究从 EWA `5d46eef6f3bdbf560e4af0e30728106f39c5c1b8` 开始。冻结 BM02 Preview 与 `PARETO_DIAGNOSTICS.json`、BM02-08 C 和 CP04 均已核对。VisuReach `6466eebe6b618598b6e1a8c33a34f2d33ed62dbe`、EvidenWeft `323df669bb806984e18c25b3a75756504d646491`、PrediLoom `9e212088c930bce2e02d24ef74dbc337ab0a0726`。正式评分与原归档均保持原样。 [BM02 Preview](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/BENCHMARK.md) · [Pareto 原记录](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/PARETO_DIAGNOSTICS.json) · [CP04 工程报告](https://github.com/AporiFell/EvidenWeft-Archive/blob/e7735762fd1abdf306a3c689bf4430e86d3575ee/bm01/research/isi-integration/ISI_INTEGRATION_REPORT.md)

| T11 C | 初始化至首模型区间，秒 | 首批可用图，事件／距开始 | 整场工具耗时，秒 | 整场模型等待，秒 | 尾部／未归因，秒 | 完成，秒／回答字节 |
|---|---:|---|---:|---:|---:|---:|
| R1 | 1.516 | 27，`source_resample`／10.031 s | 3.515 | 337.296 | 0.078／0.173 | 342.578／9,251 |
| R2 | 1.485 | 24，`source_resample`／8.547 s | 20.530 | 422.346 | 0.063／0.186 | 444.610／10,805 |
| R3 | 1.500 | 30，`delivery_request`／18.391 s | 7.267 | 283.326 | 0.078／0.267 | 292.438／7,290 |

每场事件 14 绑定视频，后续发出目标与文本目录查询。`catalog_search` 只给候选和时间，首批可用图均为原分辨率 658×480、8 张。三场各自的最终回答均有 SHA、字节数和正常完成回执。完成墙钟包括尾部，不能作为专门的回答事件时间。初始化为发布的首模型区间前耗时，逐条绑定、首图前各模型区间和工具执行无公开时间戳。按 `TIMING.json` 的模型与工具区间并集统计整场，重叠均为 0。公开收据不把首图前的剩余时间拆成工具或模型等待。 [正式公开调用](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/08/observations/bm02_08_18_receipts_sanitized.json) · [整场时间](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/08/evaluations/TIMING.json)

三场独立匹配均包括源第 0 帧，相关系数 1.0，匹配表从 0 ms 起记。锁仍以源容器 PTS 3、时间基 1/1000 为准。R3 首批请求的第一个 `frame_id` 也明确给出源序号 0、PTS 3。公开图像条目只含事件、尺寸、字节等字段，匹配表列的是截短附件 ID，缺直接连接键。R3 的首批请求和冻结工具合同支持首批已在交付原图，独立匹配到该结果的精确时间仍不可回填。不能把匹配数组顺序当作交付时序。没有观察到可单列的第二次核验调用。R1/R2 的首图调用已走生产 `nativeBatch`，候选不改变这两条记录所指的路径。 [独立帧匹配](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/08/evaluations/FRAME_PROVENANCE.json) · [BM02-08 素材锁](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/08/EXPERIMENT_LOCK.json)

M09 的公开原文件与 Commons 转发入口均在本云代理返回 403 CONNECT，GitHub 归档明确未附原二进制。未取得冻结 SHA 的 M09，无法重放 T11 历史时延。以有相同四步调用和 8 个确切帧 ID 的历史 T12 C R3 为主控制，以 T03 C R2 的历史三帧交付检验另一素材。两者均来自 GitHub 的公开合成片 M01、M02。预设计中 M02 曾误写为 M03，本地首次使用的别名也已校正。实际每次均用 M02 锁定 SHA `715ea3af6764c31928ad7e93d9560023a9f81100ae8330389714b6a75e55f999`，请求 ID 与素材匹配。 [素材获取诊断](results/source-access.json) · [预设门槛](DESIGN.md) · [公共清单](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm01/corpus/TASK_MANIFEST.public.json)

## 完整 Linux 静态 MCP 冷重放

每臂新进程和独立冷应用缓存，保留原历史顺序、目标与原图请求。先筛选两次冻结基线。首批 8 帧触发 8 个顺序 FFmpeg 子进程，子进程墙钟共 1.981、2.094 秒，占首批前缀工具墙钟 58.1%、60.8%，通过 0.75 秒与 25% 的进入门槛。这一段在首个可用图返回之前。候选在不超过 30 秒的短片，且仅以确切 `frame_ids` 请求多个未缓存帧时，复用已用于 `source_resample` 的精确序号批解码。回包顺序、原图核验和账本照原路径。遇到已有缓存、使用 PTS、较长素材或批失败时进入原逐帧路径。仅 VisuReach 独立研究分支提交 `25dc37a4e5670a0a7aab87b60cc8d3e4c93e6244`。 [候选代码](https://github.com/AporiFell/dsh-visureach/commit/25dc37a4e5670a0a7aab87b60cc8d3e4c93e6244)

| 实际运行顺序 | 从绑定到首批原帧的工具墙钟，基线 → 候选 | 首批交付墙钟 | 前缀进程树 CPU，秒 | 前缀采样峰值 RSS，MiB |
|---|---:|---:|---:|---:|
| T12 基线 → 候选 | 3.488 → 1.752 s（降 49.8%） | 2.066 → 0.531 s | 5.17 → 2.63 | 146.1 → 150.0 |
| T12 候选 → 基线 | 3.237 → 1.763 s（降 45.5%） | 2.095 → 0.551 s | 4.80 → 2.60 | 149.7 → 146.3 |
| T03 基线 → 候选 | 2.722 → 2.254 s（降 17.2%） | 1.178 → 0.710 s | 4.00 → 3.28 | 151.9 → 147.9 |

两组 T12 均达到至少快 0.5 秒且 20% 的完整前缀门槛。首批解码进程数每组 8→1，T03 为 3→1。T12 第一次交付调用的 RSS 由 114.5→122.3 MiB 和 107.4→123.6 MiB，完整前缀峰值一组升一组降。采样可能漏短峰。关闭子进程探针后另做一对方向检查，前缀 3.353→1.891 秒。主表包含请求至 JSON-RPC 响应解析的先前历史调用，不含额外诊断、独立解码核验、模型间隔或 MCP 初始化。RSS 以约 50 ms 采样进程树，CPU 为进程树 ticks 差。MCP 初始化单列在原始结果，子进程计时为 Node `spawn` 到 `close`，正式宿主的工具并集与此测量口径不同。 [逐组墙钟、CPU、RSS](results/summary.json)

T12 每次首批保持 **8 张、1,100,294 B**，历史后续证据合计 15 张、2,057,865 B。T03 首批保持 3 张、276,144 B，历史后续合计 6 张、587,938 B。字节量为 MCP 端解码的 PNG 附件大小。工具回包保留 PTS、顺序、查询候选和未知范围，分别核对 T12 4 条和 T03 71 条候选总数及可见页排序。每张图均核对独立 FFprobe 的源 PTS、文件 PNG 哈希、运输 PNG 哈希和独立 FFmpeg RGB 解码。受保护的错误对照保持拒绝非法严格 PTS。另在子进程边界令首批批解码失败，记录退出码 47 并确认弹回 8 次成功逐帧解码，回包及所有原图哈希与基线一致。比较时规范化每会话的随机证据／任务 ID 和本地路径，并保留引用关系。 [证据检查与门槛](verify.py)

研究分支候选证明的是所测 Linux 机制，T11 原片、首图至独立原帧的实际间隔、Windows DSH 与真实 Agent 或模型端到端影响仍未知。后续若有额外授权且能获得 M09 锁定二进制及带附件连接键的原始时间戳，可用冻结 R3 的四步路径重复比较。首图如果就是可连接的已核验原帧，将有证据支持该间隔为零。本轮到此停止。

## 复验

从纯净目录执行下列完整脚本后，两组 T12 复验的前缀墙钟分别为 3.242→1.644 秒和 3.282→1.730 秒。历史重建、T12 及 T03 的响应语义摘要和批失败回退摘要与首轮一致。 [独立复验汇总](results/clean-replay-summary.json)

从新 Linux 目录运行，`ARCHIVE` 指向包含本报告且可读取 GitHub 的 EWA 研究检出。需要 Git、Node、Python 3.12、FFmpeg 和 ffprobe。命令验证冻结输入并重放替代工程素材。公开 T11 重建无需模型或视频。

```bash
study="$ARCHIVE/bm02/research/engineering/VR-ENG-010"
bash "$study/run.sh" "$ARCHIVE" "$PWD/out"
python3 -B "$study/verify.py" "$study/results"
```
