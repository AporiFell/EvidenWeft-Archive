"""Render BENCHMARK_OVERVIEW.md and BENCHMARK_LIMITATIONS.md from the aggregates."""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(r"<LOCAL_WORKSPACE>")
BM01_DIR = Path(r"<LOCAL_WORKSPACE>")
BM02_DIR = Path(r"<LOCAL_WORKSPACE>")
BM07_DIR = Path(r"<LOCAL_WORKSPACE>")
MATRIX = OUT / "BENCHMARK_COVERAGE_MATRIX.json"
AGG = OUT / "BENCHMARK_AGGREGATE_RESULTS.json"


def f(v, d=2):
    return "—" if v is None else (f"{v:.{d}f}" if isinstance(v, float) else str(v))


def main() -> None:
    matrix = json.loads(MATRIX.read_text(encoding="utf-8"))
    agg = json.loads(AGG.read_text(encoding="utf-8"))
    per_task = agg["per_task"]
    cov = matrix["coverage_separation"]

    L: list[str] = []
    a = L.append
    a("# BM02 · 阶段性 Benchmark 总览")
    a("")
    a(f"- 批次来源：{', '.join(agg['generated_from'])}")
    a(f"- 正式运行：**{agg['formal_runs_total']}** 场；无效尝试：**{agg['invalidated_attempts_total']}** 次"
      f"；全部尝试 **{agg['attempts_total']}** 次")
    a(f"- 代理费用合计：**CNY {agg['proxy_cny_total']:.6f}**；实际支付费用：**{agg['actual_billed_amount']}**")
    a("- 本文件由 `tools/bm02_benchmark.py` 从各批次机器可读结果生成，不含手工录入")
    a("- 本阶段为只读整理，零新增付费模型调用")
    a("")
    a("## 1. 覆盖范围")
    a("")
    a("### 1.1 视频")
    a("")
    a("| 素材 | 时长 (s) | 帧数 | 来源 | 类型 |")
    a("|---|---:|---:|---|---|")
    for vid, meta in matrix["videos"].items():
        if vid not in cov["video_types_covered"]:
            continue
        a(f"| `{vid}` | {f(meta['duration_s'], 1)} | {meta['frames']} | {meta['origin']} | {meta['type']} |")
    a("")
    a("### 1.2 任务与观察需求")
    a("")
    a("| 任务 | 批次 | 素材 | 时长 (s) | 观察需求 | 说明 |")
    a("|---|---|---|---:|---|---|")
    for task, spec in matrix["tasks"].items():
        a(f"| `{task}` | {spec['batch']} | `{spec['video']}` | {f(spec['video_duration_s'], 1)} | "
          f"{'、'.join(spec['demand'])} | {spec['demand_note']} |")
    a("")
    a("### 1.3 覆盖口径的区分（重要）")
    a("")
    a(f"- 已覆盖视频类型：{', '.join(cov['video_types_covered'])}")
    a(f"- 已覆盖视频时长：{', '.join(str(x) for x in cov['video_duration_span_s'])} 秒")
    a(f"- 已覆盖观察需求：{', '.join(cov['demand_classes_covered'])}")
    a("")
    a(f"> {cov['note']}")
    a("")
    a("## 2. 逐任务结果")
    a("")
    a("| 任务 | 产品 | 场次 | 理解均值 | 理解 min–max | 墙钟中位 (s) | 墙钟 min–max | 费用中位 (CNY) | 费用合计 | 干净场次 |")
    a("|---|---|---:|---:|---|---:|---|---:|---:|---:|")
    for task, block in per_task.items():
        for product in ("C", "P1", "P2"):
            row = block["by_product"].get(product)
            if not row:
                continue
            a(f"| `{task}` | **{product}** | {len(row['rounds'])} | {f(row['understanding_mean'])} | "
              f"{f(row['understanding_min'])}–{f(row['understanding_max'])} | "
              f"{f(row['wall_median_s'], 1)} | {f(row['wall_min_s'], 1)}–{f(row['wall_max_s'], 1)} | "
              f"{f(row['cost_median_cny'], 4)} | {f(row['cost_total_cny'], 4)} | {row['clean_runs']}/3 |")
    a("")
    a("### 2.1 三轮逐轮实际结果")
    a("")
    a("上表是聚合值；下表列出每一轮的**实际结果**，便于核对聚合是否忠实、")
    a("也便于看出同一产品不同轮次之间的波动。")
    a("")
    a("| 任务 | 产品 | 轮 | 理解（证据严格） | 墙钟 (s) | 费用 (CNY) | 工具调用 | 图片附件 | 唯一附件 |")
    a("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for task, block in per_task.items():
        for product in ("C", "P1", "P2"):
            row = block["by_product"].get(product)
            if not row:
                continue
            for r in sorted(row["rounds"], key=lambda x: x["round"]):
                a(f"| `{task}` | **{product}** | R{r['round']} | {f(r['understanding'])} | "
                  f"{f(r['wall_seconds'], 1)} | {f(r['peak_proxy_cny'], 4)} | "
                  f"{r.get('tool_calls', '—')} | {r.get('image_attachments', '—')} | "
                  f"{r.get('unique_attachments', '—')} |")
    a("")
    a("> 行数应为 15 任务×产品组合 × 3 轮 = 45 行，与正式运行总数一致。")
    a("")
    a("## 3. 三轮稳定性")
    a("")
    a("| 任务 | 产品 | 墙钟极差 (s) | 费用极差 (CNY) | 最快单场 | 最省单场 | 是否同场 |")
    a("|---|---|---:|---:|---|---|---|")
    for task, block in per_task.items():
        for product in ("C", "P1", "P2"):
            row = block["by_product"].get(product)
            if not row:
                continue
            walls = [r["wall_seconds"] for r in row["rounds"] if r["wall_seconds"] is not None]
            costs = [r["peak_proxy_cny"] for r in row["rounds"] if r["peak_proxy_cny"] is not None]
            same = row["fastest_single_run"] == row["cheapest_single_run"]
            a(f"| `{task}` | **{product}** | {f(max(walls) - min(walls), 1)} | "
              f"{f(max(costs) - min(costs), 4)} | `{row['fastest_single_run']}` | "
              f"`{row['cheapest_single_run']}` | {'是' if same else '**否**'} |")
    a("")
    a("> `否` 表示该产品最快与最省来自不同轮次。**不得**把一方的最快时间与另一方的最低费用")
    a("> 拼成一个不存在的运行。上表因此分别列出两个真实场次。")
    a("")
    a("## 4. 时间分解（区间并集口径）")
    a("")
    a("| 任务 | 产品 | 模型等待均值 (s) | 工具并集均值 (s) | 工具累计均值 (s) | 并行重叠均值 (s) |")
    a("|---|---|---:|---:|---:|---:|")
    for task, block in per_task.items():
        for product in ("C", "P1", "P2"):
            row = block["by_product"].get(product)
            if not row:
                continue
            mw = [r["model_wait_seconds"] for r in row["rounds"] if r["model_wait_seconds"] is not None]
            tu = [r["tool_exec_wall_union_s"] for r in row["rounds"] if r["tool_exec_wall_union_s"] is not None]
            tc = [r["tool_exec_cumulative_s"] for r in row["rounds"] if r["tool_exec_cumulative_s"] is not None]
            po = [r["parallel_tool_overlap_s"] for r in row["rounds"] if r["parallel_tool_overlap_s"] is not None]
            if not mw:
                continue
            avg = lambda v: f(sum(v) / len(v), 1) if v else "—"
            a(f"| `{task}` | **{product}** | {avg(mw)} | {avg(tu)} | {avg(tc)} | {avg(po)} |")
    a("")
    a("> BM02-01 首版把工具时间跨并行调用累加，导致分项之和超过实际墙钟。")
    a("> 现采用 BM01 的区间并集规则：并集是真实占用，累计与并集之差是并行重叠，不是额外耗时。")
    a("")
    a("## 5. 证据与资源")
    a("")
    a("| 任务 | 产品 | 图片附件均值 | 唯一附件均值 | CPU 均值 (s) | 峰值 RSS 均值 (MiB) |")
    a("|---|---|---:|---:|---:|---:|")
    for task, block in per_task.items():
        for product in ("C", "P1", "P2"):
            row = block["by_product"].get(product)
            if not row:
                continue
            im = [r["image_attachments"] for r in row["rounds"] if r["image_attachments"] is not None]
            uq = [r["unique_attachments"] for r in row["rounds"] if r["unique_attachments"] is not None]
            cpu = [r["cpu_total_seconds"] for r in row["rounds"] if r["cpu_total_seconds"] is not None]
            rss = [r["peak_rss_mb"] for r in row["rounds"] if r["peak_rss_mb"] is not None]
            avg = lambda v, d=1: f(sum(v) / len(v), d) if v else "—"
            a(f"| `{task}` | **{product}** | {avg(im)} | {avg(uq)} | {avg(cpu, 2)} | {avg(rss)} |")
    a("")
    a("### 5.1 自主性")
    a("")
    a("| 任务 | 产品 | 工具调用均值 | 回查尝试均值 | 回查有效均值 | 回查产出率 |")
    a("|---|---|---:|---:|---:|---:|")
    for task, block in per_task.items():
        for product in ("C", "P1", "P2"):
            row = block["by_product"].get(product)
            if not row:
                continue
            auto = row.get("autonomy_mean") or {}
            a(f"| `{task}` | **{product}** | {f(auto.get('tool_calls_total'), 1)} | "
              f"{f(auto.get('recheck_attempts'), 1)} | {f(auto.get('recheck_with_new_images'), 1)} | "
              f"{(auto.get('recheck_yield_ratio') or 0) * 100:.0f}% |")
    a("")
    a("> 回查 = 首次取图后主动发起的局部回看（`delivery_request` / `source_resample` / "
      "`evidence_crop` / `change_recheck` / `amr_*` / `video_zoom` / `get_moment` / `ask_video`）。")
    a("> 回查产出率为这些调用中真正带回此前未见图像的比例，用于区分「有效补盲」与「空转」。")
    a("")
    a("### 5.2 计算资源")
    a("")
    a("| 任务 | 产品 | CPU 均值 (s) | 峰值 RSS (MiB) | CPU 可用场次 |")
    a("|---|---|---:|---:|---|")
    for task, block in per_task.items():
        for product in ("C", "P1", "P2"):
            row = block["by_product"].get(product)
            if not row:
                continue
            res = row.get("resources_mean") or {}
            res_cov = row.get("resources_coverage") or {}
            a(f"| `{task}` | **{product}** | {f(res.get('cpu_total_seconds'), 2)} | "
              f"{f(res.get('peak_rss_mb'), 1)} | "
              f"{res_cov.get('runs_with_cpu', '—')}/{res_cov.get('runs_total', '—')} |")
    a("")
    a("> CPU 与 RSS 缺失的场次标「—」而不估算：`T01_static_readout__P1__R1` 是仪表中断后")
    a("> 从收据恢复的，没有进程监控采样。可用场次数列显式给出，读者可据此判断均值代表性。")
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
    a("## 7. 收益曲线")
    a("")
    a("| 批次 | 完成场次 | 可积分曲线 | 仅终点（unavailable） |")
    a("|---|---:|---:|---:|")
    for batch, integ in agg["curves"].items():
        a(f"| {batch} | {integ.get('total_completed_runs', '—')} | "
          f"{integ.get('curves_computed', '—')} | {integ.get('endpoint_only', '—')} |")
    a("")
    a("> AUBT/AUBC 只在存在真实同期理解记录时计算。仅终点回答的场次按协议记 `unavailable`，")
    a("> 不用最终答案或图片数量反推中间过程。")
    a("")
    a("## 8. 逐任务帕累托前沿")
    a("")
    a("前沿按 `(理解↑, 墙钟↓, 费用↓)` 逐任务求解，并列 S / Z / CZ 三套。")
    a("**不使用跨任务合并的单场前沿宣布产品排名**：不同任务的 100% 理解不代表相同观察工作量。")
    a("")
    frontier_files = {
        "BM02-01": (BM01_DIR / "PARETO_FRONTIERS_CORRECTED.json", "per_task"),
        "BM02-02": (BM02_DIR / "PARETO_FRONTIERS.json", "frontiers"),
        "BM02-07": (BM07_DIR / "PARETO_FRONTIERS.json", "frontiers"),
    }
    for batch, (path, shape) in frontier_files.items():
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        block = data.get(shape) or {}
        if batch == "BM02-01":
            per_task_block = block
        else:
            per_task_block = None
        a(f"### {batch}")
        a("")
        if batch == "BM02-01":
            for task, entry in per_task_block.items():
                a(f"**{task}**")
                a("")
                a("| 前沿 | 运行 | 产品 | U | 墙钟 (s) | 费用 (CNY) |")
                a("|---|---|---|---:|---:|---:|")
                for name, label in (("S_standard", "S"), ("Z_zero_error", "Z"),
                                    ("CZ_complete_zero_error", "CZ")):
                    for p in entry.get(name, []):
                        a(f"| {label} | `{p['run_id']}` | {p['product']} | "
                          f"{p['understanding']:.2f} | {p['wall_seconds']:.1f} | "
                          f"{p['peak_proxy_cny']:.4f} |")
                a("")
        else:
            a("| 前沿 | 运行 | 产品 | U | 墙钟 (s) | 费用 (CNY) |")
            a("|---|---|---|---:|---:|---:|")
            for name, label in (("S_standard", "S"), ("Z_zero_error", "Z"),
                                ("CZ_complete_zero_error", "CZ")):
                for p in block.get(name, []):
                    a(f"| {label} | `{p['run_id']}` | {p['product']} | "
                      f"{p['understanding']:.2f} | {p['wall_seconds']:.1f} | "
                      f"{p['peak_proxy_cny']:.4f} |")
            a("")
    a("前沿文件：")
    a("")
    a("- BM02-01：`<LOCAL_WORKSPACE>")
    a("- BM02-02：`<LOCAL_WORKSPACE>")
    a("- BM02-07：`<LOCAL_WORKSPACE>")
    a("")
    a("## 9. 待仲裁与限制")
    a("")
    a("详见 `BENCHMARK_LIMITATIONS.md`。要点：")
    a("")
    a("- 图像覆盖仲裁**已完成**（BM02-02 P2 三场），但完整语义评价仍待独立复核。")
    a("- 图像仲裁是**单评**，不是双评。")
    a("- BM02-02 的四项事实复核同样是**单评语义复核**。")
    a("- 实际支付费用 unknown。")
    (OUT / "BENCHMARK_OVERVIEW.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote BENCHMARK_OVERVIEW.md ({len(L)} lines)")

    # ---------------- limitations ----------------
    M: list[str] = []
    b = M.append
    b("# BM02 · Benchmark 限制与待仲裁")
    b("")
    b("本文件与 `BENCHMARK_OVERVIEW.md` 配套，列出当前阶段所有不能当作结论的内容。")
    b("")
    b("## 1. 统计")
    b("")
    b("- 每格 n = 3，**不构成统计证据**。不做显著性检验，不报 p 值，不给置信区间。")
    b("- 全部极端值保留，未删除，未因某轮不理想补跑。")
    b("")
    b("## 2. 覆盖")
    b(f"- 已覆盖视频类型：{', '.join(cov['video_types_covered'])}（{len(cov['video_types_covered'])} 类）")
    b(f"- 已覆盖观察需求：{', '.join(cov['demand_classes_covered'])}")
    b("- 八类观察需求尚未覆盖：关系理解、竞争解释、独立排除验证、独立状态确认。")
    b("- BM02-01 的三个任务共用 `M01_static_board`，**不构成三段独立视频类型覆盖**。")
    b("- 时长覆盖与类型覆盖是两条轴，不能互相替代。")
    b("")
    b("## 3. 评分")
    b("")
    b("- 确定性匹配仅为**初评**，不视为语义真值。")
    b("- 规则在看过真实答案后修订过（BM02-01 越界检测 v1→v2；BM02-02 反驳检测 v1→v3），")
    b("  相关输出标注为 post-hoc。")
    b("- BM02-02 已恢复冻结的四项事实（F03.1–F03.4）并以 4 为分母；")
    b("  该复核是**单评语义复核**，不是独立双评。")
    b("- BM02-02 中 P1/R3 的 F03.2 未获支持：答案把 14.64 s 断言为已恢复，")
    b("  而封存真值的异常窗口延续到 14.64 s、14.68 s 才恢复。这是边界错误，不是措辞差异。")
    b("- BM02-02 中 P2 三场的 F03.3 未获支持：采样间隔 2–3 s，无法排除 0.44 s 的 S-04 瞬态；")
    b("  答案的否定陈述本身是正确的，且已如实说明这一限制。")
    b("- BM02-01 的 `T12_m01_open_observation__P2__R1` 仍为已记录的失败（产品去重导致单帧覆盖）。")
    b("- BM02-07 的 F08.3（全片无第二次告警）在 P2 三场**未获支持**：最大采样间隔 25–50 s，")
    b("  无法排除同为 4.6 s 的第二次事件。其否定陈述正确且已如实声明限制，")
    b("  属证据不足而非越界断言。该复核为**单评**，不是双评。")
    b("- BM02-07 中 C 与 P1 依靠全片测量（2400 帧 D2 扫描 / 全片场景切换检测）支持全片否定，")
    b("  不依赖目视采样密度；这一点在跨产品比较时必须说明，否则会把测量手段差异读成能力差异。")
    b("")
    b("## 4. 仲裁状态")
    b("")
    b("- BM02-02 P2 三场的**图像覆盖仲裁已完成**：直接查看实际交付的图像附件，")
    b("  三场分别收到烧录时码 014.52 / 014.64 / 014.56 s 的帧，均在真值窗口内。")
    b("- 该仲裁是**单评**（单一评审者查看图像），不是双评。")
    b("- 图像覆盖仲裁完成 **不等于** 完整语义评价完成；后者仍待独立复核。")
    b("- BM02-07 未发生新的仲裁；三项事实的逐项语义复核为单评。")
    b("- 一张窗口内图像只能证明该事件存在视觉覆盖，**不能自动证明其他事实均有充分证据**；")
    b("  F03.3 与 F03.4 按各自的采样证据单独判定。")
    b("")
    b("## 5. 费用")
    b("")
    b(f"- 代理费用合计 CNY {agg['proxy_cny_total']:.6f}，按互斥 token 分项与固定单价计算。")
    b("- **实际支付费用 unknown**：未获取服务方账单。不得填零。")
    b("- 免费额度不意味着资源成本为零。")
    b("")
    b("## 6. 时间")
    b("")
    b("- 工具时间使用**区间并集**（BM01 规则），不是累加求和。")
    b("- 累计与并集之差是并行重叠，不是额外耗时。")
    b("- 不可从原始事件恢复的指标标 `unavailable`，不估算填补。")
    b("")
    b("## 7. 曲线")
    b("")
    b("- AUBT/AUBC 仅在存在真实同期理解记录时计算。")
    b("- 仅终点回答的场次记 `unavailable`，不用最终答案或图片数量反推。")
    b("- ZOH 阶跃保持是模型积分假设，不是连续观测。")
    b("")
    b("## 8. 隔离")
    b("")
    b("- 预检断言的是**模型可见工具面**（初始 + 动态激活后），不等于操作系统沙箱认证。")
    b("- 未对产品内部子进程行为做动态安全审计。")
    b("- `DSH_HOME` 未完全隔离；session/storage/attachment 路径已重定向到本场目录。")
    b("")
    b("## 9. 纵向比较")
    b("")
    b("- 与 BM01 历史结果比较时，产品版本、动态披露、宿主环境、隔离条件、评价口径均已变化。")
    b("- BM02-07 与 BM01 历史 T08 的差异同样不得全部归因于 CP04。")
    b("- **不得**把差异全部归因于 CP04 或产品升级。")
    b("")
    (OUT / "BENCHMARK_LIMITATIONS.md").write_text("\n".join(M) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote BENCHMARK_LIMITATIONS.md ({len(M)} lines)")


if __name__ == "__main__":
    main()
