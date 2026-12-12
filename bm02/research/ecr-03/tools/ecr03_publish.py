"""Build the ECR-03 archive payload with fail-closed sanitisation.

Output:
  publish/ecr-03/                        -> bm02/research/ecr-03/ in the archive repo
  publish/dsh-visureach-ecr-03/          -> experiments/ecr-03-atomic-claim-store/ in the product repo

Sanitisation is structural, not blacklist-by-known-value:
  * JSON is parsed first, identifier keys are removed, then every remaining string is
    scrubbed; prose is scrubbed with the same generic patterns;
  * every Windows/absolute path shape is replaced, not a list of known paths;
  * product-generated UUID ids (derived/pack) are replaced by deterministic short hashes;
  * session ids are replaced by stable labels everywhere (including file names);
  * after writing, the whole payload is rescanned for paths, UUIDs, session ids, provider
    keys and binary media; any hit aborts publication.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

ROOT = Path("<local-path>")
OUT = ROOT / "publish"
ARCHIVE = OUT / "ecr-03"
PRODUCT = OUT / "dsh-visureach-ecr-03"

ID_KEYS = {
    "session_id", "sessionId", "session", "account_id", "accountId", "userId", "user_id",
    "call_id", "callId", "message_id", "messageId", "request_id", "requestId",
    "provider_request_id", "journal_id", "journal_seq", "seq", "id",
}

PATH_PATTERNS = [
    re.compile(r"file:///[A-Za-z]:[^\s\"'<>|]*"),
    re.compile(r"\b[A-Za-z]:\\{1,6}[^\s\"'<>|,;)\]]*"),
    re.compile(r"\b[A-Za-z]:/[^\s\"'<>|,;)\]]*"),
    re.compile(r"\\\\[A-Za-z0-9_.-]+\\[^\s\"'<>|]*"),
]
UUID_RE = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
DERIVED_RE = re.compile(r"\b(derived|pack)-([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})")
SECRET_RE = re.compile(r"\bsk-[A-Za-z0-9_-]{16,}")

SESSION_LABELS: dict[str, str] = {}


def register_session(session_id: str, label: str) -> None:
    if session_id and session_id not in SESSION_LABELS:
        SESSION_LABELS[session_id] = label


def collect_sessions() -> None:
    for condition in ("A", "B"):
        dispatch = ROOT / "runs" / f"T09_real_bottle_flip__{condition}__R1" / "dispatch.json"
        if dispatch.exists():
            data = json.loads(dispatch.read_text(encoding="utf-8"))
            register_session(data.get("session_id"), f"sess-run-{condition}")
            store = ROOT / "runs" / f"T09_real_bottle_flip__{condition}__R1" / "claim-store"
            if store.exists():
                for path in store.glob("claims-*.jsonl"):
                    register_session(path.name[len("claims-"):-len(".jsonl")], f"sess-run-{condition}")
    preflight = ROOT / "preflight" / "ENGINEERING_PREFLIGHT.json"
    if preflight.exists():
        data = json.loads(preflight.read_text(encoding="utf-8"))
        for condition in ("A", "B"):
            register_session(
                data["conditions"][condition].get("session_key"), f"sess-pf-{condition}"
            )


def scrub_text(text: str) -> str:
    for pattern in PATH_PATTERNS:
        text = pattern.sub("<local-path>", text)
    text = DERIVED_RE.sub(lambda m: f"{m.group(1)}-" + hashlib.sha256(m.group(2).encode()).hexdigest()[:12], text)
    for session_id, label in SESSION_LABELS.items():
        text = text.replace(session_id, label)
    text = SECRET_RE.sub("<redacted-key>", text)
    return text


def scrub_obj(node):
    if isinstance(node, dict):
        return {key: scrub_obj(value) for key, value in node.items() if key not in ID_KEYS}
    if isinstance(node, list):
        return [scrub_obj(item) for item in node]
    if isinstance(node, str):
        return scrub_text(node)
    return node


def write_json(source: Path, target: Path) -> None:
    data = json.loads(source.read_text(encoding="utf-8"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(scrub_obj(data), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )


def write_text(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(scrub_text(source.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")


def write_claim_journal(source: Path, target: Path) -> None:
    """Scrub a claim-store JSONL journal row by row."""
    target.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for line in source.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rows.append(json.dumps(scrub_obj(json.loads(line)), ensure_ascii=False))
    target.write_text(("\n".join(rows) + "\n") if rows else "", encoding="utf-8", newline="\n")


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    ARCHIVE.mkdir(parents=True)
    PRODUCT.mkdir(parents=True)
    collect_sessions()

    top_level_json = [
        "EXPERIMENT_LOCK.json", "CLAIM_LEDGER.json", "CLAIM_QUERY_TRACE.json",
        "CLAIM_DEPENDENCIES.json", "ATOMICITY_EVALUATION.json", "SEMANTIC_EVALUATION.json",
        "REASONING_TRACE_MANIFEST.json", "PERFORMANCE_BREAKDOWN.json", "RESEARCH_STATE.json",
        "RUN_INDEX.json",
    ]
    top_level_md = ["DESIGN.md", "TOOL_CONTRACT.md", "ENGINEERING_PREFLIGHT.md", "EXPERIMENT_RESULTS.md", "REUSE_ANALYSIS.md"]
    for name in top_level_json:
        source = ROOT / name
        if source.exists():
            write_json(source, ARCHIVE / name)
    for name in top_level_md:
        write_text(ROOT / name, ARCHIVE / name)

    write_json(ROOT / "preflight" / "ENGINEERING_PREFLIGHT.json", ARCHIVE / "preflight" / "ENGINEERING_PREFLIGHT.json")
    write_json(ROOT / "tests" / "store_tests_report.json", ARCHIVE / "tests" / "store_tests_report.json")
    write_text(ROOT / "protocols" / "condition_b_addendum.md", ARCHIVE / "protocols" / "condition_b_addendum.md")
    write_json(ROOT / "tools" / "ecr03_tasks.json", ARCHIVE / "tools" / "ecr03_tasks.json")
    write_json(ROOT / "tools" / "ecr03_fixtures.json", ARCHIVE / "tools" / "ecr03_fixtures.json")

    for name in (
        "claim_store.mjs", "evidence_registry.mjs", "claim_tools.mjs", "README.md",
    ):
        source = ROOT / "claimstore" / name
        if source.exists():
            write_text(source, ARCHIVE / "claimstore" / name)

    tool_files = [
        "ecr03_profile.py", "ecr03_runner.py", "ecr03_preflight_probe.mjs",
        "ecr03_store_tests.mjs", "ecr03_extract.py", "ecr03_build_claims.py",
        "ecr03_build_perf.py", "ecr03_review.py", "ecr03_review_sheet.py",
        "ecr03_extract_frames.py", "ecr03_scaffold.py", "ecr03_lock.py",
        "ecr03_state.py", "ecr03_preflight_doc.py", "ecr03_publish.py",
    ]
    for name in tool_files:
        source = ROOT / "tools" / name
        if source.exists():
            write_text(source, ARCHIVE / "tools" / name)

    evaluation_text = ["ANSWER_A.md", "ANSWER_B.md", "REVIEW_SHEET.md"]
    evaluation_json = ["EXTRACT.json", "REVIEW.json"]
    for name in evaluation_json:
        write_json(ROOT / "evaluation" / name, ARCHIVE / "evaluation" / name)
    for name in evaluation_text:
        source = ROOT / "evaluation" / name
        if source.exists():
            write_text(source, ARCHIVE / "evaluation" / name)

    # raw run receipts, result and dispatch, per run
    for condition in ("A", "B"):
        run_id = f"T09_real_bottle_flip__{condition}__R1"
        run_dir = ROOT / "runs" / run_id
        target = ARCHIVE / "runs" / run_id
        write_json(run_dir / "result.json", target / "result.json")
        write_json(run_dir / "dispatch.json", target / "dispatch.json")
        write_text(run_dir / "profile.yml", target / "profile.yml")
        receipts = run_dir / "sdk-receipts.jsonl"
        label = SESSION_LABELS.get(
            json.loads((run_dir / "dispatch.json").read_text(encoding="utf-8")).get("session_id"),
            f"sess-run-{condition}",
        )
        target.mkdir(parents=True, exist_ok=True)
        rows = []
        for line in receipts.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rows.append(json.dumps(scrub_obj(json.loads(line)), ensure_ascii=False))
        (target / "sdk-receipts.jsonl").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
        store = run_dir / "claim-store"
        if store.exists():
            for journal in sorted(store.glob("claims-*.jsonl")):
                original_key = journal.name[len("claims-"):-len(".jsonl")]
                write_claim_journal(journal, target / "claim-store" / f"claims-{SESSION_LABELS.get(original_key, 'sess')}.jsonl")
            for journal in sorted(store.glob("trace-*.jsonl")):
                original_key = journal.name[len("trace-"):-len(".jsonl")]
                write_claim_journal(journal, target / "claim-store" / f"trace-{SESSION_LABELS.get(original_key, 'sess')}.jsonl")

    # media is third-party and is not redistributed
    media = {
        "title": "Water bottle flipping",
        "creator": "LittleT889",
        "license": "CC-BY-SA-4.0",
        "source": "https://commons.wikimedia.org/wiki/File:Water_bottle_flipping.webm",
        "media_redistributed": False,
        "sha256": "9468eefac873f6c065b57c3f61f3d62ee89e35581881eedafb00c15092d72789",
        "duration_seconds": 6.91,
        "frame_count": 208,
        "width": 658,
        "height": 480,
        "time_base": "1/1000",
        "first_pts": 3,
        "last_pts": 6910,
        "note": "Third-party material. Only provenance and the frozen hashes are recorded; the binary itself is not archived.",
    }
    (ARCHIVE / "MEDIA_PROVENANCE.json").write_text(
        json.dumps(media, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    # provenance note describing how the archive was produced
    provenance = (
        "# Archive provenance\n\n"
        "This directory is the archived ECR-03 study (`bm02/research/ecr-03/`).\n\n"
        "* Both real run receipts are included after sanitisation; the M09 media binary is not redistributed "
        "(see `MEDIA_PROVENANCE.json`).\n"
        "* Local absolute paths were replaced by `<local-path>`, session identifiers by stable labels "
        "(`sess-run-A`, `sess-run-B`, `sess-pf-A`, `sess-pf-B`), and product-generated derived/pack UUID ids by "
        "deterministic short hashes. Content hashes of delivered images are retained.\n"
        "* Because of that redaction, the `prompt_sha256` values in `EXPERIMENT_LOCK.json` refer to the unredacted "
        "prompts; the archived prompt text differs only in the replaced local paths.\n"
        "* Source frames used for the offline review are **not** archived (they are frames of the third-party M09 clip);\n"
        "  `tools/ecr03_extract_frames.py` regenerates exactly those files from the media file named in\n"
        "  `MEDIA_PROVENANCE.json`, so every `frames_examined` entry in `evaluation/REVIEW.json` is reproducible.\n"
        "* No file in this directory was produced by re-running any model after the two frozen observations.\n"
    )
    (ARCHIVE / "PROVENANCE.md").write_text(provenance, encoding="utf-8", newline="\n")

    readme = (
        "# ECR-03 · Atomic Claim Store\n\n"
        "Engineering-verified experimental tool that turns publishing an atomic proposition into a tool call, then two\n"
        "frozen real observations (A baseline → B claim store + protocol).\n\n"
        "Read in this order:\n\n"
        "1. `DESIGN.md` — mechanism, determinism boundary, pre-registered rubric\n"
        "2. `ENGINEERING_PREFLIGHT.md` — deterministic §7 verification (zero paid calls)\n"
        "3. `EXPERIMENT_RESULTS.md` — four-layer verdict, measurements, confound\n"
        "4. `ATOMICITY_EVALUATION.json` / `SEMANTIC_EVALUATION.json` — per-claim offline review\n"
        "5. `CLAIM_LEDGER.json`, `CLAIM_QUERY_TRACE.json`, `CLAIM_DEPENDENCIES.json` — what the store held\n"
        "6. `REUSE_ANALYSIS.md` — whether and how stored propositions were reused\n"
        "7. `PERFORMANCE_BREAKDOWN.json` — claim-tool cost separated from vision-tool cost\n\n"
        "Result: ENGINEERING_PASS → ADOPTED → QUALITY_FAIL (atomic pass rate 0.579 against a pre-registered 0.8\n"
        "threshold, while semantic correctness of stored claims is 1.00) → fourth layer not reported.\n"
    )
    (ARCHIVE / "README.md").write_text(readme, encoding="utf-8", newline="\n")

    # product repository payload: the experimental integration only
    for name in ("claim_store.mjs", "evidence_registry.mjs", "claim_tools.mjs"):
        write_text(ROOT / "claimstore" / name, PRODUCT / "claimstore" / name)
    write_text(ROOT / "TOOL_CONTRACT.md", PRODUCT / "TOOL_CONTRACT.md")
    write_text(ROOT / "protocols" / "condition_b_addendum.md", PRODUCT / "condition_b_addendum.md")
    write_text(ROOT / "tools" / "ecr03_store_tests.mjs", PRODUCT / "tests" / "ecr03_store_tests.mjs")
    write_text(ROOT / "tools" / "ecr03_preflight_probe.mjs", PRODUCT / "tools" / "ecr03_preflight_probe.mjs")
    write_text(ROOT / "tools" / "ecr03_profile.py", PRODUCT / "tools" / "ecr03_profile.py")
    write_text(ROOT / "tools" / "ecr03_runner.py", PRODUCT / "tools" / "ecr03_runner.py")
    product_readme = (
        "# ECR-03 experimental atomic claim store (research branch only)\n\n"
        "This directory is an experimental integration living on the branch\n"
        "`research/ecr-03-atomic-claim-store`. It is **not** wired into the product's default profile and it does not\n"
        "modify any visual measurement, sampling, indexing or evidence-delivery algorithm.\n\n"
        "* `claimstore/claim_store.mjs` — deterministic store (no model calls, no embeddings, no similarity search)\n"
        "* `claimstore/evidence_registry.mjs` — read-only adapter over the product's own delivery journal\n"
        "* `claimstore/claim_tools.mjs` — a separate Cordis plugin row exposing four claim tools\n"
        "* `tools/ecr03_profile.py` — composes the overlay: the unchanged VisReach row plus, for condition B only, the\n"
        "  claim-store row\n"
        "* `tools/ecr03_preflight_probe.mjs` — zero-paid host-integration probe\n"
        "* `tests/ecr03_store_tests.mjs` — 25 independent module tests\n\n"
        "Mounting: add the claim-store plugin as one extra row in a profile overlay. The product row is produced by the\n"
        "frozen profile composer and stays byte-identical between conditions.\n\n"
        "Local absolute paths and session identifiers in these scripts were replaced with placeholders for publication;\n"
        "the scripts therefore expect the study harness layout and are not runnable verbatim from this branch. The\n"
        "deterministic store and tool modules themselves are complete and side-effect free.\n\n"
        "The study archive (results, claim ledger, evaluation) lives in `AporiFell/EvidenWeft-Archive` under\n"
        "`bm02/research/ecr-03/`.\n"
    )
    (PRODUCT / "README.md").write_text(product_readme, encoding="utf-8", newline="\n")

    # manifest of the archive payload
    files = []
    for path in sorted(ARCHIVE.rglob("*")):
        if not path.is_file():
            continue
        data = path.read_bytes()
        files.append({
            "path": str(path.relative_to(ARCHIVE)).replace("\\", "/"),
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        })
    (ARCHIVE / "MANIFEST.json").write_text(
        json.dumps({"study": "ECR-03", "files": files, "file_count": len(files)}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )

    # ---------------------------------------------------------------- fail-closed scan
    problems = []
    BINARY_SUFFIXES = {".webm", ".mp4", ".png", ".jpg", ".jpeg", ".onnx", ".whl", ".sqlite", ".zstd"}
    for path in list(ARCHIVE.rglob("*")) + list(PRODUCT.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() in BINARY_SUFFIXES:
            problems.append(f"binary media artifact: {path}")
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if any(pattern.search(text) for pattern in PATH_PATTERNS):
            problems.append(f"absolute path survived: {path}")
        if UUID_RE.search(text):
            problems.append(f"UUID survived: {path}: {UUID_RE.search(text).group(0)}")
        for session_id in SESSION_LABELS:
            if session_id in text:
                problems.append(f"session id survived: {path}")
        if SECRET_RE.search(text):
            problems.append(f"provider key survived: {path}")
        if "<local-path>" in text or "<local-path>" in text or "/<local-path>" in text:
            problems.append(f"known local root survived: {path}")
    if problems:
        raise SystemExit("PUBLICATION REFUSED:\n" + "\n".join(problems[:40]))
    print(f"archive payload: {len(files)} files, {sum(f['bytes'] for f in files)} bytes -> {ARCHIVE}")
    print(f"product payload: {sum(1 for p in PRODUCT.rglob('*') if p.is_file())} files -> {PRODUCT}")
    print("fail-closed scan: clean")


if __name__ == "__main__":
    main()
