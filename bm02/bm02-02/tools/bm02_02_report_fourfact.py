"""Render the restored four-fact evaluation into the BM02-02 report set.

Appends a section to REPEATED_TRIAL_ANALYSIS.md and EXPERIMENT_RESULTS.md without
rewriting the original initial-score content. The generator is the source of
truth so the section survives regeneration.
"""
from __future__ import annotations

from pathlib import Path

REPORT = Path(r"<LOCAL_WORKSPACE>")
MERGED = Path(r"<LOCAL_WORKSPACE>")

ANCHOR_ANALYSIS = '''    b("## 8. 限制")'''
NEW_ANALYSIS = '''    b("## 8. 恢复冻结四项事实后的复核（F03.1–F03.4）")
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
            i = row["initial_three_fact"]["supported_fact_coverage"]
            r = row["restored_four_fact"]["supported_fact_coverage"]
            un = ", ".join(row["restored_four_fact"]["unsupported_facts"]) or "—"
            b(f"| `{row['run_id']}` | {i:.2f} | {r:.2f} | {row['coverage_delta']:+.2f} | {un} |")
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
    b("## 9. 限制")'''

ANCHOR_RESULTS = '''    a("## 7. 统计口径声明")'''
NEW_RESULTS = '''    a("## 7. 恢复冻结四项事实（F03.1–F03.4）")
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
            i = row["initial_three_fact"]["supported_fact_coverage"]
            r = row["restored_four_fact"]["supported_fact_coverage"]
            un = ", ".join(row["restored_four_fact"]["unsupported_facts"]) or "—"
            a(f"| `{row['run_id']}` | {i:.2f} | {r:.2f} | {un} |")
        a("")
        a("初始评分完整保留于 `evaluation/SCORES.json`；")
        a("并列结果见 `evaluation/SCORES_WITH_FOUR_FACT.json`；")
        a("逐项理由见 `evaluation/FOUR_FACT_REVIEW.json`。")
        a("帕累托前沿仍以初评为基准。该复核为**单评**，不是双评。")
        a("")
    a("## 8. 统计口径声明")'''


def main() -> None:
    s = REPORT.read_text(encoding="utf-8")
    for old, new, label in ((ANCHOR_ANALYSIS, NEW_ANALYSIS, "analysis"),
                            (ANCHOR_RESULTS, NEW_RESULTS, "results")):
        if old not in s:
            raise SystemExit(f"ABORT: {label} anchor not found")
    s = s.replace(ANCHOR_ANALYSIS, NEW_ANALYSIS, 1)
    s = s.replace(ANCHOR_RESULTS, NEW_RESULTS, 1)
    REPORT.write_text(s, encoding="utf-8", newline="\n")
    print("report generator extended with four-fact section")


if __name__ == "__main__":
    main()
