#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -f .bato-minecraft/menu.py ]; then
    cd .bato-minecraft
fi
mkdir -p logs home/tmp
exec /usr/bin/python3 -B -E -s ./bootstrap.py >>logs/launcher.log 2>&1
