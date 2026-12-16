"""Command line entry points for pptx-typst."""

from __future__ import annotations

import argparse
from importlib import resources
import os
from pathlib import Path
import runpy
import shutil
import subprocess

from .typst_to_pptx import main as _typst_to_pptx_main


def pptx_to_typst() -> None:
    """Run the forward converter's established command line interface."""
    runpy.run_module("pptx_typst.pptx_to_typst", run_name="__main__")


def typst_to_pptx() -> None:
    """Run the reverse converter's command line interface."""
    _typst_to_pptx_main()


def validate_layout() -> None:
    """Run the optional source geometry validation script."""
    runpy.run_module("pptx_typst.validate_layout", run_name="__main__")


def _write_template(name: str, destination: Path, force: bool) -> None:
    if destination.exists() and not force:
        raise SystemExit(f"Refusing to overwrite {destination}; pass --force to replace it.")
    package = resources.files("pptx_typst")
    source = package.joinpath("templates", name).read_text(encoding="utf-8")
    if name == "pptx-typst.typ":
        paragraph_helper = package.joinpath("table_paragraph.typ").read_text(encoding="utf-8")
        source += "\n" + paragraph_helper
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(source, encoding="utf-8")
    print(f"Created {destination}")


def _starter_assets() -> list[tuple[str, bytes]]:
    assets = resources.files("pptx_typst").joinpath("templates", "assets")
    return [(asset.name, asset.read_bytes()) for asset in sorted(assets.iterdir(), key=lambda item: item.name) if asset.is_file()]


def _init_git(project: Path) -> None:
    marker = project / ".git"
    # A worktree or submodule uses a file instead of a .git directory.
    if marker.is_symlink() or marker.exists():
        return
    git = shutil.which("git")
    if git is None:
        raise SystemExit("Git was not found on PATH. Install Git or pass --no-git.")
    # Do not let overrides in the calling shell point Git to another repository.
    overrides = {
        "GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE",
        "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    }
    env = {key: value for key, value in os.environ.items() if key.upper() not in overrides}
    try:
        result = subprocess.run(
            [git, "init", "--quiet", "--template=", "--", str(project.resolve())],
            env=env, capture_output=True, text=True, errors="replace", check=False,
        )
    except OSError as exc:
        raise SystemExit(f"Could not run Git: {exc}. Pass --no-git to skip Git.") from exc
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or f"exit code {result.returncode}"
        raise SystemExit(
            f"Could not initialize Git in {project}: {detail}\n"
            "Fix the Git error or pass --no-git to skip Git."
        )
    print(f"Initialized local Git repository in {project}")


def main() -> None:
    """Create the starter Typst module or initialize an authoring project."""
    parser = argparse.ArgumentParser(
        prog="pptx-typst",
        description="Create a Typst authoring project for the supported PPTX subset.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    module = commands.add_parser("module", help="write only pptx-typst.typ")
    module.add_argument("--output", type=Path, default=Path("pptx-typst.typ"))
    module.add_argument("--force", action="store_true", help="replace an existing output file")

    init = commands.add_parser("init", help="create a starter Typst project and local Git repository")
    init.add_argument("directory", nargs="?", type=Path, default=Path("pptx-typst-project"))
    init.add_argument("--force", action="store_true", help="replace generated files that already exist")

    init.add_argument("--no-git", action="store_true",
                      help="skip Git initialization (e.g. inside an existing repository)")

    compile_parser = commands.add_parser("compile", help="render Typst using typst-py")
    compile_parser.add_argument("source", type=Path)
    compile_parser.add_argument("--output", type=Path, required=True)
    compile_parser.add_argument("--font-path", action="append", type=Path, default=[])
    compile_parser.add_argument("--root", type=Path)
    compile_parser.add_argument("--format", choices=["pdf", "svg", "png"])
    compile_parser.add_argument("--ppi", type=float)

    args = parser.parse_args()
    if args.command == "compile":
        from .engine import compile_document
        args.output.parent.mkdir(parents=True, exist_ok=True)
        compile_document(args.source, args.output, font_paths=args.font_path,
                         root=args.root, format=args.format, ppi=args.ppi)
        return

    if args.command == "module":
        _write_template("pptx-typst.typ", args.output, args.force)
        return

    project = args.directory
    outputs = [project / "pptx-typst.typ", project / "main.typ"]
    assets = _starter_assets()
    outputs.extend(project / "assets" / name for name, _ in assets)
    conflicts = [path for path in outputs if path.exists() or path.is_symlink()]
    if conflicts and not args.force:
        names = ", ".join(str(path) for path in conflicts)
        raise SystemExit(f"Refusing to overwrite {names}; pass --force to replace them.")
    if project.exists() and not project.is_dir():
        raise SystemExit(f"{project} is not a directory.")
    if any(path.is_dir() or path.is_symlink() for path in conflicts):
        raise SystemExit("A starter file path is a directory or a symbolic link; move it before retrying.")
    asset_directory = project / "assets"
    if asset_directory.is_symlink() or (asset_directory.exists() and not asset_directory.is_dir()):
        raise SystemExit(f"{asset_directory} must be a regular directory.")
    if not args.no_git:
        _init_git(project)
    project.mkdir(parents=True, exist_ok=True)
    for name in ("pptx-typst.typ", "main.typ"):
        _write_template(name, project / name, force=True)
    asset_directory.mkdir(exist_ok=True)
    for name, content in assets:
        destination = asset_directory / name
        destination.write_bytes(content)
        print(f"Created {destination}")

if __name__ == '__main__':
    main()
