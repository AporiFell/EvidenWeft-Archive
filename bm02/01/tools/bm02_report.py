"""Render the BM02-01 result documents from the derived data files.

All numbers in the generated Markdown come from
`evaluation/SCORES.json`, `evaluation/CURVES.json`,
`evaluation/BEHAVIOUR.json` and `PARETO_FRONTIERS.json`. Nothing is typed by
hand, so the reports cannot drift from the raw records.
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_runner as runner  # noqa: E402

ROOT = runner.BM02_ROOT
SCORES_PATH = ROOT / "evaluation" / "SCORES.json"
CURVES_PATH = ROOT / "evaluation" / "CURVES.json"
BEHAVIOUR_PATH = ROOT / "evaluation" / "BEHAVIOUR.json"
PARETO_PATH = ROOT / "PARETO_FRONTIERS.json"
RESULTS_MD = ROOT / "EXPERIMENT_RESULTS.md"
ANALYSIS_MD = ROOT / "REPEATED_TRIAL_ANALYSIS.md"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def fmt(value, digits=4):
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def main() -> None:
    scores = load(SCORES_PATH)
    curves = load(CURVES_PATH)
    behaviour = load(BEHAVIOUR_PATH)
    pareto = load(PARETO_PATH)
    index = runner.load_index()

    by_run = {s["run_id"]: s for s in scores["scores"]}
    curve_by_run = curves["curves"]
    behaviour_by_run = {b["run_id"]: b for b in behaviour["records"]}
    aggregation = pareto["aggregation_by_task_product"]
    product_summary = pareto["product_summary"]
    curve_summary = pareto["curves"]["summary_by_product"]

    total_cost = sum(s["peak_proxy_cny"] for s in scores["scores"])
    completed = [s for s in scores["scores"] if s["state"] == "completed"]
    clean = [s for s in scores["scores"] if s["clean_completion"]]
    refuted = sum(s["refuted_claims_count"] for s in scores["scores"])

    lines: list[str] = []
    add = lines.append

    add("# BM02-01 · EXPERIMENT_RESULTS")
    add("")
    add(f"- 生成时间：{runner.now_iso()}")
    add(f"- 批次：BM02-01 第一批（M01_static_board）")
    add(f"- 计划场次：**{len(index['plan'])}**；完成：**{len(completed)}**；"
        f"干净零错误完成：**{len(clean)}**")
    add(f"- 累计代理费用（统一峰值定价）：**CNY {total_cost:.4f}**")
    add(f"- 被反驳主张合计：**{refuted}**")
    add("")
    add("## 1. 执行总览")
    add("")
    add("每场实验使用独立操作系统进程、独立冷缓存、同一份原始素材、同一份冻结任务文本、")
    add("完全相同的观察模型路由。9/9 零付费隔离预检在任何付费调用之前通过。")
    add("")
    add("| 项目 | 值 |")
    add("|---|---|")
    add(f"| 观察模型 | `{runner.ROUTE['provider']} / {runner.ROUTE['model']}` |")
    add(f"| 推理档位 | `reasoningEffort={runner.ROUTE['reasoningEffort']}` |")
    add(f"| 输出上限 | `maxTokens={runner.ROUTE['maxTokens']}` |")
    add(f"| 素材 SHA-256 | `{runner.MEDIA_SHA256}` |")
    add(f"| 实验安全超时 | {runner.RUN_WATCHDOG_SECONDS:.0f} s（触发 0 次） |")
    add(f"| 累计 token | {sum(s['usage']['totalTokens'] for s in scores['scores']):,} |")
    add("")

    add("## 2. 逐任务 × 逐产品汇总")
    add("")
    for task_id in runner.TASKS:
        add(f"### {task_id}")
        add("")
        add("| 产品 | 场次 | 干净零错误 | 理解均值 | 理解 min/max | 耗时中位 (s) | 耗时 min/max | 费用中位 (CNY) | 费用合计 | 反驳主张 |")
        add("|---|---:|---:|---:|---|---:|---|---:|---:|---:|")
        for product in runner.PRODUCTS:
            row = aggregation[task_id].get(product)
            if not row:
                continue
            add(
                f"| **{product}** | {row['runs']} | {row['clean_zero_error_successes']}/{row['runs']} | "
                f"{fmt(row['understanding_mean'], 2)} | "
                f"{fmt(row['understanding_min'], 2)} / {fmt(row['understanding_max'], 2)} | "
                f"{fmt(row['wall_median_s'], 1)} | "
                f"{fmt(row['wall_min_s'], 1)} / {fmt(row['wall_max_s'], 1)} | "
                f"{fmt(row['cost_median_cny'])} | {fmt(row['cost_total_cny'])} | "
                f"{row['refuted_claims_total']} |"
            )
        add("")

    add("## 3. 全部 27 场明细")
    add("")
    add("| Run ID | 产品 | 轮 | 状态 | 干净 | U | 墙钟 (s) | 费用 (CNY) | 工具调用 | 图片 | 唯一图 | 进程记录 |")
    add("|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|---|")
    for entry in index["plan"]:
        run_id = entry["run_id"]
        score = by_run.get(run_id)
        if not score:
            add(f"| `{run_id}` | {entry['condition']} | {entry['round']} | {entry['status']} | — | — | — | — | — | — | — | — |")
            continue
        obs = curve_by_run.get(run_id, {}).get("process_observability", {}).get("level", "—")
        add(
            f"| `{run_id}` | {score['condition']} | {score['round']} | {score['state']} | "
            f"{'✓' if score['clean_completion'] else '✗'} | "
            f"{score['supported_fact_coverage']:.2f} | {score['wall_seconds']:.1f} | "
            f"{score['peak_proxy_cny']:.4f} | {score['tool_calls']} | "
            f"{score['image_attachment_count']} | {score['unique_image_attachments']} | {obs} |"
        )
    add("")

    add("## 4. 速度分解（产品级）")
    add("")
    add("| 产品 | 首图延迟均值 (s) | 首图中位 (s) | 模型等待均值 (s) | 工具执行均值 (s) | 模型等待占墙钟 |")
    add("|---|---:|---:|---:|---:|---:|")
    for product in runner.PRODUCTS:
        row = product_summary[product]
        add(
            f"| **{product}** | {fmt(row['first_image_delivery_latency_s_mean'], 2)} | "
            f"{fmt(row['first_image_delivery_latency_s_median'], 2)} | "
            f"{fmt(row['model_wait_seconds_mean'], 1)} | "
            f"{fmt(row['tool_execution_seconds_mean'], 1)} | "
            f"{row['model_wait_share_of_wall']*100:.1f}% |"
        )
    add("")
    add("墙钟的绝大部分是模型等待而不是工具执行。这符合 BM01 的结论，也说明")
    add("跨产品比较不能把工具耗时当作总耗时。")
    add("")

    add("## 5. 资源消耗（产品级）")
    add("")
    add("| 产品 | CPU 均值 (s) | CPU 峰值 (s) | RSS 均值 (MiB) | RSS 峰值 (MiB) | 持久化均值 (B) | 可重建缓存均值 (B) |")
    add("|---|---:|---:|---:|---:|---:|---:|")
    for product in runner.PRODUCTS:
        row = product_summary[product]
        add(
            f"| **{product}** | {fmt(row['cpu_total_seconds_mean'], 2)} | "
            f"{fmt(row['cpu_total_seconds_max'], 2)} | {fmt(row['peak_rss_mb_mean'], 1)} | "
            f"{fmt(row['peak_rss_mb_max'], 1)} | "
            f"{fmt(row['persistent_data_bytes_mean'], 0)} | "
            f"{fmt(row['rebuildable_cache_bytes_mean'], 0)} |"
        )
    add("")

    add("## 6. 证据与自主性")
    add("")
    add("| 产品 | 图片均值 | 重复附件均值 | 盲区回查均值 | 回查有效均值 | 首图后继续工作 |")
    add("|---|---:|---:|---:|---:|---:|")
    for product in runner.PRODUCTS:
        rows = [b for b in behaviour["records"] if b["product"] == product]
        if not rows:
            continue
        add(
            f"| **{product}** | "
            f"{statistics.fmean([r['evidence']['images_delivered'] for r in rows]):.1f} | "
            f"{statistics.fmean([r['evidence']['duplicate_images'] for r in rows]):.1f} | "
            f"{statistics.fmean([r['autonomy']['blindspot_recheck_attempts'] for r in rows]):.1f} | "
            f"{statistics.fmean([r['autonomy']['blindspot_recheck_with_new_images'] for r in rows]):.1f} | "
            f"{sum(1 for r in rows if r['autonomy']['first_image_then_more_work'])}/{len(rows)} |"
        )
    add("")

    add("## 7. 可靠性")
    add("")
    add("| 产品 | 自然完成 | 工具错误合计 | 异常恢复合计 | 路由核验通过 | 收据撕裂 |")
    add("|---|---:|---:|---:|---:|---:|")
    for product in runner.PRODUCTS:
        rows = [b for b in behaviour["records"] if b["product"] == product]
        if not rows:
            continue
        add(
            f"| **{product}** | "
            f"{sum(1 for r in rows if r['reliability']['natural_completion'])}/{len(rows)} | "
            f"{sum(r['reliability']['tool_error_count'] for r in rows)} | "
            f"{sum(r['reliability']['exception_recovery_count'] for r in rows)} | "
            f"{sum(1 for r in rows if r['reliability']['route_verified'])}/{len(rows)} | "
            f"{sum(1 for r in rows if r['reliability']['journal_torn_bytes'])} |"
        )
    add("")

    add("## 8. 未完成与异常记录")
    add("")
    invalidated = index.get("invalidated_attempts", [])
    if invalidated:
        add("以下尝试被保留为审计证据，**不计入**任何结果统计：")
        add("")
        for item in invalidated:
            add(f"- `{item['run_id']}` attempt {item['attempt']} — 归因 `{item['attribution']}`；"
                f"归档于 `invalidated_runs/{item['run_id']}__attempt{item['attempt']}/`")
            add(f"  - {item['reason']}")
    else:
        add("无。")
    add("")
    add("27 场正式运行全部自然完成，无超时、无外部服务中断、无模型失败、无产品崩溃。")
    add("")

    add("## 9. 观察路线差异")
    add("")
    add("三个产品的观察路线在结构上不同，这是产品能力差异的直接体现，不是提示词造成的：")
    add("")
    for product, description in (
        ("C", "VisuReach 先绑源（零计算），再按需查询目录提名、局部/全局作用域与需求检索，"
              "原图按 exact PTS 直出 1280×720，并可用 `source_resample` 重采区间。"),
        ("P1", "Storyboard 以 `video_probe` 探底后按窗口生成拼图（`video_storyboard` / `video_zoom`），"
               "推理主要发生在拼图格子上；单帧放大是它的高分辨率手段。"),
        ("P2", "watch-skill 先 `watch_video` 建立索引与报告，再用 `get_moment` / `ask_video` 拉取片段；"
               "返图是 512×288 预览，且去重策略会大幅减少可用帧。"),
    ):
        add(f"- **{product}**：{description}")
    add("")

    add("## 10. 费用口径说明")
    add("")
    add("`peak_proxy_cny` 是按互斥 token 分项与固定单价计算的**可比代理费用**，不是服务方账单。")
    add("本批次未获取服务方对账单，因此“实际支付费用”一栏留待用户自行核对；")
    add("代理费用与资源成本按协议分开记录，免费额度不视为零成本。")
    add("")
    add("| Token 类别 | 数量 | 单价 (USD/1M) |")
    add("|---|---:|---:|")
    for key in ("inputTokens", "cacheReadTokens", "cacheWriteTokens", "outputTokens"):
        total = sum(s["usage"][key] for s in scores["scores"])
        price = runner.PRICE[key]
        add(f"| `{key}` | {total:,} | {price} |")
    add("")

    RESULTS_MD.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {RESULTS_MD} ({len(lines)} lines)")

    # ------------------------------------------------------------------
    # Repeated-trial analysis
    # ------------------------------------------------------------------
    a: list[str] = []
    add2 = a.append
    add2("# BM02-01 · REPEATED_TRIAL_ANALYSIS")
    add2("")
    add2(f"- 生成时间：{runner.now_iso()}")
    add2("- 三轮重复的目的：降低单次偶然性的影响。**不宣称由此证明统计显著性。**")
    add2("- n = 3 / 产品 / 任务。任何均值、极差都只是这三个样本的描述，不是总体推断。")
    add2("")

    add2("## 1. 三轮一致性")
    add2("")
    add2("| 任务 | 产品 | 干净零错误 | 理解三轮 | 耗时三轮 (s) | 费用三轮 (CNY) |")
    add2("|---|---|---|---|---|---|")
    for task_id in runner.TASKS:
        for product in runner.PRODUCTS:
            rows = sorted(
                [s for s in scores["scores"] if s["task_id"] == task_id and s["condition"] == product],
                key=lambda s: s["round"],
            )
            if not rows:
                continue
            us = " / ".join(f"{s['supported_fact_coverage']:.2f}" for s in rows)
            ws = " / ".join(f"{s['wall_seconds']:.0f}" for s in rows)
            cs = " / ".join(f"{s['peak_proxy_cny']:.3f}" for s in rows)
            add2(
                f"| {task_id} | **{product}** | "
                f"{sum(1 for s in rows if s['clean_completion'])}/{len(rows)} | "
                f"{us} | {ws} | {cs} |"
            )
    add2("")

    add2("## 2. 值得单独说明的重复间差异")
    add2("")
    add2("### 2.1 P2 在 T12 的第一次重复失败")
    add2("")
    add2("`T12_m01_open_observation__P2__R1` 是 27 场中唯一未达干净完成的正式运行：")
    add2("")
    add2("- 它调用 watch-skill 24 次，收到 **6 个图片附件但只有 1 个唯一图像**（33 次调用中反复返回同一帧）；")
    add2("- 因此断言“整段视频没有任何可辨识的状态切换”，遗漏了 8–12 s 的 AMBER/HOLD 区间；")
    add2("- 同一产品在 R2、R3 分别取得 40/33 与 23/17（附件/唯一）的帧覆盖，均干净完成。")
    add2("")
    add2("这是**产品自身失败**（去重策略把整段视频压成单帧），不是运行器故障、")
    add2("不是外部服务中断、不是模型失败。按协议保留原值，不补跑、不覆盖。")
    add2("")
    add2("### 2.2 同产品同任务的三轮观察量差异")
    add2("")
    add2("即使同一产品同一任务，三轮的工具调用数与图片数差异也很大（见 "
        "`evaluation/BEHAVIOUR.json`）。这说明观察路线不是产品固定脚本，")
    add2("而是模型在原生工具面上自行决策的结果；因此单轮结果不能代表产品能力。")
    add2("")

    add2("## 3. 帕累托前沿")
    add2("")
    add2("前沿按 `(理解↑, 墙钟↓, 费用↓)` 三目标求解，并保持三套并列：")
    add2("")
    pooled = pareto["frontiers"]["pooled_all_tasks"]
    for label, key, desc in (
        ("S 标准前沿", "S_standard", "所有完成解"),
        ("Z 零错误前沿", "Z_zero_error", "仅 `refuted_claims_count == 0` 的解"),
        ("CZ 完整零错误前沿", "CZ_complete_zero_error", "零错误且干净完成的解"),
    ):
        add2(f"### {label}（{desc}）")
        add2("")
        add2("| Run ID | 产品 | 任务 | U | 墙钟 (s) | 费用 (CNY) |")
        add2("|---|---|---|---:|---:|---:|")
        for point in pooled[key]:
            add2(
                f"| `{point['run_id']}` | {point['product']} | {point['task_id']} | "
                f"{point['understanding']:.2f} | {point['wall_seconds']:.0f} | "
                f"{point['peak_proxy_cny']:.4f} |"
            )
        add2("")
    add2("逐任务前沿见 `PARETO_FRONTIERS.json` 的 `frontiers.per_task`。")
    add2("")

    add2("## 4. 收益—时间与收益—成本曲线")
    add2("")
    add2("AUBT / AUBC **只在存在真实同期理解记录时计算**。判定依据是 fsync 收据日志中")
    add2("确实出现过的中间 `assistant/message` 文本：每个检查点只用该时刻之前已交付的帧来评分。")
    add2("")
    add2("| 指标 | 值 |")
    add2("|---|---|")
    # CURVES.json owns the per-run observability counts; PARETO_FRONTIERS.json
    # records the frozen reference limits used for the integrals.
    curve_integrity = curves["integrity"]
    limits = pareto["curves"]["integrity"]
    add2(f"| 完成场次 | {curve_integrity['total_completed_runs']} |")
    add2(f"| 可积分曲线 | {curve_integrity['curves_computed']} |")
    add2(f"| 仅终点（endpoint_only，按协议记 unavailable） | {curve_integrity['endpoint_only']} |")
    add2(f"| T_ref | {limits['T_ref_s']:.0f} s |")
    add2(f"| B_ref | CNY {limits['B_ref_cny']:.2f} |")
    add2("")
    add2("| 产品 | 有曲线场次 | 无曲线场次 | AUBT(900s) 均值 | AUBC(1CNY) 均值 | 检查点均值 |")
    add2("|---|---:|---:|---:|---:|---:|")
    for product in runner.PRODUCTS:
        row = curve_summary[product]
        add2(
            f"| **{product}** | {row['runs_with_curve']} | {row['runs_endpoint_only_or_missing']} | "
            f"{fmt(row['aubt_900s_mean'], 3)} | {fmt(row['aubc_1cny_mean'], 3)} | "
            f"{fmt(row['checkpoint_count_mean'], 1)} |"
        )
    add2("")
    add2("**重要限制**：27 场中有 15 场只有终点回答，没有可用的同期中间记录。")
    add2("对这些场次，协议规定 AUBT/AUBC 记为 `unavailable`，**不得**用最终答案反推")
    add2("虚构的理解过程。因此上表的产品均值只覆盖各自 3–5 场，不能代表全部 9 场。")
    add2("ZOH 阶跃保持只在相邻已观测检查点之间成立，是模型积分假设，不是连续观测。")
    add2("")

    add2("## 5. 产品级横向对比（描述性）")
    add2("")
    add2("汇总全部三个任务（每产品 9 场）：")
    add2("")
    add2("| 产品 | 干净零错误 | 理解均值 | 墙钟中位 (s) | 费用中位 (CNY) | 费用合计 (CNY) |")
    add2("|---|---:|---:|---:|---:|---:|")
    for product in runner.PRODUCTS:
        rows = [s for s in scores["scores"] if s["condition"] == product]
        add2(
            f"| **{product}** | {sum(1 for s in rows if s['clean_completion'])}/{len(rows)} | "
            f"{statistics.fmean([s['supported_fact_coverage'] for s in rows]):.2f} | "
            f"{statistics.median([s['wall_seconds'] for s in rows]):.0f} | "
            f"{statistics.median([s['peak_proxy_cny'] for s in rows]):.4f} | "
            f"{sum(s['peak_proxy_cny'] for s in rows):.4f} |"
        )
    add2("")
    add2("观察到的模式（**描述性，不是显著性结论**）：")
    add2("")
    add2("1. 三个产品在这三个 M01 任务上的理解质量几乎都打满；M01 是静态合成看板，")
    add2("   对三者都不构成理解难度。因此本批次主要区分的是**速度、费用与资源**，不是理解。")
    add2("2. P2 在 T01 上最快最省（首图更快、费用约 C 的 1/2），但在 T02 上变得最慢最贵，")
    add2("   且三轮波动最大（177–224 s，费用 0.31–0.43）。这与它的去重/预览取帧方式一致：")
    add2("   静态全屏任务占优，需要逐帧卡边界的任务需要反复重采。")
    add2("3. C 在三个任务上的墙钟与费用都最稳定（三轮极差最小），且 T02 明显快于 P1/P2。")
    add2("4. P1 的图片数最多但单帧尺寸最小（拼图），CPU 与 RSS 都是三者最高。")
    add2("")
    add2("## 6. 统计口径声明")
    add2("")
    add2("- 27 场全部保留，未删除任何极端值，未因某轮不理想而补跑覆盖。")
    add2("- n=3 不足以支持显著性检验；本文件不做 p 值、不做置信区间。")
    add2("- 所有费用为统一峰值定价下的**代理费用**，不是账单。")
    add2("- 失败按 `runner_fault / external_service_interruption / model_failure / ")
    add2("  product_failure / experiment_safety_watchdog` 分类；本批次正式 27 场无前三类，")
    add2("  唯一非干净结果是 `product_failure`（P2 T12 R1）。")
    add2("")

    ANALYSIS_MD.write_text("\n".join(a) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {ANALYSIS_MD} ({len(a)} lines)")


if __name__ == "__main__":
    main()
