"""Enforce HyperFrames determinism, opaque PBR shaders, and run `hyperframes check --json` before final export."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
HW_CONFIG_PATH = REPO_ROOT / "core" / "hwConfig.json"
DEFAULT_HF_CLI = REPO_ROOT / "node_modules" / "hyperframes" / "bin" / "hyperframes.mjs"

FORBIDDEN_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    ("date_now", re.compile(r"\bDate\.now\s*\("), "Use hf-seek / timeline time instead of Date.now()"),
    ("new_date", re.compile(r"\bnew\s+Date\s*\("), "Use timeline time instead of new Date()"),
    ("perf_now", re.compile(r"\bperformance\.now\s*\("), "Use hf-seek / timeline time instead of performance.now()"),
    ("math_random", re.compile(r"\bMath\.random\s*\("), "Use a deterministic PRNG / hash instead of Math.random()"),
    ("crypto_random", re.compile(r"\bcrypto\.getRandomValues\s*\("), "Use a deterministic seed instead of crypto.getRandomValues()"),
    ("infinite_repeat", re.compile(r"\brepeat\s*:\s*-1\b"), "Use finite duration tweens instead of repeat: -1"),
    ("raf_loop", re.compile(r"\brequestAnimationFrame\s*\("), "Drive rendering from hf-seek instead of requestAnimationFrame"),
    ("set_interval", re.compile(r"\bsetInterval\s*\("), "Use timeline time instead of setInterval"),
    ("webgl_transmission", re.compile(r"\btransmission\s*:\s*(?!0(?:\.0+)?\b)[0-9.]+"), "Tier 2A requires strictly opaque materials (no WebGL transmission glass)"),
]


def _strip_js_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    return text


def scan_determinism(production_dir: Path) -> list[dict[str, Any]]:
    prod = production_dir.resolve()
    files: list[Path] = []
    if (prod / "index.html").is_file():
        files.append(prod / "index.html")
    for sub in ("compositions", "core"):
        d = prod / sub
        if d.is_dir():
            for ext in ("*.html", "*.js", "*.mjs"):
                files.extend(sorted(d.rglob(ext)))

    violations: list[dict[str, Any]] = []
    for path in files:
        rel = path.relative_to(prod).as_posix()
        # Pinned third-party renderer internals are distinct from authored timeline code.
        if path.name.endswith(".glb.js") or rel.startswith("core/vendor/three/"):
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            violations.append({"file": rel, "rule": "utf8", "message": f"Invalid UTF-8: {exc}"})
            continue
        if "\ufffd" in raw:
            violations.append({"file": rel, "rule": "utf8_replacement", "message": "Contains U+FFFD replacement glyph"})

        cleaned = _strip_js_comments(raw)
        for rule_id, pat, advice in FORBIDDEN_PATTERNS:
            for m in pat.finditer(cleaned):
                line_no = cleaned[: m.start()].count("\n") + 1
                violations.append(
                    {
                        "file": rel,
                        "line": line_no,
                        "rule": rule_id,
                        "match": m.group(0),
                        "advice": advice,
                    }
                )
    return violations


def run_hyperframes_check(production_dir: Path) -> dict[str, Any]:
    hf_cli = DEFAULT_HF_CLI
    if HW_CONFIG_PATH.is_file():
        cfg = json.loads(HW_CONFIG_PATH.read_text(encoding="utf-8"))
        cli_str = cfg.get("hyperframes", {}).get("cli_path")
        if cli_str:
            hf_cli = REPO_ROOT / Path(cli_str)
    if not hf_cli.is_file():
        return {"returncode": 1, "passed": False, "error": f"HyperFrames CLI not found at {hf_cli}"}

    proc = subprocess.run(
        ["node", str(hf_cli), "check", "--json"],
        cwd=str(production_dir.resolve()),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdin=subprocess.DEVNULL,
    )
    parsed: Any
    try:
        parsed = json.loads(proc.stdout)
    except json.JSONDecodeError:
        parsed = {"raw_stdout": proc.stdout.strip(), "raw_stderr": proc.stderr.strip()}
    return {
        "returncode": proc.returncode,
        "passed": proc.returncode == 0,
        "result": parsed,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("production_dir", type=Path, help="Episode directory (productions/<slug>)")
    parser.add_argument("--skip-hf-check", action="store_true", help="Run static scan only (skip hyperframes check --json)")
    parser.add_argument("--json-out", type=Path, help="Optional JSON report path")
    args = parser.parse_args()

    violations = scan_determinism(args.production_dir)
    hf_check = None if args.skip_hf_check else run_hyperframes_check(args.production_dir)
    hf_ok = True if hf_check is None else bool(hf_check["passed"])
    passed = len(violations) == 0 and hf_ok

    report = {
        "production_dir": str(args.production_dir.resolve()),
        "passed": passed,
        "static_violations": violations,
        "hyperframes_check": hf_check,
    }
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(report, indent=2))
    if not passed:
        sys.exit(1)


if __name__ == "__main__":
    main()
