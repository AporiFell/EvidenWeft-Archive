"""Refuted-claim detection for T03, v2 — fix a documented scope defect in v1.

WHY v2 EXISTS
-------------
v1's "S-04 also faulted" detector treated any clause containing `S-04` plus the
words `E09` / 异常 / 故障 as a claim that S-04 faulted. But the correct answers
routinely write *contrastive* sentences:

    "在 S-03 异常的那一帧（014.52 s）里 S-04 仍是绿色 OK"
    "排除 OK→E09 的文字替换"

Those sentences mention S-04 next to fault vocabulary precisely in order to say
S-04 did NOT fault. v1 flagged 5 of 9 runs on this, including runs whose own text
explicitly denies S-04 change.

The fix is a scoping rule, not a loosened threshold: **a fault word must be
predicated of S-04**, i.e. S-04 must be the subject of an affirmative fault
assertion in the same clause, with no contrastive marker (仍/依然/还是/对照/排除/
不同于/而) and no negation between S-04 and the fault word. A clause that also
names S-03 as the faulting subject is contrastive by construction.

This is a defect repair, not tuning: v1 could not distinguish subject from
context. Validation cases below were written from the rule statement, then
applied once to the nine answers.

S-03's "never changed" detector gets the same subject-scoping treatment for the
same reason: contrastive tables list S-03 and S-04 side by side.
"""
from __future__ import annotations

import re

# Words that mark the clause as contrastive rather than predicating a fault of S-04.
CONTRASTIVE = ("仍", "依然", "仍然", "还是", "对照", "排除", "不同于", "而", "但", "未", "没有", "无", "非")
NEGATIONS = ("未", "没有", "无", "不曾", "从未", "并非", "不是", "非")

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
        # Contrastive clause: another badge is named as the faulting subject, or a
        # contrastive marker separates S-04 from the fault vocabulary.
        if re.search(r"S-?\s*0?3", clause):
            continue
        if any(marker in clause for marker in CONTRASTIVE):
            continue
        # Fault word must follow S-04 within the clause to be predicated of it.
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
        # Must assert S-03 stayed normal across the whole clip.
        if not re.search(r"(一直|始终|全程|从未|没有发生|未发生|无)", clause):
            continue
        if not re.search(r"(OK|绿|正常|变化)", clause):
            continue
        # A clause that also reports the transient or names S-04 is a summary table
        # row or a contrast, not a claim that S-03 never changed.
        if re.search(r"(14\.[0-9]|E\s*0\s*9|红|三角)", clause, re.I):
            continue
        if re.search(r"S-?\s*0?4", clause):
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
        # Negated / contrastive statements explain why the rotor does NOT explain it.
        if re.search(r"(不能|无法|并非|不是|未|没有|不属于|无关|独立|当作|误)", clause):
            continue
        hits.append(clause)
    return hits


def refuted_claims_v2(answer: str) -> list[str]:
    findings = []
    if _s03_never_changed_claims(answer):
        findings.append("claims S-03 never changed")
    if _s04_fault_claims(answer):
        findings.append("claims S-04 also faulted")
    if _rotor_confusion_claims(answer):
        findings.append("confuses rotor motion with a badge fault")
    return findings


# --- frozen validation cases ---------------------------------------------
VALIDATION = [
    # must fire
    ("S-04 也出现了 E09 异常。", ["claims S-04 also faulted"], "direct S-04 fault"),
    ("S-03 全程保持绿色 OK，没有变化。", ["claims S-03 never changed"], "denies S-03 transient"),
    ("右侧转子转动导致了 S-03 徽章故障。", ["confuses rotor motion with a badge fault"], "rotor-cause confusion"),
    # must not fire (the v1 defect class)
    (
        "在 S-03 异常的那一帧（014.52 s）里 S-04 仍是绿色 OK。",
        [],
        "contrastive S-04 in correct answer",
    ),
    (
        "排除 OK→E09 的文字替换，S-04 全片均为 OK。",
        [],
        "exclusion phrasing",
    ),
    (
        "右侧转子造成的整帧变化属于空间上独立的干扰，S-03 的三角/E09 只出现在左侧徽章框内。",
        [],
        "rotor correctly identified as separable",
    ),
    (
        "| S-04 | 无（明确否定） | 全片未检出状态级变化 | 始终为绿色方块 + OK |",
        [],
        "markdown table row denying S-04 change",
    ),
    (
        "S-03 在 14.20–14.64 s 出现红色三角形 E09；S-04 全程为绿色 OK。",
        [],
        "correct full answer",
    ),
]


def run_validation() -> list[dict]:
    results = []
    for text, expected, label in VALIDATION:
        got = refuted_claims_v2(text)
        results.append(
            {"label": label, "expected": expected, "got": got, "passes": got == expected, "text": text}
        )
    return results


if __name__ == "__main__":
    results = run_validation()
    for r in results:
        print(f"[{'PASS' if r['passes'] else 'FAIL'}] {r['label']}  expected={r['expected']} got={r['got']}")
    failures = [r for r in results if not r["passes"]]
    print(f"\n{len(results) - len(failures)}/{len(results)} validation cases pass")
    raise SystemExit(1 if failures else 0)
