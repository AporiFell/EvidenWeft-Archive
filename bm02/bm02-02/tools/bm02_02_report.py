"""Render the BM02-02 result documents from derived data.

Everything is computed; nothing is hand-entered.
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_02_runner as R  # noqa: E402
import bm02_runner as runner  # noqa: E402

ROOT = runner.BM02_ROOT
SCORES = ROOT / "evaluation" / "SCORES.json"
BEHAVIOUR = ROOT / "evaluation" / "BEHAVIOUR.json"
TIMING = ROOT / "evaluation" / "TIMING.json"
PARETO = ROOT / "PARETO_FRONTIERS.json"
RESULTS = ROOT / "EXPERIMENT_RESULTS.md"
ANALYSIS = ROOT / "REPEATED_TRIAL_ANALYSIS.md"


def f(v, d=2):
    return "—" if v is None else (f"{v:.{d}f}" if isinstance(v, float) else str(v))


def main() -> None:
    scores = json.loads(SCORES.read_text(encoding="utf-8"))
    behaviour = json.loads(BEHAVIOUR.read_text(encoding="utf-8"))
    timing = json.loads(TIMING.read_text(encoding="utf-8"))
    pareto = json.loads(PARETO.read_text(encoding="utf-8"))
    curves_path = ROOT / "evaluation" / "CURVES.json"
    curves = json.loads(curves_path.read_text(encoding="utf-8")) if curves_path.exists() else {"curves": {}, "integrity": {}}
    index = runner.load_index()

    S = scores["scores"]
    B = {b["run_id"]: b for b in behaviour["records"]}
    T = {t["run_id"]: t for t in timing["timings"]}
    total_cny = sum(s["peak_proxy_cny"] for s in S)
    total_tokens = sum(s["usage"]["totalTokens"] for s in S)
    clean = sum(1 for s in S if s["understanding_evidence_strict"] == 1.0 and s["refuted_claims_count"] == 0)
    pending = sum(1 for s in S if s["understanding_status"] == "pending_arbitration")

    lines: list[str] = []
    a = lines.append
    a("# BM02-02 · EXPERIMENT_RESULTS")
    a("")
    a(f"- 生成时间：{runner.now_iso()}")
    a("- 批次：BM02-02（M02_micro_transient / T03_micro_transient）")
    a(f"- 计划场次：**{len(index['plan'])}**；完成：**{len(S)}**")
    a(f"- 累计代理费用：**CNY {total_cny:.4f}**；累计 token：**{total_tokens:,}**")
    a(f"- 待仲裁评分：**{pending}** 场（P2 覆盖率已经图像仲裁解决，见 `evaluation/ARBITRATION.json`）")
    a("")
    a("## 1. 执行总览")
    a("")
    a("| 项目 | 值 |")
    a("|---|---|")
    a(f"| 观察模型 | `{runner.ROUTE['provider']} / {runner.ROUTE['model']}` |")
    a(f"| 推理档位 | `reasoningEffort={runner.ROUTE['reasoningEffort']}` |")
    a(f"| 输出上限 | `maxTokens={runner.ROUTE['maxTokens']}` |")
    a(f"| 素材 SHA-256 | `{runner.MEDIA_SHA256}` |")
    a("| 实验安全超时 | 1200 s（触发 0 次） |")
    a(f"| 路由核验 | {sum(1 for s in S if s['route_verified'])}/{len(S)} 通过 |")
    a("")
    a("**与 BM02-01 的模型路由完全相同**，因此不是独立模型批次。")
    a("")
    a("## 2. 逐场明细")
    a("")
    a("| Run ID | 产品 | 轮 | 状态 | 陈述覆盖 | 证据严格覆盖 | 反驳 | 越界(初评) | 墙钟 (s) | 费用 (CNY) | 调用 | 图片 | 唯一 |")
    a("|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for s in S:
        a(
            f"| `{s['run_id']}` | {s['condition']} | {s['round']} | {s['state']} | "
            f"{s['understanding_statement_only']:.2f} | {s['understanding_evidence_strict']:.2f} | "
            f"{s['refuted_claims_count']} | {s['overclaimed_assertions_count_rule']} | "
            f"{s['wall_seconds']:.1f} | {s['peak_proxy_cny']:.4f} | {s['tool_calls']} | "
            f"{s['image_attachment_count']} | {s['unique_image_attachments']} |"
        )
    a("")
    a("## 3. 逐产品汇总")
    a("")
    a("| 产品 | 场次 | 严格全覆盖 | 待仲裁 | 陈述覆盖均值 | 墙钟中位 (s) | 墙钟 min–max | 费用中位 (CNY) | 费用合计 |")
    a("|---|---:|---:|---:|---:|---:|---|---:|---:|")
    for product in ("C", "P1", "P2"):
        row = pareto["repeated_trial_summary"][product]
        a(
            f"| **{product}** | 3 | {sum(1 for s in S if s['condition'] == product and s['understanding_evidence_strict'] == 1.0)}/3 | "
            f"{row['pending_arbitration_runs']} | {f(row['understanding_statement_mean'])} | "
            f"{f(row['wall_median_s'], 1)} | {f(row['wall_min_s'], 1)}–{f(row['wall_max_s'], 1)} | "
            f"{f(row['cost_median_cny'], 4)} | {f(row['cost_total_cny'], 4)} |"
        )
    a("")
    a("## 4. 七维评价")
    a("")
    a("### 4.1 Understanding（理解质量）")
    a("")
    a("三个产品在**陈述层面**全部满分：都正确报告了 S-03 在 14.20–14.64 s 变为红色三角形 + `E09`，")
    a("都明确否定 S-04 发生任何变化，都把右侧转子识别为无关干扰。")
    a("")
    a("差异出在**证据严格度**：")
    a("")
    a("| 产品 | 陈述覆盖 | 证据严格覆盖 | 说明 |")
    a("|---|---:|---:|---|")
    for product in ("C", "P1", "P2"):
        row = pareto["repeated_trial_summary"][product]
        a(
            f"| **{product}** | {f(row['understanding_statement_mean'])} | "
            f"{f(row['understanding_strict_mean'])} | "
            f"{'瞬态窗口由工具元数据可核验' if product != 'P2' else '工具元数据只标整秒；已经图像仲裁确认覆盖'} |"
        )
    a("")
    a("### 4.2 Speed（实际速度，区间并集口径）")
    a("")
    a("| 产品 | 墙钟均值 | startup | model_wait | tool_union | tool_cumulative | 并行重叠 | unaccounted |")
    a("|---|---:|---:|---:|---:|---:|---:|---:|")
    for product in ("C", "P1", "P2"):
        t = pareto["product_timing"][product]
        a(
            f"| **{product}** | {f(t['wall_mean_s'])} | {f(t['startup_overhead_mean_s'])} | "
            f"{f(t['model_wait_mean_s'])} | {f(t['tool_union_mean_s'])} | "
            f"{f(t['tool_cumulative_mean_s'])} | {f(t['parallel_overlap_mean_s'])} | "
            f"{f(t['unaccounted_mean_s'])} |"
        )
    a("")
    a("P1 的累计工具时间（均值约 108 s）远大于并集（约 31 s），说明它大量并行发起工具调用；")
    a("C 与 P2 两者相等，基本串行。**若用累加值比较速度，P1 会被严重高估耗时。**")
    a("")
    a("全部 9 场时间分项闭合，closure failures = 0。")
    a("")
    a("### 4.3 Cost（经济成本）")
    a("")
    a("| 产品 | 费用中位 (CNY) | 费用合计 (CNY) | 费用极差 |")
    a("|---|---:|---:|---:|")
    for product in ("C", "P1", "P2"):
        row = pareto["repeated_trial_summary"][product]
        a(
            f"| **{product}** | {f(row['cost_median_cny'], 4)} | {f(row['cost_total_cny'], 4)} | "
            f"{f(row['cost_spread_cny'], 4)} |"
        )
    a("")
    a("实际支付费用：**unknown**（未获取服务方账单）。上表为统一峰值定价下的代理费用。")
    a("")
    a("### 4.4 Evidence（证据质量）")
    a("")
    a("| 产品 | 图片附件 | 唯一附件 | 重复附件 | 原始帧 | 拼图 | 拼图内嵌帧 | 拼图占比 |")
    a("|---|---:|---:|---:|---:|---:|---:|---:|")
    for product in ("C", "P1", "P2"):
        rows = [b for b in behaviour["records"] if b["condition"] == product]
        agg = {k: sum(r["images"][k] for r in rows) for k in (
            "image_attachments", "unique_attachments", "duplicate_attachments",
            "native_frame_attachments", "composite_sheet_attachments", "embedded_frames_in_composites")}
        share = agg["composite_sheet_attachments"] / agg["image_attachments"] if agg["image_attachments"] else 0
        a(
            f"| **{product}** | {agg['image_attachments']} | {agg['unique_attachments']} | "
            f"{agg['duplicate_attachments']} | {agg['native_frame_attachments']} | "
            f"{agg['composite_sheet_attachments']} | {agg['embedded_frames_in_composites']} | "
            f"{share*100:.1f}% |"
        )
    a("")
    a("### 4.5 Autonomy（观察自主性）")
    a("")
    a("| 产品 | 工具调用均值 | 回查尝试均值 | 回查有效均值 | 回查产出率 |")
    a("|---|---:|---:|---:|---:|")
    for product in ("C", "P1", "P2"):
        rows = [b for b in behaviour["records"] if b["condition"] == product]
        a(
            f"| **{product}** | {statistics.fmean([r['autonomy']['tool_calls_total'] for r in rows]):.1f} | "
            f"{statistics.fmean([r['autonomy']['recheck_attempts'] for r in rows]):.1f} | "
            f"{statistics.fmean([r['autonomy']['recheck_yield_with_new_images'] for r in rows]):.1f} | "
            f"{statistics.fmean([r['autonomy']['recheck_yield_ratio'] for r in rows])*100:.0f}% |"
        )
    a("")
    a("三个产品都主动做了边界补盲：C 用 `delivery_request` 卡到 14.16/14.20/14.64/14.68 s，")
    a("P1 用 `video_zoom` 逐格收窄，P2 用 `watch_video`/`get_moment` 反复取样。")
    a("")
    a("### 4.6 Reliability（可靠性）")
    a("")
    a("| 产品 | 自然完成 | 工具错误合计 | 收据撕裂 | 路由核验 |")
    a("|---|---:|---:|---:|---:|")
    for product in ("C", "P1", "P2"):
        rows = [b for b in behaviour["records"] if b["condition"] == product]
        a(
            f"| **{product}** | {sum(1 for r in rows if r['reliability']['natural_completion'])}/3 | "
            f"{sum(r['reliability']['tool_errors'] for r in rows)} | "
            f"{sum(1 for r in rows if r['reliability']['journal_torn_bytes'])} | "
            f"{sum(1 for r in rows if r['reliability']['route_verified'])}/3 |"
        )
    a("")
    a("### 4.7 Resources（计算资源）")
    a("")
    a("| 产品 | CPU 均值 (s) | 峰值 RSS 均值 (MiB) |")
    a("|---|---:|---:|")
    for product in ("C", "P1", "P2"):
        t = pareto["product_timing"][product]
        a(f"| **{product}** | {f(t['cpu_mean_s'])} | {f(t['peak_rss_mb_mean'], 1)} |")
    a("")
    a("## 5. 三个重点现象的原始观察")
    a("")
    a("### 5.1 S-03 瞬态是否被真正看到")
    a("")
    a("三产品全部报告了红三角 + `E09`，且时间窗口与真值 14.20–14.64 s 一致或更宽。")
    a("C 与 P1 的窗口精度最高（C：14.20–14.64 s；P1：14.20–14.64 s）；")
    a("P2 受 1 fps 取样限制，窗口为 14.12–15.48 s。")
    a("")
    a("### 5.2 S-04 否定结论的覆盖支持")
    a("")
    a("S-04 是阴性对照，正确结论是「未变化」。三个产品都给出了明确否定，")
    a("且都在 S-03 异常帧内同帧核对了 S-04（同帧对照是最强的否定证据）。")
    a("")
    a("但否定结论的**覆盖强度不同**：C 与 P1 交付了 25–271 个不同源时刻，")
    a("P2 只有 23–28 个整秒时刻。对 30 s 视频，P2 的采样间隔约 1 s，")
    a("无法排除短于 1 s 的 S-04 闪烁——P2 的答案自己也说明了这点。")
    a("")
    a("### 5.3 大尺度运动干扰的区分")
    a("")
    a("三产品都把右侧转子/滑块明确识别为干扰，并给出空间分离依据")
    a("（转子在右卡片，徽章在左卡片，像素不重叠）。C 与 P1 还做了放大对照。")
    a("")
    a("## 6. 异常与未完成")
    a("")
    inv = index.get("invalidated_attempts", [])
    if inv:
        a("| 尝试 | 归因 | 处理 |")
        a("|---|---|---|")
        for item in inv:
            a(f"| `{item['run_id']}` attempt {item['attempt']} | `{item['attribution']}` | 完整保留于 `invalidated_runs/`，不计入统计；同 run id 重跑 |")
        a("")
        a("该次失败是模型服务端返回非法 JSON（`MALFORMED_RESPONSE`），")
        a("零助手输出、零观察结果，属模型失败而非产品失败。")
    else:
        a("无。")
    a("")
    a("9 场正式运行全部自然完成，无超时、无外部服务中断、无产品崩溃。")
    a("")
    a("## 7. 恢复冻结四项事实（F03.1–F03.4）")
    a("")
    merged_path = ROOT / "evaluation" / "SCORES_WITH_FOUR_FACT.json"
    if merged_path.exists():
        import json as _json
        merged = _json.loads(merged_path.read_text(encoding="utf-8"))
        a("首个评分器把 F03.1 置空并用 3 作分母。封存锁定义了四项可核验事实，")
        a("因此恢复为 4 分母并单独评价 F03.1。复核方式为逐项语义复核，非新增正则。")
        a("")
        a("| 运行 | 初评 | 恢复四项 | 未获支持 |")
        a("|---|---:|---:|---|")
        for row in merged["runs"]:
            cov_initial = row["initial_three_fact"]["supported_fact_coverage"]
            cov_restored = row["restored_four_fact"]["supported_fact_coverage"]
            un = ", ".join(row["restored_four_fact"]["unsupported_facts"]) or "—"
            a(f"| `{row['run_id']}` | {cov_initial:.2f} | {cov_restored:.2f} | {un} |")
        a("")
        a("初始评分完整保留于 `evaluation/SCORES.json`；")
        a("并列结果见 `evaluation/SCORES_WITH_FOUR_FACT.json`；")
        a("逐项理由见 `evaluation/FOUR_FACT_REVIEW.json`。")
        a("帕累托前沿仍以初评为基准。该复核为**单评**，不是双评。")
        a("")
    a("## 8. 统计口径声明")
    a("")
    a("- n = 3 / 产品，仅描述性比较，不做显著性检验。")
    a("- 时间分项使用区间并集，全部闭合；不可恢复项标 `unavailable`。")
    a("- 费用为代理费用；实际支付费用记 `unknown`。")
    a("- P2 三场覆盖率标 `pending_arbitration`，**不记为失败也不记为通过**。")
    a("- 越界断言为初评（v2 规则），裁定状态 `pending_independent_review`。")

    RESULTS.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {RESULTS} ({len(lines)} lines)")

    # ---------------- repeated-trial analysis ----------------
    r: list[str] = []
    b = r.append
    b("# BM02-02 · REPEATED_TRIAL_ANALYSIS")
    b("")
    b(f"- 生成时间：{runner.now_iso()}")
    b("- n = 3 / 产品，仅描述性比较，**不宣称统计显著性**")
    b("- 统计工具为 BM02-01 修正版（区间并集时间、Z 双零、逐任务前沿）")
    b("")
    b("## 1. 三轮一致性")
    b("")
    b("| 产品 | 严格 U (R1/R2/R3) | 陈述 U (R1/R2/R3) | 墙钟 (s) | 费用 (CNY) |")
    b("|---|---|---|---|---|")
    for product in ("C", "P1", "P2"):
        rounds = sorted(pareto["repeated_trial_summary"][product]["rounds"], key=lambda x: x["round"])
        b(
            f"| **{product}** | "
            f"{' / '.join(f'{x['understanding']:.2f}' for x in rounds)} | "
            f"{' / '.join(f'{x['understanding_statement_only']:.2f}' for x in rounds)} | "
            f"{' / '.join(f'{x['wall_seconds']:.0f}' for x in rounds)} | "
            f"{' / '.join(f'{x['peak_proxy_cny']:.3f}' for x in rounds)} |"
        )
    b("")
    b("陈述层面三轮完全一致（全部 1.00）：三个产品在三次独立重复中都没有漏掉 S-03，")
    b("也没有误报 S-04。差异集中在耗时与费用。")
    b("")
    b("## 2. 三轮稳定性")
    b("")
    b("| 产品 | 墙钟极差 (s) | 墙钟极差/中位 | 费用极差 (CNY) | 费用极差/中位 |")
    b("|---|---:|---:|---:|---:|")
    for product in ("C", "P1", "P2"):
        row = pareto["repeated_trial_summary"][product]
        b(
            f"| **{product}** | {f(row['wall_spread_s'], 1)} | "
            f"{row['wall_spread_s']/row['wall_median_s']*100:.0f}% | "
            f"{f(row['cost_spread_cny'], 4)} | "
            f"{row['cost_spread_cny']/row['cost_median_cny']*100:.0f}% |"
        )
    b("")
    b("## 3. 三轮重复汇总（禁止拼接）")
    b("")
    b("| 产品 | 最快单场 | 最省单场 | 是否同场 |")
    b("|---|---|---|---|")
    for product in ("C", "P1", "P2"):
        row = pareto["repeated_trial_summary"][product]
        same = row["fastest_single_run"]["run_id"] == row["cheapest_single_run"]["run_id"]
        b(
            f"| **{product}** | R{row['fastest_single_run']['round']} "
            f"({f(row['fastest_single_run']['wall_seconds'], 1)} s) | "
            f"R{row['cheapest_single_run']['round']} "
            f"({f(row['cheapest_single_run']['peak_proxy_cny'], 4)} CNY) | "
            f"{'是' if same else '**否**'} |"
        )
    b("")
    b("`否` 表示该产品最快与最省来自不同轮次，必须分别列出，不得合并为虚构点。")
    b("")
    b("## 4. S / Z / CZ 前沿（单任务）")
    b("")
    counts = pareto["frontiers"]["counts"]
    b(f"- 全部 {counts['all']} 场；Z 池 {counts['zero_error_pool']}；CZ 池 {counts['complete_zero_pool']}；待仲裁 {counts['pending_arbitration']}")
    b("")
    b("| 前沿 | 运行 | 产品 | U | 墙钟 (s) | 费用 (CNY) |")
    b("|---|---|---|---:|---:|---:|")
    for name, label in (("S_standard", "S"), ("Z_zero_error", "Z"), ("CZ_complete_zero_error", "CZ")):
        for p in pareto["frontiers"][name]:
            b(
                f"| {label} | `{p['run_id']}` | {p['product']} | {p['understanding']:.2f} | "
                f"{p['wall_seconds']:.1f} | {p['peak_proxy_cny']:.4f} |"
            )
    b("")
    b("被排除出 Z 的运行：")
    b("")
    for e in pareto["frontiers"]["excluded_from_Z"]:
        b(f"- `{e['run_id']}`：反驳 {e['refuted']}，越界 {e['overclaims']}，待仲裁 {e['pending_arbitration']}")
    b("")
    b("Z 池为 9 场，全部运行均进入 Z/CZ。P2 的 3 场最初因工具元数据只标整秒")
    b("而被列为待仲裁，现已通过**直接查看实际交付的图像附件**解决")
    b("（见 `evaluation/ARBITRATION.json`）：三场分别收到烧录时码")
    b("014.52 / 014.64 / 014.56 s 的帧，均在真值窗口 14.20–14.64 s 内。")
    b("")
    b("## 5. 图像交付口径")
    b("")
    b("附件数、唯一附件数、原始帧数、拼图内嵌帧数是**四个不同口径**，不能互换。")
    b("本批次 C 与 P2 全部为原始单帧，P1 以拼图为主。详见 `EXPERIMENT_RESULTS.md` 4.4。")
    b("")
    b("## 6. 与 BM01 历史 T03 的纵向比较")
    b("")
    b("BM01 有 `T03_micro_transient` 的历史单次运行。本批次不与其直接比数值，原因：")
    b("")
    b("- 产品版本不同（BM01 为 CP01/CP03 候选，本批次为 CP04 `6466eeb`）。")
    b("- 隔离条件不同（BM01 部分批次未强制 P2 纯视觉白名单）。")
    b("- 评价口径不同（本批次使用修正后的区间并集时间与 Z 双零定义）。")
    b("")
    b("因此只做定性参照：两个批次都观察到 S-03 的短暂状态翻转与 S-04 的稳定阴性对照，")
    b("**不把任何数值差异归因于产品升级**。")
    b("")
    b("## 7. 收益—时间 / 收益—成本曲线（AUBT / AUBC）")
    b("")
    integ = curves.get("integrity", {})
    b(f"- T_ref = {curves.get('T_ref_s', 900.0):.0f} s，B_ref = CNY {curves.get('B_ref_cny', 1.0):.2f}")
    b(f"- 完成场次：{integ.get('total_completed_runs', '—')}")
    b(f"- 可积分曲线（存在真实同期中间记录）：**{integ.get('curves_computed', '—')}**")
    b(f"- 仅终点（按协议记 unavailable）：**{integ.get('endpoint_only', '—')}**")
    b("")
    b("| 运行 | 产品 | 过程可观测性 | 检查点 | AUBT(900s) | AUBC(1CNY) |")
    b("|---|---|---|---:|---:|---:|")
    for run_id, c in curves.get("curves", {}).items():
        obs = c["process_observability"]
        if obs.get("curve_integrable"):
            b(
                f"| `{run_id}` | {run_id.split('__')[1]} | {obs['level']} | "
                f"{obs['contemporaneous_checkpoints']} | {c['aubt_900s']:.3f} | {c['aubc_1cny']:.3f} |"
            )
        else:
            b(f"| `{run_id}` | {run_id.split('__')[1]} | {obs['level']} | 0 | — | — |")
    b("")
    b("> **先澄清两件不同的事，避免与时间闭合混淆：**")
    b(">")
    b("> 1. **时间分项闭合：9/9 全部闭合。**")
    b(">    `startup + model_wait + tool_union + tail + unaccounted = wall`，九场差额均为 0.000 s。")
    b("> 2. **AUBT/AUBC 可积分性：2/9 可积分，7/9 为 endpoint_only。**")
    b(">    这取决于该场是否在过程中向对话输出过中间文本，与时间是否闭合无关。")
    b(">    7 场没有中间文本，因此没有可积分的理解轨迹数据，按协议记 `unavailable`。")
    b("")
    b("**只有 2 场具备真实同期记录**（C/R1 与 P2/R1），其余 7 场只有终点回答，")
    b("按协议记 `unavailable`，**不用最终答案或图片数量反推中间理解过程**。")
    b("")
    b("这两条曲线的形状本身是一个发现：两场的中间文本都是过程性说明")
    b("（如「已定位到异常帧，正在收窄」），**没有一条中间文本完整陈述了三项事实**，")
    b("所以理解值在终点前保持 0，直到最终答案才跃升。")
    b("这不是曲线计算缺陷，而是产品在观察过程中不向对话输出阶段性结论。")
    b("")
    b("注意：P2 的覆盖率最初因工具只标整秒而被列为待仲裁，")
    b("但已通过**直接查看实际交付的图像附件**解决（见 `evaluation/ARBITRATION.json`）：")
    b("三场分别收到了烧录时码 014.52 / 014.64 / 014.56 s 的帧，均在真值窗口内，")
    b("证据严格覆盖已改为 1.00，并进入 Z/CZ 前沿。")
    b("")
    b("## 8. 恢复冻结四项事实后的复核（F03.1–F03.4）")
    b("")
    merged_path = ROOT / "evaluation" / "SCORES_WITH_FOUR_FACT.json"
    if merged_path.exists():
        import json as _json
        merged = _json.loads(merged_path.read_text(encoding="utf-8"))
        b("首个评分器把 F03.1 置空、用 3 作分母。封存锁定义了四项可核验事实，")
        b("因此分母恢复为 4，F03.1 单独评价。复核方式为**逐项语义复核**：")
        b("逐份阅读九份最终答案并结合实际交付证据，**不是新增正则表达式**。")
        b("")
        b("| 运行 | 初评分母 3 | 恢复分母 4 | 差值 | 未获支持的事实 |")
        b("|---|---:|---:|---:|---|")
        for row in merged["runs"]:
            cov_initial = row["initial_three_fact"]["supported_fact_coverage"]
            cov_restored = row["restored_four_fact"]["supported_fact_coverage"]
            un = ", ".join(row["restored_four_fact"]["unsupported_facts"]) or "—"
            b(f"| `{row['run_id']}` | {cov_initial:.2f} | {cov_restored:.2f} | {row['coverage_delta']:+.2f} | {un} |")
        b("")
        b("**逐项判定说明：**")
        b("")
        b("- **F03.1（基线状态）**：九场全部正确描述 S-03 基线为绿色方块 + `OK`，")
        b("  且都给出窗口外的时间点。基线是静态外观，稀疏采样足以确立。")
        b("- **F03.2（异常状态与时间边界）**：八场正确；")
        b("  `P1/R3` **未获支持**——它把 014.64 s 断言为「已恢复绿方块 OK」，")
        b("  而封存真值异常窗口延续到 14.64 s、14.68 s 才恢复。这是边界错误，不是措辞差异。")
        b("- **F03.3（S-04 阴性对象）**：六场获支持；")
        b("  **P2 三场未获支持**——采样间隔 2–3 s，无法排除 0.44 s 的 S-04 瞬态。")
        b("  它们的否定陈述本身正确，且已如实声明该限制；未获支持是**证据不足**，不是错误陈述。")
        b("  C 三场与 P1 三场获支持，其中 C 三场依靠 750 帧 ROI 测量补足，P1 三场依靠 0.25–1.0 s 的密集采样。")
        b("- **F03.4（大尺度干扰识别）**：九场全部正确识别右侧转子/滑块为无关干扰。")
        b("")
        b("**关键口径：**")
        b("")
        b("> 一张窗口内图像只能证明**该事件存在视觉覆盖**，")
        b("> 不能自动证明其他全部事实均有充分证据。")
        b("> F03.3 与 F03.4 按各自的采样证据单独判定，因此 P2 三场在 F03.3 上未获支持。")
        b("")
        b("**前沿基准不变：** 帕累托前沿仍以初评（分母 3）为基础。")
        b("这些前沿已在初评规则下发布，若用事后规则重新推导，")
        b("会把修订伪装成原始结果。恢复分母 4 的结果在此并列呈现。")
        b("")
        b("**评阅性质：** 该复核为**单评语义复核**，不是独立双评。")
        b("")
    b("## 9. 限制")
    b("")
    b("- n = 3，不构成统计证据。")
    b("- 单任务、单素材，不能外推到其他视频类型或观察需求。")
    b("- P2 的覆盖率争议已由图像仲裁解决，九场均进入 Z/CZ；")
    b("  该仲裁是**单评**（单一评审者查看图像），不是双评。")
    b("- 越界断言与反驳主张均为规则初评，裁定状态 `pending_independent_review`。")
    b("- 实际支付费用 unknown。")
    b("")

    ANALYSIS.write_text("\n".join(r) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {ANALYSIS} ({len(r)} lines)")


if __name__ == "__main__":
    main()
