"""#35: the default cache lives in the per-user cache folder, never inside the package."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from currens import service


@pytest.fixture
def home(monkeypatch, tmp_path) -> Path:
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path / "home"))
    monkeypatch.delenv("XDG_CACHE_HOME", raising=False)
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    return tmp_path / "home"


def test_linux_defaults_to_dot_cache(monkeypatch, home) -> None:
    monkeypatch.setattr(sys, "platform", "linux")

    assert service._user_cache_dir() == home / ".cache"


def test_linux_honours_an_absolute_xdg_cache_home(monkeypatch, home, tmp_path) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))

    assert service._user_cache_dir() == tmp_path / "xdg"


@pytest.mark.parametrize("value", ["relative/cache", ""], ids=["relative", "empty"])
def test_linux_ignores_a_relative_or_empty_xdg_cache_home(
    monkeypatch, home, value
) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setenv("XDG_CACHE_HOME", value)

    assert service._user_cache_dir() == home / ".cache"


def test_macos_uses_library_caches(monkeypatch, home) -> None:
    monkeypatch.setattr(sys, "platform", "darwin")

    assert service._user_cache_dir() == home / "Library" / "Caches"


def test_windows_uses_local_app_data(monkeypatch, home, tmp_path) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))

    assert service._user_cache_dir() == tmp_path / "local"


def test_windows_without_local_app_data_falls_back_under_home(
    monkeypatch, home
) -> None:
    monkeypatch.setattr(sys, "platform", "win32")

    assert service._user_cache_dir() == home / "AppData" / "Local"


def test_default_cache_is_outside_the_package() -> None:
    package_dir = Path(service.__file__).resolve().parent
    default = service._default_db_path()

    assert default.parent.name == "currens"
    assert default.name == "exchange_rates.db"
    assert not default.is_relative_to(package_dir)


def test_no_home_fails_only_when_the_default_is_used(monkeypatch, tmp_path) -> None:
    def no_home(cls):
        raise RuntimeError("Could not determine home directory.")

    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delenv("XDG_CACHE_HOME", raising=False)
    monkeypatch.setattr(Path, "home", classmethod(no_home))
    monkeypatch.setattr(service, "_configured_db_path", None)

    with pytest.raises(RuntimeError, match="configure_service_database"):
        service.configure_service_database()
    service.configure_service_database(tmp_path / "c.db")
    assert service._current_db_path() == (tmp_path / "c.db").resolve()


def test_import_does_not_need_a_home_directory() -> None:
    # Containers running as an arbitrary uid have neither $HOME nor a passwd entry.
    import os
    import subprocess

    script = (
        "import pathlib\n"
        "def no_home(cls): raise RuntimeError('Could not determine home directory.')\n"
        "pathlib.Path.home = classmethod(no_home)\n"
        "import currens, currens.__main__\n"
        "print('ok')\n"
    )
    env = {**os.environ, "PYTHONPATH": str(Path(service.__file__).resolve().parents[1])}
    result = subprocess.run(  # noqa: S603 - this interpreter, a script written above
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "ok"
