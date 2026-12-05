import sys
import types
from importlib.metadata import version
from pathlib import Path

import pytest

from echoscribe.cli import DEFAULT_MODEL, build_parser, main


@pytest.fixture
def fake_whisper(monkeypatch):
    """Replace mlx_whisper with a stub so tests need neither Metal nor a model download."""
    calls = []

    def transcribe(audio, **kwargs):
        calls.append((audio, kwargs))
        return {"text": "  hello world  ", "language": "en"}

    monkeypatch.setitem(sys.modules, "mlx_whisper", types.SimpleNamespace(transcribe=transcribe))
    return calls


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


def test_main_prints_stripped_text(fake_whisper, capsys):
    main(["lecture.mp4", "-l", "en"])
    out = capsys.readouterr()
    assert out.out == "hello world\n"
    assert "language: en" in out.err
    audio, kwargs = fake_whisper[0]
    assert audio == "lecture.mp4"
    assert kwargs == {"path_or_hf_repo": DEFAULT_MODEL, "language": "en", "verbose": False}


def test_main_writes_output_file(fake_whisper, tmp_path, capsys):
    out_file = tmp_path / "out.txt"
    main(["lecture.mp4", "-o", str(out_file)])
    assert out_file.read_text() == "hello world\n"
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("flag", ["--version", "-V"])
def test_version(flag, capsys):
    with pytest.raises(SystemExit) as exc:
        build_parser().parse_args([flag])
    assert exc.value.code == 0
    assert capsys.readouterr().out == f"echoscribe {version('echoscribe')}\n"
