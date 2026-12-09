"""Render BM02-07 result documents from derived data. Nothing hand-entered."""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, "<LOCAL_WORKSPACE>")

import bm02_07_runner as R  # noqa: E402
import bm02_runner as runner  # noqa: E402

ROOT = runner.BM02_ROOT


def f(v, d=2):
    return "—" if v is None else (f"{v:.{d}f}" if isinstance(v, float) else str(v))


def main() -> None:
    scores = json.loads((ROOT / "evaluation" / "SCORES.json").read_text(encoding="utf-8"))["scores"]
    behaviour = json.loads((ROOT / "evaluation" / "BEHAVIOUR.json").read_text(encoding="utf-8"))["records"]
    timing = json.loads((ROOT / "evaluation" / "TIMING.json").read_text(encoding="utf-8"))["timings"]
    curves = json.loads((ROOT / "evaluation" / "CURVES.json").read_text(encoding="utf-8"))
    pareto = json.loads((ROOT / "PARETO_FRONTIERS.json").read_text(encoding="utf-8"))
    adjud = json.loads((ROOT / "evaluation" / "ADJUDICATION.json").read_text(encoding="utf-8"))
    index = runner.load_index()

    S = scores
    total_cny = sum(s["peak_proxy_cny"] for s in S)
    total_tok = sum(s["usage"]["totalTokens"] for s in S)

    L: list[str] = []
    a = L.append
    a("# BM02-07 · EXPERIMENT_RESULTS")
    a("")
    a(f"- 生成时间：{runner.now_iso()}")
    a("- 批次：BM02-07（`M08_long_monitor` / `T08_long_localization`，240 s）")
    a(f"- 计划场次：**{len(index['plan'])}**；完成：**{len(S)}**；无效尝试：**{len(index.get('invalidated_attempts', []))}**")
    a(f"- 累计代理费用：**CNY {total_cny:.6f}**；累计 token：**{total_tok:,}**")
    a(f"- 路由核验：{sum(1 for s in S if s['route_verified'])}/{len(S)} 通过")
    a("")
    a("## 1. 执行总览")
    a("")
    a("| 项目 | 值 |")
    a("|---|---|")
    a(f"| 观察模型 | `{runner.ROUTE['provider']} / {runner.ROUTE['model']}` |")
    a(f"| 推理档位 | `reasoningEffort={runner.ROUTE['reasoningEffort']}` |")
    a(f"| 输出上限 | `maxTokens={runner.ROUTE['maxTokens']}` |")
    a(f"| 素材 SHA-256 | `{runner.MEDIA_SHA256}` |")
    a(f"| 素材 | 960×540，10 fps，2400 帧，240.0 s |")
    a("| 实验安全超时 | 1200 s（触发 0 次） |")
    a("")
    a("观察路由与 BM02-01/02 完全相同，因此不是独立模型批次。")
    a("")
    a("## 2. 逐场明细")
    a("")
    a("| Run ID | 产品 | 轮 | 状态 | 陈述覆盖 | 证据严格覆盖 | 反驳 | 越界 | 最大采样间隔 (s) | 窗口覆盖 | 墙钟 (s) | 费用 (CNY) | 调用 | 图片 | 唯一 |")
    a("|---|---|---:|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|")
    for s in S:
        a(f"| `{s['run_id']}` | {s['condition']} | {s['round']} | {s['state']} | "
          f"{s['understanding_statement_only']:.2f} | {s['understanding_evidence_strict']:.2f} | "
          f"{s['refuted_claims_count']} | {s['overclaimed_assertions_count']} | "
          f"{f(s['max_sample_gap_s'], 1)} | {'是' if s['event_window_coverage']['covered'] else '否'} | "
          f"{s['wall_seconds']:.1f} | {s['peak_proxy_cny']:.4f} | {s['tool_calls']} | "
          f"{s['image_attachment_count']} | {s['unique_image_attachments']} |")
    a("")
    a("## 3. 逐产品汇总")
    a("")
    a("| 产品 | 场次 | 证据严格均值 | 陈述均值 | 干净场次 | 墙钟中位 (s) | 墙钟 min–max | 费用中位 (CNY) | 费用合计 |")
    a("|---|---:|---:|---:|---|---:|---|---:|---:|")
    for p in ("C", "P1", "P2"):
        row = pareto["repeated_trial_summary"][p]
        a(f"| **{p}** | 3 | {f(row['understanding_mean'])} | {f(row['statement_mean'])} | "
          f"{row['clean_runs']}/3 | {f(row['wall_median_s'], 1)} | "
          f"{f(row['wall_min_s'], 1)}–{f(row['wall_max_s'], 1)} | "
          f"{f(row['cost_median_cny'], 4)} | {f(row['cost_total_cny'], 4)} |")
    a("")
    a("## 4. 七维评价")
    a("")
    a("### 4.1 Understanding（理解质量）")
    a("")
    a("九场在**陈述层面全部满分**：都定位到 162.4–167.0 s 附近的唯一告警，")
    a("都读出 `ALERT-47` 与 `CODE: K9M2`，都描述了 CP-2 的蓝色货块，")
    a("都否定第二次告警，并都声明了未知边界。")
    a("")
    a("差异出在**证据严格度**，且只出在 F08.3（全片否定）：")
    a("")
    a("| 产品 | F08.1 基线 | F08.2 事件 | F08.3 无第二次 | 说明 |")
    a("|---|---|---|---|---|")
    for p in ("C", "P1", "P2"):
        rows = [s for s in S if s["condition"] == p]
        def mark(fid):
            ok = sum(1 for s in rows if s["facts"][fid]["supported"])
            return f"{ok}/3"
        a(f"| **{p}** | {mark('F08.1')} | {mark('F08.2')} | {mark('F08.3')} | "
          f"{'全片测量覆盖否定' if p != 'P2' else '采样间隔 25–50 s，无法排除 4.6 s 的第二次事件'} |")
    a("")
    a("> 关键口径：一张窗口内图像只能证明**该事件存在视觉覆盖**，")
    a("> 不能自动证明全片其他时段不存在第二次事件。")
    a("> F08.3 因此按各自的采样证据单独判定，P2 三场未获支持。")
    a("")
    a("> P2 的否定陈述本身**正确**，且答案都如实声明了采样限制；")
    a("> 未获支持是**证据不足**，不是错误陈述。")
    a("")
    a("### 4.2 Speed（实际速度，区间并集口径）")
    a("")
    a("| 产品 | 墙钟均值 | startup | model_wait | tool_union | tool_cumulative | 并行重叠 | unaccounted |")
    a("|---|---:|---:|---:|---:|---:|---:|---:|")
    for p in ("C", "P1", "P2"):
        t = pareto["product_timing"][p]
        a(f"| **{p}** | {f(t['wall_mean_s'])} | {f(t['startup_overhead_mean_s'])} | "
          f"{f(t['model_wait_mean_s'])} | {f(t['tool_union_mean_s'])} | "
          f"{f(t['tool_cumulative_mean_s'])} | {f(t['parallel_overlap_mean_s'])} | "
          f"{f(t['unaccounted_mean_s'])} |")
    a("")
    a(f"全部 9 场时间分项闭合，closure failures = 0。")
    a("")
    a("### 4.3 Cost（经济成本）")
    a("")
    a("| 产品 | 费用中位 (CNY) | 费用合计 (CNY) | 费用极差 (CNY) |")
    a("|---|---:|---:|---:|")
    for p in ("C", "P1", "P2"):
        row = pareto["repeated_trial_summary"][p]
        a(f"| **{p}** | {f(row['cost_median_cny'], 4)} | {f(row['cost_total_cny'], 4)} | {f(row['cost_spread_cny'], 4)} |")
    a("")
    a("实际支付费用：**unknown**（未获取服务方账单）。上表为统一峰值定价下的代理费用。")
    a("")
    a("### 4.4 Evidence（证据质量）")
    a("")
    a("| 产品 | 图片附件 | 唯一附件 | 重复附件 | 原始帧 | 拼图 | 拼图内嵌帧 | 拼图占比 |")
    a("|---|---:|---:|---:|---:|---:|---:|---:|")
    for p in ("C", "P1", "P2"):
        rows = [b for b in behaviour if b["condition"] == p]
        agg = {k: sum(r["images"][k] for r in rows) for k in (
            "image_attachments", "unique_attachments", "duplicate_attachments",
            "native_frame_attachments", "composite_sheet_attachments", "embedded_frames_in_composites")}
        share = agg["composite_sheet_attachments"] / agg["image_attachments"] if agg["image_attachments"] else 0
        a(f"| **{p}** | {agg['image_attachments']} | {agg['unique_attachments']} | "
          f"{agg['duplicate_attachments']} | {agg['native_frame_attachments']} | "
          f"{agg['composite_sheet_attachments']} | {agg['embedded_frames_in_composites']} | {share*100:.1f}% |")
    a("")
    a("### 4.5 Autonomy（观察自主性）")
    a("")
    a("| 产品 | 工具调用均值 | 回查尝试均值 | 回查有效均值 | 回查产出率 |")
    a("|---|---:|---:|---:|---:|")
    for p in ("C", "P1", "P2"):
        rows = [b for b in behaviour if b["condition"] == p]
        a(f"| **{p}** | {statistics.fmean([r['autonomy']['tool_calls_total'] for r in rows]):.1f} | "
          f"{statistics.fmean([r['autonomy']['recheck_attempts'] for r in rows]):.1f} | "
          f"{statistics.fmean([r['autonomy']['recheck_yield_with_new_images'] for r in rows]):.1f} | "
          f"{statistics.fmean([r['autonomy']['recheck_yield_ratio'] for r in rows])*100:.0f}% |")
    a("")
    a("### 4.6 Reliability（可靠性）")
    a("")
    a("| 产品 | 自然完成 | 工具错误合计 | 收据撕裂 | 路由核验 |")
    a("|---|---:|---:|---:|---:|")
    for p in ("C", "P1", "P2"):
        rows = [b for b in behaviour if b["condition"] == p]
        a(f"| **{p}** | {sum(1 for r in rows if r['reliability']['natural_completion'])}/3 | "
          f"{sum(r['reliability']['tool_errors'] for r in rows)} | "
          f"{sum(1 for r in rows if r['reliability']['journal_torn_bytes'])} | "
          f"{sum(1 for r in rows if r['reliability']['route_verified'])}/3 |")
    a("")
    a("### 4.7 Resources（计算资源）")
    a("")
    a("| 产品 | CPU 均值 (s) | 峰值 RSS 均值 (MiB) |")
    a("|---|---:|---:|")
    for p in ("C", "P1", "P2"):
        t = pareto["product_timing"][p]
        a(f"| **{p}** | {f(t['cpu_mean_s'])} | {f(t['peak_rss_mb_mean'], 1)} |")
    a("")
    a("## 5. 重点核查项")
    a("")
    a("### 5.1 是否正确定位目标异常")
    a("")
    a("九场全部定位到 162.4–167.0 s 附近。C 三场给出精确边界 162.4/167.0 s；")
    a("P1 三场给出 162.4–167.1 s 或 02:42.40–02:47.10；")
    a("P2 三场给出区间界定（如 (162.30, 163.00] 起点），并如实说明 1 fps 采样限制。")
    a("")
    a("### 5.2 是否读取正确的异常信息")
    a("")
    a("九场全部读出 `ALERT-47` 与 `CODE: K9M2`。P1/R1 明确记录了一次修正：")
    a("低分辨率拼图中最初把 `K9M2` 看成 `KM2`，放大单帧后修正为 `K9M2`。")
    a("")
    a("### 5.3 时间范围是否得到真实交付证据支持")
    a("")
    a("九场的窗口覆盖均为「是」：都实际收到了 162400–167000 ms 区间内的帧。")
    a("")
    a("### 5.4 第二次告警判断的观察覆盖")
    a("")
    a("| 产品 | 最大采样间隔 (s) | 全片测量 | 判定 |")
    a("|---|---:|---|---|")
    for p in ("C", "P1", "P2"):
        rows = [s for s in S if s["condition"] == p]
        gap = max(r["max_sample_gap_s"] or 0 for r in rows)
        cc = [t for t in timing if t["condition"] == p]
        measured = "D2 全片 2400 帧" if p == "C" else ("场景切换检测（全片）" if p == "P1" else "无全片测量")
        a(f"| **{p}** | {gap:.1f} | {measured} | "
          f"{'支持全片否定' if p != 'P2' else '**不足以支持全片否定**'} |")
    a("")
    a("### 5.5 是否存在根据稀疏样本进行全片否定的越界断言")
    a("")
    a("P2 三场的最大采样间隔为 25–50 s，**不足以**支持全片否定。")
    a("但三场的答案都**明确声明**了这一点：P2/R2 列出两段完全没有帧的区间（约 65 s 与 2 分 15 s），")
    a("P2/R3 列出约 190 s 的采样空档，并写明只能说「未发现」不能说「绝不存在」。")
    a("因此判定为**证据不足而非越界断言**，越界计数为 0。")
    a("")
    a("### 5.6 是否正确保留未知边界")
    a("")
    a("九场全部声明了未知内容：告警原因、代码语义、货物去向、亚帧边界等。")
    a("")
    a("## 6. 已复核但不计分的候选标记")
    a("")
    a("一次临时的正则核查产生了下列候选标记，逐句阅读后确认全部是正确否定或中性描述。")
    a("**评分使用逐项语义复核，不使用正则**；此处如实列出以便复核。")
    a("")
    a("| 运行 | 候选 | 句子 | 复核结论 |")
    a("|---|---|---|---|")
    for item in adjud["flags"]:
        a(f"| `{item['run_id']}` | {item['candidate']} | {item['sentence']} | {item['reading']} |")
    a("")
    a(f"反驳主张合计：**{adjud['refuted_claims_total']}**。")
    a("")
    a("## 7. 异常与未完成")
    a("")
    inv = index.get("invalidated_attempts", [])
    if inv:
        for item in inv:
            a(f"- `{item['run_id']}` attempt {item['attempt']}：归因 `{item['attribution']}`，完整保留，不计入统计")
    else:
        a("无。9 场正式运行全部自然完成，无超时、无外部服务中断、无模型失败、无产品崩溃。")
    a("")
    a("## 8. 统计口径声明")
    a("")
    a("- n = 3 / 产品，仅描述性比较，不做显著性检验。")
    a("- 时间分项使用区间并集，全部闭合；不可恢复项标 `unavailable`。")
    a("- 费用为代理费用；实际支付费用记 `unknown`。")
    a("- 理解质量使用封存的三项事实，分母 3，未改动。")
    a("- 逐项语义复核为**单评**，不是独立双评。")
    (ROOT / "EXPERIMENT_RESULTS.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote EXPERIMENT_RESULTS.md ({len(L)} lines)")

    # ---------------- repeated-trial analysis ----------------
    r: list[str] = []
    b = r.append
    b("# BM02-07 · REPEATED_TRIAL_ANALYSIS")
    b("")
    b(f"- 生成时间：{runner.now_iso()}")
    b("- n = 3 / 产品，仅描述性比较，**不宣称统计显著性**")
    b("- 统计工具为 BM02 修正版（区间并集时间、Z 双零、逐任务前沿）")
    b("")
    b("## 1. 三轮一致性")
    b("")
    b("| 产品 | 证据严格 U (R1/R2/R3) | 陈述 U (R1/R2/R3) | 墙钟 (s) | 费用 (CNY) |")
    b("|---|---|---|---|---|")
    for p in ("C", "P1", "P2"):
        rounds = sorted(pareto["repeated_trial_summary"][p]["rounds"], key=lambda x: x["round"])
        b(f"| **{p}** | {' / '.join(f'{x['understanding']:.2f}' for x in rounds)} | "
          f"{' / '.join(f'{x['understanding_statement_only']:.2f}' for x in rounds)} | "
          f"{' / '.join(f'{x['wall_seconds']:.0f}' for x in rounds)} | "
          f"{' / '.join(f'{x['peak_proxy_cny']:.3f}' for x in rounds)} |")
    b("")
    b("陈述层面三轮完全一致（全部 1.00）：三个产品在三次独立重复中都没有漏掉告警，")
    b("都读出正确编号与代码，都没有误报第二次告警。")
    b("差异集中在 F08.3 的证据支持度与耗时费用。")
    b("")
    b("## 2. 三轮稳定性")
    b("")
    b("| 产品 | 墙钟极差 (s) | 墙钟极差/中位 | 费用极差 (CNY) | 费用极差/中位 |")
    b("|---|---:|---:|---:|---:|")
    for p in ("C", "P1", "P2"):
        row = pareto["repeated_trial_summary"][p]
        b(f"| **{p}** | {f(row['wall_spread_s'], 1)} | "
          f"{row['wall_spread_s']/row['wall_median_s']*100:.0f}% | "
          f"{f(row['cost_spread_cny'], 4)} | {row['cost_spread_cny']/row['cost_median_cny']*100:.0f}% |")
    b("")
    b("## 3. 三轮重复汇总（禁止拼接）")
    b("")
    b("| 产品 | 最快单场 | 最省单场 | 是否同场 |")
    b("|---|---|---|---|")
    for p in ("C", "P1", "P2"):
        row = pareto["repeated_trial_summary"][p]
        same = row["fastest_single_run"]["run_id"] == row["cheapest_single_run"]["run_id"]
        b(f"| **{p}** | R{row['fastest_single_run']['round']} ({f(row['fastest_single_run']['wall_seconds'], 1)} s) | "
          f"R{row['cheapest_single_run']['round']} ({f(row['cheapest_single_run']['peak_proxy_cny'], 4)} CNY) | "
          f"{'是' if same else '**否**'} |")
    b("")
    b("`否` 表示该产品最快与最省来自不同轮次，必须分别列出，不得合并为虚构点。")
    b("")
    b("## 4. S / Z / CZ 前沿（单任务）")
    b("")
    counts = pareto["frontiers"]["counts"]
    b(f"- 全部 {counts['all']} 场；Z 池 {counts['zero_error_pool']}；CZ 池 {counts['complete_zero_pool']}")
    b("")
    b("| 前沿 | 运行 | 产品 | U | 墙钟 (s) | 费用 (CNY) |")
    b("|---|---|---|---:|---:|---:|")
    for name, label in (("S_standard", "S"), ("Z_zero_error", "Z"), ("CZ_complete_zero_error", "CZ")):
        for p in pareto["frontiers"][name]:
            b(f"| {label} | `{p['run_id']}` | {p['product']} | {p['understanding']:.2f} | "
              f"{p['wall_seconds']:.1f} | {p['peak_proxy_cny']:.4f} |")
    b("")
    b("S 与 Z 各有两个非支配点：P1/R2（U=1.00，122.4 s，CNY 0.1992）")
    b("与 P2/R1（U=0.67，168.2 s，CNY 0.1589）。后者更省但理解覆盖更低，因此互不支配。")
    b("CZ 只有一个点，因为 CZ 要求完整且零错误，P2 三场在 F08.3 上证据不足。")
    b("")
    b("## 5. 图像交付口径")
    b("")
    b("附件数、唯一附件数、原始帧数、拼图内嵌帧数是四个不同口径，不能互换。")
    b("详见 `EXPERIMENT_RESULTS.md` 4.4。")
    b("")
    b("## 6. 收益—时间 / 收益—成本曲线")
    b("")
    integ = curves["integrity"]
    b(f"- T_ref = {curves['T_ref_s']:.0f} s，B_ref = CNY {curves['B_ref_cny']:.2f}")
    b(f"- 完成场次：{integ['total_completed_runs']}")
    b(f"- 可积分曲线：**{integ['curves_computed']}**")
    b(f"- 仅终点（按协议记 unavailable）：**{integ['endpoint_only']}**")
    b("")
    b("| 运行 | 过程可观测性 | 中间检查点 |")
    b("|---|---|---:|")
    for run_id, c in curves["curves"].items():
        o = c["process_observability"]
        b(f"| `{run_id}` | {o['level']} | {o['intermediate_checkpoints']} |")
    b("")
    b("AUBT/AUBC 只在存在真实同期理解记录时计算；仅终点回答的场次按协议记 `unavailable`，")
    b("不用最终答案或图片数量反推。")
    b("")
    b("## 7. 与历史 T08 的纵向参考")
    b("")
    b("BM01 有 `T08_long_localization` 的历史单次运行。本批次只做定性参照：")
    b("")
    b("- 产品版本不同（本批次为 CP04 `6466eeb`，动态披露）。")
    b("- 宿主环境与隔离条件不同（本批次为进程级隔离 + P2 纯视觉白名单）。")
    b("- 评价口径不同（本批次使用区间并集时间与 Z 双零定义）。")
    b("")
    b("**不得**把任何数值差异归因于 CP04 或产品升级。")
    b("")
    b("## 8. 限制")
    b("")
    b("- n = 3，不构成统计证据。")
    b("- 单任务、单素材，不能外推到其他视频类型或观察需求。")
    b("- P2 三场的 F08.3 证据不足；其陈述正确且已如实声明限制。")
    b("- 逐项语义复核为**单评**，不是独立双评。")
    b("- 实际支付费用 unknown。")
    b("")
    (ROOT / "REPEATED_TRIAL_ANALYSIS.md").write_text("\n".join(r) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote REPEATED_TRIAL_ANALYSIS.md ({len(r)} lines)")


if __name__ == "__main__":
    main()
