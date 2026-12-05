# echoscribe

Transcribe audio to text on Apple Silicon using [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper).
Runs Whisper locally on the GPU via MLX — no audio leaves your machine.

## Requirements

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
echoscribe <audio-file> [-m MODEL] [-l LANGUAGE] [-o OUTPUT]
```

| Option | Description | Default |
| --- | --- | --- |
| `audio` | Path to an audio file — any format ffmpeg can read (mp3, m4a, wav, ogg, mp4, ...) | — |
| `-m`, `--model` | Hugging Face repo of an MLX Whisper model | `mlx-community/whisper-large-v3-turbo` |
| `-l`, `--language` | Language code (`en`, `ru`, `de`, ...); auto-detected if omitted | auto |
| `-o`, `--output` | Write the transcript to this file instead of stdout | stdout |

### Examples

```sh
# Print the transcript
echoscribe recording.m4a

# Force the language and save to a file
echoscribe interview.mp3 -l ru -o interview.txt

# Use a smaller, faster model
echoscribe memo.wav -m mlx-community/whisper-small-mlx
```

The model is downloaded from Hugging Face on first use and cached in `~/.cache/huggingface`.
The default `large-v3-turbo` model is ~1.6 GB.

### Models

Any model from the [mlx-community Whisper models](https://huggingface.co/mlx-community?search_models=whisper) works. Common choices:

| Model | Notes |
| --- | --- |
| `mlx-community/whisper-tiny-mlx` | Fastest, lowest quality |
| `mlx-community/whisper-small-mlx` | Good speed/quality balance |
| `mlx-community/whisper-large-v3-turbo` | Default — near large-v3 quality, much faster |
| `mlx-community/whisper-large-v3-mlx` | Best quality, slowest |

## Development

- Python dependencies live in `pyproject.toml`; run `uv sync` after changing it.
- The CLI is in `src/echoscribe/cli.py`.
- Flakes only see git-tracked files — `git add` new files before Nix can use them.

## License

[MIT](LICENSE) © 2026 Artyom Fartygin
