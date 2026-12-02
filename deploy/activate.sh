#!/bin/sh
set -eu
exec python3.14 "$(dirname "$0")/../deploy/release.py" activate
