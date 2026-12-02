#!/bin/sh
set -eu
for python in python3 python3.14 python3.13 python3.12; do
  if command -v "$python" >/dev/null 2>&1 && "$python" -c 'import sys; sys.exit(sys.version_info < (3, 12))'; then
    exec "$python" "$(dirname "$0")/release.py" activate
  fi
done
printf '%s\n' 'Python 3.12 or later is required' >&2
exit 1
