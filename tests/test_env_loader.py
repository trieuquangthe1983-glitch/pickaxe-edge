"""env_loader tests — isolated temp .env, no global state leakage."""

import os

import pytest

from core.env_loader import find_env_file, load_dotenv, parse_env


def test_parse_basic_kv():
    d = parse_env("A=1\nB=two\n")
    assert d == {"A": "1", "B": "two"}


def test_parse_ignores_comments_and_blanks():
    d = parse_env("# comment\n\nA=1\n   # indented comment\nB=2\n")
    assert d == {"A": "1", "B": "2"}


def test_parse_strips_surrounding_quotes():
    d = parse_env('A="hello world"\nB=\'single\'\nC=no_quotes\n')
    assert d["A"] == "hello world"
    assert d["B"] == "single"
    assert d["C"] == "no_quotes"


def test_parse_keeps_inner_equals():
    d = parse_env('JSON={"a":"b=c"}\n')
    assert d["JSON"] == '{"a":"b=c"}'


def test_parse_handles_export_prefix():
    d = parse_env("export FOO=bar\n")
    assert d == {"FOO": "bar"}


def test_load_sets_env(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("PICKAXE_TEST_KEY=from_dotenv\n", encoding="utf-8")
    monkeypatch.delenv("PICKAXE_TEST_KEY", raising=False)
    load_dotenv(env, force=True)
    assert os.environ["PICKAXE_TEST_KEY"] == "from_dotenv"


def test_real_env_wins_by_default(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("PICKAXE_TEST_KEY=from_dotenv\n", encoding="utf-8")
    monkeypatch.setenv("PICKAXE_TEST_KEY", "from_real_env")
    load_dotenv(env, force=True)
    # real env must NOT be clobbered
    assert os.environ["PICKAXE_TEST_KEY"] == "from_real_env"


def test_override_true_replaces(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("PICKAXE_TEST_KEY=from_dotenv\n", encoding="utf-8")
    monkeypatch.setenv("PICKAXE_TEST_KEY", "from_real_env")
    load_dotenv(env, override=True, force=True)
    assert os.environ["PICKAXE_TEST_KEY"] == "from_dotenv"


def test_missing_file_is_noop(tmp_path):
    missing = tmp_path / "nope.env"
    assert load_dotenv(missing, force=True) == {}


def test_find_env_file_walks_up(tmp_path):
    root = tmp_path / "proj"
    sub = root / "a" / "b"
    sub.mkdir(parents=True)
    (root / ".env").write_text("X=1", encoding="utf-8")
    found = find_env_file(sub)
    assert found is not None and found.name == ".env"


def test_repo_has_real_env_file_loadable():
    """The committed repo ships a real .env (gitignored). If present, it parses."""
    from pathlib import Path
    repo_env = Path(__file__).resolve().parent.parent / ".env"
    if repo_env.is_file():
        d = parse_env(repo_env.read_text(encoding="utf-8"))
        assert isinstance(d, dict)  # parses without error
