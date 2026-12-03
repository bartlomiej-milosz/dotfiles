#!/bin/zsh
# ShellCheck has no Zsh dialect. Use zsh -n for syntax checks.
# shellcheck disable=SC1071

[[ -o interactive ]] || return

# Homebrew uses a different prefix on Apple Silicon and Intel Macs.
if ! command -v brew &>/dev/null; then
  if [[ -x /opt/homebrew/bin/brew ]]; then
    eval "$(/opt/homebrew/bin/brew shellenv)"
  elif [[ -x /usr/local/bin/brew ]]; then
    eval "$(/usr/local/bin/brew shellenv)"
  fi
fi
typeset -U path
path=("$HOME/.local/bin" $path)

# Shared history; a leading space keeps a command out of the history file.
HISTFILE="$HOME/.zsh_history"
HISTSIZE=1200000
SAVEHIST=1000000
setopt SHARE_HISTORY HIST_IGNORE_ALL_DUPS HIST_IGNORE_SPACE HIST_VERIFY
setopt AUTO_CD NO_BEEP

# Completion and ordinary readline-style editing.
autoload -Uz compinit
compinit -d "$HOME/.zcompdump"
zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-z}={A-Z}'
bindkey -e

export EDITOR="${EDITOR:-nano}"
export VISUAL="${VISUAL:-$EDITOR}"

# Use the terminal palette so both the light and dark themes stay readable.
export FZF_DEFAULT_OPTS='--height 40% --layout=reverse --color=16'
if command -v fzf &>/dev/null && _fzf_init=$(fzf --zsh 2>/dev/null); then
  eval "$_fzf_init"
fi
unset _fzf_init

export SDKMAN_DIR="${SDKMAN_DIR:-$HOME/.sdkman}"
[[ -s "$SDKMAN_DIR/bin/sdkman-init.sh" ]] && source "$SDKMAN_DIR/bin/sdkman-init.sh"

# Machine-specific paths and editor overrides belong outside the shared config.
[[ -r "$HOME/.zshrc.local" ]] && source "$HOME/.zshrc.local"

PROMPT='%~ %# '
command -v starship &>/dev/null && eval "$(starship init zsh)"

# Load highlighting last, after other widgets have been registered.
if command -v sheldon &>/dev/null; then
  eval "$(sheldon source)"
  if zle -l autosuggest-accept >/dev/null; then
    bindkey '^ ' autosuggest-accept
  fi
fi
