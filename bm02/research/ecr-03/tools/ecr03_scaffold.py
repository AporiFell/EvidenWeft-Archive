"""ECR-03 scaffolding: frozen task extract, media copy, §6 protocol addendum.

Deterministic, no model calls. Writes only inside <local-path>
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path("<local-path>")
SRC_TASKS = Path("<local-path>")
SRC_MEDIA = Path("<local-path>")
SPEC = ROOT / "tools" / "recovered" / "ECR03_SPEC_VERBATIM.md"
MEDIA_SHA256 = "9468eefac873f6c065b57c3f61f3d62ee89e35581881eedafb00c15092d72789"

for sub in ("media", "protocols", "tools", "tests", "runs", "preflight", "evaluation", "logs"):
    (ROOT / sub).mkdir(parents=True, exist_ok=True)

# ---- frozen task extract (identical task text to BM02/ECR-01/ECR-02) --------
tasks = json.loads(SRC_TASKS.read_text(encoding="utf-8"))
(ROOT / "tools" / "ecr03_tasks.json").write_text(
    json.dumps(tasks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
)

# ---- media (third-party, not redistributed in the archive) ----------------
target = ROOT / "media" / "bm01_real_bottle_flip.webm"
if not target.exists():
    shutil.copy2(SRC_MEDIA, target)
digest = hashlib.sha256(target.read_bytes()).hexdigest()
assert digest == MEDIA_SHA256, f"media sha256 mismatch: {digest}"

# ---- §6 protocol addendum, copied verbatim from the recovered spec --------
lines = SPEC.read_text(encoding="utf-8").split("\n")
start = next(i for i, line in enumerate(lines) if line.startswith("你拥有外部原子命题存储工具"))
end = next(i for i, line in enumerate(lines) if line.startswith("B 组附加指令结束"))
body = "\n".join(lines[start:end]).rstrip() + "\n"
assert "claim_commit" in body and "命题复用规则" in body and "观察自主性" in body
addendum = ROOT / "protocols" / "condition_b_addendum.md"
addendum.write_text(body, encoding="utf-8", newline="\n")

manifest = {
    "task_id": tasks["tasks"][0]["task_id"],
    "task_prompt_sha256": hashlib.sha256(tasks["tasks"][0]["prompt"].encode()).hexdigest(),
    "common_answer_instruction_sha256": hashlib.sha256(tasks["common_answer_instruction"].encode()).hexdigest(),
    "media_path": str(target),
    "media_sha256": digest,
    "media_bytes": target.stat().st_size,
    "addendum_path": str(addendum),
    "addendum_bytes": addendum.stat().st_size,
    "addendum_sha256": hashlib.sha256(addendum.read_bytes()).hexdigest(),
    "spec_sha256": hashlib.sha256(SPEC.read_bytes()).hexdigest(),
}
(ROOT / "tools" / "ecr03_fixtures.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
)
print(json.dumps(manifest, ensure_ascii=False, indent=2))
