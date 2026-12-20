"""Phase D regression suite: export verifier controls & opt-in bundle packaging."""
from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import wave
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
AUDITS_DIR = REPO_ROOT / "workflows" / "audits"
if str(AUDITS_DIR) not in sys.path:
    sys.path.insert(0, str(AUDITS_DIR))

from tools import publish_bundle  # noqa: E402
from tools.hyperframes_runtime import ensure_local_gsap  # noqa: E402

VERIFY_SCRIPT = AUDITS_DIR / "verify_export.py"
HYPERFRAMES_CLI = REPO_ROOT / "node_modules" / "hyperframes" / "bin" / "hyperframes.mjs"


def _write_tone_wav(path: Path, dur_s: float, target_dbfs: float = -16.0, rate: int = 48000, channels: int = 2) -> None:
    """Write a clean speech-like pulsed sine WAV calibrated to match FFmpeg EBU R128 integrated loudness."""
    n = int(round(dur_s * rate))
    t = np.arange(n, dtype=np.float32) / rate
    env = 0.55 + 0.45 * np.sin(2.0 * np.pi * 2.3 * t)
    sig = env * (0.65 * np.sin(2.0 * np.pi * 220.0 * t) + 0.35 * np.sin(2.0 * np.pi * 440.0 * t + 0.4))
    rms = float(np.sqrt(np.mean(sig * sig))) or 1.0
    # Empirical K-weighting + AAC envelope adjustment (-2.0 dB relative to RMS keeps integrated LUFS dead on target)
    target_rms = 10.0 ** ((target_dbfs - 2.0) / 20.0)
    scaled = np.clip(sig * (target_rms / rms), -0.89, 0.89)
    pcm = (scaled * 32767.0).astype(np.int16)
    if channels == 2:
        pcm = np.column_stack([pcm, pcm]).reshape(-1)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(pcm.tobytes())


def _ffmpeg_mux_synthetic(
    out_mp4: Path,
    *,
    overlay_x: str = "16+t*45",
    overlay_y: str = "140",
    overlay_size: tuple[int, int] = (110, 110),
    overlay_color: str = "#eab308",
    extra_vf: str = "",
    dur_s: float = 5.0,
    width: int = 360,
    height: int = 640,
    fps: int = 30,
    pix_fmt: str = "yuv420p",
    audio_wav: Path | None = None,
    sample_rate: int = 48000,
    channels: int = 2,
    audio_dbfs: float = -16.0,
    base_color: str = "#224466",
) -> Path:
    """Render an animated synthetic FFmpeg test fixture via frame-evaluated overlay."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    own_wav = audio_wav is None
    wav_path = audio_wav or out_mp4.with_suffix(".tmp_src.wav")
    if own_wav:
        _write_tone_wav(wav_path, dur_s, target_dbfs=audio_dbfs, rate=sample_rate, channels=channels)

    bw, bh = overlay_size
    tail = f"[v0];[v0]{extra_vf}[v]" if extra_vf else "[v]"
    fc = f"[0:v][1:v]overlay=x='{overlay_x}':y='{overlay_y}':eval=frame{tail}"
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "lavfi", "-i", f"color=c={base_color}:s={width}x{height}:r={fps}:d={dur_s}",
        "-f", "lavfi", "-i", f"color=c={overlay_color}:s={bw}x{bh}:r={fps}:d={dur_s}",
        "-i", str(wav_path),
        "-filter_complex", fc,
        "-map", "[v]", "-map", "2:a",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "22", "-pix_fmt", pix_fmt,
        "-c:a", "aac", "-ar", str(sample_rate), "-ac", str(channels), "-b:a", "128k",
        "-shortest",
        str(out_mp4),
    ]
    subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True)
    if own_wav and wav_path.exists():
        wav_path.unlink(missing_ok=True)
    return out_mp4


def _run_verify(video_path: Path, *extra_args: str, audio_mode: str = "voice_mix") -> tuple[int, dict[str, Any], str, str]:
    json_out = video_path.with_name(f"{video_path.stem}_test_qc.json")
    cmd = [
        sys.executable,
        str(VERIFY_SCRIPT),
        str(video_path),
        "--audio-mode", audio_mode,
        "--json-out", str(json_out),
        *extra_args,
    ]
    proc = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)
    report = json.loads(json_out.read_text(encoding="utf-8")) if json_out.is_file() else {}
    return proc.returncode, report, proc.stdout, proc.stderr


class PhaseDQcTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="phase_d_qc_", ignore_cleanup_errors=True)
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_rejects_mid_video_black_gap(self) -> None:
        mp4 = self.root / "mid_black.mp4"
        _ffmpeg_mux_synthetic(
            mp4,
            extra_vf="drawbox=x=0:y=0:w=iw:h=ih:color=black@1:t=fill:enable='between(t,1.0,1.52)'",
            dur_s=5.0,
        )
        rc, rep, _, _ = _run_verify(mp4, "--width", "360", "--height", "640", "--fps", "30", "--duration", "5.0")
        self.assertNotEqual(rc, 0)
        self.assertFalse(rep["passed"])
        self.assertEqual(rep["check_statuses"]["black_gaps"], "fail")
        unex = rep["black_gaps"]["unexcused"]
        self.assertTrue(any(iv["start"] <= 1.05 and iv["end"] >= 1.48 for iv in unex), unex)

    def test_catches_eof_open_freeze(self) -> None:
        mp4 = self.root / "eof_freeze.mp4"
        _ffmpeg_mux_synthetic(
            mp4,
            overlay_x="20+min(t,2.38)*95",
            overlay_y="160",
            overlay_size=(100, 100),
            overlay_color="#f97316",
            dur_s=5.0,
        )
        rc, rep, _, _ = _run_verify(
            mp4, "--width", "360", "--height", "640", "--fps", "30", "--duration", "5.0",
            "--max-freeze-frames", "0",
        )
        self.assertNotEqual(rc, 0)
        self.assertFalse(rep["passed"])
        self.assertEqual(rep["check_statuses"]["near_freezes"], "fail")
        unex = rep["near_freezes"]["unexcused"]
        self.assertTrue(any(iv.get("open_at_eof") and iv["duration"] >= 2.0 for iv in unex), unex)
        self.assertTrue(rep["review_state"]["hold_review_required"])
        self.assertEqual(rep["review_state"]["hold_review_status"], "unresolved")

    def test_catches_opening_and_trailing_black(self) -> None:
        mp4 = self.root / "open_trail_black.mp4"
        _ffmpeg_mux_synthetic(
            mp4,
            overlay_color="#38bdf8",
            extra_vf="drawbox=x=0:y=0:w=iw:h=ih:color=black@1:t=fill:enable='lt(t,0.45)+gt(t,4.55)'",
            dur_s=5.0,
        )
        rc, rep, _, _ = _run_verify(mp4, "--width", "360", "--height", "640", "--fps", "30", "--duration", "5.0")
        self.assertNotEqual(rc, 0)
        self.assertEqual(rep["check_statuses"]["frame0"], "fail")
        self.assertEqual(rep["check_statuses"]["black_gaps"], "fail")
        self.assertGreaterEqual(len(rep["black_gaps"]["unexcused"]), 2)

    def test_catches_noisy_near_freeze_behind_animated_captions(self) -> None:
        mp4 = self.root / "frozen_upper_moving_captions.mp4"
        # Static upper artwork + 4Hz bouncing lower Stickman caption bar in y=1200..1330 (> n=0.002 globally so
        # full-frame freezedetect sees motion; ONLY crop=1080:1140:0:0 visual_lane isolation catches upper freeze!).
        _ffmpeg_mux_synthetic(
            mp4,
            overlay_x="130+mod(floor(t*4),2)*240",
            overlay_y="1200",
            overlay_size=(540, 120),
            overlay_color="#facc15",
            extra_vf="drawbox=x=120:y=350:w=600:h=220:color=#f8fafc@1:t=fill",
            dur_s=4.5, width=1080, height=1920, fps=30,
        )
        rc, rep, _, _ = _run_verify(mp4, "--width", "1080", "--height", "1920", "--fps", "30", "--duration", "4.5")
        self.assertNotEqual(rc, 0)
        self.assertTrue(rep["near_freezes"]["visual_lane_isolated"])
        self.assertEqual(rep["check_statuses"]["near_freezes"], "fail")
        self.assertTrue(any(iv["source_lane"] == "visual_lane" for iv in rep["near_freezes"]["measured"]), rep["near_freezes"])

    def test_rejects_wrong_fps_pixfmt_and_audio_format(self) -> None:
        mp4_fps = self.root / "wrong_fps_pixfmt.mp4"
        _ffmpeg_mux_synthetic(mp4_fps, dur_s=3.5, fps=25, pix_fmt="yuv422p")
        rc1, rep1, _, _ = _run_verify(mp4_fps, "--width", "360", "--height", "640", "--fps", "30", "--duration", "3.5")
        self.assertNotEqual(rc1, 0)
        self.assertTrue(any("yuv420p" in f for f in rep1["failures"]), rep1["failures"])
        self.assertTrue(any("fps 30" in f for f in rep1["failures"]), rep1["failures"])

        mp4_aud = self.root / "bad_audio.mp4"
        _ffmpeg_mux_synthetic(mp4_aud, dur_s=3.5, sample_rate=44100, channels=1)
        rc2, rep2, _, _ = _run_verify(mp4_aud, "--width", "360", "--height", "640", "--fps", "30", "--duration", "3.5")
        self.assertNotEqual(rc2, 0)
        self.assertTrue(any("48000 Hz" in f for f in rep2["failures"]), rep2["failures"])
        self.assertTrue(any("2 audio channels" in f for f in rep2["failures"]), rep2["failures"])

    def test_rejects_corrupt_file_stale_sheet_and_truncated_narration(self) -> None:
        corrupt = self.root / "corrupt.mp4"
        corrupt.write_bytes(b"not_an_mp4_stream_header_123456789")
        rc_c, rep_c, _, _ = _run_verify(corrupt)
        self.assertNotEqual(rc_c, 0)
        self.assertFalse(rep_c.get("passed", True))
        self.assertIn("unavailable", rep_c.get("check_statuses", {}).values())

        ep = self.root / "trunc_ep"
        ep.mkdir()
        long_voice = ep / "voice.wav"
        _write_tone_wav(long_voice, dur_s=5.0, target_dbfs=-16.0)
        (ep / "voice_timings.json").write_text(json.dumps({"total_duration_s": 5.0}), encoding="utf-8")
        short_mp4 = ep / "master.mp4"
        _ffmpeg_mux_synthetic(short_mp4, dur_s=3.0, audio_wav=long_voice)
        stale_sheet = ep / "master_sheet.jpg"
        stale_sheet.write_bytes(b"STALE_JPEG")
        os.chmod(stale_sheet, stat.S_IREAD)
        try:
            rc_t, rep_t, _, _ = _run_verify(
                short_mp4,
                "--width", "360", "--height", "640", "--fps", "30",
                "--voice", str(long_voice),
                "--sheet-out", str(stale_sheet),
            )
        finally:
            if stale_sheet.exists():
                os.chmod(stale_sheet, stat.S_IWRITE | stat.S_IREAD)
        self.assertNotEqual(rc_t, 0)
        self.assertTrue(any("narration truncated" in f.lower() for f in rep_t["failures"]), rep_t["failures"])
        self.assertEqual(rep_t["check_statuses"]["contact_sheet"], "fail")

    def test_rejects_undocumented_extension_and_blanket_exceptions(self) -> None:
        mp4 = self.root / "extended_black.mp4"
        _ffmpeg_mux_synthetic(
            mp4,
            extra_vf="drawbox=x=0:y=0:w=iw:h=ih:color=black@1:t=fill:enable='between(t,1.0,1.95)'",
            dur_s=5.0,
        )
        exc_partial = self.root / "exc_partial.json"
        exc_partial.write_text(json.dumps([
            {"kind": "transition", "start": 1.0, "end": 1.4, "reason": "short fade"}
        ]), encoding="utf-8")
        rc1, rep1, _, _ = _run_verify(
            mp4, "--width", "360", "--height", "640", "--fps", "30", "--duration", "5.0",
            "--exceptions", str(exc_partial),
        )
        self.assertNotEqual(rc1, 0)
        self.assertTrue(any(iv["start"] >= 1.39 and iv["end"] >= 1.90 for iv in rep1["black_gaps"]["unexcused"]), rep1["black_gaps"])

        exc_blanket = self.root / "exc_blanket.json"
        exc_blanket.write_text(json.dumps([
            {"kind": "transition", "start": 0.0, "end": 3.5, "reason": "ignore 70 percent"}
        ]), encoding="utf-8")
        rc2, rep2, _, _ = _run_verify(
            mp4, "--width", "360", "--height", "640", "--fps", "30", "--duration", "5.0",
            "--exceptions", str(exc_blanket),
        )
        self.assertNotEqual(rc2, 0)
        self.assertTrue(any("Blanket" in f for f in rep2["failures"]), rep2["failures"])

    def test_positive_controls_dark_moving_slow_pan_permitted_cut_and_reviewed_hold(self) -> None:
        mp4_dark = self.root / "dark_moving.mp4"
        _ffmpeg_mux_synthetic(
            mp4_dark,
            overlay_x="20+t*45",
            overlay_y="80+t*60",
            overlay_size=(95, 95),
            overlay_color="#94a3b8",
            dur_s=4.5, base_color="#12141a",
        )
        rc_d, rep_d, _, _ = _run_verify(mp4_dark, "--width", "360", "--height", "640", "--fps", "30", "--duration", "4.5")
        self.assertEqual(rc_d, 0, rep_d.get("failures"))
        self.assertTrue(rep_d["passed"])

        mp4_pan = self.root / "slow_pan.mp4"
        _ffmpeg_mux_synthetic(
            mp4_pan,
            overlay_x="20+t*36",
            overlay_y="120+t*24",
            overlay_size=(120, 160),
            overlay_color="#f8fafc",
            dur_s=5.0,
        )
        rc_p, rep_p, _, _ = _run_verify(mp4_pan, "--width", "360", "--height", "640", "--fps", "30", "--duration", "5.0")
        self.assertEqual(rc_p, 0, rep_p.get("failures"))
        self.assertTrue(rep_p["passed"])

        mp4_cut = self.root / "permitted_cut.mp4"
        _ffmpeg_mux_synthetic(
            mp4_cut,
            extra_vf="drawbox=x=0:y=0:w=iw:h=ih:color=black@1:t=fill:enable='between(t,2.0,2.45)'",
            dur_s=5.0,
        )
        exc_cut = self.root / "exc_cut.json"
        exc_cut.write_text(json.dumps([
            {"kind": "transition", "start": 1.98, "end": 2.48, "reason": "intentional chapter dip"}
        ]), encoding="utf-8")
        rc_c, rep_c, _, _ = _run_verify(
            mp4_cut, "--width", "360", "--height", "640", "--fps", "30", "--duration", "5.0",
            "--exceptions", str(exc_cut),
        )
        self.assertEqual(rc_c, 0, rep_c.get("failures"))
        self.assertGreaterEqual(len(rep_c["black_gaps"]["measured"]), 1)
        self.assertEqual(rep_c["black_gaps"]["unexcused"], [])

        mp4_hold = self.root / "deliberate_hold.mp4"
        _ffmpeg_mux_synthetic(
            mp4_hold,
            overlay_x="20+min(t,1.0)*80+max(0,t-4.0)*80",
            overlay_y="140",
            overlay_size=(100, 100),
            overlay_color="#22d3ee",
            dur_s=6.0,
        )
        exc_unreviewed = self.root / "exc_hold_unrev.json"
        exc_unreviewed.write_text(json.dumps([
            {"kind": "hold", "start": 0.95, "end": 4.05, "reason": "dramatic pause", "reviewed": False}
        ]), encoding="utf-8")
        rc_u, rep_u, _, _ = _run_verify(
            mp4_hold, "--width", "360", "--height", "640", "--fps", "30", "--duration", "6.0",
            "--max-freeze-frames", "0", "--exceptions", str(exc_unreviewed),
        )
        self.assertNotEqual(rc_u, 0, rep_u)
        self.assertEqual(rep_u["review_state"]["hold_review_status"], "unresolved", rep_u)

        exc_reviewed = self.root / "exc_hold_rev.json"
        exc_reviewed.write_text(json.dumps([
            {"kind": "hold", "start": 0.95, "end": 4.05, "reason": "dramatic pause", "reviewed": True, "reviewer": "director"}
        ]), encoding="utf-8")
        rc_r, rep_r, _, _ = _run_verify(
            mp4_hold, "--width", "360", "--height", "640", "--fps", "30", "--duration", "6.0",
            "--max-freeze-frames", "0", "--exceptions", str(exc_reviewed),
        )
        self.assertEqual(rc_r, 0, rep_r.get("failures"))
        self.assertEqual(rep_r["review_state"]["hold_review_status"], "reviewed")

        mp4_bed = self.root / "unvoiced_bed.mp4"
        _ffmpeg_mux_synthetic(mp4_bed, overlay_color="#4ade80", dur_s=4.0, audio_dbfs=-43.0)
        rc_b, rep_b, _, _ = _run_verify(
            mp4_bed, "--width", "360", "--height", "640", "--fps", "30", "--duration", "4.0", audio_mode="bed"
        )
        self.assertEqual(rc_b, 0, rep_b.get("failures"))
        self.assertTrue(rep_b["passed"])

    def _create_mini_hyperframes_episode(self, slug: str = "bundle-ep", dur_s: float = 2.0) -> Path:
        """Create a real 2-second HyperFrames episode for crisp clean-MP4 + SRT + bundle tests."""
        ep = self.root / slug
        (ep / "compositions").mkdir(parents=True)
        (ep / "index.html").write_text("""<!doctype html>
<html lang="en">
  <head><meta charset="utf-8" /><script src="./assets/gsap.min.js"></script><style>html,body,#root{margin:0;width:1080px;height:1920px;overflow:hidden;background:#000}.clip{position:absolute;inset:0;width:100%;height:100%}</style></head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="2.0" data-width="1080" data-height="1920" data-fps="30">
      <div id="s01_scene" class="clip" data-composition-id="s01_scene" data-composition-src="compositions/s01_scene.html" data-start="0" data-duration="2.0" data-track-index="1" data-track-kind="graphics" style="z-index:1;"></div>
      <div id="captions" class="clip" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="2.0" data-track-index="3" data-track-kind="captions" style="z-index:30;"></div>
      <audio id="master-mix" class="clip" src="mix.wav" data-start="0" data-duration="2.0" data-track-index="4" data-volume="1"></audio>
    </div>
  </body>
</html>
""", encoding="utf-8")
        ensure_local_gsap(ep)

        _write_tone_wav(ep / "mix.wav", dur_s=dur_s, target_dbfs=-16.0)
        words = [
            {"w": "हिन्दी", "s": 0.10, "e": 0.42},
            {"w": "2026", "s": 0.44, "e": 0.80},
            {"w": "বাংলা", "s": 0.85, "e": 1.25},
            {"w": "40%", "s": 1.28, "e": 1.58},
            {"w": "launch!", "s": 1.60, "e": 1.88},
        ]
        (ep / "words.json").write_text(json.dumps(words, ensure_ascii=False, indent=2), encoding="utf-8")
        (ep / "voice_timings.json").write_text(json.dumps({"total_duration_s": 1.9}), encoding="utf-8")
        (ep / "production-plan.json").write_text(
            json.dumps({
                "slug": slug,
                "title": "Unicode Bundle Demo",
                "output": {"width": 1080, "height": 1920, "fps": 30, "duration_s": dur_s},
                "voiced": True,
                "audio_mode": "voice_mix",
                "beats": [{"id": "b1", "start_s": 0.0, "end_s": dur_s}],
            }),
            encoding="utf-8",
        )
        (ep / "hyperframes.json").write_text(
            json.dumps({"format": "mp4", "fps": 30, "width": 1080, "height": 1920, "duration": dur_s}),
            encoding="utf-8",
        )
        (ep / "compositions" / "s01_scene.html").write_text("""<template>
  <style>#root{position:absolute;inset:0;width:100%;height:100%;background:#162032;overflow:hidden}.card{position:absolute;left:160px;top:460px;width:540px;height:320px;background:#f59e0b;border:8px solid #fffbeb;border-radius:16px}</style>
  <div id="root" data-composition-id="s01_scene"><div id="hero-card" class="card" data-start="0" data-duration="2.0"></div></div>
  <script>
    (function(){
      var card = document.getElementById("hero-card");
      function render(t){ card.style.transform = "translateX(" + (t * 95).toFixed(2) + "px)"; }
      var tl = gsap.timeline({ paused: true });
      tl.to({}, { duration: 2.0, onUpdate: function(){ render(this.time()); } }, 0);
      window.__timelines = window.__timelines || {};
      window.__timelines["s01_scene"] = tl;
      window.addEventListener("hf-seek", function(e){ var t = Number((e.detail && e.detail.time != null) ? e.detail.time : 0); render(t); });
      render(0);
    })();
  </script>
</template>
""", encoding="utf-8")
        cap_mod = publish_bundle._load_build_captions_module()
        subprocess.run([sys.executable, str(publish_bundle.BUILD_CAPTIONS_PATH), str(ep)], check=True)
        proc = subprocess.run(
            ["node", str(HYPERFRAMES_CLI), "render", "--quality", "delivery", "--fps", "30", "--workers", "2", "-o", "master.mp4"],
            cwd=ep, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False,
        )
        self.assertEqual(proc.returncode, 0, f"{proc.stderr}\n{proc.stdout}")
        shutil.rmtree(ep / ".hyperframes", ignore_errors=True)
        self.assertIsNotNone(cap_mod)
        return ep

    def test_packaging_defaults_optin_subsets_srt_retry_safety_and_copy_preservation(self) -> None:
        ep = self._create_mini_hyperframes_episode()
        master_sha_before = publish_bundle._sha256_file(ep / "master.mp4")
        index_before = (ep / "index.html").read_text(encoding="utf-8")
        out_root = self.root / "exports"

        # 1) SRT-only request creates ONLY .srt, checks Unicode, numerals, monotonic cues & final word
        rep_srt = publish_bundle.build_publish_bundle(ep, out_root=out_root, srt=True)
        self.assertEqual(rep_srt["mode"], "extras_bundle")
        self.assertEqual(list(rep_srt["output_files"].keys()), ["srt"])
        bundle_dir = Path(rep_srt["bundle_dir"])
        self.assertEqual(sorted(p.name for p in bundle_dir.iterdir() if not p.name.startswith(".")), ["Unicode_Bundle_Demo.srt"])
        srt_text = (bundle_dir / "Unicode_Bundle_Demo.srt").read_text(encoding="utf-8")
        self.assertIn("हिन्दी", srt_text)
        self.assertIn("2026", srt_text)
        self.assertIn("বাংলা", srt_text)
        self.assertIn("40%", srt_text)
        self.assertIn("launch!", srt_text.splitlines()[-1])

        # 2) Clean-only request removes caption band cleanly without altering captioned master or index.html
        out_root_clean = self.root / "exports_clean"
        rep_clean = publish_bundle.build_publish_bundle(ep, out_root=out_root_clean, clean_mp4=True)
        clean_dir = Path(rep_clean["bundle_dir"])
        self.assertEqual(sorted(p.name for p in clean_dir.iterdir() if not p.name.startswith(".")), ["Unicode_Bundle_Demo_clean.mp4"])
        self.assertTrue(rep_clean["extras"]["clean_mp4"]["caption_track_stripped"])
        self.assertTrue(rep_clean["extras"]["clean_mp4"]["caption_diff_check"]["verified"])
        self.assertEqual(publish_bundle._sha256_file(ep / "master.mp4"), master_sha_before)
        self.assertEqual((ep / "index.html").read_text(encoding="utf-8"), index_before)

        # 3) Explicit failure when unvoiced episode requests SRT
        unvoiced = self.root / "unvoiced_ep"
        unvoiced.mkdir()
        _ffmpeg_mux_synthetic(
            unvoiced / "master.mp4",
            overlay_y="200", overlay_size=(160, 160), overlay_color="#fde047",
            dur_s=2.0, width=1080, height=1920, audio_dbfs=-43.0,
        )
        (unvoiced / "production-plan.json").write_text(json.dumps({"title": "Unvoiced Cut", "voiced": False, "audio_mode": "bed"}), encoding="utf-8")
        with self.assertRaises(RuntimeError):
            publish_bundle.build_publish_bundle(unvoiced, out_root=out_root_clean, srt=True)

        # 4) All 4 extras together (clean_mp4 + srt + cover + post_copy) & edit preservation + failed-retry safety
        out_root_all = self.root / "exports_all"
        rep_all = publish_bundle.build_publish_bundle(
            ep, out_root=out_root_all, check_ig_safe=True, clean_mp4=True, srt=True, cover=True, post_copy=True
        )
        all_dir = Path(rep_all["bundle_dir"])
        self.assertEqual(
            sorted(p.name for p in all_dir.iterdir() if not p.name.startswith(".")),
            ["Unicode_Bundle_Demo.png", "Unicode_Bundle_Demo.srt", "Unicode_Bundle_Demo.txt", "Unicode_Bundle_Demo_clean.mp4"],
        )
        txt_file = all_dir / "Unicode_Bundle_Demo.txt"
        txt_file.write_text("USER EDITED COPY DO NOT CLOBBER", encoding="utf-8")
        rep_rerun = publish_bundle.build_publish_bundle(ep, out_root=out_root_all, post_copy=True)
        self.assertTrue(rep_rerun["extras"]["post_copy"]["preserved_user_edits"])
        self.assertEqual(txt_file.read_text(encoding="utf-8"), "USER EDITED COPY DO NOT CLOBBER")

        # Simulated failed retry over existing good cover PNG leaves good cover untouched
        cover_file = all_dir / "Unicode_Bundle_Demo.png"
        good_cover_sha = publish_bundle._sha256_file(cover_file)
        with mock.patch("tools.publish_bundle.probe_media", side_effect=[publish_bundle.probe_media(ep / "master.mp4"), RuntimeError("boom")]):
            with self.assertRaises(RuntimeError):
                publish_bundle.build_publish_bundle(ep, out_root=out_root_all, cover=True)
        self.assertEqual(publish_bundle._sha256_file(cover_file), good_cover_sha)

        # 5) Default 3-file bundle baseline still works cleanly
        out_root_def = self.root / "exports_default"
        rep_def = publish_bundle.build_publish_bundle(ep, out_root=out_root_def, check_ig_safe=True)
        self.assertEqual(rep_def["mode"], "default_bundle")
        self.assertTrue(rep_def["qa"]["passed"], rep_def["qa"].get("failures"))
        def_dir = Path(rep_def["bundle_dir"])
        self.assertEqual(
            sorted(p.name for p in def_dir.iterdir() if not p.name.startswith(".")),
            ["Unicode_Bundle_Demo.mp4", "Unicode_Bundle_Demo.png", "Unicode_Bundle_Demo.txt"],
        )


if __name__ == "__main__":
    unittest.main()
