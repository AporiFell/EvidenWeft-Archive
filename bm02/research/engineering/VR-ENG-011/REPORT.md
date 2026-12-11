# VR-ENG-011 · T02 批解码边界

**`VERIFIED_IMPROVEMENT`，限本轮冻结 Linux 静态 MCP 的 T02 C R3。** 两组冷前缀从绑定至首批原图的工具墙钟分别少 51.0% 和 50.3%，8 个 FFmpeg 解码进程降为 1 个。全部 8 张原图的顺序、PTS 与 PNG 字节哈希保留。两组单帧工程对照未见明显回退。FFmpeg 成功退出但暂存少一张图时，候选完整回退到逐帧交付。 [原始测量与汇总](results/summary.json)

## 冻结与范围

2026-12-11 05:41–10:41 UTC 窗口第 4 轮。从 EWA `38450b04c612de811b5621282dad440072e0f697` 取得 VR-ENG-010 原报告和状态。VisuReach 基线 `6466eebe6b618598b6e1a8c33a34f2d33ed62dbe`，候选始终为 `25dc37a4e5670a0a7aab87b60cc8d3e4c93e6244`，树 `a778480fd43e966e48ac369058b0c6ad2e85a4eb`。两臂共用冻结 EvidenWeft `323df669bb806984e18c25b3a75756504d646491` 和 PrediLoom `9e212088c930bce2e02d24ef74dbc337ab0a0726`。沿用 CP04 及 BM02-01 的冻结版本和动态取证行为，产品文件与评分保持原样。 [候选](https://github.com/AporiFell/dsh-visureach/commit/25dc37a4e5670a0a7aab87b60cc8d3e4c93e6244) · [CP04 锁](https://github.com/AporiFell/EvidenWeft-Archive/blob/e7735762fd1abdf306a3c689bf4430e86d3575ee/bm01/research/isi-integration/ISI_RELEASE_CANDIDATE_LOCK.json) · [BM02-01 锁](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/01/EXPERIMENT_LOCK.json) · [预设标准](DESIGN.md)

T02 是不同于 T12 的历史任务，首批覆盖 23.96 秒。两者共用 24 秒公开合成片 M01，结论只覆盖跨任务与请求差异。使用收据中事件 14、19、24、29、36，保留 `video_open(analysis=source)`、原观察目标、目录和求助调用，只替换清洗后的源文件地址。历史事件 37 同时是首图与首批原图，归档正式宿主的两个首图指标均为 10.125 秒。这个数字包括正式宿主时间，未用于 Linux 工具测量。 [历史前缀](results/T02-history.json) · [收据来源](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/01/observations/bm02_01_27_receipts_sanitized.json)

## 历史冷前缀

各臂新进程与冷应用缓存，Linux 静态 MCP 入口真实处理原调用。工具墙钟从发请求至收到并解析 JSON-RPC 回包，前缀统计从绑定到首批交付，MCP 初始化、离线核验及后置严格错误和覆盖诊断另计。先前工具结果没有图，首次可用图与离线验证的原帧同属 `delivery_request` 回包。CPU 为进程树 ticks，峰值 RSS 为约 50 ms 采样的树总和。每组实际运行次序反转。系统页缓存自然，两个配对不足以估计极端时延。

| 实际顺序 | 前缀墙钟，基线 → 候选 | 首批原图工具墙钟 | 原图解码启动 | 前缀 CPU，秒 | 前缀峰值 RSS，MiB |
|---|---:|---:|---:|---:|---:|
| 基线 → 候选 | 3.609 → 1.767 s（降 51.0%） | 2.179 → 0.548 s | 8 → 1 | 5.31 → 2.62 | 151.15 → 151.26 |
| 候选 → 基线 | 3.366 → 1.675 s（降 50.3%） | 2.167 → 0.530 s | 8 → 1 | 5.11 → 2.45 | 145.61 → 150.26 |

首批交付阶段自身 CPU 分别为 3.35→0.92 秒和 3.39→0.89 秒。该阶段峰值 RSS 为 115.21→123.89 MiB 和 110.12→122.80 MiB，批解码在所测两组中用更多瞬时内存。首批每次传送 1,101,991 个 PNG 字节，PTS 按原顺序为 `0, 3320, 6600, 9920, 13200, 16520, 20640, 23960`，时间基 1/1000。两臂以独立 FFprobe 查验源序号与 PTS，用 FFmpeg 独立解码全图 RGB，并核对原始文件 PNG 和运输 PNG 的完整 SHA-256。文本归一化仅消除本地路径及随机会话标识，引用、未知记录和非法严格 PTS 的拒绝语义保持一致。 [第一配对基线](results/historical-baseline-ab.json) · [第一配对候选](results/historical-candidate-ab.json) · [第二配对基线](results/historical-baseline-ba.json) · [第二配对候选](results/historical-candidate-ba.json)

## 工程边界

- **单帧。** 将历史首批请求改为末帧一个确切 ID，其余首批前缀照原来执行。两臂各一次原帧解码，交付耗时 0.456→0.443 秒和 0.443→0.422 秒。完整前缀分别略增约 43 ms 和 10 ms，均低于 0.10 秒门槛。最后一帧 PTS 23960 的 133,319 个传输 PNG 字节及所有核验摘要均一致。 [单帧配对](results/summary.json)
- **成功退出、暂存缺一张。** 010 已测试解码进程失败退出，本轮让 FFmpeg 完成实际批解码并以 0 退出，随后在独立暂存目录从 8 张中删掉 `7.png`。产品拒绝使用残批，按历史请求顺序成功运行 8 次逐帧解码，无遗留批目录。首批仍交付 8 张且全部哈希等同基线，覆盖和错误响应一致。回退此次耗时 2.712 秒，较配对基线的 2.179 秒多约 0.53 秒，反映故障时先尝试一轮批解码的代价。故障注入结果未进入提速门槛。 [部分输出控制原记录](results/partial-candidate.json)

本轮只选一个历史前缀及上述必要控制。未尝试取 M09，未测 T11、Windows DSH、真实 Agent、模型端到端收益、其他媒体或乱序／重复 PTS。未修改候选。

## 复验

从新 Linux 工作目录执行。脚本取回锁定产品、历史公开前缀和素材，运行两组 AB／BA 与工程控制。

```bash
study="$ARCHIVE/bm02/research/engineering/VR-ENG-011"
bash "$study/run.sh" "$ARCHIVE" "$PWD/out"
python3 -B "$study/verify.py" "$study/results"
```
