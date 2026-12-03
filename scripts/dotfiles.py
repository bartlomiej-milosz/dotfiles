"""Install and manage the macOS dotfiles."""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI_PACKAGES = ("git", "sheldon", "starship", "zsh")
DESKTOP_PACKAGES = (*CLI_PACKAGES, "ghostty")


def stow(*args: str) -> None:
    subprocess.run(
        [
            "stow",
            "--no-folding",
            r"--ignore=\.DS_Store$",
            r"--ignore=\.swp$",
            f"--dir={ROOT}",
            f"--target={Path.home()}",
            *args,
        ],
        cwd=ROOT,
        check=True,
    )


def sync(*, cli: bool, dry_run: bool = False) -> None:
    packages = CLI_PACKAGES if cli else DESKTOP_PACKAGES
    # Check all selected packages before changing any links.
    stow("--simulate", "--restow", *packages)
    if dry_run:
        print("Dry run complete.")
        return
    stow("--restow", *packages)
    print("Dotfiles linked.")


def install_sdkman() -> None:
    directory = Path(os.environ.get("SDKMAN_DIR") or Path.home() / ".sdkman")
    init_script = directory / "bin/sdkman-init.sh"
    if init_script.is_file() and init_script.stat().st_size:
        return

    with tempfile.TemporaryDirectory() as temp_dir:
        installer = Path(temp_dir) / "sdkman-install.sh"
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--output",
                installer,
                "https://get.sdkman.io?rcupdate=false",
            ],
            check=True,
        )
        subprocess.run(
            ["/bin/zsh", "-f", installer],
            env={**os.environ, "SDKMAN_DIR": str(directory)},
            check=True,
        )

    if not init_script.is_file() or not init_script.stat().st_size:
        raise RuntimeError(f"SDKMAN installation did not initialize {init_script}.")


def install(*, cli: bool) -> None:
    profile = "cli" if cli else "desktop"
    subprocess.run(
        ["brew", "bundle", "install", "--no-upgrade", f"--file={ROOT / 'Brewfile'}"],
        env={**os.environ, "HOMEBREW_DOTFILES_PROFILE": profile},
        check=True,
    )
    install_sdkman()
    sync(cli=cli)
    config = ROOT / "sheldon/.config/sheldon/plugins.toml"
    subprocess.run(["sheldon", "--config-file", str(config), "lock"], check=True)
    print("Ready. Open a new terminal or run: exec zsh")


def purge(package: str | None) -> None:
    if package is None:
        try:
            answer = input("Unlink all managed configs? [y/N] ")
        except EOFError:
            return
        if answer.lower() != "y":
            return
    packages = DESKTOP_PACKAGES if package is None else (package,)
    stow("--delete", *packages)
    print("Configs unlinked.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    installer = commands.add_parser("install", help="install packages and link configs")
    linker = commands.add_parser("sync", help="link configs with GNU Stow")
    linker.add_argument(
        "--dry-run", action="store_true", help="check for link conflicts"
    )
    unlinker = commands.add_parser("purge", help="unlink managed configs")
    unlinker.add_argument("package", nargs="?", choices=DESKTOP_PACKAGES)
    for command in (installer, linker):
        profile = command.add_mutually_exclusive_group()
        profile.add_argument("--cli", action="store_true", help="shell tools only")
        profile.add_argument(
            "--desktop",
            dest="cli",
            action="store_false",
            help="include Ghostty (default)",
        )
        command.set_defaults(cli=False)
    args = parser.parse_args()
    if sys.platform != "darwin":
        parser.exit(1, "This toolkit requires macOS.\n")

    try:
        if args.command == "install":
            install(cli=args.cli)
        elif args.command == "sync":
            sync(cli=args.cli, dry_run=args.dry_run)
        else:
            purge(args.package)
    except FileNotFoundError as error:
        print(
            f"Required command not found: {error.filename}. See the README for setup.",
            file=sys.stderr,
        )
        return 1
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    except subprocess.CalledProcessError:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
