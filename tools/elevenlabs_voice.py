"""Optional ElevenLabs provider for MotionLab's cue-based narrator."""

import os
from pathlib import Path

import numpy as np

DEFAULT_VOICE = "JBFqnCBsd6RMkjVDRZzb"
MODEL = "eleven_multilingual_v2"
SAMPLE_RATE = 24000


class ElevenLabsVoice:
    def __init__(self, voice: str, speed: float):
        if not 0.7 <= speed <= 1.2:
            raise ValueError("Use an ElevenLabs speed between 0.7 and 1.2.")
        try:
            from dotenv import dotenv_values
            from elevenlabs import ElevenLabs, VoiceSettings
            from elevenlabs.core.api_error import ApiError
        except ImportError:
            raise RuntimeError("Install the optional requirements-elevenlabs.txt in MotionLab's main environment.") from None

        key = os.environ.get("ELEVENLABS_API_KEY")
        if not key:
            env_path = Path(__file__).resolve().parents[1] / ".env"
            key = dotenv_values(env_path, encoding="utf-8-sig", interpolate=False).get("ELEVENLABS_API_KEY")
        if not key or not key.strip():
            raise RuntimeError("Run ElevenLabs onboarding or set ELEVENLABS_API_KEY locally.")

        self.client = ElevenLabs(api_key=key.strip())
        self.voice = voice
        self.settings = VoiceSettings(speed=speed)
        self.api_error = ApiError

    def synthesize(self, text: str) -> np.ndarray:
        try:
            pcm = b"".join(self.client.text_to_speech.convert(
                voice_id=self.voice,
                text=text,
                model_id=MODEL,
                output_format="pcm_24000",
                voice_settings=self.settings,
                request_options={"max_retries": 0},
            ))
        except self.api_error as error:
            raise RuntimeError(f"ElevenLabs speech request failed (HTTP {error.status_code}).") from None
        except Exception:
            raise RuntimeError("Could not complete the ElevenLabs speech request.") from None
        if not pcm or len(pcm) % 2:
            raise RuntimeError("ElevenLabs returned empty or incomplete PCM audio.")
        return np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
