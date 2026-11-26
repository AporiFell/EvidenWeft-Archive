# P3-11｜开放单帧描述与原清晰度交付

2026-11-21 · G2 短机械臂（生成素材）与 G3 遮挡实拍 · DeepSeek Flash 最高推理档

**给一张原图，模型能在这些样本中主动看出关键关系。** 短机械臂 6.924 和 7.124 秒的原生单图各答对 2/2，四条都明确写出夹爪与球已经分开。G3 左右两张各答对 2/2。中间未见控制的四条里，一条明确说没有别的可辨物，三条没提这一点。按预先指定的关系共 15 条正确、0 条明确错误、3 条未提及、0 条明确不确定；其中部分回答仍有其他画面细节或物理推断问题。

**这个实验没有复现多帧导致的间隙误读。** 对 S0 合格的 7.124 秒，原生单图、缩小单图、原生独立双图、缩小独立双图和等格拼图各做两条，五种都是 2/2。旧 P3-10 错误仍成立。新实验只指定一帧、使用两帧呈现以及开放描述，旧实验接收 11 张的拼图并要综合时间过程。现有对照不能进一步区分旧失败来自完整呈现、提示目标、跨帧整合还是随机性。 [旧最高档报告](../if19_max_20261121/recovered_32768/P3_10_MAX_REPORT.md)

## S0 单帧开放描述

先冻结执行协议，再从旧实际送达记录定位原生 PNG。用原视频独立解码核对 9 张图的 RGB、PTS、帧号、时间基和源 SHA-256。每张 1280×720，独立新会话重复两次。每个请求只有同一条中文开放描述与一张 PNG。时间、文件名、预期关系、答案和其他帧都留在会话外。SDK 核对了 18 个请求的附件 SHA-256、PNG MIME、宽高与字节数。观察路线固定 `deepseek-account/deepseek-flash`、`reasoningEffort=max`、单轮上限 32,768，所有有效会话都有非空推理事件。 [协议锁](protocol_lock.json) · [原图索引](input/frames.json) · [原图审查标准](pixel_reference.md) · [完整可见答复与附件](session_evidence.json)

| 画面 | 源秒 | PTS | 原图直接支持 | 正确 / 错误 / 未提及 / 不确定 |
|---|---:|---:|---|---:|
| G2 | 6.324 | 189720 | 双指与球的投影紧邻或重叠 | 2 / 0 / 0 / 0 |
| G2 | 6.924 | 207720 | 球在盘内，夹爪和球有可见间隙 | 2 / 0 / 0 / 0 |
| G2 | 7.124 | 213720 | 球在盘内，夹爪和球有可见间隙 | 2 / 0 / 0 / 0 |
| G2 | 7.324 | 219720 | 球和夹爪明显分离 | 2 / 0 / 0 / 0 |
| G2 | 10.124 | 303720 | 球在盘内，空夹爪在左上 | 2 / 0 / 0 / 0 |
| G3 | 4.400 | 2640 | 红白小物在杯的画面右侧 | 2 / 0 / 0 / 0 |
| G3 | 4.766667 | 2860 | 这个样本中红白小物不可辨 | 0 / 0 / 2 / 0 |
| G3 | 5.000 | 3000 | 这个样本中红白小物不可辨 | 1 / 0 / 1 / 0 |
| G3 | 5.400 | 3240 | 红白小物在杯的画面左侧 | 2 / 0 / 0 / 0 |

「正确」评价该行的关系。6.324 秒一条回复正确描述两指夹在球上方两侧的画面关系，同时把实际接触说得过于确定。7.124 秒一条正确说出间隙，却把夹爪相对红球的横向偏移写反。开放描述也出现对模糊字样和物件身份的猜测。分离能支持这一帧的可见关系，释放时点、力学原因、经历的路径和遮挡后的同一性仍未知。G3 的未提及保留为覆盖缺口。S1 预锁规则只追问早期分离帧中出现遗漏或明确不确定的目标，本批没有触发。 [逐条裁定 CSV](S0_adjudication.csv) · [冻结后的阶段门](S0_grade_lock.json)

## S2 只测预锁允许的一张困难帧

7.124 秒优先于其余已合格的目标，按照锁定优先级入选。两份多图条件都使用相同的 6.324 秒作为第二个独立观察，目标始终是编号 1。只描述指定图，五臂用同一条文字。带拼图与独立缩小双图的单格像素完全一样，拼图目标固定在左格；只有诊断使用缩放与拼图。 [S2 输入与位置锁](S2_input/manifest.json) · [S2 逐条裁定](S2_grades.json)

| 条件 | 实际 SDK 收到的图像项 | 分离关系正确 |
|---|---|---:|
| 原生单图 | 1 张 1280×720 | 2/2 |
| 缩小单图 | 1 张 340×191 | 2/2 |
| 原生独立双图 | 2 张 1280×720 | 2/2 |
| 缩小独立双图 | 2 张 340×191 | 2/2 |
| 等格拼图 | 1 张 680×191，单格 340×191 | 2/2 |

这些结果只覆盖一张目标图和该清晰度下的可见间隙。它们不能为小字、纹理、其他局部关系或完整旧拼图背书。比如 S2 一条原生回复识别了分离，同时错误描述球顶低于盘沿。模型内部可能另行处理图片，实验核验止于可观察的 SDK 附件回执。

## M8/M9 保真送图演练

新增 `if20_research.native_delivery` 入口，沿用冻结的候选库、检索、分页与原视频解码。首次图和每次有图的响应均发送独立的原生 PNG。发送端先验证原生宽高及对应文件哈希，随后验证 SDK 对每张附件的回执。编号、PTS、源索引和前一张之间的时间间隔放在文字映射中，PNG 字节保持一致。元数据检索自身返回 0 图。每页上限用于传输，完整库不减帧。

首次完整实测 G3 自主选择元数据滤镜、继续目录分页、按 PTS 点读并选窗重读。8 轮核验 28 个图像项、27 个不同 PTS。首次 2 张，目录点读 1 张，原窗首批 12 张，原视频后续页 13 张。全部以 1280×720 原生 PNG 送达，逐张回执、独立 RGB 及 ffprobe PTS 核验一致。一次目录外 PTS 返回 0 图，一次超过分页上限，模型随后继续完成。 [首轮实际工具与答复](native_delivery/result.json) · [首轮附件与时间映射审计](delivery_audit.json)

首轮发现 3 个跨批次的「上一张」元数据错误，旧实现引用了已送达的最大时间点。修正后，用首轮 Agent 的原始调用做本机离线重放，28 个附件的哈希仍一致，发送顺序映射全通过。另一次真实 SDK 复验送达 26 个原生图像项，包含首次输入、原窗首批与续页，上一张的映射全部准确。该次自主检索的维度和关系组合命中 0 项，随后点读的 PTS 也不在目录，所以未重复覆盖目录分页和成功点读。首轮真实目录交付证据与修正后的离线原调用重放均保留。 [修正后同调用本地重放](native_time_order_host_replay/result.json) · [修正后实际 SDK 回执](native_timeline_check/delivery_audit.json) · [复验模型调用](native_timeline_check/native_delivery/result.json)

首个仅宿主检查生成了工具回执，但在汇总时因 Windows 路径类型无法序列化而退出。将存档路径统一写成字符串后，宿主重跑对 17 个不同原帧完成独立像素核验。  [首次宿主分页回执](native_host_check/call_05/tool_receipt.json) · [宿主重跑结果](native_host_recheck/native_host_check/result.json)

## 回归与成本

S0 共 18 条有效会话，S2 共 10 条，无需技术重试。S0 的 SDK 输出 29,423 token，S2 为 18,675 token，原图工具演练与时序复验分别为 17,250 和 18,479 token，均含推理。推理档、候选池、选帧器与历史结果保持冻结。历史审计覆盖 44,982 个工程文件与 25 个外部来源及执行卡引用，哈希全部一致。早期完整场景的回归入口第一次因旧桌面绝对路径丢失而报错。按冻结 SHA-256 在素材目录找到内容相同的源视频，仅在回归进程内解析该路径，再运行 136 项全部通过。 [运行清单](run_manifest.json) · [历史核验](history_verification.json) · [首次回归](regression.log) · [按源哈希定位后的回归](regression_resolved_source.log)

## 运行入口

在 `[local path]` 的 PowerShell 下使用新的输出目录。观察与烟测会用当前 DeepSeek 账户发起新的线上会话。根据新答复重新裁定，S2 阶段门只读新一轮封存裁定。

```powershell
$p311Out = 'if20_p311_replay'
$p311Card = '[local path] (1).md'
.venv/Scripts/python.exe -X utf8 -B -m if20_research.history --out $p311Out --card $p311Card
.venv/Scripts/python.exe -X utf8 -B -m if20_research.direct --phase prepare --out $p311Out
.venv/Scripts/python.exe -X utf8 -B -m if20_research.direct --phase s0 --out $p311Out --workers 5
.venv/Scripts/python.exe -X utf8 -B -m if20_research.followup --phase retry --out $p311Out
# 在输出目录写入独立原图裁定 S0_grades.json 后锁定。
.venv/Scripts/python.exe -X utf8 -B -m if20_research.followup --phase grade-lock --out $p311Out
.venv/Scripts/python.exe -X utf8 -B -m if20_research.followup --phase s1 --out $p311Out
.venv/Scripts/python.exe -X utf8 -B -m if20_research.followup --phase s2 --out $p311Out --workers 5
.venv/Scripts/python.exe -X utf8 -B -m if20_research.native_delivery --phase host --out $p311Out
.venv/Scripts/python.exe -X utf8 -B -m if20_research.native_delivery --phase smoke --out $p311Out
.venv/Scripts/python.exe -X utf8 -B -m if20_research.audit_run --out $p311Out
.venv/Scripts/python.exe -X utf8 -B -m if20_research.history --out $p311Out --verify
```

可用 `native_delivery --phase observe --case g3 --task "用户问题"` 在同一原生送图路线做限定视频的目标观察。历史入口用于重放旧结果。P3-11 的证据不足以恢复降尺寸拼图，也不足以决定其他视频模型或新的选帧算法。
