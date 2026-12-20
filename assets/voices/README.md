# Chatterbox voice references

Place a clean 5–10 second WAV of a voice you have permission to clone in this directory. For example, save it as `assets/voices/narrator.wav` and pass `--ref-wav assets/voices/narrator.wav` to the MotionLab TTS entrypoint. Base can use its built-in voice, and Turbo requires a reference. WAV files in this directory stay out of Git.

If you rebuild `.venv-chatterbox` with Chatterbox 0.1.7 and Perth 1.0.1, pin `setuptools==80.9.0` in that environment so Perth can load its watermarking model. [Upstream issue](https://github.com/resemble-ai/chatterbox/issues/588)
