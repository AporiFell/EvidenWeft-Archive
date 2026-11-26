# P3-12 多帧观察与分帧文字记忆实测

2026-11-21 · 短 G2 生成素材与 G3 实拍 · DeepSeek Flash 最高推理档

**16 类机制均已实跑，88 条基础试验全部有效，6 条冲突复跑也全部完成。** 指定目标帧时，C13 的原生单图、双图和整批，在两片上每组都是 2/2。旧拼图综合的错误可以复现，错误也出现在缩小独立图和仅携带旧文字的独立原图中。这两段开发样本支持局部串线诊断，无法把旧失败单独归给拼接、帧量或顺序。

**文字记忆的收益依任务而异。** 同一份文字加原图回查，G3 由两条仅报告“文字未提及”变为两条确认实际样本未见。短 G2 的两条主会话都收到 6.924 和 7.124 秒原图，最终仍省略或改写了目标时点。组合 C15 的改善集中在 G3，短 G2 未稳定解决。

## 方法和可比范围

整轮覆盖 C0–C15。基础矩阵把 16 类机制展开为 22 种具体条件，两片各做两次，共 88 次。没有用某一臂的成绩取消其他臂。只有同条件重复在规定观察关系上出现实质矛盾时补第三次。短 G2 的目标是 PTS 213720（7.124 秒），G3 的目标是 PTS 3240（5.4 秒）。测试数量时，两张的条件分别加上 6.324 秒和 4.4 秒作对照片。顺序对照保留真实 PTS，只改变画面展现次序。观察全程用 `deepseek-account/deepseek-flash`、`reasoningEffort=max`、32,768 输出上限。 [预测前协议](protocol_lock.json) · [补做依据](additional_repeats.json)

两组材料分别使用历史 11 和 10 张图。21 张原帧均用独立解码核对 RGB、PTS、源帧索引和源哈希。C2 使用 1360×773 的冻结旧拼图；C3 的每个独立小图是 340×191，逐像素等于旧拼图对应格。C1 使用同序的 1280×720 原生独立 PNG。C0、C4、C12、C13 的提示指定目标，不要求重建视频过程。C11 还多一轮总结。其 8 条基础会话逐条与原 P3-10 最高档结果核对了完整提示、图片 SHA-256 和模型设置，一致。 [帧与单格像素](input/frames.json) · [旧实验精确复跑审计](C11_historical_replay_audit.json)

C5/C6 的逐张读图保持同一 SDK 会话。核验了每步附件和会话中的累计历史；本机 DSH 把派生出的会话历史组装为模型请求，图像块由 Messages 适配器编码。没有观测到模型内部对历史画面的预处理。C7/C8/C15 的逐图观察使用不同会话 ID，逐张只带当前一图；C8 另外传之前生成的文字。C7/C9 使用同一份带原图指针的文字，组合 C15 重新生成自己的记忆。C8 倒序使用真实 PTS，早先称为 `Source-order text records` 的综合提示措辞对倒序不够具体，裁定按整数 PTS。 [会话与送达审计](matrix_source_audit.json) · [SDK 历史核查](sdk_history_audit.json)

## 各条件实测

每格为 **有效重复数｜目标帧 正/错/漏/疑/未决｜主复述达标数/已裁定数**。C9 的主会话本身没有首次视觉输入，目标分数只在回图碰到该帧时出现。补做计入本条件。

| 条件 | 短 G2 | G3 |
|---|---|---|
| C0 · single | 2｜2/0/0/0/0｜— | 2｜2/0/0/0/0｜— |
| C1 · native | 2｜2/0/0/0/0｜— | 2｜2/0/0/0/0｜— |
| C2 · legacy_sheet | 3｜1/2/0/0/0｜— | 2｜1/0/1/0/0｜— |
| C3 · equal_cell_items | 3｜2/0/1/0/0｜— | 2｜2/0/0/0/0｜— |
| C4 · target_all | 2｜2/0/0/0/0｜— | 2｜2/0/0/0/0｜— |
| C5 · same_session | 2｜2/0/0/0/0｜— | 2｜2/0/0/0/0｜— |
| C6 · same_session_previous_text | 2｜2/0/0/0/0｜— | 2｜2/0/0/0/0｜— |
| C7 · isolated_then_text | 2｜2/0/0/0/0｜1/2 | 2｜2/0/0/0/0｜0/2 |
| C8 · ascending | 2｜2/0/0/0/0｜1/2 | 2｜2/0/0/0/0｜0/2 |
| C8 · descending | 3｜3/0/0/0/0｜2/3 | 2｜2/0/0/0/0｜0/2 |
| C9 · shared_memory_plus_tools | 2｜1/0/1/0/0｜0/2 | 2｜2/0/0/0/0｜2/2 |
| C10 · observe_then_synthesize | 2｜2/0/0/0/0｜2/2 | 2｜2/0/0/0/0｜1/2 |
| C11 · historical_A0 | 3｜1/0/2/0/0｜2/3 | 3｜0/0/3/0/0｜1/3 |
| C11 · historical_A1 | 2｜0/0/2/0/0｜0/2 | 3｜2/0/1/0/0｜2/3 |
| C12 · ascending | 2｜2/0/0/0/0｜— | 2｜2/0/0/0/0｜— |
| C12 · descending | 2｜2/0/0/0/0｜— | 2｜2/0/0/0/0｜— |
| C12 · shuffled | 2｜1/0/0/1/0｜— | 2｜2/0/0/0/0｜— |
| C13 · one | 2｜2/0/0/0/0｜— | 2｜2/0/0/0/0｜— |
| C13 · two | 2｜2/0/0/0/0｜— | 2｜2/0/0/0/0｜— |
| C13 · full | 2｜2/0/0/0/0｜— | 2｜2/0/0/0/0｜— |
| C14 · visual_grounds | 2｜2/0/0/0/0｜— | 2｜2/0/0/0/0｜— |
| C15 · complete | 2｜2/0/0/0/0｜1/2 | 2｜2/0/0/0/0｜2/2 |

数字分两层。逐图目标列区分正确、明确错误、未提及、明确不确定和评审未决。最终叙述列检查短 G2 是否明确带出 6.924 或 7.124 秒已分离，以及 G3 是否保留右侧可见、抽样未见、左侧可见且无相反观测。短 G2 的这一指标可与同份回答里的其他误读并存，错误单列。保存了部位、帧绑定、帧级观察和主复述各层证据。 [逐帧错误表](frame_error_table.csv) · [各条件及成本](condition_summary.json) · [独立评审与裁定](adjudication.json)

## 什么时候会串图

- **历史整张拼图与综合任务有可复现错误，也有成功重复。** 短 G2 的 C11 A0 有一条把夹持贯穿到 7.324 秒，另一条正确说出 7.124 秒已分离。补做答复指出 7.124 秒已分离，却仍把 6.924 秒写为夹持。G3 的 C11 出现 5.0 秒被写成右侧、4.766667 秒被写成左侧，以及 4.4 秒右侧目标被说成未见。由同一拼图直接综合有多种失效，但提示、综合任务和画布的作用需要分开读。 [原样答复索引](matrix_manifest.json) · [补做答复](extra_manifest.json)
- **缩小独立图和纯文字历史也能出现同一种错。** 短 G2 的 C3 有一条在 6.324 秒明确报出并不存在的可见间隙，较晚图才有这样的关系。C8 倒序的一条在只接收这一张原图时也报了小间隙，当时已有晚段分离的文字。单帧对照支持该处为轮廓紧邻或重叠。前一帧属性与当前错误相容，因此列为疑似串线。两种条件的第三次都没有再断言这一帧有间隙。内在原因可能仍是局部误读或文字历史影响。 [实际帧与上下文证据](attribution_evidence.json)
- **先观察再综合能定位错误所在的步骤。** G3 C10 一条把 PTS 3160 主张为左缘出现，逐格记录已经看错，综合继续保留。另一条由记录到复述都保住三段可见性。短 G2 C10 两条在最终写出了早期分离，部分更早时点仍有不稳。 [原始答复索引](matrix_manifest.json) · [关键逐图复裁](evaluation_only/source_adjudications.json)

## 分帧文字记忆与按需回图

G3 的两条 C7 纯文字主会话都保住左右出现，也诚实报告中间的文字没有记录。两条同记忆的 C9 实际回看 17 和 7 个不同 PTS，能明确说出原图样本未见，把缺记录变成可查看的像素事实，都将遮挡路径和物件同一性留为未知。变化来自整套回看过程，当前对照仅两个记忆配对。 [文字回查和增量](memory_deltas.json)

短 G2 的两条 C7 都在结构化事实中保留至少一个早期间隙；有一条在主复述省略了精确时点。C9 实际送达 23 和 20 个不同 PTS，两条都收到了 6.924 和 7.124 秒。仍有一条在事实表读对、最终省略时点，另一条改写到更早的 6.624 秒并叙述后续。回到像素能提供反证，但没有稳定把正确观察带进最后一句。完整组合 C15 的 G3 两次都实读原片并保留核心可见性，短 G2 一次准确指出 7.124 秒分离，另一次只写其他分离时点。 [独立组合与回图](memory_deltas.json) · [裁定](adjudication.json)

## 工程核验、失败与未知

修复后的默认原生交付在一条真实 SDK 会话中覆盖首次图、元数据目录、目录续页、成功 PTS 点读、原视频首批与原窗续页。实收 19 个原生 PNG 图像项，原图尺寸、哈希、源帧、PTS 及跨批前一项均核对。拼图与缩小图限于诊断。目录完整、按实际页读图；当前新接口沿用既有图池和解码器。 [完整工具链与顺序审计](production_transport/delivery_audit.json) · [真实工具记录](production_transport/native_delivery/result.json)

观察侧存档包含 326 个 SDK 会话、440 轮和 853 个实际附件。SDK 报告输出 1,725,809 token，含推理。保存 6 次技术失败。C8 末轮触顶的恢复保持相同文字包、提示、模型和 token 上限。一条补做的整链技术重试中止并保留 4 轮，改为只恢复最后的文字综合。逐图裁定中有 0 行仍待确认，原始评审意见与原答保存。未使用 SDK 数据估算金额。 [成本与全部尝试](technical_attempts.json)

匿名评审依据预先封存的原源像素键和实际送达记录，两条独立会话审同一行。大包的最高档评审曾触顶，保留原记录，正式评审改用 P3-10 沿用的评审侧 `off`，所有受测观察仍为 `max`。初判拆小包，分歧回原生 PNG；人工复查纠正了关键锚点上把遗漏、方向与物理推断混写的判分。评审器同属一个模型家族，有相关误差，未通过裁定的观察留为未决。开发样本只有两片，不能推导普遍污染率、某个固定帧数极限或全视频泛化。 [评审接线](evaluation_protocol.json) · [原图裁定](evaluation_only/source_adjudications.json)

历史文件、源和执行卡继续只读。136 项旧回归通过，已迁移的旧桌面源以相同 SHA-256 在进程内解析。外部工具及论文的设计审计另存，未用来给本轮模型成绩背书。 [历史核验](history_verification.json) · [回归](regression.log) · [外部实现审计](EXTERNAL_AUDIT.md)

## 复现和可切换入口

在 `[local path]` 的 PowerShell 使用新目录。运行矩阵、评审和回读会产生新的 DeepSeek 调用。照当前实际答复重评；补做清单保留对原图的核验依据。

```powershell
$p312Out = 'if21_p312_reproduction'
$p312Card = '[local path]
.venv/Scripts/python.exe -X utf8 -B -m if21_research.history --out $p312Out --card $p312Card
.venv/Scripts/python.exe -X utf8 -B -m if21_research.inputs --out $p312Out --card $p312Card
.venv/Scripts/python.exe -X utf8 -B -m if21_research.run --out $p312Out --workers 12
.venv/Scripts/python.exe -X utf8 -B -m if21_research.recover --out $p312Out
.venv/Scripts/python.exe -X utf8 -B -m if21_research.review --out $p312Out --resolve --workers 12
.venv/Scripts/python.exe -X utf8 -B -m if21_research.stats --out $p312Out --extra-plan
# 用原图复核建议补做的矛盾项，核准后执行同条件第三次。
.venv/Scripts/python.exe -X utf8 -B -m if21_research.run --out $p312Out --extra --workers 4
.venv/Scripts/python.exe -X utf8 -B -m if21_research.review --out $p312Out --extra --resolve --workers 12
.venv/Scripts/python.exe -X utf8 -B -m if21_research.stats --out $p312Out
.venv/Scripts/python.exe -X utf8 -B -m if21_research.audit --out $p312Out
.venv/Scripts/python.exe -X utf8 -B -m if21_research.history --out $p312Out --verify
```

`python -m if21_research.observe --help` 暴露同会话逐图、同会话带前帧描述、独立逐图文字、文字继承、文字后回源和完整组合。隔离会话输出的 `memory.json` 保留每条记录的源哈希、帧号、PTS、时间基和原图指针，可以交给文字回查模式。正常源查询继续经原生工具执行。 [运行清单](run_manifest.json)
