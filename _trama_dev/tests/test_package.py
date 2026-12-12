"""Smoke tests for the trama package skeleton (T-01)."""

from importlib.metadata import version


def test_package_imports() -> None:
    import trama

    assert trama.__name__ == "trama"


def test_version_matches_metadata() -> None:
    import trama

    assert trama.__version__ == version("trama")
