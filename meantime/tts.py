"""Step 3 — synthesize the script to audio with Piper (fully local), two voices.

Each turn is rendered to a WAV with the speaker's voice, then all turns are
concatenated and encoded to MP3 with the bundled ffmpeg. No network, no API keys.
"""
import wave
from pathlib import Path

import imageio_ffmpeg
from piper import PiperVoice

VOICES_DIR = Path(__file__).resolve().parents[1] / "voices"
VOICE_FILES = {  # speaker -> model name
    "host": "en_US-amy-medium",
    "guest": "en_US-ryan-medium",
}
_cache: dict[str, PiperVoice] = {}


def _voice(speaker: str) -> PiperVoice:
    name = VOICE_FILES.get(speaker, VOICE_FILES["guest"])
    if name not in _cache:
        onnx = VOICES_DIR / f"{name}.onnx"
        if not onnx.exists():
            raise SystemExit(f"Missing voice {onnx}. See scripts/get_voices.sh")
        _cache[name] = PiperVoice.load(str(onnx))
    return _cache[name]


def synth(turns, out_mp3: Path) -> Path:
    """Render (speaker, text) turns to a single MP3; returns the path."""
    out_mp3 = Path(out_mp3)
    tmp_wav = out_mp3.with_suffix(".wav")
    first = _voice("host")
    rate = first.config.sample_rate

    with wave.open(str(tmp_wav), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        silence = b"\x00\x00" * int(rate * 0.35)  # gap between turns
        for speaker, text in turns:
            for chunk in _voice(speaker).synthesize(text):
                wav.writeframes(chunk.audio_int16_bytes)
            wav.writeframes(silence)

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    import subprocess
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", str(tmp_wav),
                    "-codec:a", "libmp3lame", "-qscale:a", "4", str(out_mp3)], check=True)
    tmp_wav.unlink(missing_ok=True)
    return out_mp3
