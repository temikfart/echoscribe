import argparse
import sys
import time
from importlib.metadata import version
from pathlib import Path

DEFAULT_MODEL = "mlx-community/whisper-large-v3-turbo"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="echoscribe", description="Transcribe audio to text with mlx-whisper")
    parser.add_argument("audio", type=Path, help="path to an audio file (any format ffmpeg reads)")
    parser.add_argument("-m", "--model", default=DEFAULT_MODEL, help="Hugging Face repo of an MLX Whisper model")
    parser.add_argument("-l", "--language", default=None, help="language code, e.g. en, ru (auto-detected if omitted)")
    parser.add_argument("-o", "--output", type=Path, default=None, help="write text here instead of stdout")
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="print segments with timestamps as they are transcribed"
    )
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {version('echoscribe')}")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)

    # Imported here so --help is instant and tests can run without MLX/Metal.
    import mlx_whisper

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
