"""Offline only: reference exact message JSON in the previous acknowledged body."""
import json
from pathlib import Path
import sys

# Same byte-level integrity test as 004. The immutable event envelope,
# tool ID, PTS, purpose, and attachment references travel together.
import hashlib


def wire(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class ReferenceFailure(ValueError):
    pass


def pack(raw, previous, session):
    body = json.loads(raw)
    assert wire(body) == raw, "Preserve original serializer bytes"
    prior = json.loads(previous)["messages"] if previous else []
    positions = {wire(item): index for index, item in enumerate(prior)}
    match_bytes, count = 0, 0
    for index, msg in enumerate(body["messages"]):
        payload = wire(msg)
        if payload in positions:
            body["messages"][index] = positions[payload]
            match_bytes += len(payload)
            count += 1
    frame = {"session": session, "previous_sha256": sha(previous) if previous else None,
             "current_sha256": sha(raw), "body": body}
    ack = wire({"session": session, "accepted_sha256": sha(raw)})
    return wire(frame), len(ack), match_bytes, count


def recover(frame, previous, session, *, recent=True):
    value = json.loads(frame)
    if value["session"] != session or not recent:
        raise ReferenceFailure("Wrong or expired session")
    if value["previous_sha256"] != (sha(previous) if previous else None):
        raise ReferenceFailure("Missing or mismatched acknowledged body")
    body = value["body"]
    prior = json.loads(previous)["messages"] if previous else []
    for index, message in enumerate(body["messages"]):
        if type(message) is int:
            if message < 0 or message >= len(prior):
                raise ReferenceFailure("Missing message index")
            body["messages"][index] = prior[message]
    raw = wire(body)
    if sha(raw) != value["current_sha256"]:
        raise ReferenceFailure("Recovered body does not match the acknowledged digest")
    return raw


def worker():
    args = json.load(sys.stdin)
    frame = Path(args["frame"]).read_bytes()
    previous = Path(args["previous"]).read_bytes() if args.get("previous") else None
    original = Path(args["fallback"]).read_bytes()
    try:
        restored = recover(frame, previous, args["session"], recent=args.get("recent", True))
        used_fallback = False
    except ReferenceFailure:
        restored = original
        used_fallback = True
    assert restored == original
    print(json.dumps({"fallback": used_fallback, "restored_sha256": sha(restored),
                      "restored_bytes": len(restored)}))


if __name__ == "__main__":
    worker()
