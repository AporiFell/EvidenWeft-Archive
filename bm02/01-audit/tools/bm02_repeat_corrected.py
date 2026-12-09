"""Corrected BM02-01 repeated-trial analysis (supersedes the metrics in the first release).

The original `REPEATED_TRIAL_ANALYSIS.md` is preserved unmodified as the
pre-correction baseline. This generates `REPEATED_TRIAL_ANALYSIS_CORRECTED.md`
from the audited statistics, with the corrected timing model and the per-task
frontiers.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_runner as runner  # noqa: E402

ROOT = runner.BM02_ROOT
STATS = ROOT / "evaluation" / "BM02_01_CORRECTED_STATS.json"
FRONTIERS = ROOT / "PARETO_FRONTIERS_CORRECTED.json"
SCORES = ROOT / "evaluation" / "SCORES.json"
CURVES = ROOT / "evaluation" / "CURVES.json"
OUT = ROOT / "REPEATED_TRIAL_ANALYSIS_CORRECTED.md"


def f(value, digits=2):
    if value is None:
        return "—"
    return f"{value:.{digits}f}" if isinstance(value, float) else str(value)


def main() -> None:
    stats = json.loads(STATS.read_text(encoding="utf-8"))
    frontiers = json.loads(FRONTIERS.read_text(encoding="utf-8"))
    scores = {s["run_id"]: s for s in json.loads(SCORES.read_text(encoding="utf-8"))["scores"]}
    curves = json.loads(CURVES.read_text(encoding="utf-8"))["curves"]
    products = stats["product_summary"]
    cells = stats["per_cell"]
    repeat = frontiers["repeated_trial_summary"]

    lines: list[str] = []
    add = lines.append

    add("# BM02-01 · 重复实验分析（统计修正版）")
    add("")
    add(f"- 生成时间：{runner.now_iso()}")
    add("- 状态：**取代**首版 `REPEATED_TRIAL_ANALYSIS.md` 中的统计口径")
    add("- 首版文件保留未改，作为修订前基线")
    add("- 本版所有数字来自 `evaluation/BM02_01_CORRECTED_STATS.json` 与 "
        "`PARETO_FRONTIERS_CORRECTED.json`")
    add("- n = 3 / 单元，仅作描述性比较，**不宣称统计显著性**")
    add("")

    add("## 1. 修正要点")
    add("")
    add("| 项目 | 首版 | 本版 |")
    add("|---|---|---|")
    add("| 工具执行时间 | 累加求和（并行调用被重复计数） | 区间并集（BM01 规则） |")
    add("| Z 零错误 | 仅 `refuted_claims_count = 0` | 反驳 + 越界断言双零 |")
    add("| 主要前沿 | 跨任务合并单场前沿 | **逐任务前沿**；合并前沿降为辅助 |")
    add("| 图片统计 | 仅附件数 | 附件数 / 唯一附件 / 原始帧 / 拼图内嵌帧分开 |")
    add("| CPU 比较 | 称 P1 最高 | P2 最高（143.98 s vs 48.86 s） |")
    add("| 极差结论 | 称 C 三项最小 | C 在 T01/T02 最小，T12 由 P1 最小 |")
    add("")

    add("## 2. 逐产品三轮原始结果")
    add("")
    for task in runner.TASKS:
        add(f"### {task}")
        add("")
        add("| 产品 | R1 U | R2 U | R3 U | 干净零错误 | 墙钟中位 (s) | 墙钟 min–max | 费用中位 (CNY) | 费用合计 |")
        add("|---|---:|---:|---:|---|---:|---|---:|---:|")
        for product in runner.PRODUCTS:
            row = repeat[task][product]
            rounds = {r["round"]: r for r in row["rounds"]}
            add(
                f"| **{product}** | {rounds[1]['understanding']:.2f} | "
                f"{rounds[2]['understanding']:.2f} | {rounds[3]['understanding']:.2f} | "
                f"{row['clean_runs']}/3 | {f(row['wall_median_s'], 1)} | "
                f"{f(row['wall_min_s'], 1)}–{f(row['wall_max_s'], 1)} | "
                f"{f(row['cost_median_cny'], 4)} | {f(row['cost_total_cny'], 4)} |"
            )
        add("")

    add("## 3. 时间分解（修正后）")
    add("")
    add("首版把工具执行时间跨并行调用累加，导致分项之和超过墙钟。")
    add("修正后按区间并集计算，分项可以合理闭合。")
    add("")
    add("| 产品 | 墙钟均值 (s) | startup | model_wait | tool_union | tool_cumulative | parallel_overlap | unaccounted |")
    add("|---|---:|---:|---:|---:|---:|---:|---:|")
    for product in runner.PRODUCTS:
        row = products[product]
        add(
            f"| **{product}** | {f(row['wall_mean_s'])} | {f(row['startup_overhead_mean_s'])} | "
            f"{f(row['model_wait_mean_s'])} | {f(row['tool_union_mean_s'])} | "
            f"{f(row['tool_cumulative_mean_s'])} | {f(row['parallel_overlap_mean_s'])} | "
            f"{f(row['unaccounted_mean_s'])} |"
        )
    add("")
    add("说明：")
    add("")
    add("- `tool_exec_wall_union` 是工具真实占用墙钟；`tool_exec_cumulative` 是各调用时长之和。")
    add("- 两者之差 `parallel_tool_overlap` 是并行调用产生的重叠，不是额外耗时。")
    add("- P1 的累计值（43.34 s）远大于并集（16.43 s），说明它大量并行发起工具调用；")
    add("  C 与 P2 两者相等，说明它们基本串行。")
    add("- `unaccounted` 是未能归入任何相位的时间，**如实保留**，不用减法摊派。")
    add("")

    add("## 4. 图像交付口径")
    add("")
    add("| 产品 | 附件 | 唯一 | 重复 | 原始帧附件 | 拼图附件 | 拼图内嵌帧 | 拼图占比 |")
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
    add("**这两个口径不能互换。** 按附件数 C 最多（272）；按内嵌帧数 P1 最多")
    add("（195 张拼图内含 392 帧）。说「谁交付图像最多」必须先声明口径。")
    add("")

    add("## 5. 逐任务帕累托前沿")
    add("")
    add("逐任务前沿是主要结果。三任务均达 100% 理解，说明本素材对三者都不构成理解难度，")
    add("因此前沿主要在区分速度与费用，而不是理解。")
    add("")
    for task in runner.TASKS:
        add(f"### {task}")
        add("")
        add("| 前沿 | 运行 | 产品 | U | 墙钟 (s) | 费用 (CNY) |")
        add("|---|---|---|---:|---:|---:|")
        for name, label in (("S_standard", "S"), ("Z_zero_error", "Z"),
                            ("CZ_complete_zero_error", "CZ")):
            for p in frontiers["per_task"][task][name]:
                add(
                    f"| {label} | `{p['run_id']}` | {p['product']} | {p['understanding']:.2f} | "
                    f"{p['wall_seconds']:.1f} | {p['peak_proxy_cny']:.4f} |"
                )
        add("")

    add("### 5.1 前沿随任务变化，不能外推")
    add("")
    add("| 任务 | S 前沿由谁占据 | 说明 |")
    add("|---|---|---|")
    for task in runner.TASKS:
        entries = frontiers["per_task"][task]["S_standard"]
        holders = ", ".join(sorted({p["product"] for p in entries}))
        add(f"| {task} | {holders} | {len(entries)} 个非支配点 |")
    add("")
    add("同一个产品在不同任务上占据或退出前沿，说明前沿位置取决于任务形态，")
    add("不是产品的固定属性。这正是要求逐任务计算、禁止用跨任务合并前沿做产品结论的原因。")
    add("")

    add("## 6. 重复实验汇总前沿")
    add("")
    add("把三轮重复视为对同一产品的三个独立抽样，汇总其非支配点：")
    add("")
    add("| 任务 | 产品 | 三轮中最好 U | 最快单场 | 最省单场 | 两场是否相同 |")
    add("|---|---|---:|---|---|---|")
    for task in runner.TASKS:
        for product in runner.PRODUCTS:
            row = repeat[task][product]
            same = row["fastest_single_run"]["run_id"] == row["cheapest_single_run"]["run_id"]
            add(
                f"| {task} | **{product}** | {f(row['understanding_max'], 2)} | "
                f"R{row['fastest_single_run']['round']} ({f(row['fastest_single_run']['wall_seconds'], 1)} s) | "
                f"R{row['cheapest_single_run']['round']} ({f(row['cheapest_single_run']['peak_proxy_cny'], 4)} CNY) | "
                f"{'是' if same else '**否**'} |"
            )
    add("")
    add("标记为「**否**」的行说明：该产品的最快场次与最省场次来自不同轮次。")
    add("**不得**把 R3 的最快时间与 R1 的最低费用拼成一个不存在的运行。")
    add("上表因此分别列出两个真实场次。")
    add("")

    add("## 7. 收益—时间 / 收益—成本曲线")
    add("")
    integrity = json.loads(CURVES.read_text(encoding="utf-8"))["integrity"]
    add(f"- 完成场次：{integrity['total_completed_runs']}")
    add(f"- 可积分曲线（存在真实同期中间记录）：{integrity['curves_computed']}")
    add(f"- 仅终点（按协议记 unavailable）：{integrity['endpoint_only']}")
    add("")
    add("曲线只用真实同期 `assistant/message` 文本作为检查点，每个检查点只用该时刻之前")
    add("已交付的帧评分。**不从最终答案或图片数量反推中间理解过程。**")
    add("")

    add("## 8. 未完成与失败")
    add("")
    add("| 运行 | 类别 | 保留方式 |")
    add("|---|---|---|")
    add("| `T01_static_readout__P1__R1` attempt 1 | 运行器故障（操作者中断，零助手输出） | `invalidated_runs/` 完整保留，不计入统计；同 run id 以新进程重跑 |")
    add("| `T12_m01_open_observation__P2__R1` | 产品失败 + 越界断言 | 原值保留，不补跑，不覆盖 |")
    add("")
    add("27 场正式运行全部自然完成，无超时、无外部服务中断、无模型失败。")
    add("")

    add("## 9. 统计口径声明")
    add("")
    add("- 27 场全部保留，未删除极端值，未因某轮不理想补跑。")
    add("- n = 3，不做显著性检验，不报 p 值。")
    add("- 费用为统一峰值定价下的**代理费用**；服务方账单未获取，实际支付费用记 `unknown`。")
    add("- 时间分项已按区间并集修正；不可恢复的指标标 `unavailable`，不估算填补。")
    add("- 越界断言计数为**初评**，裁定状态 `pending_independent_review`。")
    add("")

    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT} ({len(lines)} lines)")


if __name__ == "__main__":
    main()
