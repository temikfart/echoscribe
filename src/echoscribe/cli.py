import argparse
import sys
import time
from pathlib import Path

import mlx_whisper

DEFAULT_MODEL = "mlx-community/whisper-large-v3-turbo"


def main() -> None:
    parser = argparse.ArgumentParser(description="Transcribe audio to text with mlx-whisper")
    parser.add_argument("audio", type=Path, help="path to an audio file (any format ffmpeg reads)")
    parser.add_argument("-m", "--model", default=DEFAULT_MODEL, help="Hugging Face repo of an MLX Whisper model")
    parser.add_argument("-l", "--language", default=None, help="language code, e.g. en, ru (auto-detected if omitted)")
    parser.add_argument("-o", "--output", type=Path, default=None, help="write text here instead of stdout")
    parser.add_argument("-v", "--verbose", action="store_true", help="print segments with timestamps as they are transcribed")
    args = parser.parse_args()

    print(f"Transcribing {args.audio} with {args.model}", file=sys.stderr)
    start = time.monotonic()
    # verbose=False shows a progress bar, True also prints each segment, None is silent.
    result = mlx_whisper.transcribe(
        str(args.audio),
        path_or_hf_repo=args.model,
        language=args.language,
        verbose=args.verbose,
    )
    text = result["text"].strip()
    elapsed = time.monotonic() - start
    print(f"Done in {elapsed:.0f}s (language: {result['language']})", file=sys.stderr)

    if args.output:
        args.output.write_text(text + "\n")
        print(f"Wrote {args.output}", file=sys.stderr)
    else:
        print(text)


if __name__ == "__main__":
    main()
