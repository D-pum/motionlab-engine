# Verifying a MotionLab checkout

Run `python verify_backup.py` from the root of an unchanged checkout. It checks the size-independent SHA-256 digest of each file in [the manifest](../BACKUP-MANIFEST.json). No installed dependencies, Git history or production folders are needed. Local extra files are ignored. This check detects changed files, and does not authenticate the publisher.

## December 16, 2026 release checks

The Windows x64 test used a copy exported from the Git index with fresh Python and Node dependencies, local Kokoro model files and the host browser cache. The root environment used CPython 3.14, the speech environment used 3.13 and HyperFrames used 0.10.42.

- The stdio client discovered 11 tools and scaffolded a portrait project. Kokoro generated a British voice track, timed words and a caption composition.
- The test scene passed determinism, lint and browser checks. HyperFrames rendered a four-second MP4. Export QC decoded all 120 frames at 1080 × 1920 and 30 fps, with H.264 video and 48 kHz stereo AAC. The contact sheet showed the caption lane. The voice-sync samples passed.
- A separate four-second test of the sound template measured −42.9 LUFS for the effects bed and −16.2 LUFS for the voice mix. Both passed.
- The test used a temporary scene. Its inputs, model weights, generated media and reports are excluded. The optional Blender environment, third-party integrations and other operating systems were outside this test.

## Maintaining the manifest

1. Review and stage engine files only. Inspect `git diff --cached --stat` and `git ls-files -- productions episodes renders deliverables`. The latter should print nothing.
2. Run `python verify_backup.py --refresh`. This reads file bytes from the Git index and skips the manifest itself. If verification reports working-tree differences, review them before proceeding.
3. Stage `BACKUP-MANIFEST.json`, run `git diff --cached --check` and verify a clean copy before publishing. Rerun the refresh if staged files change.
4. See the [README](../README.md) to validate dependencies and MCP separately.
