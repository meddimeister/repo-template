#!/bin/sh
# One-time setup of the personal fnox key (postCreateCommand; see the
# "Secrets" page of the Repository chapter).
#
# The key lives on the devcontainer-fnox volume, which every repository's
# dev container shares: it is created once, the first time any container
# starts, and survives rebuilds. To use a key you already have (e.g. from a
# backup), write it to $FNOX_AGE_KEY_FILE before or instead of this.
set -eu

key=${FNOX_AGE_KEY_FILE:-$HOME/.config/fnox/age.txt}
if [ ! -s "$key" ]; then
  mkdir -p "$(dirname "$key")"
  (umask 077 && age-keygen -o "$key" 2>/dev/null)
  echo "fnox: created your personal key: $key (on the devcontainer-fnox volume)."
  echo "      Back it up, e.g. in your password manager: secrets encrypted only"
  echo "      to it cannot be decrypted without it."
fi

public=$(age-keygen -y "$key")
if [ -f fnox.toml ] && ! grep -q "$public" fnox.toml; then
  echo "fnox: your key is not a recipient in fnox.toml yet. Add it to"
  echo "      recipients in [providers.age], then run: fnox reencrypt -p age"
  echo "      $public"
fi
