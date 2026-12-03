import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = (sys.executable, str(ROOT / "scripts/dotfiles.py"))
ZSH_FIXTURE = ROOT / "tests/zsh-keybindings.zsh"
ZSH_CONFIG = ROOT / "zsh/.zshrc"
SHELL_PACKAGES = ("git", "sheldon", "starship", "zsh")


class DotfilesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def run_cli(self, *args: str, answer: str = "", succeeds: bool = True) -> str:
        result = subprocess.run(
            [*CLI, *args],
            check=False,
            cwd=self.home,
            env={**os.environ, "HOME": str(self.home)},
            input=answer,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        self.assertEqual(result.returncode == 0, succeeds, result.stdout)
        return result.stdout

    def assert_package_links(self, *packages: str) -> None:
        for package in packages:
            source_dir = ROOT / package
            for source in source_dir.rglob("*"):
                if (
                    not source.is_file()
                    or source.name == ".DS_Store"
                    or source.suffix == ".swp"
                ):
                    continue
                link = self.home / source.relative_to(source_dir)
                self.assertTrue(link.is_symlink(), link)
                self.assertEqual(link.resolve(), source.resolve())

    def assert_no_links(self) -> None:
        self.assertEqual(
            [path for path in self.home.rglob("*") if path.is_symlink()], []
        )

    def test_dry_run(self) -> None:
        self.run_cli("sync", "--dry-run")
        self.assertEqual(list(self.home.iterdir()), [])

    def test_cli_sync_is_repeatable(self) -> None:
        for _ in range(2):
            self.run_cli("sync", "--cli")
            self.assert_package_links(*SHELL_PACKAGES)
        self.assertFalse((self.home / ".config/ghostty").exists())

    def test_desktop_and_purge_preserve_local_data(self) -> None:
        local_files = (
            ".zshrc.local",
            ".gitconfig.local",
            ".zsh_history",
            ".config/cache/keep",
        )
        (self.home / ".config/cache").mkdir(parents=True)
        for name in local_files:
            (self.home / name).write_text("preserve me\n")

        self.run_cli("sync")
        self.run_cli("sync", "--desktop")
        self.run_cli("sync", "--cli")
        self.assert_package_links(*SHELL_PACKAGES, "ghostty")

        self.run_cli("purge", "ghostty")
        self.assertFalse(os.path.lexists(self.home / ".config/ghostty/config"))
        self.assert_package_links(*SHELL_PACKAGES)
        self.run_cli("purge", answer="n\n")
        self.assert_package_links(*SHELL_PACKAGES)
        self.run_cli("purge", answer="y\n")
        self.assert_no_links()
        for name in local_files:
            self.assertEqual((self.home / name).read_text(), "preserve me\n")

    def test_conflict_prevents_partial_linking(self) -> None:
        conflict = self.home / ".zshrc"
        conflict.write_text("existing config\n")
        for profile in ("--cli", "--desktop"):
            with self.subTest(profile=profile):
                output = self.run_cli("sync", profile, succeeds=False)
                self.assertIn(".zshrc", output)
                self.assert_no_links()
                self.assertEqual(list(self.home.iterdir()), [conflict])
                self.assertEqual(conflict.read_text(), "existing config\n")

    def test_zed_links_only_settings(self) -> None:
        command = ["stow", "--no-folding", f"--dir={ROOT}", f"--target={self.home}"]
        env = {**os.environ, "HOME": str(self.home)}
        config = self.home / ".config/zed"
        prompts = config / "prompts"
        prompts.mkdir(parents=True)
        keymap = config / "keymap.json"
        keymap.write_text("[]\n")

        subprocess.run([*command, "zed"], cwd=self.home, env=env, check=True)
        self.assert_package_links("zed")
        self.assertCountEqual(
            list(config.iterdir()),
            [config / "settings.json", keymap, prompts],
        )
        subprocess.run(
            [*command, "--delete", "zed"], cwd=self.home, env=env, check=True
        )
        self.assertCountEqual(list(config.iterdir()), [keymap, prompts])
        self.assertEqual(keymap.read_text(), "[]\n")

    def test_zsh_keybindings(self) -> None:
        for script in (ZSH_CONFIG, ZSH_FIXTURE):
            subprocess.run(["/bin/zsh", "-n", script], check=True)
        bin_dir = self.home / "bin"
        bin_dir.mkdir()
        (bin_dir / "mv").symlink_to("/bin/mv")
        for state in ("widget", "no-widget", "no-sheldon"):
            with self.subTest(state=state):
                zsh_home = self.home / state
                zsh_home.mkdir()
                result = subprocess.run(
                    ["/bin/zsh", "-f", "-i", ZSH_FIXTURE, ZSH_CONFIG, state],
                    check=False,
                    env={
                        "HOME": str(zsh_home),
                        "ZDOTDIR": str(zsh_home),
                        "PATH": str(bin_dir),
                        "TERM": "xterm-256color",
                    },
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                )
                self.assertEqual(result.returncode, 0, result.stdout)
