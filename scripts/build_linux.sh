#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

VERSION="${RELEASE_VERSION:-dev}"
NAME="launchlens-${VERSION}-linux-x64"
OUTPUT="artifacts/${NAME}"

rm -rf build dist artifacts launchlens.spec
mkdir -p "$OUTPUT"

python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m pytest

python -m PyInstaller --noconfirm --clean --onefile --console \
  --name launchlens --paths src src/launchlens/__main__.py

cp dist/launchlens "$OUTPUT/launchlens"

cat > "$OUTPUT/release-manifest.json" <<EOF
{
  "product": "LaunchLens",
  "version": "${VERSION}",
  "platform": "linux-x64",
  "built_utc": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF

sha256sum "$OUTPUT/launchlens" | awk '{print $1 "  launchlens"}' > "$OUTPUT/SHA256SUMS.txt"

cd artifacts
zip -r "${NAME}.zip" "${NAME}/"
cd ..
echo "Created artifacts/${NAME}.zip"
