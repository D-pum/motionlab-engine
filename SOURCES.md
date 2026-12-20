# Shared libraries and provenance

MotionLab's sole production engine is **HyperFrames** (HTML/CSS/GSAP/Canvas/Three.js sub-compositions), supported by Blender/Sand3D `.glb` authoring (`workflows/sand3d/`) and shared 3D spatial, audio, and export audits (`workflows/audits/`). Optional libraries below contribute assets, styles, direction or tools within the HyperFrames timeline; they do not replace the MotionLab contract in [AGENTS.md](AGENTS.md).

All reusable upstream source available in the captured checkouts is included under `vendor/`, excluding demos, episodes, generated video and model weights. Exact revisions and source URLs are in UPSTREAMS.json. Preserve the license files accompanying reused material. Third-party source retains its original copyright and license; no new blanket license is applied to it.

| Library | Local entry point |
|---|---|
| Lemo-Opuscar | vendor/lemo-opuscar/AGENTS.md and skills/lemo-opuscar-codex/SKILL.md |

Read the selected library's instructions and relevant references before use. Libraries have their own optional dependency manifests. Reuse existing installations and preserve local changes. Use the shared Chatterbox TTS and alignment entry point under `tools/` (`make_voice.py`, `tts_chatterbox_worker.py`, `text_norm.py`, plus `make_captions.py` fallback for external/ElevenLabs audio) by default for voiced productions; historical `tools/kokoro/` helper paths remain only as read/import compatibility shims and for legacy episode provenance. Do not let upstream setup update the pinned vendored source automatically.

For the Lemo adapter, the default library is now vendor/lemo-opuscar. Its source snapshot does not have an independent .git directory. Use the adapter for the selected style and UPSTREAMS.json for revision provenance.
