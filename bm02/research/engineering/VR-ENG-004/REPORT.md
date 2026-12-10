# VR-ENG-004 · T09 证据交付负载基线

19:41–00:41 UTC 窗口第 3 轮，属于仅本窗口临时增加的两轮。研究分支远端从 VR-ENG-003 的 ed80783 恢复。BM02-08 C 锁定 VisuReach 6466eeb、EvidenWeft 323df66 和 PrediLoom 9e21208，本轮使用原发布基线源码。

**INCONCLUSIVE**。公开 T09 收据的附件重复计数为零，完整出站上下文仍未知。M05 普通工程路径的可逆引用净节省为 **442 B（0.158%）**。显著节省只在刻意重发的正控中出现。本轮保留冻结产品合同和工具行为。

## 冻结来源与历史覆盖

BM02-08 的三仓 SHA 与 CP04 锁一致。分析沿用 e78cdab 的 BM02 Preview、T09 正式 C 收据及独立帧配准，未调整历史评分或重做已有图像配准。ISI-02 的历史重放已记录因 M09 外部依赖跳过 T09/T11。本次新增的是载荷分段与离线恢复检验。 [Preview](https://github.com/AporiFell/EvidenWeft-Archive/tree/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark) · [CP04 锁](https://github.com/AporiFell/EvidenWeft-Archive/blob/e7735762fd1abdf306a3c689bf4430e86d3575ee/bm01/research/isi-integration/ISI_RELEASE_CANDIDATE_LOCK.json) · [BM02-08 锁](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/08/EXPERIMENT_LOCK.json) · [已有 ISI-02 实验](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm01/research/isi-02/EXPERIMENT_RESULTS.md)

| T09 正式 C 收据 | R1 | R2 | R3 |
|---|---:|---:|---:|
| 工具调用 | 29 | 37 | 22 |
| 附件计数 | 69 | 85 | 56 |
| 附件字节汇总 | 16,853,635 | 17,579,744 | 11,401,991 |
| 收据的重复附件计数 | 0 | 0 | 0 |
| 裁剪与面板输入父证据引用次数 | 43 | 36 | 28 |
| 重用父 ID 且视图或用途签名改变 | 18 | 13 | 15 |
| 已有独立来源图像配准通过 | 53 | 68 | 47 |

88 调用共 210 个附件、45,835,370 附件字节，记录 1 个工具错误。107 次父证据引用中有 46 次重用父 ID（43.0%），这 46 次的工具、坐标、倍率、标签或用途签名至少一项改变。父 ID 是导出调用参数中的引用，无法单凭该记录证明历史接收方实际持有完整原图。分开记录的 168 次图像配准是历史匹配结果，剩余 42 次未配准，其中包含派生图。几何匹配计数、附件大小和收据的唯一附件计数都不能独立证明两个 PNG 的字节相等。公开收据缺逐调用正文、完整图像哈希、实际历史上下文及提供方请求，无法回填这些数据。 [公开调用](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/08/observations/bm02_08_18_receipts_sanitized.json) · [已有配准证据](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/08/evaluations/FRAME_PROVENANCE.json) · [复算](results/historical-t09.json)

LittleT889 的 M09 原片 `Water_bottle_flipping.webm` 是 CC BY-SA 4.0，GitHub 归档明确未提供文件。公开原文件端点在本云网络返回 HTTP 403 CONNECT，未取得可核验为 M09 锁定 SHA-256 的二进制。使用 GitHub 已发布的 M05 镜头移动合成控制片，SHA-256 以公开清单核验，原始视频和帧均不随本轮归档再分发。 [M09 来源](https://commons.wikimedia.org/wiki/File:Water_bottle_flipping.webm) · [M09 冻结素材说明](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/08/MEDIA_PROVENANCE.json) · [M05 公开清单](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm01/corpus/TASK_MANIFEST.public.json) · [取材诊断](diagnostics/source-access.json)

## 实际 MCP 传输与工程正控

使用冻结 VisuReach 的 Linux 静态 `mcp_stdio.js`，保留目的门禁和原合同，两个独立冷应用缓存重复。普通序列是人工指定的 11 个调用，覆盖 3 个采样原帧、覆盖账本、列表、引用复用、实际两帧关系、两张不同裁图及含两时刻的面板。另追加 5 个调用，刻意重复同用途裁剪、改变用途但保持裁剪像素、主动重查全尺寸原图、列证据、触发未授权父 ID 错误。先前一次探索仅用于检查埋点，其样本字符串误称 M04，由固定 SHA 和清单确认实际始终是 M05，探索记录未纳入两次正式工程重复。

| MCP 工具响应分段，每次实测 | 普通工程路径 | 追加正控 |
|---|---:|---:|
| JSON-RPC 原始响应，含 LF | 279,854 B | 99,087 B |
| 图像 Base64 字节 | 268,756 B | 96,084 B |
| JSON 转义后的正文 | 9,980 B | 2,463 B |
| 其余 JSON 结构与换行 | 1,118 B | 540 B |
| 解码的图像字节 | 201,561 B | 72,063 B |
| 先前逐字相同的完整正文块（UTF-8） | 465 B | 465 B |
| 先前逐字相同的文本行（≥20 B，含换行） | 626 B | 465 B |
| 正文中已知原始证据 ID | 13 次 / 195 B | 7 次 / 105 B |
| 图字节完全重复，同来源同用途 | 0 | 1 张 / 8,196 B Base64 |
| 图字节完全重复，同来源不同用途 | 0 | 2 张 / 87,888 B Base64 |
| 图字节完全重复，证据上下文不同 | 0 | 0 |
| 离线联合引用扣除引用字段后的净节省 | 442 B / 0.158% | 96,443 B / 97.33% |

Base64、转义正文和其他结构为互斥分段。UTF-8 元数据指标、已知 ID 与重复行可能重叠，不能相加为节省。普通段 6 张图均是首次出现，3 张派生图来自已知原帧，但产生了 21,392 B 新 PNG。二次采样 3 个原证据已被产品识别并引用，未另发图。入站工具请求另计 2,235 B 与 1,035 B。正控净节省使用同会话普通段先建立的字典，不能作为真实负载的重复率。合计 378,941 B、节省 96,885 B（25.57%）同样受刻意重发影响。

每次 16 个完整 JSON-RPC 响应均做 3 种离线编码和逐字节还原，包括图像、关系、原始时间戳、来源坐标、用途和错误。引用仅作用于原始字节串，保留两个用途或两个交付事件各自的数据。3 个原图用独立 FFmpeg 解码逐像素核对 RGB，裁剪检查传输哈希与源父哈希，面板核对传输哈希和像素误差。测试确认空字典拒绝未解析引用。该短原型的同会话边界由客户端隔离，仍需宿主验证会话绑定、断线、缓存淘汰、损坏与回退。观测收到的关系两端为 PTS 0/1000，未将派生图算成已看的新原帧。

普通段产品账本 13 条记录、23,021 B，其中 7 次为先前记录已出现的证据 ID（105 B）。全序列 19 条、26,456 B，其中 11 次为先前出现的 ID（165 B）。两套账本的解析记录逐条一致，副本用于恢复。账本指标来自产品磁盘 JSONL。MCP 静态入口只暴露工具结果，实际 Windows DSH/模型宿主组装和出站请求体均为未知。这里没有把磁盘记录、MCP UTF-8/Base64 或离线账本压缩换算成模型 token、时间、费用或理解质量。

两次完整工程序列工具墙钟约 3.11–3.37 s，进程树 CPU 4.98–5.41 s，50 ms 采样峰值 RSS 约 142.7–142.9 MiB。原始请求至解析的工具墙钟包含 MCP 传递，独立源像素核验和离线编码在工具计时之外。Python 3.12.14、Node 24.22.3、FFmpeg 7.1.5、OpenCV 5.0.0，Linux 6.18.64。 [两次测量汇总](results/summary.json)

## 下一轮可证伪阈值

若有冻结宿主离线入口，可将 provider 绑定到本地空响应捕获器并禁止外部模型连接。保持原工具调用顺序、所有图证、回查意图和出图权，逐次记录实际宿主交付给本地捕获器的请求与对应工具响应。区分 host 组装前、组装后、客户端编码后的字节。先选 T09 的不同公开历史轨迹，原片缺失时保留限制，并采用另一条明确可重放的公开路径作为工程对照。不得把人工重发正控计入主要样本。

建议把通过线设为至少 3 条未插入重复动作的自然历史轨迹中，有至少 2 条的实际下一请求净减少 **≥5% 且 ≥64 KiB**。计入引用元数据、索引和必要的回送。对照要求所有事件响应逐字节恢复，证据 ID、PTS、用途、关系与未知边界逐项匹配，缓存缺失或错会话时完整载荷可回退。无法获取真实组装请求则继续报告未知。如果同一条件下无明显节省，保持现合同并记录阴性结果。该阈值仅为下一轮可接受的实验判据。

## 复现

从独立 Linux 工作目录运行。需要 git、Node、Python 3.12、FFmpeg 和 ffprobe。脚本从发布归档读取冻结资料并校验素材散列，产物为汇总、逐调用字节计数与哈希。

```bash
study="$ARCHIVE/bm02/research/engineering/VR-ENG-004"
bash "$study/run.sh" "$ARCHIVE" "$PWD/out"
python3 -B "$study/verify.py" "$PWD/out"
```
