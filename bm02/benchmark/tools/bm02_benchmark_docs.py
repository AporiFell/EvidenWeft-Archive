"""Render the benchmark documents and SVGs from the combined JSON."""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

OUT = Path(r"<LOCAL_WORKSPACE>")
BM08 = Path(r"<LOCAL_WORKSPACE>")

PRODUCT_COLOR = {"C": "#1f6feb", "P1": "#d29922", "P2": "#8250df"}
PRODUCT_NAME = {"C": "VisuReach CP04", "P1": "Storyboard", "P2": "Watch-skill"}
TASK_LABEL = {
    "T01_static_readout": "T01 static", "T02_corner_indicator": "T02 corner",
    "T12_m01_open_observation": "T12 open", "T03_micro_transient": "T03 transient",
    "T08_long_localization": "T08 long", "T09_real_bottle_flip": "T09 bottle",
    "T11_m09_competing_trajectory": "T11 competing",
}


def f(v, d=2):
    if v is None:
        return "—"
    return f"{v:.{d}f}" if isinstance(v, float) else str(v)


def load():
    agg = json.loads((OUT / "BENCHMARK_AGGREGATE_RESULTS.json").read_text(encoding="utf-8"))
    mat = json.loads((OUT / "BENCHMARK_COVERAGE_MATRIX.json").read_text(encoding="utf-8"))
    diag = json.loads((OUT / "PARETO_DIAGNOSTICS.json").read_text(encoding="utf-8"))
    return agg, mat, diag


def overview() -> None:
    agg, mat, diag = load()
    per_task = agg["per_task"]
    cov = mat["coverage_separation"]
    L, a = [], None
    a = L.append
    a("# BM02 · 阶段性 Benchmark 总览")
    a("")
    a(f"- 批次来源：{', '.join(agg['generated_from'])}")
    a(f"- 正式运行：**{agg['formal_runs_total']}** 场；无效尝试：**{agg['invalidated_attempts_total']}** 次"
      f"；全部尝试 **{agg['attempts_total']}** 次")
    a(f"- 代理费用合计：**CNY {agg['proxy_cny_total']:.6f}**；实际支付费用：**{agg['actual_billed_amount']}**")
    a("- 本文件由 `tools/bm02_benchmark_all.py` 从各批次机器可读结果生成，不含手工录入")
    a("- 本阶段为只读整理；BM02-08 的 18 场为本轮新增，前 45 场未重跑、未改分")
    a("")
    a("## 1. 覆盖范围")
    a("")
    a("### 1.1 视频")
    a("")
    a("| 素材 | 时长 (s) | 帧数 | 来源 | 类型 |")
    a("|---|---:|---:|---|---|")
    for v in cov["video_types"]:
        a(f"| `{v['id']}` | {v['duration_s']:.2f} | {v['frames']} | {v['origin']} | {v['type']} |")
    a("")
    a("### 1.2 任务与观察需求")
    a("")
    a("| 任务 | 批次 | 素材 | 时长 (s) | 观察需求 |")
    a("|---|---|---|---:|---|")
    for t, spec in mat["tasks"].items():
        a(f"| `{t}` | {spec['batch']} | `{spec['video']}` | {spec['video_duration_s']:.2f} | "
          f"{'、'.join(spec['demand'])} |")
    a("")
    a("### 1.3 覆盖口径的区分（重要）")
    a("")
    a(f"- 已覆盖视频**类型**：{len(cov['video_types'])} 段（3 段受控合成 + 1 段公开真实拍摄）")
    a(f"- 已覆盖视频**时长**：{cov['duration_span_s'][0]}–{cov['duration_span_s'][1]} 秒")
    a(f"- 已覆盖观察需求：{', '.join(cov['demand_classes_covered'])}")
    a("")
    a(f"> {cov['separate_axes_note']}")
    a("")
    a("**尚未覆盖**：关系演化、独立排除验证、运镜变化。")
    a("")
    a("## 2. 逐任务结果")
    a("")
    a("| 任务 | 产品 | 场次 | 理解均值 | 理解 min–max | CZ | CZ-tool0 | 墙钟中位 (s) | 费用中位 (CNY) | 费用合计 |")
    a("|---|---|---:|---:|---|---:|---:|---:|---:|---:|")
    for task, block in per_task.items():
        for prod in ("C", "P1", "P2"):
            row = block["by_product"].get(prod)
            if not row:
                continue
            a(f"| `{TASK_LABEL.get(task, task)}` | **{prod}** | {row['runs_total']} | "
              f"{f(row['understanding_mean'])} | {f(row['understanding_min'])}–{f(row['understanding_max'])} | "
              f"{row['cz_runs']}/{row['runs_total']} | {row['cz_tool0_runs']}/{row['runs_total']} | "
              f"{f(row['wall_median_s'], 1)} | {f(row['cost_median_cny'], 4)} | {f(row['cost_total_cny'], 4)} |")
    a("")
    a("### 2.1 三轮逐轮实际结果")
    a("")
    a("| 任务 | 产品 | 轮 | 理解 | 墙钟 (s) | 费用 (CNY) | CZ | CZ-tool0 |")
    a("|---|---|---:|---:|---:|---:|---|---|")
    n = 0
    for task, block in per_task.items():
        for prod in ("C", "P1", "P2"):
            row = block["by_product"].get(prod)
            if not row:
                continue
            for r in sorted(row["rounds"], key=lambda x: x["round"] or 0):
                n += 1
                a(f"| `{TASK_LABEL.get(task, task)}` | **{prod}** | R{r['round']} | "
                  f"{f(r['understanding'])} | {f(r['wall_seconds'], 1)} | {f(r['peak_proxy_cny'], 4)} | "
                  f"{'是' if r['clean_completion'] else '否'} | "
                  f"{'是' if (r['clean_completion'] and r['tool0_eligible']) else '否'} |")
    a("")
    a(f"> 共 {n} 行，与正式运行总数 {agg['formal_runs_total']} 一致。")
    a("")
    a("## 3. 三轮稳定性")
    a("")
    a("| 任务 | 产品 | 墙钟极差 (s) | 费用极差 (CNY) | 最快单场 | 最省单场 | 是否同场 |")
    a("|---|---|---:|---:|---|---|---|")
    for task, block in per_task.items():
        for prod in ("C", "P1", "P2"):
            row = block["by_product"].get(prod)
            if not row:
                continue
            w = [r["wall_seconds"] for r in row["rounds"] if r["wall_seconds"] is not None]
            c = [r["peak_proxy_cny"] for r in row["rounds"] if r["peak_proxy_cny"] is not None]
            a(f"| `{TASK_LABEL.get(task, task)}` | **{prod}** | "
              f"{f(max(w) - min(w), 1) if w else '—'} | {f(max(c) - min(c), 4) if c else '—'} | "
              f"R{row['fastest']['round']} | R{row['cheapest']['round']} | "
              f"{'是' if row['same_run'] else '**否**'} |")
    a("")
    a("> `否` 表示该产品最快与最省来自不同轮次。**不得**把一方的最快时间与另一方的最低费用")
    a("> 拼成一个不存在的运行。上表因此分别列出两个真实场次。")
    a("")
    a("## 4. 时间分解（区间并集口径）")
    a("")
    a("| 任务 | 产品 | 模型等待均值 (s) | 工具并集均值 (s) |")
    a("|---|---|---:|---:|")
    for task, block in per_task.items():
        for prod in ("C", "P1", "P2"):
            row = block["by_product"].get(prod)
            if not row:
                continue
            mw = [r["model_wait_seconds"] for r in row["rounds"] if r["model_wait_seconds"] is not None]
            tu = [r["tool_wall_union_s"] for r in row["rounds"] if r["tool_wall_union_s"] is not None]
            if not mw and not tu:
                continue
            a(f"| `{TASK_LABEL.get(task, task)}` | **{prod}** | "
              f"{f(statistics.fmean(mw), 1) if mw else '—'} | "
              f"{f(statistics.fmean(tu), 1) if tu else '—'} |")
    a("")
    a("> 工具时间使用区间并集，不是累加求和。累计与并集之差是并行重叠，不是额外耗时。")
    a("")
    a("## 5. 证据与资源")
    a("")
    a("### 5.1 证据")
    a("")
    a("| 任务 | 产品 | 工具调用均值 | 回查尝试均值 |")
    a("|---|---|---:|---:|")
    for task, block in per_task.items():
        for prod in ("C", "P1", "P2"):
            row = block["by_product"].get(prod)
            if not row:
                continue
            tc = [r["tool_calls"] for r in row["rounds"] if r.get("tool_calls") is not None]
            rc = [r["rechecks"] for r in row["rounds"] if r.get("rechecks") is not None]
            a(f"| `{TASK_LABEL.get(task, task)}` | **{prod}** | "
              f"{f(statistics.fmean(tc), 1) if tc else '—'} | "
              f"{f(statistics.fmean(rc), 1) if rc else '—'} |")
    a("")
    a("### 5.2 计算资源")
    a("")
    a("| 任务 | 产品 | CPU 均值 (s) | 峰值 RSS 均值 (MiB) | 可用场次 |")
    a("|---|---|---:|---:|---|")
    for task, block in per_task.items():
        for prod in ("C", "P1", "P2"):
            row = block["by_product"].get(prod)
            if not row:
                continue
            cpu = [r["cpu_total_seconds"] for r in row["rounds"] if r.get("cpu_total_seconds") is not None]
            rss = [r["peak_rss_mb"] for r in row["rounds"] if r.get("peak_rss_mb") is not None]
            a(f"| `{TASK_LABEL.get(task, task)}` | **{prod}** | "
              f"{f(statistics.fmean(cpu), 2) if cpu else '—'} | "
              f"{f(statistics.fmean(rss), 1) if rss else '—'} | {len(cpu)}/{row['runs_total']} |")
    a("")
    a("> CPU/RSS 缺失的场次标 —，不估算。可用场次数列显式给出。")
    a("")
    a("## 6. 可靠性")
    a("")
    a("| 批次 | 正式运行 | 自然完成 | 无效尝试 |")
    a("|---|---:|---:|---:|")
    for batch, block in agg["reliability"].items():
        a(f"| {batch} | {block['formal_runs']} | {block['natural_completions']} | "
          f"{len(block['invalidated_attempts'])} |")
    a("")
    for batch, block in agg["reliability"].items():
        for item in block["invalidated_attempts"]:
            a(f"- `{item['run_id']}` attempt {item['attempt']}（{batch}）："
              f"归因 `{item['attribution']}`，完整保留，不计入结果统计")
    a("")
    a("## 7. 逐任务帕累托前沿（S / Z / CZ / CZ-tool0）")
    a("")
    a("前沿按 `(理解↑, 墙钟↓, 费用↓)` 逐任务求解。**不使用跨任务合并的单场前沿宣布产品排名。**")
    a("")
    a("| 任务 | 前沿 | 运行 | 产品 | U | 墙钟 (s) | 费用 (CNY) |")
    a("|---|---|---|---|---:|---:|---:|")
    for task, block in per_task.items():
        for name, label in (("S_standard", "S"), ("Z_zero_error", "Z"),
                            ("CZ_complete_zero_error", "CZ")):
            for p in block["frontiers_by_eligibility"][name]:
                a(f"| `{TASK_LABEL.get(task, task)}` | {label} | `{p['run_id']}` | {p['product']} | "
                  f"{p['understanding']:.2f} | {f(p['wall_seconds'], 1)} | {f(p['peak_proxy_cny'], 4)} |")
    a("")
    a("### 7.1 CZ-tool0 诊断")
    a("")
    a("| 任务 | CZ 场次 | CZ-tool0 场次 | CZ 中因工具错误被排除的场次 |")
    a("|---|---:|---:|---|")
    for task, block in per_task.items():
        pools = block["pools"]
        cz = {p["run_id"] for p in block["frontiers_by_eligibility"]["CZ_complete_zero_error"]}
        t0 = {p["run_id"] for p in block["frontiers_by_eligibility"]["CZ_tool0_diagnostic"]}
        diff = sorted(cz - t0)
        a(f"| `{TASK_LABEL.get(task, task)}` | {pools['clean_zero_error']} | "
          f"{pools['clean_zero_error_tool0']} | {', '.join(diff) if diff else '—'} |")
    a("")
    a("> **CZ-tool0 是独立可靠性诊断，不替换 CZ**，也不用于否定竞争产品在原始前沿中的优势。")
    a("> 语义零错误与工具执行零错误是两件不同的事。")
    a("")
    a("## 8. 同视频异目标")
    a("")
    a("BM02-08 的 T09 与 T11 共用同一段 6.91 s 实拍视频。详见")
    a("`bm02/08/SAME_VIDEO_MULTI_GOAL_ANALYSIS.md`。要点：")
    a("")
    a("- 三个产品都在 T11 上改变了输出结构（从描述动作转为逐假设裁决）。")
    a("- T11 上 C 与 P1 新增了用空间遮挡关系反驳假设的论证；T09 没有。")
    a("- 但这种适配**没有转化为可测量的理解分差**，因为 T09 的冻结事实集已被全部满足。")
    a("- 不得以工具调用差异直接证明自主性或理解能力提升。")
    a("")
    a("## 9. 待仲裁与限制")
    a("")
    a("详见 `BENCHMARK_LIMITATIONS.md`。")
    (OUT / "BENCHMARK_OVERVIEW.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote BENCHMARK_OVERVIEW.md ({len(L)} lines)")


def limitations() -> None:
    agg, mat, diag = load()
    L, a = [], None
    a = L.append
    a("# BM02 · Benchmark 限制与待仲裁")
    a("")
    a("## 1. 统计")
    a("")
    a("- 每格 n = 3，**不构成统计证据**。不做显著性检验，不报 p 值，不给置信区间。")
    a("- 全部极端值保留，未删除，未因某轮不理想补跑。")
    a("")
    a("## 2. 覆盖")
    a(f"- 已覆盖视频类型：4 段（3 段受控合成 + 1 段公开真实拍摄）")
    a(f"- 视频时长跨度：6.91–240 秒（约 35×）")
    a("- **时长跨度不等于类型覆盖**：三个 M01 任务共用一段 24 秒视频，")
    a("  是一个视频类型、一个时长，不是三段独立能力覆盖。")
    a("- 真实拍摄素材只有 **1 段 6.91 秒**。这是一次真实素材的适配验证，不是真实素材分布。")
    a("- 尚未覆盖：关系演化、独立排除验证、运镜变化。")
    a("")
    a("## 3. 评分")
    a("")
    a("- 确定性匹配仅为**初评**，不视为语义真值。")
    a("- 规则在看过真实答案后修订过，相关输出标注为 post-hoc。")
    a("- 四个任务的逐项语义复核（T03、T08、T09、T11）均为**单评**，不是独立双评。")
    a("")
    a("### 3.1 本任务明确要求保留的历史口径")
    a("")
    a("| 项目 | 状态 |")
    a("|---|---|")
    a("| **T03 旧三事实评分** | 完整保留于 `bm02/02/evaluations/SCORES.json` |")
    a("| **T03 恢复后四事实评分** | 并列保存于 `SCORES_WITH_FOUR_FACT.json`，分母 4 |")
    a("| **T03 原始前沿 vs 修订前沿** | 前沿仍以初评（分母 3）为基准；修订结果并列呈现，不替换 |")
    a("| **T02 未解决的语义仲裁** | `T02_corner_indicator__C__R2` 的 HOLD 成因句为限定推断，已撤销；见 ADV 记录 |")
    a("| **T03 阴性证据充分性** | P2 三场 F03.3 因采样间隔 2–3 s 未获支持；该限制仍待独立复核 |")
    a("| **T08 原始 CZ 与 CZ-tool0** | CZ 6 场、CZ-tool0 3 场；差异来自工具错误，不替换 CZ |")
    a("| **无效尝试** | 2 次（BM02-01 runner_fault 1、BM02-02 model_failure 1），完整保留 |")
    a("| **缺失资源数据** | BM02-01 的 `T01_static_readout__P1__R1` 无进程监控采样，标 — |")
    a("")
    a("**不借本次更新重新评价旧任务。** 前 45 场的分数、分母与前端口径均未改动。")
    a("")
    a("## 4. 待仲裁")
    a("")
    a("- BM02-02 的图像覆盖仲裁已完成，且为**单评**。")
    a("- BM02-01 的两处 overclaim 标记已复核：一处撤销、一处去重；待仲裁项为 0。")
    a("- BM02-07 与 BM02-08 未发生新的仲裁；其逐项语义复核为单评。")
    a("- 一张窗口内图像只证明该事件存在视觉覆盖，不自动证明其他事实均有充分证据。")
    a("")
    a("## 5. 证据测量方法")
    a("")
    a("BM02-08 暴露了一个测量陷阱，如实记录：")
    a("")
    a("- 三个产品的交付格式不同：C 交付原始帧与拼图，P1 交付「拼图 + 缩放裁切」，")
    a("  P2 交付带黑边的预览帧。")
    a("- 用单一方法测量覆盖率会在某一产品上产生假象。第一次尝试用原始图像相关匹配，")
    a("  P1 因画幅被裁切与放大而全部匹配失败（相关上限 0.72），若不核查会误判 P1 未交付窗口内帧。")
    a("- 最终方案：C 与 P2 用逐帧匹配（相关 1.00），P1 用其工具声明的采样窗口，")
    a("  并在 `DELIVERED_COVERAGE.json` 中逐场标注使用了哪一种度量。")
    a("")
    a("**限制**：P1 的覆盖率来自其工具声明的窗口，不是对每张拼图逐格拆解后验证。")
    a("")
    a("## 6. 费用")
    a("")
    a(f"- 代理费用合计 CNY {agg['proxy_cny_total']:.6f}，按互斥 token 分项与固定单价计算。")
    a("- **实际支付费用 unknown**：未获取服务方账单。不得填零。")
    a("- 免费额度不意味着资源成本为零。")
    a("")
    a("## 7. 时间")
    a("")
    a("- 工具时间使用区间并集，不是累加求和。")
    a("- 全部 63 场时间分项闭合，无未闭合场次。")
    a("- 不可从原始事件恢复的指标标 `unavailable`。")
    a("")
    a("## 8. 曲线")
    a("")
    a("- AUBT/AUBC 仅在存在真实同期理解记录时计算。")
    a("- 仅终点回答的场次记 `unavailable`，不用最终答案或图片数量反推。")
    a("")
    a("## 9. 隔离")
    a("")
    a("- 预检断言的是**模型可见工具面**（初始 + 动态激活后），不等于操作系统沙箱认证。")
    a("- 未对产品内部子进程行为做动态安全审计。")
    a("- `DSH_HOME` 未完全隔离；session/storage/attachment 路径已重定向到本场目录。")
    a("")
    a("## 10. 纵向比较")
    a("")
    a("- 与 BM01 历史结果比较时，产品版本、动态披露、宿主环境、隔离条件、评价口径均已变化。")
    a("- **不得**把差异全部归因于 CP04 或产品升级。")
    a("")
    a("## 11. 结论边界")
    a("")
    a("- 63 场是**首个达到预定基础覆盖目标的 BM02 Preview**，不是完整 117 场基准，")
    a("  也不是完整交叉需求矩阵。")
    a("- **不得宣称已证明任一产品具有普遍视频理解优势。**")
    (OUT / "BENCHMARK_LIMITATIONS.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote BENCHMARK_LIMITATIONS.md ({len(L)} lines)")


def benchmark_md() -> None:
    agg, mat, diag = load()
    per_task = agg["per_task"]
    L, a = [], None
    a = L.append
    a("# VisuReach BM02 · Benchmark Preview")
    a("")
    a(f"> **{agg['formal_runs_total']} formal observations · 7 frozen tasks · 4 videos · "
      f"3 complete products · 3 independent rounds per cell.** A descriptive preview, not the "
      f"completed 117-run suite or proof of general video-understanding superiority.")
    a("")
    a("[Full research overview](BENCHMARK_OVERVIEW.md) · [Limitations](BENCHMARK_LIMITATIONS.md) · "
      "[Machine-readable aggregate](BENCHMARK_AGGREGATE_RESULTS.json) · "
      "[Diagnostic data](PARETO_DIAGNOSTICS.json)")
    a("")
    a("## Scope and protocol")
    a("")
    a("BM02 evaluates complete external visual-observation products used by an autonomous Agent, "
      "not standalone VLMs or isolated algorithms. The recorded observation model route is "
      "`deepseek-account/deepseek-flash`, max reasoning, 32,768 max tokens; sessions and product "
      "processes are isolated. Route configuration is not a signed backend model identity.")
    a("")
    a("| Product | ID | Frozen version |")
    a("|---|---|---|")
    a("| VisuReach + EvidenWeft + PrediLoom | C | CP04 (6466eebe / 323df669 / 9e212088) |")
    a("| dsh-video-storyboard | P1 | 0.8.3 (7fa3d7be) |")
    a("| Watch-skill | P2 | 1.4.3 (f1317c8f) |")
    a("")
    a("| Video | Duration | Origin | Tasks | Coverage |")
    a("|---|---:|---|---|---|")
    a("| M01 static board | 24 s | synthetic | T01, T02, T12 | Static readout, local sequence, open observation |")
    a("| M02 micro-transient | 30 s | synthetic | T03 | Sub-second event and motion distractor |")
    a("| M08 long monitor | 240 s | synthetic | T08 | Long-video localization and second-event exclusion |")
    a("| M09 real bottle flip | 6.91 s | **real CC BY-SA 4.0** | T09, T11 | Action order, unobservable phase, competing hypotheses |")
    a("")
    a("Three videos are controlled synthetic material; M09 is public real footage from Wikimedia "
      "Commons (LittleT889, CC BY-SA 4.0), SHA-256 recorded and hash-verified, not re-encoded. "
      "T09 and T11 share that one clip and differ only in observation goal. Duration span is "
      "6.91-240 s, but that is a range, not independent coverage: the three M01 tasks share one "
      "video, so they count as one video type.")
    a("")
    a("## Results")
    a("")
    a("![Task-local product Pareto frontiers](pareto_product.svg)")
    a("")
    a("Means use the restored four-fact semantic review for T03, the per-item review for T08, and "
      "the per-item review for T09/T11; archived evidence-strict scores elsewhere. Independent "
      "medians are descriptive summaries, not synthetic runs. CZ excludes unresolved claims and "
      "known semantic errors; tool errors are reported separately as CZ-tool0.")
    a("")
    a("| Task | Product | Mean U | CZ / 3 | CZ-tool0 / 3 | Wall median (s) | Proxy cost median (CNY) |")
    a("|---|---|---:|---:|---:|---:|---:|")
    for task, block in per_task.items():
        for prod in ("C", "P1", "P2"):
            row = block["by_product"].get(prod)
            if not row:
                continue
            a(f"| {TASK_LABEL.get(task, task).split()[0]} | {PRODUCT_NAME[prod]} | "
              f"{row['understanding_mean']:.3f} | {row['cz_runs']}/3 | {row['cz_tool0_runs']}/3 | "
              f"{f(row['wall_median_s'], 1)} | {f(row['cost_median_cny'], 4)} |")
    a("")
    a("### What this batch adds")
    a("")
    a("- **T09 is 9/9 at 3/3.** All three products got the action order, the hand-object relation "
      "and the final visible state right, and all declared the cropped base and out-of-frame apex "
      "as unknowable.")
    a("- **T11 is 6/9 at 3/3.** The three exceptions are all Watch-skill, and they fail differently: "
      "R1 received no frame inside the 1.40-1.70 s release window, R2 received one frame there and "
      "one inside the apex window, and R3 asserted the bottle was inverted at 3.4 s when "
      "label-orientation measurement shows it was already upright.")
    a("- **No run in the batch claimed to have seen the apex, the rotation count, or the bottom "
      "contact.** Every run declared at least one structural blind spot.")
    a("- **Same video, different goal:** both C and P1 changed output structure between T09 and "
      "T11, moving from describing the action to adjudicating each competing hypothesis and adding "
      "depth-order arguments. That adaptation did not produce a measurable understanding "
      "difference, because T09's frozen fact set was already fully satisfied.")
    a("")
    a("## Diagnostic frontiers")
    a("")
    a("![Diagnostic frontier panels](pareto_diagnostics.svg)")
    a("")
    a("Every panel is computed within a single task from real single-run data. A product's fastest "
      "round and cheapest round are separate runs and are never combined into one point. "
      "Engineering minimises three axes, so its panel is a 2D projection, not a complete dominance "
      "relation. Runs missing a metric are excluded from the panels that need it and are counted in "
      "`PARETO_DIAGNOSTICS.json`.")
    a("")
    a("## Reliability and integrity")
    a("")
    a("| Item | Value |")
    a("|---|---:|")
    a(f"| Formal observations | {agg['formal_runs_total']} |")
    a(f"| Invalidated attempts (retained) | {agg['invalidated_attempts_total']} |")
    a(f"| Total attempts | {agg['attempts_total']} |")
    a(f"| Proxy cost, CNY | {agg['proxy_cny_total']:.6f} |")
    a(f"| Actually billed | {agg['actual_billed_amount']} |")
    a("")
    a("An invalidated attempt is kept, attributed and counted in the attempt total. The provider "
      "invoice was not obtained, so the actually billed amount is unknown rather than zero.")
    a("")
    a("## Limits")
    a("")
    a("- n = 3 per cell; no significance claim is made and none should be inferred.")
    a("- One real clip of 6.91 s. Real-footage coverage is a single sample, not a distribution.")
    a("- Semantic review is single-reviewer, not an independent double review.")
    a("- T03's negative-evidence limitation (P2's sparse sampling for F03.3) is still awaiting "
      "independent review; both the original three-fact and restored four-fact results are "
      "preserved and the frontier still uses the original.")
    a("- CZ-tool0 is a reliability diagnostic only. It does not replace CZ and does not negate a "
      "competitor's legitimate advantage on the original front.")
    a("- This is a baseline-coverage preview, not the full 117-run matrix, and not evidence that "
      "any product has general video-understanding superiority.")
    (OUT / "BENCHMARK.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote BENCHMARK.md ({len(L)} lines)")


if __name__ == "__main__":
    overview()
    limitations()
    benchmark_md()
