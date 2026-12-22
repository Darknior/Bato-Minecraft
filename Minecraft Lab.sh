#!/bin/sh
set -eu
cd "$(dirname "$0")/.minecraft-lab"
mkdir -p logs home/tmp
exec /usr/bin/python3 -B -E -s ./menu.py >>logs/launcher.log 2>&1
