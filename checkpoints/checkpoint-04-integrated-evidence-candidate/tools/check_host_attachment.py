"""Independently verify the SDK-host attachment bytes from the ISI control."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--host-root", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    summary = json.loads((args.host_root / "summary.json").read_text(encoding="utf-8"))
    checks = summary["cases"]["C_isi_contract"]["result"]["checks"]
    target = checks["attachment_sha256"]
    store = args.host_root / "runs" / "C_isi_contract" / "data"
    matches = [path for path in store.rglob("*") if path.is_file()
               and hashlib.sha256(path.read_bytes()).hexdigest() == target]
    if len(matches) != 1:
        raise SystemExit("The actual host attachment bytes do not uniquely match the receipt")
    value = {"host_attachment_sha256": target, "actual_attachment_bytes": matches[0].stat().st_size,
             "actual_bytes_match_receipt": True, "native_png_sha256": checks["native_png_sha256"],
             "native_redecode_verified_by_host": checks["original_verified"]}
    args.out.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
