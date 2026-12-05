import argparse
import shutil
import sys
import time
from importlib.metadata import version
from pathlib import Path

DEFAULT_MODEL = "mlx-community/whisper-large-v3-turbo"
DEFAULT_ORG = "mlx-community"
MODELS_URL = "https://huggingface.co/mlx-community?search_models=whisper"


class UserError(Exception):
    """An error with a message meant for the user: printed without a traceback."""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="echoscribe", description="Transcribe audio to text with mlx-whisper")
    parser.add_argument("audio", type=Path, help="path to an audio file (any format ffmpeg reads)")
    parser.add_argument(
        "-m",
        "--model",
        default=DEFAULT_MODEL,
        help=f"MLX Whisper model: a Hugging Face repo, a bare name (assumed to be in {DEFAULT_ORG}/) or a local folder",
    )
    parser.add_argument("-l", "--language", default=None, help="language code, e.g. en, ru (auto-detected if omitted)")
    parser.add_argument("-o", "--output", type=Path, default=None, help="write text here instead of stdout")
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="print segments with timestamps as they are transcribed"
    )
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {version('echoscribe')}")
    return parser


def log(message: str) -> None:
    print(message, file=sys.stderr)


def resolve_model_name(model: str) -> str:
    """A local folder is used as is; a bare name like `whisper-large-v3-mlx` gets the mlx-community/ prefix."""
    if Path(model).expanduser().is_dir() or "/" in model:
        return model
    return f"{DEFAULT_ORG}/{model}"


def ensure_model(model: str) -> str:
    """Return a local folder with the model, downloading it from Hugging Face on first use."""
    local = Path(model).expanduser()
    if local.is_dir():
        return str(local)

    from huggingface_hub import get_token, snapshot_download
    from huggingface_hub.errors import GatedRepoError, LocalEntryNotFoundError, RepositoryNotFoundError
    from huggingface_hub.utils import logging as hf_logging

    try:
        cached = snapshot_download(repo_id=model, local_files_only=True)
        # An interrupted download leaves a snapshot without weights: download again to complete it.
        if any(Path(cached).glob("weights.*")):
            return cached
    except LocalEntryNotFoundError:
        pass  # not cached yet: download below

    log(f"Downloading model {model} (first run only; cached in ~/.cache/huggingface)")
    if get_token() is None:
        log("Tip: set HF_TOKEN (https://huggingface.co/settings/tokens) for faster downloads and higher rate limits.")
    # The Hub sends warnings (e.g. about missing HF_TOKEN) that are printed into the middle of the
    # progress bars; we print our own hint above instead.
    hf_logging.set_verbosity_error()

    try:
        return snapshot_download(repo_id=model)
    except GatedRepoError as e:
        raise UserError(
            f"Model '{model}' is gated: accept its terms at https://huggingface.co/{model} "
            "and set HF_TOKEN to a token of that account."
        ) from e
    except RepositoryNotFoundError as e:
        raise UserError(
            f"Model '{model}' not found on Hugging Face.\n"
            f"Use a full repo id such as {DEFAULT_MODEL} or {DEFAULT_ORG}/whisper-large-v3-mlx.\n"
            f"Available MLX Whisper models: {MODELS_URL}"
        ) from e
    except LocalEntryNotFoundError as e:
        raise UserError(
            f"Could not download model '{model}': Hugging Face is unreachable. Check your internet connection."
        ) from e
    except OSError as e:
        raise UserError(f"Could not download model '{model}': {e}") from e


def transcribe(audio: Path, model_path: str, language: str | None, verbose: bool) -> dict:
    import mlx_whisper

    try:
        # verbose=False shows a progress bar, True also prints each segment, None is silent.
        return mlx_whisper.transcribe(str(audio), path_or_hf_repo=model_path, language=language, verbose=verbose)
    except RuntimeError as e:
        if "Failed to load audio" not in str(e):
            raise
        details = str(e).strip().splitlines()[-1]
        raise UserError(f"ffmpeg could not read audio from {audio}: {details}") from e


def run(args: argparse.Namespace) -> None:
    if not args.audio.is_file():
        raise UserError(f"No such file: {args.audio}")
    if shutil.which("ffmpeg") is None:
        raise UserError("ffmpeg is not installed or not on PATH; install it with: brew install ffmpeg")

    model = resolve_model_name(args.model)
    if model != args.model:
        log(f"Using model {model}")
    model_path = ensure_model(model)

    log(f"Transcribing {args.audio} with {model}")
    start = time.monotonic()
    result = transcribe(args.audio, model_path, args.language, args.verbose)
    text = result["text"].strip()
    elapsed = time.monotonic() - start
    log(f"Done in {elapsed:.0f}s (language: {result['language']})")

    if args.output:
        args.output.write_text(text + "\n")
        log(f"Wrote {args.output}")
    else:
        print(text)


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    try:
        run(args)
    except UserError as e:
        log(f"echoscribe: error: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        log("echoscribe: interrupted")
        sys.exit(130)


if __name__ == "__main__":
    main()
