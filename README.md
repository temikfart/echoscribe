# echoscribe

Transcribe audio to text on Apple Silicon using [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper).
Runs Whisper locally on the GPU via MLX — no audio leaves your machine.

## Install

Requires a Mac with Apple Silicon, [uv](https://docs.astral.sh/uv/) and ffmpeg.
Each [GitHub release](https://github.com/temikfart/echoscribe/releases) has a wheel to install as a uv tool:

```sh
brew install uv ffmpeg
uv tool install https://github.com/temikfart/echoscribe/releases/download/X.Y.Z/echoscribe-X.Y.Z-py3-none-any.whl
```

This puts `echoscribe` on your `PATH` in its own isolated environment. The exact command is in each release's notes.
Upgrade by running `uv tool install --force` with the newer wheel URL; remove with `uv tool uninstall echoscribe`.

## Development requirements

- Mac with Apple Silicon (`aarch64-darwin`)
- [Nix](https://nixos.org/download) with flakes enabled
- [direnv](https://direnv.net/) (with [nix-direnv](https://github.com/nix-community/nix-direnv) recommended for caching)

The Nix dev shell provides Python 3.12, [uv](https://docs.astral.sh/uv/) and ffmpeg. Python packages are managed by uv in `.venv`.

## Setup

```sh
git clone https://github.com/temikfart/echoscribe
cd echoscribe
direnv allow   # loads the Nix dev shell
uv sync        # creates .venv and installs mlx-whisper (downloads ~120 MB of PyTorch the first time)
```

After `uv sync`, re-enter the directory (or run `direnv reload`) so the venv is activated.
From then on, `cd`-ing into the project activates everything automatically.

Without direnv, use `nix develop` and then `uv run echoscribe ...`.

## Usage

```sh
echoscribe <audio-file> [-m MODEL] [-l LANGUAGE] [-o OUTPUT] [-v] [-V]
```

| Option | Description | Default |
| --- | --- | --- |
| `audio` | Path to an audio file — any format ffmpeg can read (mp3, m4a, wav, ogg, mp4, ...) | — |
| `-m`, `--model` | MLX Whisper model: a Hugging Face repo (`owner/name`), a bare name (assumed to be in `mlx-community/`) or a local folder | `mlx-community/whisper-large-v3-turbo` |
| `-l`, `--language` | Language code (`en`, `ru`, `de`, ...); auto-detected if omitted | auto |
| `-o`, `--output` | Write the transcript to this file instead of stdout | stdout |
| `-v`, `--verbose` | Print segments with timestamps as they are transcribed | off |
| `-V`, `--version` | Print the installed version and exit | — |

### Examples

```sh
# Print the transcript
echoscribe recording.m4a

# Force the language and save to a file
echoscribe interview.mp3 -l ru -o interview.txt

# Use a smaller, faster model
echoscribe memo.wav -m mlx-community/whisper-small-mlx
```

The model is downloaded from Hugging Face on first use and cached in `~/.cache/huggingface`; later runs work offline.
Downloads work without an account, but setting `HF_TOKEN` to a [Hugging Face token](https://huggingface.co/settings/tokens) makes them faster.
The default `large-v3-turbo` model is ~1.6 GB.

### Models

Any model from the [mlx-community Whisper models](https://huggingface.co/mlx-community?search_models=whisper) works, with or without the `mlx-community/` prefix (`-m whisper-large-v3-mlx`). Common choices:

| Model | Notes |
| --- | --- |
| `mlx-community/whisper-tiny-mlx` | Fastest, lowest quality |
| `mlx-community/whisper-small-mlx` | Good speed/quality balance |
| `mlx-community/whisper-large-v3-turbo` | Default — near large-v3 quality, much faster |
| `mlx-community/whisper-large-v3-mlx` | Best quality, slowest |

## Development

- Python dependencies live in `pyproject.toml`; run `uv sync` after changing it.
- The CLI is in `src/echoscribe/cli.py`, tests are in `tests/`.
- Lint, format and test: `ruff check . && ruff format --check . && pytest`.
- Flakes only see git-tracked files — `git add` new files before Nix can use them.

### CI and releases

`.github/workflows/ci.yml` lints, tests and builds on every branch push and pull request.
To release, bump `version` in `pyproject.toml`, merge to `main`, then tag that commit and push the tag:

```sh
git tag 0.2.0 && git push origin 0.2.0
```

The tag must be on `main` and match the package version. The workflow then creates a GitHub release named after the tag,
with the wheel and sdist attached, install instructions, the commits since the previous tag and GitHub's generated changelog.

## License

[MIT](LICENSE) © 2026 Artyom Fartygin
