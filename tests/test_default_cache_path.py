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

    assert service.DEFAULT_DB_PATH.parent.name == "currens"
    assert service.DEFAULT_DB_PATH.name == "exchange_rates.db"
    assert not service.DEFAULT_DB_PATH.is_relative_to(package_dir)
