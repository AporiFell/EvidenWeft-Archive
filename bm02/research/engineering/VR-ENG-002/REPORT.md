# VR-ENG-002 · 完成冻结 T08 候选验收

窗口始于 2026-12-10 19:41 UTC，第 1 轮。归档远端研究分支的 HEAD 与 VR-ENG-001 暂停提交一致。EvidenWeft 候选研究分支仍指向 87f41cc242458f422821e18de9f971d0205e07cc。沿用冻结产品 SHA 和公开原片。已有的 R3 两臂与 R2/R3 带剖析测量直接复用，R2 候选沿原客户端冷启动以恢复暂停时的应用缓存状态。

[001 暂停提交](https://github.com/AporiFell/EvidenWeft-Archive/commit/add19d109f28f6aceb0337b4d98c33e4aafbc292) · [候选提交](https://github.com/AporiFell/EvidenWeft/commit/87f41cc242458f422821e18de9f971d0205e07cc)

## 冻结输入与测量范围

VisuReach 6466eebe6b618598b6e1a8c33a34f2d33ed62dbe、EvidenWeft 基线 323df669bb806984e18c25b3a75756504d646491、PrediLoom 9e212088c930bce2e02d24ef74dbc337ab0a0726。原始 M08 的 SHA-256 为 02ec5a0867074edfeca1fdf26059519f2f1e62edcc2ddcc0d09d817a80375799，与 BM02-07 锁定值一致。Linux 6.18.64 x86_64、Xeon Platinum 8573C、3 个可见逻辑 CPU、2 核配额、8 GiB 内存上限。Node 24.22.3、Python 3.12.14、FFmpeg 7.1.5，NumPy 2.5.5、opencv-python-headless 5.0.0.93、Pillow 13.0.0。使用产品原入口 `video_observer_offline060/mcp_stdio.js`、静态工具注册和真实源图交付。每臂新进程及冷应用缓存，页缓存自然，串行执行，墙钟为逐调用 MCP 请求到解析结束的合计。CPU 为 Linux 进程树 ticks 差，RSS 约 50 ms 采样，可能漏短时峰值并重复累计共享页。缓存字节在追加控制后统计。无模型请求。 [BM02-07 版本锁](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/07/EXPERIMENT_LOCK.json)

## 产品入口结果

每条轨迹有一组无剖析配对和两组先前已完成的带剖析配对。两种测量分开报告。VR-ENG-002 只新跑 R2 无剖析两臂。候选断点事件 31 前已生成全局缓存，原进程已终止，因此重新使用相同前缀恢复缓存和会话，再走完整轨迹。

| 无剖析单组，基线 → 候选 | R2 本轮 | R3 复用 |
|---|---:|---:|
| 首个 ROI 工具墙钟，秒 | 10.224 → 4.725 | 10.425 → 4.730 |
| 首个 ROI 进程树 CPU，秒 | 10.50 → 5.00 | 10.73 → 5.00 |
| 全部历史调用工具墙钟，秒 | 48.395 → 40.580 | 102.962 → 94.186 |
| 全部历史调用 CPU，秒 | 59.98 → 51.03 | 110.83 → 102.06 |
| 历史调用采样峰值 RSS，MiB | 680.59 → 654.60 | 919.04 → 877.32 |
| 包含追加控制的缓存文件总量，字节 | 445,513,175 → 443,950,278 | 446,102,949 → 444,541,142 |
| 包含追加控制的缓存文件数 | 166 → 160 | 176 → 172 |

R2 第 36 号与 R3 第 42 号都把 2,392 对重复配准变为 2,392 次全局特征命中，新增分析栅格均为 0。全局特征与栅格缓存大小各臂一致，文件总量下降约 1.56 MB 与避免持久化一份 ROI 配准副本一致。其他文件的会话记账尺寸也会变化，因此不把文件数差直接作为配准文件数。全局 D2 已计算后才出现该收益。R2 热精确复查为 9.66 → 8.74 ms，另一 ROI 为 3.56 → 3.36 秒，D4 控制为 1.86 → 1.69 秒。这些单组差异不足以归因于补丁。R3 第 37 号 D5 目录不经过候选逻辑，其 56.960 → 55.188 秒的漂移包含在无剖析全路径墙钟内。

先前两次带剖析中，R2 首个 ROI 11.25–13.06 → 5.49–5.71 秒，整段 49.80–56.12 → 46.70–51.42 秒。R3 首个 ROI 10.63–13.03 → 5.09–6.22 秒，整段 104.89–107.69 → 103.88–106.98 秒。基线重复配准占该工具路径的 R2 11.96%–12.05%、R3 5.35%–6.33%。首个 ROI 耗时区间分离，完整路径耗时区间重叠。RSS 也有波动，R2 两次带剖析的候选峰值略增。样本只支持本工作负载中的局部复用与查询提速，完整路径结果按观测值报告。 [逐调用复现记录](../VR-ENG-001/REPORT.md)

R2 两臂对 19 个历史调用加 5 个追加控制逐项比对。6 次查询的规范化候选与顺序、测量范围和未知边界均相同，完整目录摘要匹配。72 张原生 PNG 和 76 个传输附件逐项同 SHA-256，其中 75 个附件来自历史序列。源交付 PTS 顺序相同，另用 FFmpeg 独立解码，72 个原生 RGB 像素哈希逐项与源帧相同。两臂均无工具错误。R3 两臂包含原序列 21 个调用及 5 个控制，37 张原生 PNG、38 个传输附件（历史序列 37 个）和 37 个独立 RGB 对照一致。第 87/89 号历史裁图的父帧 PTS 未披露，两个同会话证据 ID 恢复错误均保留，追加有效裁图通过。算法回归沿用同一候选的 12/12 通过记录。 [R2 基线](results/r2-baseline.json) · [R2 候选](results/r2-candidate.json) · [R3 基线](../VR-ENG-001/results/u3b.json) · [R3 候选](../VR-ENG-001/results/u3c.json) · [算法回归](../VR-ENG-001/results/ew-candidate-unittest.txt)

## 缓存回退与分类

在冻结 SO-02 的 12 帧竞争与边界夹具上，通过真实 MCP 顺序运行每臂 5 种场景。全局优先时首个 ROI 基线计算 11 对，候选复用 11 对。ROI 优先时首个 ROI 冷解码 12 张并计算 11 对。全局 motion 缺失、等长损坏及读文件发生 I/O 错误时，两臂均计算 11 对，复用已有 12 张栅格。I/O 错误通过把该文件路径换成目录注入。五种场景的第二个 ROI 均从缓存取得 11 对。每臂 35 个调用，包含 5 次故意越界的同样拒绝、25 张原生 PNG、25 个传输附件和 25 次独立源像素比较。比对了查询返回的候选与排序、范围与未知边界。另经算法入口完成 24 个 off/json/zlib 对照，目录与覆盖摘要相同。

首次夹具调用时目的门禁正确拒绝未建立观察目标的交付，补齐 `observation_goal` 后复测。直接算法夹具初次摘要包含临时目录差异，逐字段定位到 `source_image.source_path` 后，只对与夹具输入完全相同的路径做归一化。两次诊断均保留。没有产品代码修正。 [MCP 基线](results/fixture-baseline.json) · [MCP 候选](results/fixture-candidate.json) · [逐项汇总](results/summary.json) · [诊断](diagnostics)

**VERIFIED_IMPROVEMENT**，限定为冻结 RC 的 Linux 静态 MCP 在已有全局 D2 特征时首次守护 ROI 的配准复用与查询加速。首个 ROI 无剖析测量约降 54%，且带剖析重复支持同一方向。整段墙钟和 RSS 的推广仍需更多独立样本。当前云主机是 Linux，Windows DSH 动态工具注册、原宿主二进制和候选实际 Windows 验收未测。CP04 是旧冻结版本的 Windows 验收，正式 Agent 收据只用于历史请求来源。真实 Agent 的决策、成本、理解与端到端耗时仍属未知。下一个可独立证伪的假设是同样的跨路径复用能在 Windows DSH 的文件系统、动态注册、原图读取与回退条件下保持语义和原始证据哈希。

## 复现

从空 Linux 工作目录执行，`STUDY` 指向本报告目录。前两条命令从 GitHub 锁定版本重放 R2，后两臂夹具沿用相同工作目录。验证脚本读取归档的 R3 和带剖析原始记录作比较。

```bash
prior="$STUDY/../VR-ENG-001"
bash "$prior/reproduce.sh" "$prior" 2 baseline resume unprofiled
bash "$prior/reproduce.sh" "$prior" 2 candidate resume unprofiled
mkdir -p "$STUDY/results"
cp baseline-R2-resume.json "$STUDY/results/r2-baseline.json"
cp candidate-R2-resume.json "$STUDY/results/r2-candidate.json"
bash "$STUDY/fixtures.sh" "$STUDY" "$STUDY/results"
python3 -B "$STUDY/verify.py"
```
