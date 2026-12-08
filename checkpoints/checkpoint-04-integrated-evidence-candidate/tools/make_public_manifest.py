"""Create a per-file allowlist and SHA-256 inventory for this integration."""
import hashlib
import json
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    target = root / "ISI_PUBLIC_MANIFEST.json"
    entries = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path == target or "__pycache__" in path.parts:
            continue
        rel = path.relative_to(root).as_posix()
        category = ("install_package" if rel.startswith("artifacts/") and path.suffix != ".md"
                    else "measurement" if rel.startswith("results/")
                    else "verification_tool" if rel.startswith("tools/") else "report_or_lock")
        license_id = ("Apache-2.0" if rel.endswith((".tgz", "evidenweft_runtime-0.7.0rc3-py3-none-any.whl"))
                      else "CC-BY-SA-4.0" if "replay" in rel and rel.startswith("results/") else "MIT")
        entries.append({"path": rel, "category": category, "license": license_id,
                        "bytes": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    data = {"source_repositories": {
        "dsh-visureach": "6466eebe6b618598b6e1a8c33a34f2d33ed62dbe",
        "EvidenWeft": "323df669bb806984e18c25b3a75756504d646491",
        "PrediLoom": "9e212088c930bce2e02d24ef74dbc337ab0a0726",
        "EvidenWeft-Archive_base": "e2cba2c9163fe9f2c27cde8796b66be967d76585"},
        "m09_attribution": {"title": "Water bottle flipping", "creator": "LittleT889",
            "license": "CC-BY-SA-4.0", "source": "https://commons.wikimedia.org/wiki/File:Water_bottle_flipping.webm",
            "media_redistributed": False},
        "excluded": ["original video and frame files", "raw model prompts and SDK events", "account and session credentials",
                     "private annotations", "local absolute paths", "rebuildable caches"],
        "files": entries}
    target.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
