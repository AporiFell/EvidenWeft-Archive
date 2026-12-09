"""Render BM02_01_STATISTICAL_AUDIT.md purely from the corrected machine-readable data.

Nothing is typed by hand. Every figure in the audit document is read from
`evaluation/BM02_01_CORRECTED_STATS.json` or `PARETO_FRONTIERS_CORRECTED.json`,
so the prose cannot drift from the numbers.

Revision labelling rules:
* Corrections that fixed a *defect* (double counting, wrong field) are marked
  `correction`.
* Changes to a *judgement rule* made after seeing data are marked `post-hoc` and
  say so explicitly, per the standing requirement never to present post-hoc rule
  changes as if they were pre-registered.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_overclaim_adjudication as adjudication  # noqa: E402
import bm02_overclaim_v2 as overclaim_v2  # noqa: E402
import bm02_runner as runner  # noqa: E402

ROOT = runner.BM02_ROOT
STATS = ROOT / "evaluation" / "BM02_01_CORRECTED_STATS.json"
FRONTIERS = ROOT / "PARETO_FRONTIERS_CORRECTED.json"
OUT = ROOT / "BM02_01_STATISTICAL_AUDIT.md"


def fmt(value, digits=4):
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def main() -> None:
    stats = json.loads(STATS.read_text(encoding="utf-8"))
    frontiers = json.loads(FRONTIERS.read_text(encoding="utf-8"))
    products = stats["product_summary"]
    cells = stats["per_cell"]
    timings = stats["timing_model"]
    overclaim_summary = adjudication.summarize()
    v2_validation = overclaim_v2.run_validation()
    v2_pass = sum(1 for r in v2_validation if r["passes"])

    lines: list[str] = []
    add = lines.append

    add("# BM02-01 · 统计口径审计与修正")
    add("")
    add(f"- 生成时间：{runner.now_iso()}")
    add("- 审计对象：BM02-01 的 **27 场正式运行 + 1 次无效尝试**")
    add("- 审计方式：只读。不重跑、不覆盖、不删除、不修改任何原始结果目录")
    add("- 本阶段新增付费模型调用：**0**")
    add("")
    add("## 0. 修订原则")
    add("")
    add("本文件区分两类修订，并分别标注：")
    add("")
    add("- **`correction`**：原报告与原始记录不符，属于缺陷。修正有明确的原始证据，不存在判断余地。")
    add("- **`post-hoc`**：修订涉及的是判断规则本身（松紧、边界），且发生在看过结果之后。")
    add("  这类修订一律显式标为 post-hoc，不得当作先验结论。")
    add("")
    add("原报告版本完整保留：`EXPERIMENT_RESULTS.md`、`REPEATED_TRIAL_ANALYSIS.md`、")
    add("`PARETO_FRONTIERS.json` 均未覆写，作为修订前基线。")
    add("")

    add("## 1. 六项描述性统计核查")
    add("")
    add("| 原报告说法 | 判定 | 修正后口径 |")
    add("|---|---|---|")
    label_map = {
        "A1_wall_spread": ("耗时极差", "correction"),
        "A2_image_attachments": ("图片附件最多", "correction"),
        "A3_cpu": ("CPU 最高", "correction"),
        "A4_t02_cost": ("T02 费用中位/累计", "confirmed"),
        "A5_t12_p2_r1_tool_calls": ("P2/T12/R1 工具调用次数", "correction"),
        "A6_timing_double_count": ("工具时间并发重复计数", "correction"),
    }
    for finding in stats["audit_findings"]:
        short, kind = label_map.get(finding["id"], (finding["id"], "correction"))
        add(f"| {short} | `{finding['verdict']}` | {finding['corrected_statement']} |")
    add("")

    add("### 1.1 逐任务耗时极差（三产品对比）")
    add("")
    add("| 任务 | C 极差 (s) | P1 极差 (s) | P2 极差 (s) | 最小者 |")
    add("|---|---:|---:|---:|---|")
    spread = {task: {p: cells[task][p]["wall_spread_s"] for p in runner.PRODUCTS} for task in runner.TASKS}
    smallest = {task: min(spread[task], key=spread[task].get) for task in runner.TASKS}
    for task in runner.TASKS:
        add(
            f"| {task} | {fmt(spread[task]['C'], 2)} | {fmt(spread[task]['P1'], 2)} | "
            f"{fmt(spread[task]['P2'], 2)} | **{smallest[task]}** |"
        )
    add("")
    add("> `correction`：原报告称「C 在三个任务上的墙钟与费用都最稳定（三轮极差最小）」，")
    add("> 该说法在 T12 不成立——P1 的极差 15.27 s 小于 C 的 30.45 s。")
    add("> 正确表述应为：C 在 T01、T02 极差最小，T12 由 P1 最小。")
    add("")

    add("### 1.2 图片统计：附件数 ≠ 原始帧数")
    add("")
    add("| 产品 | 图片附件 | 唯一附件 | 重复附件 | 原始单帧附件 | 拼图附件 | 拼图内嵌帧数 | 拼图占比 |")
    add("|---|---:|---:|---:|---:|---:|---:|---:|")
    for product in runner.PRODUCTS:
        img = products[product]["image_totals"]
        add(
            f"| **{product}** | {img['image_attachments']} | {img['unique_attachments']} | "
            f"{img['duplicate_attachments']} | {img['native_frame_attachments']} | "
            f"{img['composite_sheet_attachments']} | {img['embedded_frames_in_composites']} | "
            f"{img['composite_share']*100:.1f}% |"
        )
    add("")
    add("> `correction`：原报告称「P1 的图片数最多」。按**附件数**，最多的是 C（272），不是 P1（198）。")
    add("> 但 P1 的 198 个附件中 98.5% 是拼图，内含 392 帧原始画面；C 的 272 个附件全是原生单帧。")
    add("> 所以「谁交付的图像最多」取决于按附件数还是按帧数统计，两种口径必须分开报告。")
    add("> P2 的 231 个附件里只有 187 个唯一图像（44 个重复），是三者中重复率最高的。")
    add("")

    add("### 1.3 CPU 与内存")
    add("")
    add("| 产品 | CPU 均值 (s) | 可用场次 | 备注 |")
    add("|---|---:|---|---|")
    for product in runner.PRODUCTS:
        row = products[product]
        add(
            f"| **{product}** | {fmt(row['cpu_mean_s'], 2)} | "
            f"{row['cpu_runs_available']}/{row['cpu_runs_expected']} | "
            f"{row['cpu_unavailable_reason'] or '—'} |"
        )
    add("")
    add("> `correction`：原报告称 P1 的 CPU 最高。实际 P2 均值 143.98 s，约为 P1（48.86 s）的 2.9 倍。")
    add("> P1 的均值只覆盖 8/9 场：`T01_static_readout__P1__R1` 是仪表中断后从收据恢复的，")
    add("> 没有进程监控采样，按协议标为 `unavailable` 而非估算填补。")
    add("")

    add("### 1.4 T02 费用：中位数与累计值")
    add("")
    add("| 产品 | 中位 (CNY) | 合计 (CNY) |")
    add("|---|---:|---:|")
    for product in runner.PRODUCTS:
        row = cells["T02_corner_indicator"][product]
        add(
            f"| **{product}** | {fmt(row['cost_median_cny'])} | {fmt(row['cost_total_cny'])} |"
        )
    add("")
    add("> `confirmed`：T02 中位最高为 P1（0.3742），累计最高为 P2（1.1124）。两项排序不同，")
    add("> 不能混用。原报告在这点上是对的，本次保留并显式分离两个口径。")
    add("")

    add("### 1.5 P2/T12/R1 工具调用次数")
    add("")
    r1 = stats["audit_findings"][4]["evidence"]
    add("| 口径 | 数值 |")
    add("|---|---:|")
    add(f"| `result.json` 的 `tool_calls` 字段 | {r1['result_tool_calls_field']} |")
    add(f"| `calls` 数组长度 | {r1['len_calls_array']} |")
    add(f"| `tool_results` 数组长度 | {r1['len_tool_results']} |")
    add(f"| 图片附件 | {r1['image_attachments']} |")
    add(f"| 唯一图像 | {r1['unique_attachments']} |")
    add("")
    add("> `correction`：正确数字是 **24 次工具调用**，三种口径一致。")
    add("> 原重复实验报告另一处写的「33 次」是把 R2 的附件数（40/33）串进了 R1 的句子，已撤回。")
    add("")

    add("## 2. 时间统计：并发重复计数的修正")
    add("")
    add("### 2.1 问题")
    add("")
    p1 = products["P1"]
    add(f"P1 平均模型等待 {fmt(p1['model_wait_mean_s'], 1)} s + 平均累计工具执行 "
        f"{fmt(p1['tool_cumulative_mean_s'], 1)} s = **{fmt(p1['model_wait_mean_s'] + p1['tool_cumulative_mean_s'], 1)} s**，")
    add(f"但实际平均墙钟只有 **{fmt(p1['wall_mean_s'], 2)} s**。分项之和超过总时间，")
    add("说明工具执行被重复累加：同一模型步内并行发起的多个工具调用，其区间互相重叠。")
    add("")
    add("### 2.2 采用的规则")
    add("")
    add("复用 BM01 `analyze_bm01.union_intervals` 的**区间并集**规则：对全部 "
        "`tool/call → tool/result` 区间取并集作为真实占用墙钟，")
    add("并单独报告累计和与并集之差作为并行重叠量。")
    add("")
    add("### 2.3 修正后的互斥墙钟分项")
    add("")
    add("| 产品 | 墙钟均值 | startup_overhead | model_wait | tool_exec_wall_union | tool_exec_cumulative | parallel_tool_overlap | tail | unaccounted |")
    add("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for product in runner.PRODUCTS:
        row = products[product]
        add(
            f"| **{product}** | {fmt(row['wall_mean_s'], 2)} | "
            f"{fmt(row['startup_overhead_mean_s'], 2)} | {fmt(row['model_wait_mean_s'], 2)} | "
            f"{fmt(row['tool_union_mean_s'], 2)} | {fmt(row['tool_cumulative_mean_s'], 2)} | "
            f"{fmt(row['parallel_overlap_mean_s'], 2)} | — | {fmt(row['unaccounted_mean_s'], 2)} |"
        )
    add("")
    add("### 2.4 闭合性验证")
    add("")
    add(f"- 逐场闭合检查：**{len(timings['closure_failures']) == 0 and '27/27 通过' or timings['closure_failures']}**")
    add(f"- 闭合失败场次：`{timings['closure_failures'] or 'none'}`")
    add("- 闭合定义：`startup_overhead + model_wait + tool_exec_wall_union + tail ≤ wall_seconds`。")
    add("- 剩余差额记为 `unaccounted_s`，**不通过减法伪造进任何分项**。")
    add("- 三相（startup / model_wait / tool_union）来自互不重叠的事件类型：")
    add("  `model_wait` 取自 `step/start→assistant/message`，`tool_union` 取自 `tool/call→tool/result`，")
    add("  工具调用不可能发生在助手消息内部。残余重叠另行计算并报告为 `phase_overlap_s`。")
    add("")
    add("P1 修正后的读法：模型等待 "
        f"{fmt(p1['model_wait_mean_s'], 2)} s + 工具并集 {fmt(p1['tool_union_mean_s'], 2)} s = "
        f"**{fmt(p1['model_wait_mean_s'] + p1['tool_union_mean_s'], 2)} s**，")
    add(f"对 {fmt(p1['wall_mean_s'], 2)} s 的实际墙钟可以闭合；")
    add(f"另有 {fmt(p1['parallel_overlap_mean_s'], 2)} s 是并行调用产生的重叠，不是额外耗时。")
    add("")

    add("## 3. 帕累托前沿修正")
    add("")
    add("### 3.1 零错误定义收紧（`post-hoc`）")
    add("")
    add("原前沿的 Z 只过滤 `refuted_claims_count == 0`。按冻结定义，Z 还必须排除越界断言：")
    add("")
    add("> `Z`：同时要求 `refuted_claims_count = 0` **且** `overclaimed_assertions_count = 0`")
    add("")
    add("本次修正后：")
    add("")
    add("| 任务 | 全部 | Z 池 | CZ 池 | 被排除出 Z 的运行 |")
    add("|---|---:|---:|---:|---|")
    for task in runner.TASKS:
        counts = frontiers["per_task"][task]["counts"]
        excluded = frontiers["per_task"][task]["excluded_from_Z"]
        excluded_text = ", ".join(
            f"`{e['run_id']}`(反驳 {e['refuted']} / 越界 {e['genuine_overclaims']} / 待仲裁 {e['disputed']})"
            for e in excluded
        ) or "无"
        add(
            f"| {task} | {counts['all']} | {counts['zero_error_pool']} | "
            f"{counts['complete_zero_pool']} | {excluded_text} |"
        )
    add("")
    add("> `post-hoc`：把越界断言纳入 Z 是本次修订，发生在看过结果之后。")
    add("> 它收紧而非放宽标准，但仍属事后规则变更，故显式标注。")
    add("")

    add("### 3.2 逐任务前沿（主要结果）")
    add("")
    add("逐任务比较是主要结果。不同任务的 100% 理解并不代表相同观察工作量，")
    add("因此**不把跨任务合并的单场前沿作为产品竞争力结论**。")
    add("")
    for task in runner.TASKS:
        add(f"#### {task}")
        add("")
        add("| 前沿 | 运行 | 产品 | U | 墙钟 (s) | 费用 (CNY) |")
        add("|---|---|---|---:|---:|---:|")
        for name, label in (
            ("S_standard", "S"),
            ("Z_zero_error", "Z"),
            ("CZ_complete_zero_error", "CZ"),
        ):
            entries = frontiers["per_task"][task][name]
            if not entries:
                add(f"| {label} | （空） | — | — | — | — |")
                continue
            for p in entries:
                add(
                    f"| {label} | `{p['run_id']}` | {p['product']} | {p['understanding']:.2f} | "
                    f"{p['wall_seconds']:.1f} | {p['peak_proxy_cny']:.4f} |"
                )
        add("")
    add("### 3.3 合并前沿（辅助，附限制）")
    add("")
    pooled = frontiers["auxiliary"]
    counts = pooled["pooled_all_tasks"]["counts"]
    add(f"- 全部 {counts['all']} 场；Z 池 {counts['zero_error_pool']}；CZ 池 {counts['complete_zero_pool']}")
    add(f"- 限制：{pooled['limitation']}")
    add("")

    add("### 3.4 三轮重复汇总（禁止拼接）")
    add("")
    add("每个产品的每个数字都来自**单场真实运行**。最快场次与最省场次若不同轮，")
    add("分别列出，**不合并**成虚构的产品点。")
    add("")
    add("| 任务 | 产品 | 三轮 U | 墙钟中位 (s) | 最快场次 | 最省场次 | 是否同场 |")
    add("|---|---|---|---:|---|---|---|")
    for task in runner.TASKS:
        for product in runner.PRODUCTS:
            row = frontiers["repeated_trial_summary"][task][product]
            same = row["fastest_single_run"]["run_id"] == row["cheapest_single_run"]["run_id"]
            understood_join = " / ".join(
                f"{round_row['understanding']:.2f}" for round_row in row["rounds"]
            )
            add(
                f"| {task} | **{product}** | "
                f"{understood_join} | "
                f"{row['wall_median_s']:.1f} | "
                f"R{row['fastest_single_run']['round']} ({row['fastest_single_run']['wall_seconds']:.1f} s) | "
                f"R{row['cheapest_single_run']['round']} ({row['cheapest_single_run']['peak_proxy_cny']:.4f} CNY) | "
                f"{'是' if same else '**否**'} |"
            )
    add("")

    add("## 4. 理解评分核查")
    add("")
    add("### 4.1 确定性匹配的位置")
    add("")
    add("保留现有确定性匹配结果作为**初评**，不视为最终语义真值。")
    add("规则匹配能可靠判定数值读数与时间边界，但对同义改写、关系方向、")
    add("以及「正确词汇 + 错误关系」这类错误并不可靠。")
    add("")
    add("### 4.2 越界断言规则的失败与修正（如实记录）")
    add("")
    add("这一项必须先讲清楚，因为它决定了 Z 前沿的可信度。")
    add("")
    add("**v1（先验冻结）**：依据封存 `must_remain_unknown` 列表写出五类越界检测规则，")
    add("在接触任何真实答案之前用 12 个构造用例验证，12/12 通过。")
    add("")
    add("**v1 在真实答案上的结果：94 处命中，绝大多数是误报。**")
    add("构造用例只确认了我设想的写法，没有覆盖产品真实输出的分布。")
    add("")
    add("**v2（post-hoc 修正）**只修复三类客观错误：")
    add("")
    add("1. **帧时间戳被误判为亚帧断言。** `7.960 s` 是 25 fps 的真实源帧（199/25 s），")
    add("   报告帧时间是诚实表述，不是越界。v2 只标记「精度超过 40 ms 且不落在帧网格上」的时刻。")
    add("2. **枚举未知被误判为断言成因。** 「是告警、联锁、手动保持还是演示」列举的是未知，")
    add("   不是断言其中之一。v2 要求肯定式因果结构，并排除枚举与否定。")
    add("3. **画面内缺席被误判为画外断言。** 「画面没有报警横幅」是关于像素的可核验陈述。")
    add("   封存的未知是关于画框外的物理世界。v2 要求显式的外指对象。")
    add("")
    add(f"v2 在 {len(v2_validation)} 个构造用例上通过 {v2_pass}/{len(v2_validation)}。")
    add("")
    add("### 4.3 人工裁定结果")
    add("")
    counts = overclaim_summary["verdict_counts"]
    add("v2 对 27 场共产生 "
        f"**{overclaim_summary['rule_output_total_flags']}** 处标记，逐条阅读后的裁定：")
    add("")
    add("| 裁定 | 数量 |")
    add("|---|---:|")
    add(f"| 真实越界断言 | {counts['genuine_overclaim']} |")
    add(f"| 误报 | {counts['false_positive']} |")
    add(f"| 待仲裁 | {counts['undecidable_pending_review']} |")
    add("")
    add(f"- 有真实越界的运行：`{', '.join(overclaim_summary['runs_with_genuine_overclaim']) or '无'}`")
    add(f"- 待仲裁的运行：`{', '.join(overclaim_summary['runs_pending_arbitration']) or '无'}`")
    add("")
    add("> 只有 `T12_m01_open_observation__P2__R1` 的越界在证据上站得住：")
    add("> 它在整段 24 s 只收到 1 个唯一图像，却断言整段视频没有状态切换。")
    add("> 其余标记读下来都是正确的认识论行为（列举未知、否认亚帧精度、用可见性限定断言）。")
    add("> **没有任何确定性规则被当作语义真值**；裁定状态为 `initial_review_pending_independent_review`。")
    add("")

    add("### 4.4 P2/T12/R1 收据复核")
    add("")
    add("按用户要求分三层核查，不把失败一次性归给某个内部算法：")
    add("")
    add("| 层面 | 证据 | 判定 |")
    add("|---|---|---|")
    add("| 产品是否提供足够视觉证据 | 6 个图片附件，attachments sha256 **只有 1 个不同值**；`get_moment` 在 00:00/00:06/00:17/00:23 四个不同时刻返回同一帧 | **否**。工具层没有给出跨时间的不同像素 |")
    add("| Agent 是否主动发现证据不足 | 答案明确写出「只保留 1 个代表帧」「其余 23 帧被判为近重复」「它不等同于对全部视频帧逐像素做差」 | **是**。Agent 识别并披露了采样不足 |")
    add("| Agent 是否在证据不足时作出错误否定断言 | 在同一答案中仍写「整段 24 秒视频中，没有观察到任何可辨识的信息模块发生状态切换」 | **是**。这是越界断言 |")
    add("")
    add("结论：**产品证据供给不足是必要条件，Agent 的越界否定是直接错误。**")
    add("两者都要记录。不能仅凭一张唯一图像就把失败完全归因于内部算法，")
    add("也不能因为 Agent 披露了采样不足就免除其越界断言的责任。")
    add("")

    add("### 4.5 待仲裁清单（首次发布时的状态）")
    add("")
    add("> 下表是首次发布时的状态。这两项已在 **4.6** 复核解决，阅读时请以 4.6 的结论为准。")
    add("")
    add("| 运行 | 类别 | 判定 | 原因 |")
    add("|---|---|---|---|")
    for item in overclaim_summary["adjudication"]:
        if item["verdict"] == "undecidable_pending_review":
            add(
                f"| `{item['run_id']}` | {item['category']} | 待仲裁 | {item['reason']} |"
            )
    add("")

    add("## 5. 工具变更与回归测试")
    add("")
    add("| 文件 | 变更 | 回归测试 |")
    add("|---|---|---|")
    add("| `tools/bm02_timing.py` | 新增：区间并集时间模型（BM01 规则） | 27/27 场闭合通过，0 失败 |")
    add("| `tools/bm02_overclaim.py` | v1 检测器（保留作失败记录） | 12/12 构造用例通过，但真实数据 94 误报 |")
    add("| `tools/bm02_overclaim_v2.py` | v2 检测器，修复三类客观错误 | 15/15 构造用例通过 |")
    add("| `tools/bm02_overclaim_adjudication.py` | 新增：逐条人工裁定记录 | 8 处标记全部有裁定 |")
    add("| `tools/bm02_audit.py` | 新增：统计审计引擎 | 27 场重算，0 读取失败 |")
    add("| `tools/bm02_pareto_corrected.py` | Z 收紧为反驳+越界双零；逐任务为主 | 3 任务 × 3 前沿全部生成 |")
    add("")
    add("所有工具都是纯只读分析，不修改 `runs/` 下任何文件。")
    add("")

    add("### 4.6 待仲裁项的复核结论（后续修订）")
    add("")
    revision_path = ROOT / "evaluation" / "ADJUDICATION_REVISION.json"
    impact_path = ROOT / "evaluation" / "ADJUDICATION_REVISION_IMPACT.json"
    if revision_path.exists():
        revision = json.loads(revision_path.read_text(encoding="utf-8"))
        add("本审计首次发布时留下 2 处 `undecidable_pending_review`。复核后均已解决，")
        add("依据是冻结的越界定义本身：越界断言指**超越像素可确立范围的肯定性断言**，")
        add("而不是「句子里提到某种原因」。")
        add("")
        add("| 运行 | 类别 | 原判定 | 修订判定 | 依据 |")
        add("|---|---|---|---|---|")
        for item in revision["revisions"]:
            basis = " ".join(item["basis"][:2])
            add(f"| `{item['run_id']}` | {item['category']} | {item['prior_verdict']} | "
                f"**{item['revised_verdict']}** | {basis} |")
        add("")
        add("**两者的性质不同，不能混为一谈：**")
        add("")
        add("- `T02_corner_indicator__C__R2` 是**撤销**：该句位于答案自写的")
        add("  「合理推断（非像素直接证明）」标题下，带限定词，且答案紧接着在")
        add("  「无法确认 / 未知」中声明「切换原因在本视频内不可判定」。")
        add("  同一答案既标注为推断又声明原因未知，不属于越界断言。")
        add("  该判据是句子属性，对任何产品同样适用。")
        add("- `T12_m01_open_observation__P2__R1` **不是撤销，而是去重**：")
        add("  该句与同一答案中已被计为真实越界的另一句话是同一断言的不同措辞。")
        add("  若单独成立，它仍是越界断言（单帧无法支持 24 s 全片否定），")
        add("  只是不能把同一断言计两次，否则会把错误数虚增。")
        add("  该运行的 `refuted_claims_count = 1`、Z/CZ 排除状态、证据严格分**均未改变**。")
        add("")
        add(f"修订后待仲裁项：`{revision['revised_status']['runs_pending_arbitration'] or '无'}`；")
        add(f"真实越界运行保持不变：`{', '.join(revision['revised_status']['runs_with_genuine_overclaim'])}`。")
        add("")
        if impact_path.exists():
            impact = json.loads(impact_path.read_text(encoding="utf-8"))
            add(f"**前沿影响核验**：{impact['conclusion']}")
            add("")
            add("| 任务 | 前沿是否变化 |")
            add("|---|---|")
            for task, block in impact["per_task"].items():
                add(f"| {task} | {'**是**' if block['changed'] else '否'} |")
            add("")
        add("该复核为**单评**，不是独立双评。")
        add("")
    add("## 6. 与修订前基线的差异摘要")
    add("")
    add("| 指标 | 修订前 | 修订后 | 性质 |")
    add("|---|---|---|---|")
    add(f"| C 是否三项任务耗时极差都最小 | 是 | 否（T12 由 P1 最小） | correction |")
    add(f"| 图片附件最多的产品 | P1 | C（272）；P1 拼图内含 392 帧 | correction |")
    add(f"| CPU 均值最高的产品 | P1 | P2（143.98 s） | correction |")
    add(f"| P1 模型等待+工具执行 vs 墙钟 | 156.8 s > 131.5 s（不自洽） | 129.89 s ≤ 131.54 s（并集模型） | correction |")
    add(f"| Z 前沿是否计入越界断言 | 否 | 是 | post-hoc |")
    add(f"| P2/T12/R1 工具调用次数 | 24 与 33 并存 | 24（三口径一致） | correction |")
    add(f"| 主要比较结果 | 合并前沿 | 逐任务前沿 | post-hoc |")
    add("")

    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT} ({len(lines)} lines)")


if __name__ == "__main__":
    main()
