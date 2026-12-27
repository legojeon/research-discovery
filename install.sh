#!/bin/sh
set -eu
root=$(CDPATH='' cd -P "$(dirname "$0")" && pwd)
exec "${PYTHON:-python3.11}" -I -B "$root/tools/install.py" "$@"
