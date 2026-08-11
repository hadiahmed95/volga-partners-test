"""
Tests use a mocked Whisper model so they run fast and without
needing real audio files or model downloads.
"""

from unittest.mock import MagicMock, patch

from app.transcriber import Transcriber


@patch("app.transcriber.whisper.load_model")
@patch("app.transcriber.os.path.exists", return_value=True)
def test_transcribe_returns_expected_shape(mock_exists, mock_load_model):
    mock_model = MagicMock()
    mock_model.transcribe.return_value = {
        "text": "  hello world  ",
        "language": "en",
        "segments": [
            {"start": 0.0, "end": 2.0, "text": " hello "},
            {"start": 2.0, "end": 4.0, "text": " world "},
        ],
    }
    mock_load_model.return_value = mock_model

    t = Transcriber(model_size="base")
    result = t.transcribe("fake_audio.wav")

    assert result["text"] == "hello world"
    assert result["language"] == "en"
    assert result["segments"] == [
        {"start": 0.0, "end": 2.0, "text": "hello"},
        {"start": 2.0, "end": 4.0, "text": "world"},
    ]


@patch("app.transcriber.whisper.load_model")
def test_transcribe_missing_file_raises(mock_load_model):
    mock_load_model.return_value = MagicMock()
    t = Transcriber(model_size="base")

    try:
        t.transcribe("does_not_exist.wav")
        assert False, "Expected FileNotFoundError"
    except FileNotFoundError:
        pass
