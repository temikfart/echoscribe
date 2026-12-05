# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

A small CLI (`echoscribe`) that transcribes audio files with `mlx-whisper` on the Apple Silicon GPU. The whole tool is `src/echoscribe/cli.py`: argparse → `mlx_whisper.transcribe(...)` → print or write `result["text"]`. Only `aarch64-darwin` is supported (MLX requires Metal).

## Environment: Nix + direnv + uv

There are two layers, split on purpose:

- **Nix (`flake.nix`)** provides only system tools: Python 3.12, `uv`, `ffmpeg` (mlx-whisper decodes audio by shelling out to ffmpeg). It sets `UV_PYTHON` to the Nix interpreter and `UV_PYTHON_DOWNLOADS=never`, so uv never fetches its own Python.
- **uv (`pyproject.toml` / `uv.lock`)** manages all Python packages in `.venv`. mlx-whisper isn't packaged in Nix, so Python deps belong here, not in the flake.
- **`.envrc`** runs `use flake` (cached by nix-direnv), then activates `.venv` if it exists.

Do not put `uv sync` (or any other slow or networked step) in the flake's `shellHook` or in `.envrc`. It would run on every directory entry and hang direnv. The first sync pulls in PyTorch (~120 MB, a transitive dep of mlx-whisper).

Flakes only see git-tracked files: `git add` new files before Nix evaluation can see them. That's also why the repo is a git repo; without one, the flake would copy `.venv` into the Nix store.

## Commands

```sh
uv sync                     # install/update Python deps after editing pyproject.toml
direnv reload               # re-activate after creating .venv or changing flake.nix
echoscribe <file> [-m MODEL] [-l LANG] [-o OUT]
uv add <pkg>                # add a dependency (updates pyproject.toml and uv.lock)
nix develop                 # dev shell without direnv; then use `uv run echoscribe ...`
```

There are no tests or linters configured yet.

The default model is `mlx-community/whisper-large-v3-turbo` (~1.6 GB, downloaded from Hugging Face on first run into `~/.cache/huggingface`). For quick manual checks, use `-m mlx-community/whisper-tiny-mlx`.
