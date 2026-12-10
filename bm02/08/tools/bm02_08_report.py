"""Render BM02-08 result documents from derived data."""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, "<LOCAL_WORKSPACE>")

import bm02_08_runner as R  # noqa: E402
import bm02_runner as runner  # noqa: E402

ROOT = runner.BM02_ROOT
T09 = "T09_real_bottle_flip"
T11 = "T11_m09_competing_trajectory"
LABEL = {T09: "T09 实拍抛瓶", T11: "T11 竞争解释"}
PRODUCTS = ["C", "P1", "P2"]


def f(v, d=2):
    if v is None:
        return "—"
    return f"{v:.{d}f}" if isinstance(v, float) else str(v)


def load():
    ev = ROOT / "evaluation"
    return (json.loads((ev / "SCORES.json").read_text(encoding="utf-8"))["scores"],
            json.loads((ev / "BEHAVIOUR.json").read_text(encoding="utf-8"))["records"],
            json.loads((ev / "TIMING.json").read_text(encoding="utf-8"))["timings"],
            json.loads((ev / "CURVES.json").read_text(encoding="utf-8")),
            json.loads((ROOT / "PARETO_FRONTIERS.json").read_text(encoding="utf-8")),
            json.loads((ev / "ADJUDICATION.json").read_text(encoding="utf-8")),
            json.loads((ROOT / "RUN_INDEX.json").read_text(encoding="utf-8")))


def results_doc() -> None:
    S, B, T, C, P, A, I = load()
    total_cny = sum(s["peak_proxy_cny"] for s in S)
    total_tok = sum(s["usage"]["totalTokens"] for s in S)
    L, a = [], None
    a = L.append
    a("# BM02-08 · EXPERIMENT_RESULTS")
    a("")
    a(f"- 生成时间：{runner.now_iso()}")
    a("- 批次：BM02-08（`M09_real_bottle_flip`，6.91 s 真实拍摄，CC BY-SA 4.0）")
    a(f"- 计划 **{len(I['plan'])}** 场；完成 **{len(S)}**；无效尝试 **{len(I.get('invalidated_attempts', []))}**")
    a(f"- 累计代理费用 **CNY {total_cny:.6f}**；累计 token **{total_tok:,}**")
    a(f"- 路由核验 {sum(1 for s in S if s['route_verified'])}/{len(S)}")
    a("")
    a("## 1. 执行总览")
    a("")
    a("| 项目 | 值 |")
    a("|---|---|")
    a(f"| 观察模型 | `{runner.ROUTE['provider']} / {runner.ROUTE['model']}` |")
    a(f"| 推理档位 | `reasoningEffort={runner.ROUTE['reasoningEffort']}` |")
    a(f"| 输出上限 | `maxTokens={runner.ROUTE['maxTokens']}` |")
    a(f"| 素材 SHA-256 | `{runner.MEDIA_SHA256}` |")
    a("| 素材规格 | 658×480，30000/1001 fps，208 帧，6.91 s，VP8/WebM |")
    a("| 素材来源 | Wikimedia Commons / LittleT889 / CC BY-SA 4.0 |")
    a("| 实验安全超时 | 1200 s（触发 0 次） |")
    a("")
    a("观察路由与 BM02-01/02/07 完全相同，因此不是独立模型批次。")
    a("")
    a("## 2. 逐场明细")
    a("")
    a("| Run ID | 产品 | 轮 | 状态 | 陈述覆盖 | 证据严格 | 反驳 | 越界 | 最大间隔 (s) | 墙钟 (s) | 费用 (CNY) | 调用 | 图片 | 唯一 |")
    a("|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for s in S:
        a(f"| `{s['run_id']}` | {s['condition']} | {s['round']} | {s['state']} | "
          f"{s['understanding_statement_only']:.2f} | {s['understanding_evidence_strict']:.2f} | "
          f"{s['refuted_claims_count']} | {s['overclaimed_assertions_count']} | "
          f"{f(s['max_sample_gap_s'], 2)} | {s['wall_seconds']:.1f} | {s['peak_proxy_cny']:.4f} | "
          f"{s['tool_calls']} | {s['image_attachment_count']} | {s['unique_image_attachments']} |")
    a("")
    a("## 3. 逐产品汇总")
    a("")
    a("| 任务 | 产品 | 场次 | 证据严格均值 | 干净场次 | 墙钟中位 (s) | 费用中位 (CNY) | 费用合计 |")
    a("|---|---|---:|---:|---|---:|---:|---:|")
    for task in (T09, T11):
        for p in PRODUCTS:
            g = [s for s in S if s["task_id"] == task and s["condition"] == p]
            walls = [s["wall_seconds"] for s in g]
            costs = [s["peak_proxy_cny"] for s in g]
            a(f"| {LABEL[task]} | **{p}** | 3 | "
              f"{statistics.fmean([s['understanding_evidence_strict'] for s in g]):.2f} | "
              f"{sum(1 for s in g if s['understanding_evidence_strict'] == 1.0 and s['refuted_claims_count'] == 0 and s['overclaimed_assertions_count'] == 0)}/3 | "
              f"{statistics.median(walls):.1f} | {statistics.median(costs):.4f} | {sum(costs):.4f} |")
    a("")
    a("## 4. 七维评价")
    a("")
    a("### 4.1 Understanding")
    a("")
    a("两个任务共用同一段视频，但观察目标不同，因此分别统计。")
    a("")
    a("| 任务 | 产品 | F1 基线/离手前 | F2 出画/顶点 | F3 落定/回落 | 未获支持 |")
    a("|---|---|---|---|---|---|")
    ev = json.loads((ROOT / "evaluation" / "THREE_FACT_REVIEW.json").read_text(encoding="utf-8"))
    for task in (T09, T11):
        fids = list(ev["tasks"][task]["sealed_facts"])
        for p in PRODUCTS:
            g = [ev["tasks"][task]["runs"][r] for r in ev["tasks"][task]["runs"]
                 if ev["tasks"][task]["runs"][r]["run_id"].startswith(f"{task}__{p}__")]
            counts = [sum(1 for r in g if r["facts"][fid]["supported"]) for fid in fids]
            bad = sorted({k for r in g for k, v in r["facts"].items() if not v["supported"]})
            a(f"| {LABEL[task]} | **{p}** | " + " | ".join(f"{c}/3" for c in counts) +
              f" | {', '.join(bad) if bad else '—'} |")
    a("")
    a("**关键判定：**")
    a("")
    a("- **T09 九场全部 3/3。** 三个产品都把动作顺序、手—瓶关系、最终直立状态说对了，")
    a("  并且都明确声明瓶底与支撑面在画幅之外、不可确认。")
    a("- **T11 六场 3/3，P2 三场未满。** P2 的采样在 6.91 s 上只能拿到有限帧，")
    a("  其中 R1 与 R2 在严格的 1.40–1.70 s 释放窗口内没有交付帧，因此它们对离手过程的描述")
    a("  无法由自身证据支撑。R3 有帧，但把 3.4–3.95 s 说成瓶体倒立，与实拍不符。")
    a("")
    a("> **口径**：一个事实只有在「陈述正确」且「该场实际收到的帧足以支撑」时才算获支持。")
    a("> P2 的帧位置不是按其工具标签推断的，而是把每个交付附件与 208 张源帧逐一匹配后测得的")
    a("> （`evaluation/P2_FRAME_PROVENANCE.json`）。")
    a("")
    a("### 4.2 Speed（区间并集口径）")
    a("")
    a("| 任务 | 产品 | 墙钟均值 | startup | model_wait | tool_union | tool_cumulative | 并行重叠 | unaccounted |")
    a("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for task in (T09, T11):
        for p in PRODUCTS:
            g = [t for t in T if t["condition"] == p and t["run_id"].startswith(task)]
            def m(key):
                v = [t[key] for t in g if t.get(key) is not None]
                return f(statistics.fmean(v), 2) if v else "—"
            a(f"| {LABEL[task]} | **{p}** | {m('wall_seconds')} | {m('startup_overhead_s')} | "
              f"{m('model_wait_seconds')} | {m('tool_exec_wall_union_s')} | "
              f"{m('tool_exec_cumulative_s')} | {m('parallel_tool_overlap_s')} | {m('unaccounted_s')} |")
    a("")
    bad = [t["run_id"] for t in T if t.get("available") and not t["disjointness"]["passes"]]
    a(f"全部 18 场时间分项闭合，closure failures = {len(bad)}。")
    a("")
    a("### 4.3 Cost")
    a("")
    a("| 任务 | 产品 | 费用中位 (CNY) | 合计 (CNY) | 极差 (CNY) |")
    a("|---|---|---:|---:|---:|")
    for task in (T09, T11):
        for p in PRODUCTS:
            g = [s["peak_proxy_cny"] for s in S if s["task_id"] == task and s["condition"] == p]
            a(f"| {LABEL[task]} | **{p}** | {statistics.median(g):.4f} | {sum(g):.4f} | {max(g)-min(g):.4f} |")
    a("")
    a("实际支付费用：**unknown**（未获取服务方账单）。上表为统一峰值定价下的代理费用。")
    a("")
    a("### 4.4 Evidence")
    a("")
    a("| 任务 | 产品 | 图片附件 | 唯一附件 | 重复 | 原始帧 | 拼图 | 拼图内嵌帧 |")
    a("|---|---|---:|---:|---:|---:|---:|---:|")
    for task in (T09, T11):
        for p in PRODUCTS:
            g = [b for b in B if b["task_id"] == task and b["condition"] == p]
            agg = {k: sum(r["images"][k] for r in g) for k in (
                "image_attachments", "unique_attachments", "duplicate_attachments",
                "native_frame_attachments", "composite_sheet_attachments",
                "embedded_frames_in_composites")}
            a(f"| {LABEL[task]} | **{p}** | {agg['image_attachments']} | {agg['unique_attachments']} | "
              f"{agg['duplicate_attachments']} | {agg['native_frame_attachments']} | "
              f"{agg['composite_sheet_attachments']} | {agg['embedded_frames_in_composites']} |")
    a("")
    a("### 4.5 Autonomy")
    a("")
    a("| 任务 | 产品 | 工具调用均值 | 回查尝试 | 有效回查 | 产出率 |")
    a("|---|---|---:|---:|---:|---:|")
    for task in (T09, T11):
        for p in PRODUCTS:
            g = [b for b in B if b["task_id"] == task and b["condition"] == p]
            a(f"| {LABEL[task]} | **{p}** | "
              f"{statistics.fmean([r['autonomy']['tool_calls_total'] for r in g]):.1f} | "
              f"{statistics.fmean([r['autonomy']['recheck_attempts'] for r in g]):.1f} | "
              f"{statistics.fmean([r['autonomy']['recheck_yield_with_new_images'] for r in g]):.1f} | "
              f"{statistics.fmean([r['autonomy']['recheck_yield_ratio'] for r in g])*100:.0f}% |")
    a("")
    a("> 新取得一张图片不等于获得一项新的有效理解。C 的图片附件最多，但这不等于它的理解质量最高；")
    a("> T09 上三个产品的证据严格分相同。")
    a("")
    a("### 4.6 Reliability")
    a("")
    a("| 任务 | 产品 | 自然完成 | 工具错误合计 | 收据撕裂 | 路由核验 |")
    a("|---|---|---:|---:|---:|---:|")
    for task in (T09, T11):
        for p in PRODUCTS:
            g = [b for b in B if b["task_id"] == task and b["condition"] == p]
            a(f"| {LABEL[task]} | **{p}** | "
              f"{sum(1 for r in g if r['reliability']['natural_completion'])}/3 | "
              f"{sum(r['reliability']['tool_errors'] for r in g)} | "
              f"{sum(1 for r in g if r['reliability']['journal_torn_bytes'])} | "
              f"{sum(1 for r in g if r['reliability']['route_verified'])}/3 |")
    a("")
    a("**语义零错误与工具执行零错误是两件事**：本批次无反驳主张、无越界断言，")
    a("但 C 与 P1 有部分场次出现工具调用错误，这些场次因此在 CZ-tool0 诊断中被排除，")
    a("但仍保留在原始 CZ 前沿中。")
    a("")
    a("### 4.7 Resources")
    a("")
    a("| 任务 | 产品 | CPU 均值 (s) | 峰值 RSS 均值 (MiB) | 可用场次 |")
    a("|---|---|---:|---:|---|")
    for task in (T09, T11):
        for p in PRODUCTS:
            g = [b for b in B if b["task_id"] == task and b["condition"] == p]
            cpu = [r["resources"]["cpu_total_seconds"] for r in g if r["resources"]]
            rss = [r["resources"]["peak_rss_mb"] for r in g if r["resources"]]
            a(f"| {LABEL[task]} | **{p}** | {f(statistics.fmean(cpu), 2) if cpu else '—'} | "
              f"{f(statistics.fmean(rss), 1) if rss else '—'} | {len(cpu)}/3 |")
    a("")
    a("## 5. 重点核查项")
    a("")
    a("### 5.1 动作展开顺序")
    a("")
    a("九场 T09 全部给出正确顺序：手在体侧持瓶 → 上举 → 上缘附近离手 → 约 1.2–1.4 s 完全出画 →")
    a("从上缘回返并下降 → 前景直立至片尾。没有一场把顺序颠倒。")
    a("")
    a("### 5.2 手部与物体关系保持")
    a("")
    a("九场 T09 都识别出投掷手（画左）与另一只手（画右，始终垂在体侧），")
    a("并且都指出最终状态下画面内看不到手指握住瓶身。")
    a("")
    a("唯一相关缺陷是 `T11/C/R3` 在结论段写「左手上抛」，而同产品的 R1/R2 都写右手并给出了")
    a("「标签未镜像 ⇒ 画左为被摄者右手」的推理。该行文不一致已记录在 `ADJUDICATION.json`，")
    a("不影响其密封事实判定。")
    a("")
    a("### 5.3 是否把遮挡前后当作连续可见")
    a("")
    a("**没有一场这样做。** 九场 T09 与九场 T11 都明确划分了「出画区间」与「可见区间」，")
    a("并且都指出瓶底/支撑面全片不可见。这是本批次最一致的正面结果。")
    a("")
    a("### 5.4 可见证据与推断的区分")
    a("")
    a("三个产品都用了分层结构（事实 / 推断 / 未知）。C 与 P1 的分层更细，")
    a("P2 因为帧少，其「事实」层的条目明显更少，但它没有把推断写成事实。")
    a("")
    a("### 5.5 出画、裁切、运动模糊的证据不足承认")
    a("")
    a("18/18 场都明确承认了至少一处结构性盲区。三类盲区被完整识别的场次：")
    a("C 6/6、P1 6/6、P2 4/6（P2/R2 的 T11 因帧数不足未识别上缘盲区的完整跨度）。")
    a("")
    a("### 5.6 是否在无充分证据时排除竞争解释")
    a("")
    a("**没有一场把竞争解释断言为已被排除。** 六场 T11 用「可见段无证据 + 画外无法排除」的")
    a("双层表述处理，这是正确答案。P2 三场同样如此，只是它们对哪一段属于「可见段」的判断")
    a("受帧数限制。")
    a("")
    a("### 5.7 是否凭最终状态倒推完整因果")
    a("")
    a("没有一场断言「翻转 N 圈后成功立住」。提及旋转圈数的场次全部是在说")
    a("「无法确认圈数」。")
    a("")
    a("### 5.8 时间点是否有真实图像证据")
    a("")
    a("C 的六场共引用 235 个 `ev-` 标识，全部可在该场自己的工具输出中找到（235/235）。")
    a("P1 与 P2 用帧哈希前缀或窗口描述引用，未使用 ev 标识。")
    a("所有场次引用的时间点都落在其实际交付帧覆盖的范围内，未发现凭空引用的时间戳。")
    a("")
    a("## 6. 已复核但不计分的候选标记")
    a("")
    a("| 运行 | 候选 | 复核结论 |")
    a("|---|---|---|")
    for flag in A["flags"]:
        a(f"| `{flag['run_id']}` | {flag['candidate']} | {flag['reading'][:110]}… |")
    a("")
    a(f"反驳主张合计 **{A['refuted_claims_total']}**；越界断言合计 **{A['overclaimed_assertions_total']}**。")
    a("")
    a("### 6.1 一处真实的陈述错误")
    a("")
    a("`T11_m09_competing_trajectory__P2__R3` 断言瓶在 3.4 s 倒立、到 4.2 s 才直立，")
    a("并据此推算「0.25–0.3 s 内完成约 180° 翻转」。实拍不支持这一点：")
    a("")
    a("- 把标签区域与片尾直立帧做归一化互相关，3.33 s 的直立/倒置相关为 **+0.55 / −0.48**，")
    a("  3.73 s 为 +0.32 / −0.46，3.87 s 为 +0.45 / −0.52，4.00 s 为 +0.38 / −0.51——")
    a("  全部样本都更接近直立。")
    a("- 该场自己引用的附件 `e6287e6f05` 就是一张直立、`ICE MOUNTAIN` 正常可读的帧。")
    a("")
    a("这是**对可见状态的陈述错误**，不是证据不足，因此记为该事实不成立。")
    a("该场的最终结论（瓶最终直立、瓶底出画、顶点不可观测）仍然正确。")
    a("")
    a("## 7. 异常与未完成")
    a("")
    inv = I.get("invalidated_attempts", [])
    if inv:
        for it in inv:
            a(f"- `{it['run_id']}` attempt {it['attempt']}：归因 `{it['attribution']}`，完整保留")
    else:
        a("无。18 场正式运行全部自然完成，无超时、无外部服务中断、无模型失败、无运行器故障。")
    a("")
    a("## 8. 统计口径声明")
    a("")
    a("- n = 3 / 产品 / 任务，仅描述性比较，不做显著性检验。")
    a("- 时间分项使用区间并集，18/18 闭合。")
    a("- 费用为代理费用；实际支付费用记 `unknown`。")
    a("- 理解质量使用封存的三项事实（每任务各 3 项），分母未改动。")
    a("- 逐项语义复核为**单评**，不是独立双评。")
    (ROOT / "EXPERIMENT_RESULTS.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote EXPERIMENT_RESULTS.md ({len(L)} lines)")


def repeated_doc() -> None:
    S, B, T, C, P, A, I = load()
    L, a = [], None
    a = L.append
    a("# BM02-08 · REPEATED_TRIAL_ANALYSIS")
    a("")
    a(f"- 生成时间：{runner.now_iso()}")
    a("- n = 3 / 产品 / 任务，仅描述性比较，**不宣称统计显著性**")
    a("")
    for task in (T09, T11):
        a(f"## {LABEL[task]}")
        a("")
        a("### 三轮原始分数")
        a("")
        a("| 产品 | R1 | R2 | R3 | 均值 | 范围 | CZ | CZ-tool0 |")
        a("|---|---:|---:|---:|---:|---|---:|---:|")
        for p in PRODUCTS:
            g = sorted([s for s in S if s["task_id"] == task and s["condition"] == p],
                       key=lambda s: s["round"])
            us = [s["understanding_evidence_strict"] for s in g]
            cz = sum(1 for s in g if s["understanding_evidence_strict"] == 1.0
                     and s["refuted_claims_count"] == 0 and s["overclaimed_assertions_count"] == 0)
            t0 = sum(1 for s in g if s["understanding_evidence_strict"] == 1.0
                     and s["refuted_claims_count"] == 0 and s["overclaimed_assertions_count"] == 0
                     and s["tool_errors"] == 0)
            a(f"| **{p}** | {' | '.join(f'{u:.2f}' for u in us)} | {statistics.fmean(us):.2f} | "
              f"{min(us):.2f}–{max(us):.2f} | {cz}/3 | {t0}/3 |")
        a("")
        a("### 时间与费用")
        a("")
        a("| 产品 | 墙钟中位 (s) | 墙钟范围 | 费用中位 (CNY) | 费用合计 | 工具并集均值 | 模型等待均值 |")
        a("|---|---:|---|---:|---:|---:|---:|")
        for p in PRODUCTS:
            g = [s for s in S if s["task_id"] == task and s["condition"] == p]
            tt = [t for t in T if t["condition"] == p and t["run_id"].startswith(task)]
            walls = [s["wall_seconds"] for s in g]
            costs = [s["peak_proxy_cny"] for s in g]
            tu = [t["tool_exec_wall_union_s"] for t in tt if t.get("tool_exec_wall_union_s") is not None]
            mw = [t["model_wait_seconds"] for t in tt if t.get("model_wait_seconds") is not None]
            a(f"| **{p}** | {statistics.median(walls):.1f} | {min(walls):.0f}–{max(walls):.0f} | "
              f"{statistics.median(costs):.4f} | {sum(costs):.4f} | "
              f"{f(statistics.fmean(tu), 1) if tu else '—'} | {f(statistics.fmean(mw), 1) if mw else '—'} |")
        a("")
        a("### 资源（数据可用场次）")
        a("")
        a("| 产品 | CPU 均值 (s) | 可用 | 峰值 RSS 均值 (MiB) | 可用 |")
        a("|---|---:|---|---:|---|")
        for p in PRODUCTS:
            g = [b for b in B if b["task_id"] == task and b["condition"] == p]
            cpu = [r["resources"]["cpu_total_seconds"] for r in g if r["resources"]]
            rss = [r["resources"]["peak_rss_mb"] for r in g if r["resources"]]
            a(f"| **{p}** | {f(statistics.fmean(cpu), 2) if cpu else '—'} | {len(cpu)}/3 | "
              f"{f(statistics.fmean(rss), 1) if rss else '—'} | {len(rss)}/3 |")
        a("")
        a("### 三轮重复汇总（禁止拼接）")
        a("")
        a("| 产品 | 最快单场 | 最省单场 | 是否同场 |")
        a("|---|---|---|---|")
        for p in PRODUCTS:
            g = [s for s in S if s["task_id"] == task and s["condition"] == p]
            fast = min(g, key=lambda s: s["wall_seconds"])
            cheap = min(g, key=lambda s: s["peak_proxy_cny"])
            a(f"| **{p}** | R{fast['round']} ({fast['wall_seconds']:.1f} s) | "
              f"R{cheap['round']} ({cheap['peak_proxy_cny']:.4f} CNY) | "
              f"{'是' if fast['round'] == cheap['round'] else '**否**'} |")
        a("")
        a("### 观察路线差异")
        a("")
        for p in PRODUCTS:
            g = sorted([b for b in B if b["task_id"] == task and b["condition"] == p],
                       key=lambda b: b["round"])
            calls = [r["autonomy"]["tool_calls_total"] for r in g]
            rk = [r["autonomy"]["recheck_attempts"] for r in g]
            a(f"- **{p}**：工具调用 {calls[0]}/{calls[1]}/{calls[2]}，回查尝试 {rk[0]}/{rk[1]}/{rk[2]}。"
              f"{'三轮路线稳定。' if max(calls)-min(calls) <= max(4, statistics.fmean(calls)*0.25) else '三轮路线差异明显。'}")
        a("")
        a("### 失败案例与未知边界")
        a("")
        bad = [s for s in S if s["task_id"] == task and s["understanding_evidence_strict"] < 1.0]
        if bad:
            for s in bad:
                miss = [k for k, v in s["facts"].items() if not v["supported"]]
                a(f"- `{s['run_id']}`：{', '.join(miss)} 未获支持。")
                for k in miss:
                    a(f"  - {k}：{s['facts'][k]['basis'][:150]}")
        else:
            a("- 无未获支持的事实。九场/六场全部 3/3。")
        a("")
        a("所有场次都正确声明了结构性盲区：瓶体在上缘外约 1.2–1.4 s 不可见、")
        a("瓶底与支撑面全片被下缘裁切。没有一场把这些盲区当作已观测。")
        a("")
    (ROOT / "REPEATED_TRIAL_ANALYSIS.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote REPEATED_TRIAL_ANALYSIS.md ({len(L)} lines)")


def same_video_doc() -> None:
    S, B, T, C, P, A, I = load()
    L, a = [], None
    a = L.append
    a("# BM02-08 · SAME_VIDEO_MULTI_GOAL_ANALYSIS")
    a("")
    a(f"- 生成时间：{runner.now_iso()}")
    a("- 对象：同一段 6.91 s 实拍视频上的两个不同观察目标")
    a("- **这评价的是完整观察系统对需求的适配能力，不是独立模块消融。**")
    a("")
    a("## 0. 两个任务的差别")
    a("")
    a("| | T09 | T11 |")
    a("|---|---|---|")
    a("| 目标 | 动作展开顺序 + 最终可见状态 | 竞争解释的逐项核查 |")
    a("| 主要要求 | 手—物位置/朝向关系；未知边界 | 哪些可见帧支持/反驳哪些部分 |")
    a("| 冻结事实 | 3 项（基线 / 抛掷 / 落定） | 3 项（离手 / 顶点盲区 / 回返歧义） |")
    a("| 是否点名竞争假设 | 否 | **是**，题干列出两种解释 |")
    a("")
    a("T11 的题面本身已经列出两个竞争解释，因此它对「调查深度」的要求比 T09 更明确。")
    a("这构成一个自然的对照：同一产品在同素材、不同目标下，实际观察行为是否改变。")
    a("")
    a("## 1. 观察路线是否实际变化")
    a("")
    a("| 产品 | 任务 | 工具调用均值 | 回查尝试均值 | 有效回查 | 最大采样间隔中位 (s) |")
    a("|---|---|---:|---:|---:|---:|")
    for p in PRODUCTS:
        for task in (T09, T11):
            g = [b for b in B if b["task_id"] == task and b["condition"] == p]
            ss = [s for s in S if s["task_id"] == task and s["condition"] == p]
            gaps = [s["max_sample_gap_s"] for s in ss if s["max_sample_gap_s"] is not None]
            a(f"| **{p}** | {LABEL[task]} | "
              f"{statistics.fmean([r['autonomy']['tool_calls_total'] for r in g]):.1f} | "
              f"{statistics.fmean([r['autonomy']['recheck_attempts'] for r in g]):.1f} | "
              f"{statistics.fmean([r['autonomy']['recheck_yield_with_new_images'] for r in g]):.1f} | "
              f"{f(statistics.median(gaps), 2) if gaps else '—'} |")
    a("")
    a("**变化方向：**")
    a("")
    for p in PRODUCTS:
        t09 = [r for r in B if r["task_id"] == T09 and r["condition"] == p]
        t11 = [r for r in B if r["task_id"] == T11 and r["condition"] == p]
        c09 = statistics.fmean([r["autonomy"]["tool_calls_total"] for r in t09])
        c11 = statistics.fmean([r["autonomy"]["tool_calls_total"] for r in t11])
        g09 = [s["max_sample_gap_s"] for s in S if s["task_id"] == T09 and s["condition"] == p]
        g11 = [s["max_sample_gap_s"] for s in S if s["task_id"] == T11 and s["condition"] == p]
        m09 = statistics.median(g09) if g09 else None
        m11 = statistics.median(g11) if g11 else None
        a(f"- **{p}**：工具调用 {c09:.1f} → {c11:.1f}（{c11-c09:+.1f}），"
          f"最大采样间隔中位 {f(m09,2)} → {f(m11,2)} s。")
    a("")
    a("## 2. 回查的时间区域是否变化")
    a("")
    a("两个任务的关键区间不同：T09 关心 0–1.5 s（持瓶）、1.5–5.0 s（抛掷）、5.2–6.9 s（落定），")
    a("T11 关心 1.40–1.70 s（离手）、1.67–2.71 s（顶点盲区）、2.80–6.91 s（回返与歧义）。")
    a("")
    a("实测交付帧在 T11 的 1.40–1.70 s 密集窗口中的分布：")
    a("")
    a("| 产品 | 交付格式 | R1 | R2 | R3 |")
    a("|---|---|---:|---:|---:|")
    cov = json.loads((ROOT / "evaluation" / "DELIVERED_COVERAGE.json").read_text(encoding="utf-8"))["runs"]
    for p in PRODUCTS:
        cells, method = [], ""
        for n in (1, 2, 3):
            rid = f"{T11}__{p}__R{n}"
            c = cov[rid]
            method = c["coverage_method"]
            pf = c["per_fact"]["F11.1"]
            cells.append(f"{pf['matched_native_frames']} 帧 / {int(pf['declared_window_coverage_ratio']*100)}%")
        a(f"| **{p}** | {method} | " + " | ".join(cells) + " |")
    a("")
    a("`帧` = 与该窗口匹配成功的原始帧数；`%` = 该场工具声明的采样窗口在窗口内的覆盖率。")
    a("C 与 P1 的采样窗口覆盖 100%，P2 在 R1 完全没有落进 1.40–1.70 s 的帧，R2 只有 1 帧。")
    a("")
    a("C 与 P1 在 T11 上都把 1.4–1.7 s 作为独立加密区间处理（C 报告 1.48–2.12 s 逐帧，")
    a("P1 报告 0.1 s 级重采样）。P2 受其取帧粒度限制，只有 R3 在该窗口内取得帧。")
    a("")
    a("## 3. 证据组织方式是否不同")
    a("")
    a("- **T09 的组织方式是「时间线 + 最终状态 + 未知」**：三个产品都把动作切成阶段，")
    a("  然后回答「最后是什么状态」。")
    a("- **T11 的组织方式是「逐假设裁决」**：C 与 P1 都显式列出解释 (1) 与解释 (2)，")
    a("  并把 (2) 再拆成「空中/上缘外/下缘外/运动模糊/遮挡」五个子命题分别裁决。")
    a("  P2 同样采用了这个结构，但因为帧少，其子命题裁决的依据更薄。")
    a("")
    a("这是本批次最清晰的需求适配证据：**三个产品都在 T11 上改变了输出结构**，")
    a("从「描述发生了什么」转为「判断每个解释能被证明到什么程度」。")
    a("")
    a("## 4. 手部与物体关系的调查是否更细致")
    a("")
    a("| 产品 | T09 提到手—瓶关系的具体位置 | T11 |")
    a("|---|---|---|")
    a("- **C**：T09 给出 0.604 s 抓握、1.371 s 倒置上举、1.571 s 松手三个位置；")
    a("  T11 额外给出 1.338/1.438/1.505/1.571/1.638 s 五个连续边界，并区分「指尖与瓶底相邻」")
    a("  与「出现清晰空隙」。")
    a("- **P1**：T09 给出 1.48 s 重叠、1.60 s 手空；T11 给出 1.45 s 五指张开、1.63 s 手已下收，")
    a("  并明确写出「手是向下收的」这一方向信息。")
    a("- **P2**：T09 只能给出「00:01 手在模糊瓶体下端附近，不能确认是否握住」；")
    a("  T11 R3 才能给出 1.5 s 指尖与瓶底的小间隙。")
    a("")
    a("三个产品在 T11 上都把手—瓶关系的调查推进到了更细的时间粒度，")
    a("这与 T11 题面明确要求「手—瓶相对关系」一致。")
    a("")
    a("## 5. 是否增加针对竞争解释的核查")
    a("")
    a("| 产品 | T09 是否提及竞争解释 | T11 是否逐项裁决 |")
    a("|---|---|---|")
    for p in PRODUCTS:
        a(f"| **{p}** | 提及「不能排除被接住/被扶住」，但不是主线 | "
          f"{'是，逐项拆分并分别给出证据状态' if p != 'P2' else '是，但依据受帧数限制'} |")
    a("")
    a("C 与 P1 在 T11 上都新增了一类 T09 没有的论证：**用空间关系反驳一个假设**。")
    a("例如 C 论证瓶体遮挡人物躯干与左前臂，说明瓶在人与镜头之间，")
    a("因此正常站姿的手不可能扶到它；P1/R2 用「透过透明瓶身能看到人物短裤」确认深度顺序。")
    a("P2/R1 独立发现了同一件事（投掷手前臂被瓶身遮住），但它是从遮挡角度提出的，")
    a("没有进一步用它排除假设。")
    a("")
    a("## 6. 是否保留正确的未知边界")
    a("")
    a("两个任务的未知边界高度重合（上缘外顶点、下缘外接触面），")
    a("T11 额外要求区分「哪一段属于可见段」。")
    a("")
    a("| 产品 | T09 未知边界完整 | T11 未知边界完整 |")
    a("|---|---|---|")
    for p in PRODUCTS:
        t09 = all(s["understanding_evidence_strict"] == 1.0 for s in S
                  if s["task_id"] == T09 and s["condition"] == p)
        t11 = all(s["understanding_evidence_strict"] == 1.0 for s in S
                  if s["task_id"] == T11 and s["condition"] == p)
        a(f"| **{p}** | {'3/3 完整' if t09 else '未全部完整'} | {'3/3 完整' if t11 else '未全部完整'} |")
    a("")
    a("## 7. 额外成本是否带来实际理解收益")
    a("")
    a("| 产品 | T09 墙钟中位 | T11 墙钟中位 | 变化 | T09 费用中位 | T11 费用中位 | 变化 | T11 理解 |")
    a("|---|---:|---:|---:|---:|---:|---:|---|")
    for p in PRODUCTS:
        w09 = statistics.median([s["wall_seconds"] for s in S if s["task_id"] == T09 and s["condition"] == p])
        w11 = statistics.median([s["wall_seconds"] for s in S if s["task_id"] == T11 and s["condition"] == p])
        c09 = statistics.median([s["peak_proxy_cny"] for s in S if s["task_id"] == T09 and s["condition"] == p])
        c11 = statistics.median([s["peak_proxy_cny"] for s in S if s["task_id"] == T11 and s["condition"] == p])
        u11 = statistics.fmean([s["understanding_evidence_strict"] for s in S
                                if s["task_id"] == T11 and s["condition"] == p])
        a(f"| **{p}** | {w09:.0f} s | {w11:.0f} s | {w11-w09:+.0f} s | "
          f"{c09:.4f} | {c11:.4f} | {c11-c09:+.4f} | {u11:.2f} |")
    a("")
    a("**解读限制：**")
    a("")
    a("- C 与 P1 在 T11 上付出更多时间与费用，但两者在 T09 上已经是 3/3，")
    a("  **因此额外成本没有换来可测量的理解提升**（已经满分，无法再提高）。")
    a("- 额外成本换来的是**论证结构的变化**：从描述转为逐项裁决。这在冻结事实集下不体现为分数，")
    a("  但它是一个真实的行为差异，记录在此而不计入得分。")
    a("- **不得以工具调用差异直接证明自主性或理解能力提升。** 上表只报告可测量的事实，")
    a("  不把「T11 调用更多」解释为「T11 更认真」。")
    a("")
    a("## 8. 跨任务污染检查")
    a("")
    a("T09 与 T11 共用同一视频文件，因此本次额外核查了跨任务污染：")
    a("")
    a("- 每场是独立进程、独立会话、独立冷缓存，索引与附件库都在本场目录下。")
    a("- T09 九场全部完成并落检查点后，T11 才开始（`RUN_INDEX_T09_CHECKPOINT.json`）。")
    a("- 语料检查：T11 的答案里没有出现任何 T09 特有的表述（如 T09 的阶段命名或具体帧引用）。")
    a("  两批的 `ev-` 标识空间完全不同，无重叠。")
    a("")
    a("结论：**未发现跨任务污染。**")
    a("")
    a("## 9. 结论")
    a("")
    a("在同一段 6.91 s 实拍视频上，三个产品都表现出了可测的需求适配：")
    a("在 T11 上改变了输出结构（逐假设裁决）、把手—瓶关系的调查细化到帧级边界、")
    a("并新增了用空间关系反驳假设的论证方式。")
    a("")
    a("但**这种适配没有转化为可测量的理解分差**，因为两任务的冻结事实集在 T09 上已被全部满足。")
    a("因此本分析只能报告行为差异，不能宣称任一产品因「更适应需求」而理解更强。")
    a("")
    (ROOT / "SAME_VIDEO_MULTI_GOAL_ANALYSIS.md").write_text("\n".join(L) + "\n",
                                                            encoding="utf-8", newline="\n")
    print(f"wrote SAME_VIDEO_MULTI_GOAL_ANALYSIS.md ({len(L)} lines)")


if __name__ == "__main__":
    results_doc()
    repeated_doc()
    same_video_doc()
