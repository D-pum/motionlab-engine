"""Verify the checkout or regenerate the manifest from the reviewed Git index."""
import argparse
import hashlib
import json
import subprocess
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "BACKUP-MANIFEST.json"


def refresh():
    # Hash the actual index blobs. Untracked files and unstaged edits never enter the manifest.
    index = subprocess.check_output(["git", "ls-files", "--stage", "-z"], cwd=ROOT)
    entries = []
    for raw in index.split(b"\0"):
        if not raw:
            continue
        meta, name = raw.split(b"\t", 1)
        mode, sha, stage = meta.split()
        path = name.decode("utf-8")
        if stage != b"0" or not mode.startswith(b"100"):
            raise SystemExit(f"Resolve non-file or unmerged entry: {path}")
        if path == MANIFEST.name:
            continue
        if set(path.lower().split("/")) & {
            "productions", "episodes", "deliverables", "renders", "node_modules", ".venv", ".hyperframes"
        } or path.lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".onnx", ".bin", ".env")):
            raise SystemExit(f"Unexpected local file in Git index: {path}")
        entries.append((sha, path))

    stream = subprocess.check_output(
        ["git", "cat-file", "--batch"], cwd=ROOT,
        input=b"".join(sha + b"\n" for sha, _ in entries),
    )
    records = []
    pos = 0
    for sha, path in entries:
        end = stream.index(b"\n", pos)
        oid, kind, size = stream[pos:end].split()
        if oid != sha or kind != b"blob":
            raise SystemExit(f"Invalid blob for {path}")
        pos = end + 1
        data = stream[pos:pos + int(size)]
        pos += len(data) + 1
        records.append({"path": path, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    payload = {"captured": date.today().isoformat(), "files": records}
    MANIFEST.write_bytes((json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def verify():
    records = json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]
    errors = []
    for entry in records:
        path = ROOT / entry["path"]
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            errors.append(entry["path"])
    if errors:
        raise SystemExit("Missing or changed payload files:\n" + "\n".join(errors))
    print(f"PASS: {len(records)} payload files match the backup manifest.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Rebuild from Git's staged snapshot, then verify")
    if parser.parse_args().refresh:
        refresh()
    verify()
