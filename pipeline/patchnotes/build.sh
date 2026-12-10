#!/bin/sh
# Rebuilds web/public/patchnotes.json from wildstar.fandom.com. Needs python3 and pandoc.
#   sh pipeline/patchnotes/build.sh [workdir]
set -e
D=$(cd "$(dirname "$0")" && pwd)
W=${1:-/tmp/patchnotes}
mkdir -p "$W"
python3 -I "$D/fetch.py" "$W/pages.json" "$W/index.json"
python3 -I "$D/build_md.py" "$W/pages.json" "$W/wiki" --keep-wikilinks
python3 -I "$D/build_json.py" "$W/wiki" "$D/../../web/public/patchnotes.json" "$W/index.json"
