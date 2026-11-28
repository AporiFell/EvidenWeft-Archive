# VisuReach 0.6.0 离线验收报告

0.6.0 的离线安装包已通过工程验收，在隔离的 Windows DSH 桌面完成加载，并用原生 DSH `deepseek-account/deepseek-flash` 的 max 档实际观察一段视频。Agent 自主组合了原片重采样、变化和波形检索、指南、图2及视觉比较。它能引用实际收到的原图，但把 CLOSED 面板消失的时间说早了。本轮未做整机公平对照，无法判断新版提高了理解准确率。 [安装包](release/local-dsh-video-observer-0.6.0.tgz) · [桌面收据](release/desktop-verification.json) · [原生 DSH 结果](native-i3ykv0ou/result.json)

实时开发按调整暂停。0.5.0 对照的 198 个文件与原始安装包 SHA 已复核，实时入口、生产脚本与协议在离线安装包内逐字节一致。已形成的连续流实验及失败留在独立本地目录，无新实时实验或发布。默认桌面配置保留，0.6.0 的本机配置可单独启用。 [保全](preservation.json) · [0.5.0 实时报告](../plugin_v050/LIVE_REPORT.md) · [可选桌面配置](release/desktop-0.6.0.patch.yml)

## 实际改进

- `evidence_routes` 可以查冻库和会话增量图1/图2、裁切及其父图、显式对象候选、状态链、观察修订和反证。按候选或修订查记录，按源帧根跨工具跟踪。从两 PTS 比较独立提名和早先计算的图1/图2，保留每个时间的原图和证据。 [实现](../video_observer_offline060/navigation_links.js) · [真实验收](links-5vaPwz/result.json)
- `observation_review` 按时间检索时解析原图、裁切、源帧计算和有区间的文字线索，可反查依赖状态。直接取图的账本保留实际时标精度。 `claim_verify` 能重解码裁切父图，分别展示父图完整性和实际裁切引用。 [观察实现](../video_observer_offline060/observation_tools.js) · [引用类型](../video_observer_offline060/proof.js)
- A/B 同时使用同一帧、同一矩形时，工具返回 `DUPLICATE_AB_REFERENCES` 和 direct 重试示例。局部 MAD 单位明确为 8 位亮度绝对残差的算术平均，像素重投影误差中位数有独立字段。保留旧工具的 32 项指南，并补充新组合和恢复说明。 [可执行示例](../plugin_v050/guide-acceptance-JOWcIw/result.json) · [0.6.0 指南](../video_observer_offline060/docs/V060.md)

## 验收、失败与成本

| 验收 | 结果 |
|---|---|
| 真实素材的六维独立性 | 92 张粗采、83 个候选、276 条提名。逐次关闭 D1–D6，各维以外的提名内容、源根和粗采时标完整一致。 |
| 图、候选、状态和修订 | 冻库真图 4 区、2 条投影边。目录外原 PTS 12800 真图 2 区、1 条投影边。计算、同根裁切、候选状态、历史冲突和字幕均查回正确来源。 |
| 续扫和长期回源样本 | 72 秒验证素材中断后复用 1 个成功窗口并完成 3 个窗口，远端 4 张原图与独立 RGB 逐图一致。源改写后拒绝原图错版读取。 |
| 可执行示例、依赖、历史回归 | 32 项指南调用、安装包的回归走完，136 项历史测试通过。隔离 Electron 44.7.0 确认加载 0.6.0。 |
| 原生 DSH 单场 | 完成 1 次独立会话，耗时 177.656 秒。97 个图片附件事件，92 张独立原图、5 次复读。每张均核对整数 PTS、时基、源 RGB、缓存 PNG 与 DSH 附件日志。模型没有自主使用联合索引、状态链或修订工具，这些链路的通过来自独立工程验收。 |
| 原生调用成本 | 58,640 非缓存输入、20,017 输出、742,400 缓存读 token。统计来自 SDK，实际账单金额未读取。 |

本轮第一次联动脚本只匹配了两种取图收据中的一种格式。原日志确认已交付 3 张，修复测试的同时发现并修正秒数舍入。DSH 源图核验脚本第一次使用了错误的缓存文件名，改用实际路径后 92 张全部通过。两次失败及复测保留。 [首次联动](links-AwufTb/result.json) · [联动复测](links-5vaPwz/result.json) · [原图核验](native-i3ykv0ou/source-audit.json) · [回归日志](historical-regression.log)

**真实读图反例。** Agent 写 8.667 秒看到橙色边条，引用图上没有可辨别的橙条。它又写 8.917 秒面板已清除，该帧实际仍有 CLOSED，右侧已露出橙色边条。9.167 秒引用图才显示面板已清除。相反，13.708333 秒与 13.750000 秒是相邻原帧，支持左侧标记在两个采样之间出现。Agent 保留了期间经过和物理身份未知。结尾布局相同有多个样本支持，不能直接证明区间内始终不变。 [实收引用图](native-i3ykv0ou/cited-originals.png)

## 余项与 GitHub

全片物理身份、遮挡内连续性、位姿/三维、自动语义包含及矛盾裁决仍属研究。全片图2波形与已实现的 I/S 波形分开审计。下一阶段先冻结源、任务、均匀基线和评分隔离方法，分别测试选图、证据组织、主动回查和最终表达。 [剩余功能清单](REMAINING_AUDIT.md) · [下一阶段研究计划](NEXT_RESEARCH.md)

GitHub 已创建历史 tags 和 Releases。EvidenWeft 是独立算法源码，共 38 个发行，覆盖可确认的 P1、v0.5–v0.8 和 IF‑01–IF‑30。VisuReach 是 DSH 插件，共 6 个发行，从 0.1.0 到离线 0.6.0。0.1.0 安装包由对应冻结源码重建，0.2.0–0.5.0 使用历史验收包。0.6.0 GitHub 安装包的 SHA 与本地 199 文件安装一致。公开范围为源码、配置及安装包。原视频、评测答案、账号和原始实验台账保留本地。 [EvidenWeft Releases](https://github.com/duahciM/EvidenWeft/releases) · [VisuReach Releases](https://github.com/duahciM/dsh-visureach/releases) · [包与源码核验](release/verification.json)
