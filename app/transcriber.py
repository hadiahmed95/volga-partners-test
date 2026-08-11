"""
Core transcription logic.
Wraps OpenAI's open-source Whisper model to convert audio into text,
with segment-level timestamps.
"""

import os
import whisper


class Transcriber:
    def __init__(self, model_size: str = "base"):
        self.model = whisper.load_model(model_size)

    def transcribe(self, file_path: str) -> dict:
        """
        Transcribe a single audio file (WAV, MP3, M4A, FLAC, etc.)

        Returns:
            {
                "text": str,
                "language": str,
                "segments": [{"start": float, "end": float, "text": str}, ...]
            }
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Audio file not found: {file_path}")

        result = self.model.transcribe(file_path)

        segments = [
            {
                "start": round(seg["start"], 2),
                "end": round(seg["end"], 2),
                "text": seg["text"].strip(),
            }
            for seg in result["segments"]
        ]

        return {
            "text": result["text"].strip(),
            "language": result["language"],
            "segments": segments,
        }
