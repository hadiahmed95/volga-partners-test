"""
Audio pre-processing helpers:
- normalize any input format to 16kHz mono WAV (what Whisper expects)
- split long audio into smaller chunks on silence, so long files
  don't have to be processed in one giant pass
"""

import subprocess


def normalize_audio(input_path: str, output_path: str = "normalized.wav") -> str:
    """Convert any audio format to 16kHz mono WAV using ffmpeg."""
    subprocess.run(
        ["ffmpeg", "-i", input_path, "-ar", "16000", "-ac", "1", output_path, "-y"],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return output_path


def split_on_silence_chunks(file_path: str, min_silence_len=500, silence_thresh=-40):
    """
    Split a long audio file into chunks based on silence gaps.
    Returns a list of pydub AudioSegment chunks.
    """
    from pydub import AudioSegment
    from pydub.silence import split_on_silence

    audio = AudioSegment.from_file(file_path)
    chunks = split_on_silence(
        audio, min_silence_len=min_silence_len, silence_thresh=silence_thresh
    )
    return chunks
