#!/usr/bin/env sh
set -eu

export PYTHONUNBUFFERED=1
mkdir -p "$(dirname "${DATABASE_PATH:-data/pibble.sqlite3}")"

if [ -z "${DISCORD_TOKEN:-}" ]; then
  echo "ERROR: falta la variable DISCORD_TOKEN en el panel del hosting."
  exit 1
fi

python -u main.py
