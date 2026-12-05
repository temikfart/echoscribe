import sys
import types
from importlib.metadata import version
from pathlib import Path

import pytest
from huggingface_hub.errors import GatedRepoError, LocalEntryNotFoundError, RepositoryNotFoundError

from echoscribe import cli
from echoscribe.cli import DEFAULT_MODEL, UserError, build_parser, ensure_model, main, resolve_model_name


@pytest.fixture
def audio(tmp_path):
    path = tmp_path / "lecture.mp4"
    path.write_bytes(b"")
    return path


@pytest.fixture
def fake_whisper(monkeypatch):
    """Replace mlx_whisper, ffmpeg lookup and model download, so tests need no Metal, ffmpeg or network."""
    calls = []

    def transcribe(audio, **kwargs):
        calls.append((audio, kwargs))
        return {"text": "  hello world  ", "language": "en"}

    monkeypatch.setitem(sys.modules, "mlx_whisper", types.SimpleNamespace(transcribe=transcribe))
    monkeypatch.setattr(cli.shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(cli, "ensure_model", lambda model: f"/models/{model}")
    return calls


def fake_snapshot_download(monkeypatch, cached, download):
    """Patch huggingface_hub.snapshot_download: `cached`/`download` are a path to return or an exception to raise."""
    calls = []

    def snapshot_download(repo_id, local_files_only=False):
        calls.append(local_files_only)
        outcome = cached if local_files_only else download
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr("huggingface_hub.snapshot_download", snapshot_download)
    monkeypatch.setattr("huggingface_hub.get_token", lambda: "token")
    return calls


def hub_error(cls, message="error"):
    """Build a huggingface_hub error without a real HTTP response (its type differs between library versions)."""
    error = cls.__new__(cls)
    Exception.__init__(error, message)
    return error


def test_parser_defaults():
    args = build_parser().parse_args(["lecture.mp4"])
    assert args.audio == Path("lecture.mp4")
    assert args.model == DEFAULT_MODEL
    assert args.language is None
    assert args.output is None
    assert args.verbose is False


def test_parser_options():
    args = build_parser().parse_args(["a.m4a", "-m", "some/model", "-l", "ru", "-o", "out.txt", "-v"])
    assert (args.model, args.language, args.output, args.verbose) == ("some/model", "ru", Path("out.txt"), True)


@pytest.mark.parametrize("flag", ["--version", "-V"])
def test_version(flag, capsys):
    with pytest.raises(SystemExit) as exc:
        build_parser().parse_args([flag])
    assert exc.value.code == 0
    assert capsys.readouterr().out == f"echoscribe {version('echoscribe')}\n"


def test_resolve_model_name(tmp_path):
    assert resolve_model_name("whisper-large-v3-mlx") == "mlx-community/whisper-large-v3-mlx"
    assert resolve_model_name("someone/whisper") == "someone/whisper"
    assert resolve_model_name(str(tmp_path)) == str(tmp_path)


def test_main_prints_stripped_text(fake_whisper, audio, capsys):
    main([str(audio), "-l", "en", "-m", "whisper-tiny-mlx"])
    out = capsys.readouterr()
    assert out.out == "hello world\n"
    assert "Using model mlx-community/whisper-tiny-mlx" in out.err
    assert "language: en" in out.err
    path, kwargs = fake_whisper[0]
    assert path == str(audio)
    assert kwargs == {"path_or_hf_repo": "/models/mlx-community/whisper-tiny-mlx", "language": "en", "verbose": False}


def test_main_writes_output_file(fake_whisper, audio, tmp_path, capsys):
    out_file = tmp_path / "out.txt"
    main([str(audio), "-o", str(out_file)])
    assert out_file.read_text() == "hello world\n"
    assert capsys.readouterr().out == ""


def run_failing(argv, capsys):
    with pytest.raises(SystemExit) as exc:
        main(argv)
    assert exc.value.code == 1
    return capsys.readouterr().err


def test_missing_audio_file(fake_whisper, capsys):
    assert "No such file: nope.mp4" in run_failing(["nope.mp4"], capsys)


def test_missing_ffmpeg(fake_whisper, audio, monkeypatch, capsys):
    monkeypatch.setattr(cli.shutil, "which", lambda name: None)
    assert "brew install ffmpeg" in run_failing([str(audio)], capsys)


def test_unreadable_audio(fake_whisper, audio, monkeypatch, capsys):
    def transcribe(audio, **kwargs):
        raise RuntimeError("Failed to load audio: ffmpeg version 8\nInvalid data found when processing input")

    monkeypatch.setitem(sys.modules, "mlx_whisper", types.SimpleNamespace(transcribe=transcribe))
    err = run_failing([str(audio)], capsys)
    assert "ffmpeg could not read audio" in err
    assert "Invalid data found when processing input" in err
    assert "Traceback" not in err


def test_ensure_model_uses_cache(monkeypatch, tmp_path):
    (tmp_path / "weights.safetensors").write_bytes(b"")
    calls = fake_snapshot_download(monkeypatch, cached=str(tmp_path), download=AssertionError("must not download"))
    assert ensure_model("mlx-community/x") == str(tmp_path)
    assert calls == [True]


def test_ensure_model_redownloads_incomplete_cache(monkeypatch, tmp_path):
    calls = fake_snapshot_download(monkeypatch, cached=str(tmp_path), download="/downloaded")
    assert ensure_model("mlx-community/x") == "/downloaded"
    assert calls == [True, False]


def test_ensure_model_local_folder(tmp_path):
    assert ensure_model(str(tmp_path)) == str(tmp_path)


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (RepositoryNotFoundError, "not found on Hugging Face"),
        (GatedRepoError, "is gated"),
        (LocalEntryNotFoundError, "Hugging Face is unreachable"),
    ],
)
def test_ensure_model_errors(monkeypatch, error, expected):
    fake_snapshot_download(monkeypatch, cached=LocalEntryNotFoundError("not cached"), download=hub_error(error))
    with pytest.raises(UserError, match=expected):
        ensure_model("mlx-community/x")
