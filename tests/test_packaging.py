"""Regression tests for Termux-specific Debian archive compatibility."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "packaging/validate_deb.py"


def test_control_uses_termux_runtime_dependencies_but_not_repository_ytdlp():
    control = (ROOT / "packaging/control.in").read_text()

    assert (
        "Depends: python, python-brotli, python-pycryptodomex, yt-dlp-ejs, deno, ffmpeg\n"
        in control
    )
    assert "python-yt-dlp" not in control


def test_vendor_lock_contains_current_pure_python_ytdlp():
    requirements = (ROOT / "packaging/vendor-requirements.txt").read_text()

    assert "yt-dlp==2026.8.19" in requirements
    assert "sha256:1d57897e94c6665a0a6f9bc54b34e584284e32c034ffab3a7df25d8f7b24eedf" in requirements


@pytest.mark.skipif(
    shutil.which("dpkg-deb") is None or shutil.which("ar") is None,
    reason="requires dpkg-deb and ar",
)
def test_validator_rejects_gzip_debian_members(tmp_path):
    control = tmp_path / "stage/DEBIAN"
    control.mkdir(parents=True)
    (control / "control").write_text(
        "Package: y2mp3\nVersion: 0.1.1\nArchitecture: all\n"
        "Maintainer: Test <test@example.invalid>\nDescription: Compression fixture\n"
    )
    package = tmp_path / "gzip.deb"
    subprocess.run(
        [
            "dpkg-deb",
            "--root-owner-group",
            "--uniform-compression",
            "-Zgzip",
            "--build",
            str(tmp_path / "stage"),
            str(package),
        ],
        check=True,
        capture_output=True,
    )

    result = subprocess.run(
        [sys.executable, str(VALIDATOR), str(package), "0.1.1"],
        capture_output=True,
        text=True,
    )

    assert result.returncode != 0
    assert "Termux requires" in result.stderr
    assert "control.tar.gz" in result.stderr
