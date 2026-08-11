# Transcription Pipeline

A simple audio-to-text pipeline built on OpenAI's open-source Whisper model.

## Features
- Accepts WAV, MP3, and most common audio formats
- Returns full text + per-segment timestamps
- Exposed as a REST API (FastAPI)
- Handles long audio via chunking utilities

## Setup

```bash
pip install -r requirements.txt
# ffmpeg is required by Whisper for audio decoding
sudo apt-get install ffmpeg
```

## Run the API

```bash
uvicorn app.main:app --reload
```

## Usage

Upload a file and get a job ID:
```bash
curl -X POST -F "file=@sample.mp3" http://localhost:8000/transcribe
```

Check status:
```bash
curl http://localhost:8000/status/<job_id>
```

Get the transcript once completed:
```bash
curl http://localhost:8000/transcript/<job_id>
```

## Run tests

```bash
pytest tests/
```

## Project structure

```
app/
  transcriber.py   # core Whisper wrapper (text + timestamps)
  audio_utils.py    # format normalization + chunking for long audio
  main.py            # FastAPI service (job-based API)
tests/
  test_transcriber.py
```

## Design Decisions

**Why Whisper, and not a custom/trained model**
The task was about pipeline engineering, not model training. Whisper is open-source,
runs locally with no API key, handles most audio formats out of the box (via ffmpeg),
and already returns segment-level timestamps and language detection. Using it let me
focus effort on the pipeline around it instead of speech recognition itself.

**Why the API is async (job-based), not synchronous**
Transcription can take a while, especially on longer audio. If `/transcribe` blocked
until the model finished, the connection could time out and the server could only
handle one request at a time per worker. Instead, the endpoint saves the file, creates
a job ID, and returns immediately. The client polls `/status/{job_id}` and then fetches
the result from `/transcript/{job_id}`. This mirrors how a real queue-based system
would behave, just without the extra infra for this demo.

**Why audio gets normalized before transcription**
Different input files can have different sample rates and channel counts (stereo,
weird sample rates, etc). Normalizing to 16kHz mono WAV first, which is what Whisper
expects internally, avoids inconsistent behavior across input formats.

**Why long audio is chunked**
Processing a very long file in one pass is slow and memory-heavy, and increases the
chance of losing everything if something fails midway. Splitting on silence gaps keeps
chunks at natural sentence boundaries, and each chunk can be transcribed and merged
back with corrected timestamps.

**Why an in-memory job store here, not a real database/queue**
This is a demo, so I used a simple dictionary to keep things runnable without needing
Redis, Postgres, or S3 set up. In production, I'd swap this for:
- A message queue (Redis/RabbitMQ/SQS) instead of `BackgroundTasks`, so jobs survive
  server restarts and can scale across multiple worker processes.
- Postgres (or similar) to store job status and transcript data, instead of memory.
- S3 (or similar blob storage) for the actual audio files, keeping only a reference
  URL in the database.

**Why tests mock the Whisper model**
Loading the real model and running it on audio is slow and needs the model downloaded.
Mocking `whisper.load_model` keeps tests fast, deterministic, and runnable in CI
without extra setup.

**Failure handling approach**
Jobs are tracked with a status field (pending, processing, completed, failed) so
nothing fails silently. In a production version, failed jobs would get a few automatic
retries, then move to a dead-letter queue if they kept failing, so they can be
inspected instead of lost.
