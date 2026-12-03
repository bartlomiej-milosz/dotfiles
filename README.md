# dotfiles

Personal macOS dotfiles for Zsh, Starship, Sheldon, Git, and Ghostty. The setup
uses Homebrew for packages and GNU Stow for configuration links. Zed settings
are available separately.

## Install

Install [Homebrew](https://docs.brew.sh/Installation) and add it to your PATH.
The installer uses Python 3.11 or later.

```sh
brew install python
git clone https://github.com/bartlomiej-milosz/dotfiles.git ~/dotfiles
cd ~/dotfiles
python3 scripts/dotfiles.py install
```

The default desktop profile includes Ghostty and JetBrains Mono. Add `--cli`
for the shared tools only. Both profiles install [SDKMAN](https://sdkman.io/install/)
when needed and prepare the Sheldon plugins. Open a new terminal and run
`sdk version` to check SDKMAN. Choose JDKs separately with `sdk`.

If Stow reports a conflict, move the file it names to a backup location and retry.

## Add packages

Edit [Brewfile](Brewfile). Use `brew "ripgrep"` for a formula or `cask "zed"` for
an app. Entries above the desktop block apply to both profiles. Entries inside
the block apply to desktop only.

Run `brew bundle install --no-upgrade` from the repository root to apply the
package list. Run `python3 scripts/dotfiles.py install` if you also want to set
up SDKMAN, links, and plugins.

## Update or remove links

Run these from the repository root.

| Command | What it does |
| --- | --- |
| `python3 scripts/dotfiles.py sync --dry-run` | Preview links and detect conflicts. |
| `python3 scripts/dotfiles.py sync` | Update the desktop profile links. Add `--cli` for shell links. |
| `python3 scripts/dotfiles.py purge` | Unlink managed configs after confirmation. Pass a package name to unlink only that package. |
| `sheldon lock --update` | Update the shell plugins. |

Use `~/.zshrc.local` or `~/.gitconfig.local` for machine-specific settings. If
you're using this configuration on another account, set your Git name and email
in `~/.gitconfig.local`. Open a new Zsh session for shell changes or press
`Cmd+Shift+,` to reload Ghostty.

## Shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl+R` / `Ctrl+T` | Search shell history / pick a file with fzf. |
| Left `Option+C` | Pick a directory with fzf in Ghostty. |
| `Ctrl+Space` | Accept a shell autosuggestion. |
| `Cmd+T` | Open a Ghostty tab. |
| `Cmd+D` / `Cmd+Shift+D` | Split Ghostty right / down. |
| `Cmd+Option` + arrow keys | Move between Ghostty splits. |
| `Shift+Enter` | Send `Alt+Enter` for multiline input in terminal apps. |

## Optional Zed settings

The [Zed settings](zed/.config/zed/settings.json) enable built-in Vim mode and
use the macOS Classic Theme extension. The configured formatters are `shfmt`,
`google-java-format`, and `sql-formatter`.

To link the settings, back up and move any existing `~/.config/zed/settings.json`, then run this from the repository root.

```sh
stow --dir="$PWD" --target="$HOME" --no-folding zed
```

Add `--delete` to remove that link.

## Checks

```sh
brew install stow ruff ty
ruff format --check .
ruff check .
ty check
python3 -m unittest discover -s tests -v
```

[GitHub Actions](.github/workflows/check.yml) runs the same checks on macOS.
The tests exercise Zsh and Stow in temporary home directories.
