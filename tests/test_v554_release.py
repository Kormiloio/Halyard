"""Guard the release job boundary and run the actual tag checks offline."""

import os
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
WORKFLOW_FILE = ROOT / ".github/workflows/publish.yml"
if not WORKFLOW_FILE.exists() and (ROOT / "PKG-INFO").exists():
    pytest.skip("Source distributions omit GitHub workflows", allow_module_level=True)
WORKFLOW = WORKFLOW_FILE.read_text(encoding="utf-8")


def test_only_upload_job_has_publishing_authority():
    build, publish = WORKFLOW.split("\n  publish:\n")
    assert "id-token:" not in build and "environment: pypi" not in build
    assert "contents: read" in build
    assert build.index("Validate tag syntax") < build.index("actions/checkout@")
    assert build.index("PKG_VERSION=") < build.index("pip install")
    assert build.index("twine check dist/*") < build.index("actions/upload-artifact@")
    assert "needs: build" in publish and "environment: pypi" in publish
    assert "id-token: write" in publish
    assert "run:" not in publish and "checkout@" not in publish
    assert publish.index("actions/download-artifact@") < publish.index("pypa/gh-action-")
    assert "name: distributions" in build and "name: distributions" in publish


def _release_shell():
    if sys.platform == "win32":
        # System32/bash.exe launches WSL, which has no distro on hosted runners.
        git = shutil.which("git")
        if git:
            shell = Path(git).parents[1] / "bin" / "bash.exe"
            if shell.is_file():
                return str(shell)
        return None
    return shutil.which("bash")


@pytest.mark.skipif(not _release_shell(), reason="Requires Bash or Git for Windows")
@pytest.mark.parametrize(
    "tag,ok", [("v1.2.3", True), ("v1.2.4", False), ("main", False), ("v1.2.3-rc", False)]
)
def test_tag_guards(tmp_path, tag, ok):
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "1.2.3"\n')
    for step in ("Validate tag syntax", "Verify the git tag"):
        body = WORKFLOW.split("- name: " + step, 1)[1].split("run: |\n", 1)[1].split("\n\n", 1)[0]
        result = subprocess.run(
            [_release_shell(), "-ec", textwrap.dedent(body)],
            cwd=tmp_path,
            env={
                **os.environ,
                "RELEASE_TAG": tag,
                "PATH": str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"],
            },
            check=False,
        )
        if result.returncode:
            break
    assert result.returncode == (0 if ok else 1)
