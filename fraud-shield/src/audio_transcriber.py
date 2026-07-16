"""
Audio transcription using OpenAI Whisper (runs fully locally, no API key needed).

Supports:
  - Uploaded audio files (mp3, wav, m4a, ogg, webm)
  - Live recorded audio from browser (via streamlit-audiorecorder)

Install:
    pip install openai-whisper streamlit-audiorecorder
    # Also needs ffmpeg:
    # Windows: winget install ffmpeg   OR  download from ffmpeg.org
    # Mac:     brew install ffmpeg
    # Linux:   sudo apt install ffmpeg

Model choice:
    'tiny'  — fastest (~1GB RAM), good for clear audio in quiet environment
    'base'  — recommended for demo (~1GB RAM), handles accents well
    'small' — best accuracy (~2GB RAM), good for noisy/accented audio
    First run downloads the model weights (~150MB for base) automatically.
"""

from pathlib import Path
import tempfile
import io

WHISPER_MODEL_SIZE = "base"   # change to "small" for better accuracy on noisy audio

_whisper_model = None   # lazy-loaded on first use


def _load_whisper():
    global _whisper_model
    if _whisper_model is None:
        try:
            import whisper
            _whisper_model = whisper.load_model(WHISPER_MODEL_SIZE)
        except ImportError:
            raise ImportError(
                "openai-whisper not installed.\n"
                "Run: pip install openai-whisper\n"
                "And install ffmpeg: https://ffmpeg.org/download.html"
            )
    return _whisper_model


def transcribe_audio_file(audio_bytes: bytes, file_extension: str = ".wav") -> dict:
    """
    Transcribes audio from raw bytes (e.g. from st.file_uploader or audiorecorder).

    Args:
        audio_bytes:    raw audio bytes
        file_extension: file type hint e.g. '.mp3', '.wav', '.m4a', '.webm'

    Returns dict:
        text:       full transcript string
        language:   detected language code (e.g. 'en', 'hi')
        segments:   list of timed segments (for future use)
        success:    bool
        error:      error message if success=False
    """
    try:
        model = _load_whisper()

        # Write to a temp file (whisper needs a file path, not bytes)
        with tempfile.NamedTemporaryFile(suffix=file_extension, delete=False) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name

        result = model.transcribe(
            tmp_path,
            language=None,          # auto-detect language
            task="transcribe",      # transcribe in original language (not translate)
            fp16=False,             # CPU safe
            verbose=False,
        )

        # Clean up temp file
        Path(tmp_path).unlink(missing_ok=True)

        transcript = result.get("text", "").strip()
        language   = result.get("language", "unknown")

        return {
            "text":     transcript,
            "language": language,
            "segments": result.get("segments", []),
            "success":  True,
            "error":    None,
        }

    except Exception as e:
        return {
            "text":     "",
            "language": "unknown",
            "segments": [],
            "success":  False,
            "error":    str(e),
        }


def is_whisper_available() -> bool:
    """Check if whisper and ffmpeg are both available."""
    try:
        import whisper
        import subprocess
        subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True, timeout=3
        )
        return True
    except (ImportError, FileNotFoundError, Exception):
        return False


def is_audiorecorder_available() -> bool:
    """Check if streamlit-audiorecorder is installed."""
    try:
        import audiorecorder
        return True
    except ImportError:
        return False