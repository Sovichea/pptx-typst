from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from pptx_typst import cli


def run_init(monkeypatch: pytest.MonkeyPatch, project: Path, *flags: str) -> None:
    monkeypatch.setattr(sys, "argv", ["pptx-typst", "init", str(project), *flags])
    cli.main()


def run_git(project: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(project), *args], check=check,
        capture_output=True, text=True,
    )


@pytest.mark.skipif(shutil.which("git") is None, reason="Git not installed")
def test_init_creates_independent_repository_without_commits_or_remotes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    run_git(tmp_path, "init", "--quiet", "--template=")
    original_config = (tmp_path / ".git" / "config").read_bytes()
    project = tmp_path / "local deck"
    with monkeypatch.context() as context:
        context.setenv("GIT_DIR", str(tmp_path / ".git"))
        context.setenv("GIT_WORK_TREE", str(tmp_path))
        run_init(context, project)
    assert Path(run_git(project, "rev-parse", "--show-toplevel").stdout.strip()).samefile(project)
    assert run_git(project, "rev-parse", "--verify", "HEAD", check=False).returncode != 0
    # Read the local file directly so a user's global config cannot affect the assertion.
    assert "[remote " not in (project / ".git" / "config").read_text(encoding="utf-8")
    assert (tmp_path / ".git" / "config").read_bytes() == original_config


def test_init_no_git_never_looks_up_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def unexpected_git(_name: str) -> None:
        pytest.fail("init --no-git must not look up Git")

    monkeypatch.setattr(cli.shutil, "which", unexpected_git)
    project = tmp_path / "starter"
    run_init(monkeypatch, project, "--no-git")
    assert not (project / ".git").exists()
    assert (project / "main.typ").is_file()


@pytest.mark.parametrize("worktree_file", [False, True])
def test_existing_repo_and_rerun_are_untouched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, worktree_file: bool,
) -> None:
    marker = tmp_path / ".git"
    if not worktree_file:
        marker.mkdir()
        marker = marker / "config"
    metadata = b"gitdir: /path/to/existing/worktree\n" if worktree_file else b"[core]\n"
    marker.write_bytes(metadata)
    user_file = tmp_path / "keep.txt"
    user_file.write_bytes(b"keep")
    monkeypatch.setattr(cli.shutil, "which", lambda _name: pytest.fail("existing Git must be untouched"))

    run_init(monkeypatch, tmp_path)
    starter = tmp_path / "main.typ"
    starter.write_bytes(b"user edits")
    with pytest.raises(SystemExit, match="Refusing to overwrite"):
        run_init(monkeypatch, tmp_path)
    assert starter.read_bytes() == b"user edits"
    run_init(monkeypatch, tmp_path, "--force")
    assert starter.read_bytes() != b"user edits"
    assert marker.read_bytes() == metadata
    assert user_file.read_bytes() == b"keep"


def test_missing_git_fails_before_writing_and_suggests_opt_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(cli.shutil, "which", lambda _name: None)
    project = tmp_path / "not-yet-created"
    with pytest.raises(SystemExit, match="Git was not found on PATH.*--no-git"):
        run_init(monkeypatch, project)
    assert not project.exists()


def test_git_failure_preserves_stderr_and_does_not_create_starter_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(cli.shutil, "which", lambda _name: "git")

    def failed_init(args: list[str], **options: object) -> subprocess.CompletedProcess[str]:
        assert "--template=" in args
        return subprocess.CompletedProcess(args, 1, "", "could not write configuration")

    monkeypatch.setattr(cli.subprocess, "run", failed_init)
    with pytest.raises(SystemExit, match="could not write configuration"):
        run_init(monkeypatch, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_init_does_not_follow_starter_symlink_even_with_force(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    external = tmp_path / "private.txt"
    external.write_bytes(b"keep")
    project = tmp_path / "starter"
    project.mkdir()
    try:
        (project / "main.typ").symlink_to(external)
    except OSError as exc:
        pytest.skip(f"runner cannot create symlinks: {exc}")
    with pytest.raises(SystemExit, match="symbolic link"):
        run_init(monkeypatch, project, "--force")
    assert external.read_bytes() == b"keep"
    assert not (project / ".git").exists()
