"""Fail if new public text contains local paths or recognizable credentials."""
from pathlib import Path
import re
import tarfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
PATTERNS = {
    "windows_absolute_path": re.compile(rb"(?<![A-Za-z])[A-Za-z]:[\\/]"),
    "private_unix_path": re.compile(rb"/(?:home|Users)/[^/\s]+/"),
    "github_token": re.compile(rb"gh[opusr]_[A-Za-z0-9]{30,}"),
    "api_key": re.compile(rb"sk-[A-Za-z0-9_-]{32,}"),
    "private_key": re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}


def main():
    failures = []
    checked = 0

    def check(name, data):
        nonlocal checked
        checked += 1
        for kind, pattern in PATTERNS.items():
            if pattern.search(data):
                failures.append((name, kind))

    for path in ROOT.rglob("*"):
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        rel = path.relative_to(ROOT).as_posix()
        if path.suffix in {".md", ".json", ".py", ".mjs", ".log", ".gitattributes"} or path.name == ".gitattributes":
            # The audit's own patterns are definitions, not credentials.
            if path.name != "audit_public.py":
                check(rel, path.read_bytes())
        elif path.suffix == ".tgz":
            with tarfile.open(path, "r:gz") as archive:
                for item in archive.getmembers():
                    if item.isfile():
                        check(rel + ":" + item.name, archive.extractfile(item).read())
        elif path.suffix == ".whl":
            with zipfile.ZipFile(path) as archive:
                for name in archive.namelist():
                    if not name.endswith("/"):
                        check(rel + ":" + name, archive.read(name))
        else:
            failures.append((rel, "unreviewed_file_type"))
    if failures:
        for name, kind in failures:
            print(kind, name)
        raise SystemExit(1)
    print(f"Public audit passed: {checked} text or package members; no media files included.")


if __name__ == "__main__":
    main()
