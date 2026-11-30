"""Package explicitly reviewed text artifacts. This tool does not publish."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import zipfile

CATEGORIES = {"reports", "evaluations", "failures", "observations", "provenance"}
SECRET = re.compile(r"(?i)(?:gh[pousr]_[a-z0-9_]{20,}|github_pat_[a-z0-9_]{20,}|\bsk-[a-z0-9_-]{20,}|BEGIN [A-Z ]*PRIVATE KEY|Bearer [a-z0-9._-]{18,}|eyJ[A-Za-z0-9_-]{12,}\.[\w-]{12,}\.[\w-]{12,}|(?:api[_ -]?key|password|access[_ -]?token)\s*[:=]\s*[\"']?[A-Za-z0-9+_./=-]{16,})")
PRIVATE_KEY = re.compile(r"(?i)(?:^(?:answer|response|prompt|claim|messages|arguments|text|description|content|caption|account|session|username|reason|error|command|notes?|label|expected|live_document|assessment|annotations|ground_truth)$|password|credential|cookie|authorization|api_?key|_token$|answer_?key|reasoning_content|session_?id|account_?id|local_alias|private_?path|workspace|transcript|raw_payload)")
PATH = re.compile(r"(?i)(?:\bfile:/+|(?<![\w/])/?[a-z]:[/\\]+|(?<![\w:/])/(?:home|Users|mnt|tmp|var/tmp)/|\\\\[^\s\\]+\\)[^\s\"'<>\x60，。；）\])]+")
EMAIL = re.compile(r"(?i)\b[\w.%+-]+@[\w.-]+\.[a-z]{2,}\b")
PHONE = re.compile(r"(?<![\w/:.])(?:(?:\+\d{1,3}[ -])?(?:\(\d{3}\)|\d{3})[ -]\d{3,4}[ -]\d{4}|09\d{8})(?![\w.])")
MEDIA = re.compile(r"(?is)<(?:img|video|audio|iframe)\b[^>]*>|!\[[^\]]*\]\([^\n]*?\)|data:[\w/+.-]+;base64,[\w/+=-]+")
URL = re.compile(r"https?://[^\s<>\"\x60)]+")
ALLOWED = {".md", ".txt", ".json", ".jsonl", ".csv"}


def clean(text):
    if SECRET.search(text):
        raise ValueError("credential pattern")
    text = MEDIA.sub("[media omitted]", text)
    text = PATH.sub("[local path omitted]", text)
    text = EMAIL.sub("[email omitted]", text)
    text = PHONE.sub("[phone omitted]", text)
    return URL.sub(lambda m: m[0] if m[0] in {"http://www.apache.org/licenses/", "http://www.apache.org/licenses/LICENSE-2.0"} or
                   (m[0].startswith("https://github.com/AporiFell/") and not any(c in m[0] for c in "?@")) else "[external link omitted]", text)


def structured(value):
    if isinstance(value, dict):
        return {clean(k): structured(v) for k,v in value.items() if not PRIVATE_KEY.search(k)}
    if isinstance(value, list):
        return [structured(v) for v in value]
    return clean(value) if isinstance(value, str) else value


def dump(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def project(path, raw):
    text = raw.decode("utf-8-sig")
    if SECRET.search(text) or "\0" in text or re.search(r"(?<![\w-])[A-Za-z0-9+/]{512,}={0,2}(?![\w-])",text):
        raise ValueError("credential or binary content")
    if path.suffix == ".json":
        return dump(structured(json.loads(text)))
    if path.suffix == ".jsonl":
        return "".join(json.dumps(structured(json.loads(line)), ensure_ascii=False) + "\n"
                       for line in text.splitlines() if line.strip()).encode()
    if path.suffix == ".csv":
        rows = list(csv.reader(io.StringIO(text)))
        out = io.StringIO()
        if rows:
            columns = [i for i,key in enumerate(rows[0]) if not PRIVATE_KEY.search(key)]
            csv.writer(out, lineterminator="\n").writerows(
                [clean(r[i]) if i < len(r) else "" for i in columns] for r in rows)
        return out.getvalue().encode()
    return clean(text).replace("\r\n", "\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def archive_path(value):
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or not re.fullmatch(r"[A-Za-z0-9_./-]+", value):
        raise ValueError("unsafe archive member")
    return path


def package(manifest, root, out):
    if not manifest["source_commits"] or any(not re.fullmatch(r"[a-zA-Z0-9_-]+", key) or
            not re.fullmatch(r"[0-9a-f]{40}", value) for key,value in manifest["source_commits"].items()):
        raise ValueError("source commits must be full Git hashes")
    groups = {}
    for entry in manifest["files"]:
        path = archive_path(entry["path"])
        source = (root / path).resolve(strict=True)
        category = entry["category"]
        if category not in CATEGORIES or entry["license"] not in {"MIT", "Apache-2.0", "CC0-1.0", "CC-BY-4.0"} \
                or path.suffix not in ALLOWED or not source.is_relative_to(root):
            raise ValueError(f"unsupported input: {path}")
        raw = source.read_bytes()
        data = project(path, raw)
        members = groups.setdefault(category,{})
        if str(path) in members:
            raise ValueError(f"duplicate archive member: {path}")
        members[str(path)] = (data, {"path":str(path), "license":entry["license"], "sha256":digest(data)})
    if not groups:
        raise ValueError("reviewed manifest is empty")
    out.mkdir()
    index = {"source_commits":manifest["source_commits"],"assets":{}}
    for category,members in sorted(groups.items()):
        output = out / (category + ".zip")
        with zipfile.ZipFile(output, "x", zipfile.ZIP_DEFLATED) as z:
            records = [metadata for _,metadata in sorted(members.values(),key=lambda pair:pair[1]["path"])]
            files = [(name,pair[0]) for name,pair in sorted(members.items())]
            files.append(("MANIFEST.json",dump({"files":records,"source_commits":manifest["source_commits"]})))
            for name,data in files:
                info = zipfile.ZipInfo(name)
                z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED)
        verify_zip(output)
        index["assets"][output.name] = {"sha256":digest(output.read_bytes()),"bytes":output.stat().st_size,"records":len(members)}
    (out/"archive-index.json").write_bytes(dump(index))


def verify_zip(path):
    with zipfile.ZipFile(path) as z:
        manifest = json.loads(z.read("MANIFEST.json"))
        if sorted(z.namelist()) != sorted(["MANIFEST.json", *(r["path"] for r in manifest["files"])]):
            raise ValueError("ZIP members differ from manifest")
        for record in manifest["files"]:
            name = archive_path(record["path"])
            raw = z.read(str(name))
            if digest(raw) != record["sha256"] or project(name,raw) != raw:
                raise ValueError(f"ZIP entry failed verification: {name}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--manifest", type=Path, required=True)
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    package(json.loads(args.manifest.read_text(encoding="utf-8")), args.root.resolve(), args.out)
