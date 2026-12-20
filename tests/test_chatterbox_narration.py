"""Chatterbox narration migration tests (MCP default, CUDA generation, safety guards, and legacy aliases)."""
from __future__ import annotations

import importlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import hyperframes_runtime, make_captions, make_voice, text_norm  # noqa: E402
from workflows import mcp_server  # noqa: E402

AUDITS_DIR = REPO_ROOT / "workflows" / "audits"
if str(AUDITS_DIR) not in sys.path:
    sys.path.insert(0, str(AUDITS_DIR))
from audit_audio import check_audio  # noqa: E402


def _run_hf(cmd: str, ep: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    cli = hyperframes_runtime.hyperframes_cli(hyperframes_runtime.load_hw_config())
    return subprocess.run(
        ["node", str(cli), cmd, str(ep), *extra],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )


def _write_test_voice_wav(path: Path, dur_s: float = 1.6, rate: int = 48000) -> None:
    t = np.arange(int(dur_s * rate), dtype=np.float32) / rate
    sig = 0.25 * np.sin(2.0 * np.pi * 220.0 * t)
    sig[int(0.6 * rate) : int(0.9 * rate)] = 0.0
    pcm = (np.clip(sig, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(pcm.tobytes())


class ChatterboxNarrationTests(unittest.TestCase):
    def test_mcp_default_chatterbox_live_cuda_inline_pause_and_overwrite_guard(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            prods_root = Path(tmp) / "productions"
            prods_root.mkdir()
            env = {**os.environ, "MOTIONLAB_ROOT": str(REPO_ROOT)}
            with patch.object(mcp_server, "PRODUCTIONS_DIR", prods_root):
                init_res = mcp_server.init_episode("cb-live-default", title="Vault Audit")
                ep = Path(init_res["episode_dir"])

                cues = [
                    {
                        "id": "C01",
                        "text": "Vault 1998 locked at $2,000. [PAUSE 0.8s] Two guards checked RBI ledgers.",
                        "pause_after": 0.3,
                    },
                    {
                        "id": "C02",
                        "text": "Every backup alarm held steady.",
                        "pause_after": 0.0,
                    },
                ]
                (ep / "voice_cues.json").write_text(json.dumps(cues, indent=2), encoding="utf-8")

                t0 = time.perf_counter()
                res = mcp_server.generate_voice_and_captions(str(ep))
                elapsed_s = time.perf_counter() - t0
                print(f"\n[Chatterbox live Base CUDA generation + Whisper + captions]: {elapsed_s:.2f}s")

                self.assertEqual(res["provider"], "chatterbox")
                # Must not invoke Kokoro-era make_captions.py on Chatterbox output.
                self.assertEqual(res["captions_stdout"], "")

                voice_wav = ep / "voice.wav"
                self.assertTrue(voice_wav.is_file())
                with wave.open(str(voice_wav), "rb") as wf:
                    self.assertEqual(wf.getnchannels(), 1)
                    self.assertEqual(wf.getframerate(), 48000)
                    self.assertEqual(wf.getsampwidth(), 2)
                    frames = wf.getnframes()
                    self.assertGreater(frames, 48000 * 3)
                    pcm = np.frombuffer(wf.readframes(frames), dtype="<i2")
                    self.assertGreater(int(np.max(np.abs(pcm))), 2000)

                timings = json.loads((ep / "voice_timings.json").read_text(encoding="utf-8"))
                self.assertEqual(timings["provider"], "chatterbox")
                self.assertEqual(timings["voice"], "base")
                self.assertEqual(timings["sample_rate"], 48000)
                cue_entries = timings["cues"]
                self.assertEqual([c["id"] for c in cue_entries], ["C01.1", "C01.2", "C02"])
                self.assertEqual([c["parent_id"] for c in cue_entries], ["C01", "C01", "C02"])
                # Approved script text with numerals and acronyms stays intact in voice_timings.json.
                self.assertIn("1998", cue_entries[0]["text"])
                self.assertIn("$2,000", cue_entries[0]["text"])
                self.assertIn("RBI", cue_entries[1]["text"])
                self.assertGreaterEqual(cue_entries[1]["start_s"] - cue_entries[0]["end_s"], 0.78)

                parent_cues = {p["id"]: p for p in timings["parent_cues"]}
                self.assertEqual(parent_cues["C01"]["segment_ids"], ["C01.1", "C01.2"])
                self.assertEqual(parent_cues["C01"]["start_s"], cue_entries[0]["start_s"])
                self.assertEqual(parent_cues["C01"]["end_s"], cue_entries[1]["end_s"])
                self.assertEqual(parent_cues["C02"]["segment_ids"], ["C02"])

                words_text = (ep / "words.json").read_text(encoding="utf-8")
                words = json.loads(words_text)
                self.assertGreaterEqual(len(words), 8)
                prev_e = 0.0
                for w in words:
                    self.assertGreaterEqual(w["s"], prev_e - 1e-6)
                    self.assertGreater(w["e"], w["s"])
                    self.assertLessEqual(w["e"], timings["total_duration_s"] + 0.05)
                    prev_e = w["e"]

                cap_html = (ep / "compositions" / "captions.html").read_text(encoding="utf-8")
                self.assertIn('window.__timelines["captions"]', cap_html)
                self.assertNotIn("fonts.googleapis.com", cap_html)

                # Build real voice_mix via starter sound.py + audit_audio to verify mix readiness.
                total_dur = round(timings["total_duration_s"] + 0.6, 2)
                sound_py = ep / "sound.py"
                sound_py.write_text(
                    sound_py.read_text(encoding="utf-8").replace(
                        "# Place transition/emphasis cues with S.place(fx, cue, t_sec).",
                        f"S.place(fx, S.pad_chord([220.0, 277.18, 329.63], {max(1.0, total_dur - 0.1):.2f}), 0.05)",
                    ),
                    encoding="utf-8",
                )
                subprocess.run(
                    [sys.executable, "-B", str(sound_py), "--duration", str(total_dur)],
                    cwd=ep,
                    env=env,
                    check=True,
                )
                ok_mix, mix_stats = check_audio(ep / "mix.wav", "voice_mix")
                self.assertTrue(ok_mix, mix_stats)

                # Mount Lane 3 captions & Lane 4 mix.wav and run HyperFrames lint/check.
                idx = ep / "index.html"
                idx_txt = re.sub(r"<!--\s*Lane [34]:[^\n]*\n(.*?)\s*-->", r"\1", idx.read_text(encoding="utf-8"), flags=re.DOTALL)
                idx_txt = idx_txt.replace('data-duration="5"', f'data-duration="{total_dur}"')
                idx.write_text(idx_txt, encoding="utf-8")
                chk_json = json.loads(_run_hf("check", ep, "--json").stdout)
                self.assertTrue(chk_json["ok"], chk_json)
                self.assertEqual(chk_json["lint"]["errorCount"], 0, chk_json)

                # Overwrite guard: calling default generate_voice_and_captions again must refuse without modifying audio.
                wav_mtime = voice_wav.stat().st_mtime_ns
                words_bytes = (ep / "words.json").read_bytes()
                with self.assertRaises(RuntimeError):
                    mcp_server.generate_voice_and_captions(str(ep))
                self.assertEqual(voice_wav.stat().st_mtime_ns, wav_mtime)
                self.assertEqual((ep / "words.json").read_bytes(), words_bytes)

                # Compatibility shim without --tts-engine chatterbox / --provider elevenlabs must fail without touching voice.wav.
                compat_def = subprocess.run(
                    [sys.executable, "-B", str(REPO_ROOT / "tools" / "kokoro" / "make_voice.py"), str(ep)],
                    cwd=REPO_ROOT,
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(compat_def.returncode, 0)
                self.assertIn("retired", (compat_def.stdout + compat_def.stderr).lower())
                self.assertEqual(voice_wav.stat().st_mtime_ns, wav_mtime)

                compat_cb = subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        str(REPO_ROOT / "tools" / "kokoro" / "make_voice.py"),
                        str(ep),
                        "--tts-engine",
                        "chatterbox",
                    ],
                    cwd=REPO_ROOT,
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(compat_cb.returncode, 0)
                self.assertIn("overwrite", (compat_cb.stdout + compat_cb.stderr).lower())
                self.assertEqual(voice_wav.stat().st_mtime_ns, wav_mtime)

    def test_chatterbox_approved_reference_cloning_explicit_only(self):
        ref = REPO_ROOT / "assets" / "voices" / "narrator.wav"
        if not ref.is_file():
            self.skipTest("assets/voices/narrator.wav not present")
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            prods_root = Path(tmp) / "productions"
            prods_root.mkdir()
            with patch.object(mcp_server, "PRODUCTIONS_DIR", prods_root):
                ep = Path(mcp_server.init_episode("cb-approved-ref")["episode_dir"])
                (ep / "voice_cues.json").write_text(
                    json.dumps([{"id": "C01", "text": "Approved reference test cue.", "pause_after": 0.0}]),
                    encoding="utf-8",
                )
                t0 = time.perf_counter()
                res = mcp_server.generate_voice_and_captions(str(ep), ref_wav="assets/voices/narrator.wav")
                print(f"\n[Chatterbox live Base + approved narrator.wav]: {time.perf_counter() - t0:.2f}s")
                self.assertEqual(res["provider"], "chatterbox")
                self.assertTrue((ep / "voice.wav").is_file())
                self.assertGreater(res["words_count"], 2)

    def test_chatterbox_validation_and_missing_env_error_guards(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            prods_root = Path(tmp) / "productions"
            prods_root.mkdir()
            with patch.object(mcp_server, "PRODUCTIONS_DIR", prods_root):
                ep = Path(mcp_server.init_episode("cb-guards")["episode_dir"])
                (ep / "voice_cues.json").write_text(
                    json.dumps([{"id": "C01", "text": "Guard test.", "pause_after": 0.0}]),
                    encoding="utf-8",
                )

                with self.assertRaisesRegex(ValueError, "Unsupported provider"):
                    mcp_server.generate_voice_and_captions(str(ep), provider="kokoro")  # type: ignore[arg-type]

                with self.assertRaisesRegex(ValueError, "variant"):
                    mcp_server.generate_voice_and_captions(str(ep), voice="bm_george")

                with self.assertRaisesRegex(ValueError, "variant"):
                    mcp_server.generate_voice_and_captions(str(ep), speed=1.10)

                # Turbo without ref_wav fails cleanly without generating audio or switching to Kokoro.
                with self.assertRaises(RuntimeError):
                    mcp_server.generate_voice_and_captions(str(ep), variant="turbo")
                self.assertFalse((ep / "voice.wav").exists())

                # Nonexistent ref_wav fails cleanly.
                with self.assertRaises(RuntimeError):
                    mcp_server.generate_voice_and_captions(str(ep), ref_wav=str(Path(tmp) / "missing_ref.wav"))
                self.assertFalse((ep / "voice.wav").exists())

                # Missing .venv-chatterbox fails cleanly in make_voice without falling back.
                with patch.object(make_voice, "chatterbox_python", return_value=Path(tmp) / "no_env" / "python.exe"):
                    with self.assertRaises(FileNotFoundError):
                        make_voice.run_chatterbox(ep, ep / "voice_cues.json")

                # Worker rejects missing CUDA cleanly without fallback.
                cuda_false_proc = subprocess.run(
                    [
                        str(make_voice.chatterbox_python()),
                        "-B",
                        "-c",
                        (
                            "import sys, torch; torch.cuda.is_available = lambda: False; "
                            "sys.path.insert(0, 'tools'); "
                            "import tts_chatterbox_worker as w; "
                            "from types import SimpleNamespace; "
                            "w.synthesize(SimpleNamespace(variant='base', ref_wav=None, lead_s=0.0, exaggeration=0.65, cfg_weight=0.35), "
                            "[('C01','Hello','C01',1,1)], 'x.wav')"
                        ),
                    ],
                    cwd=REPO_ROOT,
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(cuda_false_proc.returncode, 0)
                self.assertIn("cuda", (cuda_false_proc.stdout + cuda_false_proc.stderr).lower())

    def test_supplied_voice_and_unvoiced_without_speech_generation(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            prods_root = Path(tmp) / "productions"
            prods_root.mkdir()
            with patch.object(mcp_server, "PRODUCTIONS_DIR", prods_root):
                # 1) Supplied voice.wav + skip_voice=True aligns words via fallback without invoking speech synthesis.
                ep_sup = Path(mcp_server.init_episode("cb-supplied")["episode_dir"])
                _write_test_voice_wav(ep_sup / "voice.wav", dur_s=1.6)
                plan = json.loads((ep_sup / "production-plan.json").read_text(encoding="utf-8"))
                plan["narration"] = {"cues": [{"id": "C01", "text": "Supplied track keeps working cleanly."}]}
                (ep_sup / "production-plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")

                with patch.object(make_voice, "chatterbox_python", return_value=Path(tmp) / "unused" / "python.exe"):
                    res = mcp_server.generate_voice_and_captions(str(ep_sup), skip_voice=True)
                self.assertTrue((ep_sup / "words.json").is_file())
                self.assertTrue((ep_sup / "compositions" / "captions.html").is_file())
                self.assertEqual(res["voice_stdout"], "")
                self.assertGreater(res["words_count"], 3)

                # User-supplied/custom words.json is preserved when skip_voice=True and overwrite=False.
                custom_words = [{"w": "Locked", "s": 0.1, "e": 0.5}]
                (ep_sup / "words.json").write_text(json.dumps(custom_words), encoding="utf-8")
                mcp_server.generate_voice_and_captions(str(ep_sup), skip_voice=True)
                self.assertEqual(json.loads((ep_sup / "words.json").read_text(encoding="utf-8")), custom_words)

                # 2) Unvoiced starter produces clean draft with zero speech runtime or voice.wav.
                ep_unvoiced = Path(mcp_server.init_episode("cb-unvoiced", voiced=False, include_sound=False)["episode_dir"])
                self.assertFalse((ep_unvoiced / "voice.wav").exists())
                self.assertFalse((ep_unvoiced / "compositions" / "captions.html").exists())
                lint_json = json.loads(_run_hf("lint", ep_unvoiced, "--json").stdout)
                self.assertTrue(lint_json["ok"], lint_json)
                self.assertEqual(lint_json["errorCount"], 0, lint_json)

    def test_compatibility_aliases_reexport_canonical_helpers(self):
        legacy_norm = importlib.import_module("tools.kokoro.text_norm")
        legacy_caps = importlib.import_module("tools.kokoro.make_captions")
        self.assertIs(legacy_norm.normalize_for_tts, text_norm.normalize_for_tts)
        self.assertIs(legacy_caps.align_from_timings, make_captions.align_from_timings)
        self.assertIn("nineteen ninety-eight", legacy_norm.normalize_for_tts("In 1998"))
        self.assertIn("two thousand dollars", legacy_norm.normalize_for_tts("$2,000"))
        self.assertIn("R-B-I", legacy_norm.normalize_for_tts("RBI"))


if __name__ == "__main__":
    unittest.main()
