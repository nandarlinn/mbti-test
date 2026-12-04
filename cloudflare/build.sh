#!/usr/bin/env bash
# Copy the FastAPI app into the Worker's source folder before `pywrangler dev/deploy`.
set -euo pipefail
cd "$(dirname "$0")"
rm -rf src/app src/data.json src/static public
cp -r ../app src/app
cp ../data.json src/data.json
mkdir -p public/static
cp -r ../static/. public/static/
cp ../static/index.html public/index.html
find src/app -name __pycache__ -prune -exec rm -rf {} +
