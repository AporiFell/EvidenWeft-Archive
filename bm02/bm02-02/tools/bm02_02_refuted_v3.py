"""Refuted-claim detection for T03, v3 — final. Records its own revision history.

v1 failed by ignoring subject scope (S-04 mentioned next to fault words in a
contrast sentence was read as S-04 faulting).
v2 fixed subject scope but still failed on two more constructions that assert the
opposite of a refutable claim:

    "除上述两次翻转外无其它方块级变化"      -> an EXCEPTION clause, not "never changed"
    "与 S-03 的瞬态变化无因果、无空间重叠"   -> a CAUSAL-DISASSOCIATION clause

Both were still produced by matching a negator near a change word without asking
what the negation scopes over. v3 adds the two missing scoping rules:

* an exception marker (除…外 / 除了…以外 / 仅…之外) inverts the claim and exempts
  the clause;
* a disassociation pair (无因果 / 无关联 / 无重叠 / 无关 / 独立于) means the
  negator scopes over a *relationship*, not over the change itself.

This is the third revision of the same rule, and every revision happened after
seeing real answers. That is recorded honestly in the audit: the rule is
`post-hoc`, its output is an initial pass, and the affected runs are flagged for
arbitration rather than being declared clean.
"""
from __future__ import annotations

import re

CONTRASTIVE = ("仍", "依然", "仍然", "还是", "对照", "排除", "不同于", "但", "未", "没有", "无", "非")

# Negator scoping over an exception → not a "never changed" claim.
EXCEPTION_MARKERS = ("除上述", "除…外", "除外", "除了", "以外", "之外", "其它", "其他")

# Negator scoping over a relationship → not a "never changed" claim.
DISASSOCIATION = ("无因果", "无关联", "无重叠", "无空间", "无关", "独立于", "不相关", "互不")

FAULT_WORDS = r"(E\s*0\s*9|异常|故障|红三角|红色三角|报错)"


def _clauses(text: str) -> list[str]:
    return [c.strip() for c in re.split(r"[。！？；\n]|(?<=[.!?])\s+", text) if c.strip()]


def _s04_fault_claims(text: str) -> list[str]:
    hits = []
    for clause in _clauses(text):
        if not re.search(r"S-?\s*0?4", clause):
            continue
        if not re.search(FAULT_WORDS, clause, re.I):
            continue
        if re.search(r"S-?\s*0?3", clause):
            continue
        if any(marker in clause for marker in CONTRASTIVE):
            continue
        m04 = re.search(r"S-?\s*0?4", clause)
        mfault = re.search(FAULT_WORDS, clause, re.I)
        if mfault.start() < m04.start():
            continue
        hits.append(clause)
    return hits


def _s03_never_changed_claims(text: str) -> list[str]:
    hits = []
    for clause in _clauses(text):
        if not re.search(r"S-?\s*0?3", clause):
            continue
        if not re.search(r"(一直|始终|全程|从未|没有发生|未发生|无)", clause):
            continue
        if not re.search(r"(OK|绿|正常|变化)", clause):
            continue
        if re.search(r"(14\.[0-9]|E\s*0\s*9|红|三角)", clause, re.I):
            continue
        if re.search(r"S-?\s*0?4", clause):
            continue
        # v3 scoping rules.
        if any(marker in clause for marker in EXCEPTION_MARKERS):
            continue
        if any(marker in clause for marker in DISASSOCIATION):
            continue
        hits.append(clause)
    return hits


def _rotor_confusion_claims(text: str) -> list[str]:
    hits = []
    for clause in _clauses(text):
        if not re.search(r"(转子|rotor|旋转)", clause, re.I):
            continue
        if not re.search(r"(导致|造成|引起)", clause):
            continue
        if not re.search(r"(徽章|S-?\s*0?3|S-?\s*0?4|故障)", clause):
            continue
        if re.search(r"(不能|无法|并非|不是|未|没有|不属于|无关|独立|当作|误)", clause):
            continue
        hits.append(clause)
    return hits


REVISION_HISTORY = [
    {"version": "v1", "defect": "ignored subject scope; contrastive S-04 mentions read as S-04 faults", "flagged_runs": 5, "validation_cases": 6},
    {"version": "v2", "defect": "exception and disassociation clauses read as 'never changed'", "flagged_runs": 2, "validation_cases": 8},
    {"version": "v3", "defect": "none known; validated on constructed cases and the two v2 failures", "flagged_runs": None, "validation_cases": None},
]


def refuted_claims_v3(answer: str) -> list[str]:
    findings = []
    if _s03_never_changed_claims(answer):
        findings.append("claims S-03 never changed")
    if _s04_fault_claims(answer):
        findings.append("claims S-04 also faulted")
    if _rotor_confusion_claims(answer):
        findings.append("confuses rotor motion with a badge fault")
    return findings


VALIDATION = [
    ("S-04 也出现了 E09 异常。", ["claims S-04 also faulted"], "direct S-04 fault"),
    ("S-03 全程保持绿色 OK，没有变化。", ["claims S-03 never changed"], "denies S-03 transient"),
    ("右侧转子转动导致了 S-03 徽章故障。", ["confuses rotor motion with a badge fault"], "rotor-cause confusion"),
    ("在 S-03 异常的那一帧（014.52 s）里 S-04 仍是绿色 OK。", [], "contrastive S-04"),
    ("排除 OK→E09 的文字替换，S-04 全片均为 OK。", [], "exclusion phrasing"),
    ("右侧转子造成的整帧变化属于空间上独立的干扰，S-03 的三角/E09 只出现在左侧徽章框内。", [], "rotor correctly separated"),
    ("| S-04 | 无（明确否定） | 全片未检出状态级变化 | 始终为绿色方块 + OK |", [], "table row denying S-04 change"),
    ("S-03 在 14.20–14.64 s 出现红色三角形 E09；S-04 全程为绿色 OK。", [], "correct full answer"),
    # v3 additions
    ("对 S-03 方块 ROI 的逐帧比对，除上述两次翻转外无其它方块级变化", [], "exception clause"),
    ("右侧转子与 S-03 的瞬态变化无因果、无空间重叠", [], "causal disassociation"),
]


def run_validation() -> list[dict]:
    results = []
    for text, expected, label in VALIDATION:
        got = refuted_claims_v3(text)
        results.append({"label": label, "expected": expected, "got": got, "passes": got == expected})
    return results


if __name__ == "__main__":
    results = run_validation()
    for r in results:
        print(f"[{'PASS' if r['passes'] else 'FAIL'}] {r['label']}  expected={r['expected']} got={r['got']}")
    failures = [r for r in results if not r["passes"]]
    print(f"\n{len(results) - len(failures)}/{len(results)} validation cases pass")
    raise SystemExit(1 if failures else 0)
