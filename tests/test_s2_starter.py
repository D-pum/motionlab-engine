"""Phase S2 tests: neutral 4-lane starter, optional 3D/sound paths, and offline caption fonts."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

from tools import determinism_check, engine_router, hyperframes_runtime  # noqa: E402
from workflows import mcp_server  # noqa: E402

AUDITS_DIR = REPO_ROOT / "workflows" / "audits"
if str(AUDITS_DIR) not in sys.path:
    sys.path.insert(0, str(AUDITS_DIR))
from _stage_server import serve_workspace  # noqa: E402

CAPTIONS_SCRIPT = REPO_ROOT / ".agents" / "skills" / "motionlab-hyperframes" / "scripts" / "build_captions_html.py"
AUDIT_3D_SCRIPT = REPO_ROOT / "workflows" / "audits" / "audit_3d_scene.py"


def _run_hf(cmd: str, ep: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    cli = hyperframes_runtime.hyperframes_cli(hyperframes_runtime.load_hw_config())
    return subprocess.run(
        ["node", str(cli), cmd, str(ep), *extra],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )


class S2StarterTests(unittest.TestCase):
    def test_init_episode_2d_portrait_draft_and_no_overwrite(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            prods_root = Path(tmp) / "productions"
            prods_root.mkdir()
            with patch.object(mcp_server, "PRODUCTIONS_DIR", prods_root):
                res = mcp_server.init_episode("s2-2d-portrait", title="Sample Draft")
                ep = Path(res["episode_dir"])
                self.assertEqual(ep, prods_root / "s2-2d-portrait")

                # Inherited upstream AGENTS.md / CLAUDE.md must not linger in episode root.
                self.assertFalse((ep / "AGENTS.md").exists())
                self.assertFalse((ep / "CLAUDE.md").exists())
                self.assertIn("AGENTS.md", res["removed_docs"])
                self.assertIn("CLAUDE.md", res["removed_docs"])

                # Local runtime assets and shared core modules are present.
                self.assertTrue((ep / "assets" / "gsap.min.js").is_file())
                self.assertTrue((ep / "core" / "aeMotion.js").is_file())
                self.assertTrue((ep / "sound.py").is_file())

                plan = json.loads((ep / "production-plan.json").read_text(encoding="utf-8"))
                self.assertEqual(plan["output"]["width"], 1080)
                self.assertEqual(plan["output"]["height"], 1920)
                self.assertEqual(plan["output"]["fps"], 30)
                self.assertIsNone(plan["output"]["duration_s"])
                self.assertEqual(plan["shots"], [])

                index_html = (ep / "index.html").read_text(encoding="utf-8")
                self.assertIn('data-width="1080"', index_html)
                self.assertIn('data-height="1920"', index_html)
                self.assertIn('data-fps="30"', index_html)
                self.assertIn('src="./assets/gsap.min.js"', index_html)
                self.assertIn('window.__timelines = window.__timelines || {};', index_html)
                self.assertIn('data-composition-src="compositions/s01_scene.html"', index_html)
                self.assertIn('data-track-index="1"', index_html)
                self.assertIn('data-track-kind="graphics"', index_html)
                self.assertNotIn("https://", index_html)
                self.assertNotIn("http://", index_html)

                scene_html = (ep / "compositions" / "s01_scene.html").read_text(encoding="utf-8")
                self.assertIn("./core/aeMotion.js", scene_html)
                self.assertIn('window.__timelines = window.__timelines || {};', scene_html)
                # 2D episodes must not inject Three.js boilerplate.
                self.assertNotIn("studioStage.js", scene_html)
                self.assertNotIn("MOTIONLAB_3D_AUDIT", scene_html)
                self.assertNotIn("https://", scene_html)

                # Optional engine_router cleanly accepts draft plans without shots.
                routed = engine_router.validate_and_route(ep, provision_core=False)
                self.assertEqual(routed["errors"], [])
                self.assertEqual(routed["routed_shots"], [])

                # Duplicate init refuses to overwrite existing episode; starter helper preserves authored files.
                with self.assertRaises(FileExistsError):
                    mcp_server.init_episode("s2-2d-portrait")

                (ep / "index.html").write_text(index_html + "\n<!-- authored -->\n", encoding="utf-8")
                (ep / "compositions" / "s01_scene.html").write_text(scene_html + "\n<!-- authored -->\n", encoding="utf-8")
                (ep / "AGENTS.md").write_text("# Episode Notes\nCustom authored agent guide.\n", encoding="utf-8")
                (ep / "CLAUDE.md").write_text("# Episode Notes\nCustom authored Claude guide.\n", encoding="utf-8")
                res_existing = hyperframes_runtime.scaffold_motionlab_starter(ep, overwrite_index=False)
                self.assertEqual(res_existing["removed_docs"], [])
                self.assertIn("<!-- authored -->", (ep / "index.html").read_text(encoding="utf-8"))
                self.assertIn("<!-- authored -->", (ep / "compositions" / "s01_scene.html").read_text(encoding="utf-8"))
                self.assertTrue((ep / "AGENTS.md").is_file())
                self.assertTrue((ep / "CLAUDE.md").is_file())
                (ep / "AGENTS.md").unlink()
                (ep / "CLAUDE.md").unlink()

                # Determinism, HyperFrames lint, check, and snapshot pass on the 2D starter.
                self.assertEqual(determinism_check.scan_determinism(ep), [])
                lint = _run_hf("lint", ep, "--json")
                lint_json = json.loads(lint.stdout)
                self.assertTrue(lint_json["ok"], lint.stdout)
                self.assertEqual(lint_json["errorCount"], 0, lint.stdout)

                chk = _run_hf("check", ep, "--json")
                chk_json = json.loads(chk.stdout)
                self.assertTrue(chk_json["ok"], chk.stdout)
                self.assertEqual(chk_json["lint"]["errorCount"], 0, chk.stdout)
                self.assertEqual(chk_json["runtime"]["errorCount"], 0, chk.stdout)

                snap_dir = Path(tmp) / "snaps_2d"
                snap = _run_hf("snapshot", ep, "--at", "0,2.5", "--no-end", "--out", str(snap_dir))
                self.assertEqual(snap.returncode, 0, snap.stdout + snap.stderr)
                self.assertGreaterEqual(len(list(snap_dir.glob("*.png"))), 2)

    def test_init_episode_landscape_unvoiced_no_sound(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            prods_root = Path(tmp) / "productions"
            prods_root.mkdir()
            with patch.object(mcp_server, "PRODUCTIONS_DIR", prods_root):
                res = mcp_server.init_episode(
                    "s2-landscape",
                    orientation="landscape",
                    voiced=False,
                    include_sound=False,
                )
                ep = Path(res["episode_dir"])
                self.assertIsNone(res["sound_path"])
                self.assertFalse((ep / "sound.py").exists())
                self.assertFalse((ep / "AGENTS.md").exists())
                self.assertFalse((ep / "CLAUDE.md").exists())

                plan = json.loads((ep / "production-plan.json").read_text(encoding="utf-8"))
                self.assertEqual(plan["output"]["width"], 1920)
                self.assertEqual(plan["output"]["height"], 1080)
                self.assertIs(plan["narration"].get("enabled"), False)

                index_html = (ep / "index.html").read_text(encoding="utf-8")
                self.assertIn('data-width="1920"', index_html)
                self.assertIn('data-height="1080"', index_html)
                self.assertIn("sfx_mix.wav", index_html)

                lint_json = json.loads(_run_hf("lint", ep, "--json").stdout)
                self.assertTrue(lint_json["ok"])
                self.assertEqual(lint_json["errorCount"], 0)

    def test_init_episode_3d_starter_passes_audit_and_hyperframes(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            prods_root = Path(tmp) / "productions"
            prods_root.mkdir()
            with patch.object(mcp_server, "PRODUCTIONS_DIR", prods_root):
                res = mcp_server.init_episode("s2-3d-starter", include_3d=True)
                ep = Path(res["episode_dir"])
                scene = ep / "compositions" / "s01_scene.html"
                text = scene.read_text(encoding="utf-8")
                self.assertIn("./core/studioStage.js", text)
                self.assertIn("MOTIONLAB_3D_AUDIT", text)
                self.assertIn("hf-seek", text)
                self.assertIn("isHosted ? (e.detail.time - SCENE_START) : e.detail.time", text)
                self.assertIn("if (window.gsap)", text)

                # Hosted HyperFrames lint + check + snapshot.
                chk = _run_hf("check", ep, "--json")
                chk_json = json.loads(chk.stdout)
                self.assertTrue(chk_json["ok"], chk.stdout)
                self.assertEqual(chk_json["lint"]["errorCount"], 0, chk.stdout)
                self.assertEqual(chk_json["runtime"]["errorCount"], 0, chk.stdout)

                snap_dir = Path(tmp) / "snaps_3d"
                snap = _run_hf("snapshot", ep, "--at", "0,2.5", "--no-end", "--out", str(snap_dir))
                self.assertEqual(snap.returncode, 0, snap.stdout + snap.stderr)
                self.assertGreaterEqual(len(list(snap_dir.glob("*.png"))), 2)

                # Standalone 3D spatial/determinism/UV audit outside repo productions/ (portrait + landscape).
                audit_out = Path(tmp) / "audit_3d.json"
                proc = subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        str(AUDIT_3D_SCRIPT),
                        str(scene),
                        "--both",
                        "--duration",
                        "5",
                        "--step",
                        "1.0",
                        "--output",
                        str(audit_out),
                    ],
                    cwd=REPO_ROOT,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                report = json.loads(audit_out.read_text(encoding="utf-8"))
                self.assertTrue(report["passed"], report)
                self.assertEqual(len(report["audits"]), 2)
                for audit in report["audits"]:
                    self.assertTrue(audit["deterministic_seek"])
                    self.assertEqual(audit["material_warnings"], [])
                    self.assertEqual(audit["page_errors"], [])
                    self.assertEqual([a["asset"] for a in audit["assets_logged"]], ["subject"])

    def test_captions_offline_all_presets_pass_hyperframes_lint(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            prods_root = Path(tmp) / "productions"
            prods_root.mkdir()
            with patch.object(mcp_server, "PRODUCTIONS_DIR", prods_root):
                res = mcp_server.init_episode("s2-captions")
                ep = Path(res["episode_dir"])
                (ep / "words.json").write_text(
                    json.dumps(
                        [
                            {"w": "Hello", "s": 0.0, "e": 0.45},
                            {"w": "2026", "s": 0.5, "e": 0.95},
                            {"w": "IPO", "s": 1.0, "e": 1.45},
                        ]
                    ),
                    encoding="utf-8",
                )
                idx = ep / "index.html"
                idx_text = re.sub(
                    r"<!--\s*Lane 3:[^\n]*\n(.*?)\s*-->",
                    r"\1",
                    idx.read_text(encoding="utf-8"),
                    flags=re.DOTALL,
                )
                self.assertIn('data-composition-src="compositions/captions.html"', idx_text)
                idx.write_text(idx_text, encoding="utf-8")
                for preset in ("dossier-editorial", "tactical-mono", "swiss-clean", "kinetic-punch"):
                    proc = subprocess.run(
                        [sys.executable, "-B", str(CAPTIONS_SCRIPT), str(ep), "--preset", preset],
                        cwd=REPO_ROOT,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                    cap_html = (ep / "compositions" / "captions.html").read_text(encoding="utf-8")
                    self.assertNotIn("fonts.googleapis.com", cap_html)
                    self.assertNotIn("https://", cap_html)
                    self.assertNotIn("http://", cap_html)
                    lint_json = json.loads(_run_hf("lint", ep, "--json").stdout)
                    self.assertTrue(lint_json["ok"], f"{preset}: {lint_json}")
                    self.assertEqual(lint_json["errorCount"], 0, f"{preset}: {lint_json}")
                    self.assertEqual(lint_json["filesScanned"], 3, f"{preset}: {lint_json}")
                    self.assertEqual(lint_json["unmountedCompositions"], [], f"{preset}: {lint_json}")
                    font_findings = [
                        f for f in lint_json["findings"] if f.get("code") == "font_family_without_font_face"
                    ]
                    self.assertEqual(font_findings, [], f"{preset}: {font_findings}")

                # Explicit local @font-face font file + family override passes lint cleanly.
                local_font_dir = ep / "assets" / "fonts"
                local_font_dir.mkdir(parents=True, exist_ok=True)
                local_font = local_font_dir / "CustomCaption.woff2"
                local_font.write_bytes(b"wOF2TESTFONT")
                proc = subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        str(CAPTIONS_SCRIPT),
                        str(ep),
                        "--preset",
                        "kinetic-punch",
                        "--font-family",
                        "CustomCaption",
                        "--font-file",
                        str(local_font),
                    ],
                    cwd=REPO_ROOT,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                cap_local = (ep / "compositions" / "captions.html").read_text(encoding="utf-8")
                self.assertIn("@font-face", cap_local)
                self.assertIn("./assets/fonts/CustomCaption.woff2", cap_local)
                self.assertIn('"CustomCaption"', cap_local)
                lint_local = json.loads(_run_hf("lint", ep, "--json").stdout)
                self.assertTrue(lint_local["ok"], lint_local)
                self.assertEqual(lint_local["errorCount"], 0, lint_local)
                self.assertEqual(
                    [f for f in lint_local["findings"] if f.get("code") == "font_family_without_font_face"],
                    [],
                    lint_local,
                )

                # Reset captions back to bundled font before running full browser check.
                subprocess.run(
                    [sys.executable, "-B", str(CAPTIONS_SCRIPT), str(ep), "--preset", "kinetic-punch"],
                    cwd=REPO_ROOT,
                    check=True,
                    capture_output=True,
                    text=True,
                )
                chk_json = json.loads(_run_hf("check", ep, "--json").stdout)
                self.assertTrue(chk_json["ok"], chk_json)
                self.assertEqual(chk_json["lint"]["errorCount"], 0, chk_json)
                self.assertEqual(chk_json["runtime"]["errorCount"], 0, chk_json)

    def test_sound_scaffold_rejects_empty_silence_and_supports_unvoiced_bed(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            prods_root = Path(tmp) / "productions"
            prods_root.mkdir()
            env = {**os.environ, "MOTIONLAB_ROOT": str(REPO_ROOT)}
            with patch.object(mcp_server, "PRODUCTIONS_DIR", prods_root):
                res = mcp_server.init_episode("s2-sound")
                ep = Path(res["episode_dir"])
                sound_py = ep / "sound.py"

                # Unmodified starter refuses to write fake silent audio.
                silent_proc = subprocess.run(
                    [sys.executable, "-B", str(sound_py)],
                    cwd=ep,
                    env=env,
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(silent_proc.returncode, 0)
                self.assertIn("silent", silent_proc.stderr.lower())
                self.assertFalse((ep / "sfx_mix.wav").exists())
                self.assertFalse((ep / "mix.wav").exists())

                # Replacing compose_sfx with a procedural pulse yields audited sfx_mix.wav with no voice.wav required.
                updated = sound_py.read_text(encoding="utf-8").replace(
                    "# Place transition/emphasis cues with S.place(fx, cue, t_sec).",
                    "S.place(fx, S.rumble(4.5), 0.1)\n    S.place(fx, S.whoosh(0.5), 2.0)",
                )
                sound_py.write_text(updated, encoding="utf-8")
                bed_proc = subprocess.run(
                    [sys.executable, "-B", str(sound_py), "--bed-only"],
                    cwd=ep,
                    env=env,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(bed_proc.returncode, 0, bed_proc.stdout + bed_proc.stderr)
                self.assertTrue((ep / "sfx_mix.wav").is_file())
                self.assertFalse((ep / "mix.wav").exists())
                self.assertFalse((ep / "_bed_raw.wav").exists())
                bed_audit = json.loads((ep / "bed-audit.json").read_text(encoding="utf-8"))
                self.assertTrue(bed_audit["passed"], bed_audit)

    def test_minimal_authored_2d_ready_state_and_zero_remote_requests(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            prods_root = Path(tmp) / "productions"
            prods_root.mkdir()
            env = {**os.environ, "MOTIONLAB_ROOT": str(REPO_ROOT)}
            with patch.object(mcp_server, "PRODUCTIONS_DIR", prods_root):
                res = mcp_server.init_episode("s2-ready-2d", voiced=False)
                ep = Path(res["episode_dir"])

                # Add a single safe-zone element + GSAP fromTo tween inside the starter's existing scene.
                scene_path = ep / "compositions" / "s01_scene.html"
                scene_html = scene_path.read_text(encoding="utf-8")
                scene_html = scene_html.replace(
                    '<div class="scene-stage" data-ae-depth="hero"></div>',
                    '<div class="scene-stage" data-ae-depth="hero">'
                    '<div id="card" style="position:absolute;left:140px;top:420px;width:680px;padding:36px;'
                    'background:#18202c;border-left:6px solid #e0a44b;color:#f3ede0;'
                    'font-family:Inter,sans-serif;font-size:48px;font-weight:700;">Metric A: 42%</div>'
                    "</div>",
                ).replace(
                    "window.__timelines = window.__timelines || {};",
                    'tl.fromTo("#card", { x: -40, opacity: 0 }, { x: 0, opacity: 1, duration: 0.6, ease: "ae.out" }, 0);\n'
                    "      window.__timelines = window.__timelines || {};",
                )
                scene_path.write_text(scene_html, encoding="utf-8")

                # Generate non-silent SFX bed and mount Lane 4 audio cleanly.
                sound_py = ep / "sound.py"
                sound_py.write_text(
                    sound_py.read_text(encoding="utf-8").replace(
                        "# Place transition/emphasis cues with S.place(fx, cue, t_sec).",
                        "S.place(fx, S.rumble(4.5), 0.1)",
                    ),
                    encoding="utf-8",
                )
                subprocess.run([sys.executable, "-B", str(sound_py), "--bed-only"], cwd=ep, env=env, check=True)

                idx_path = ep / "index.html"
                idx_html = re.sub(
                    r"<!--\s*Lane 4:[^\n]*\n(.*?)\s*-->",
                    r"\1",
                    idx_path.read_text(encoding="utf-8"),
                    flags=re.DOTALL,
                )
                self.assertRegex(idx_html, r"<audio\b[^>]*src=\"sfx_mix\.wav\"")
                idx_path.write_text(idx_html, encoding="utf-8")

                # Verify zero external network requests when served in Playwright Chromium.
                remote_urls: list[str] = []
                with serve_workspace(ep, idx_path) as url, sync_playwright() as pw:
                    browser = pw.chromium.launch()
                    page = browser.new_page(viewport={"width": 1080, "height": 1920})
                    page.on("request", lambda req: remote_urls.append(req.url) if not req.url.startswith(("http://127.0.0.1:", "data:", "blob:")) else None)
                    page.goto(url, wait_until="load")
                    browser.close()
                self.assertEqual(remote_urls, [], f"Unexpected external requests: {remote_urls}")

                chk_json = json.loads(_run_hf("check", ep, "--json").stdout)
                self.assertTrue(chk_json["ok"], chk_json)
                self.assertEqual(chk_json["lint"]["errorCount"], 0, chk_json)
                self.assertEqual(chk_json["runtime"]["errorCount"], 0, chk_json)
                self.assertEqual([f for f in chk_json["audio"]["findings"] if f.get("code") == "audio_none"], [], chk_json["audio"])
                static_warnings = [f for f in chk_json["layout"]["findings"] if f.get("code") == "sweep_static"]
                self.assertEqual(static_warnings, [], chk_json["layout"])

                snap_dir = Path(tmp) / "ready_snaps"
                snap = _run_hf("snapshot", ep, "--at", "1.5", "--no-end", "--out", str(snap_dir))
                self.assertEqual(snap.returncode, 0, snap.stdout + snap.stderr)
                self.assertGreaterEqual(len(list(snap_dir.glob("*.png"))), 1)


if __name__ == "__main__":
    unittest.main()
