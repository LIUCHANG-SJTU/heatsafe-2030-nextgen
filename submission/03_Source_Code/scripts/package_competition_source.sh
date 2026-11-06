#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
archive_path="${1:-/tmp/heatsafe-2030-competition-source.tar.gz}"

case "$archive_path" in
  "$project_root"/*)
    echo "Refusing to write the source archive inside the project tree." >&2
    exit 2
    ;;
esac

tar \
  --exclude='.git' \
  --exclude='*/.env' \
  --exclude='*/.env.*' \
  --exclude='__pycache__' \
  --exclude='*.pyc' \
  --exclude='.pytest_cache' \
  --exclude='.coverage' \
  --exclude='htmlcov' \
  --exclude='.venv' \
  --exclude='venv' \
  --exclude='node_modules' \
  --exclude='dist' \
  --exclude='*.zip' \
  --exclude='*.tar.gz' \
  --exclude='data/cache' \
  --exclude='data/raw' \
  --exclude='data/interim' \
  --exclude='data/manual' \
  --exclude='*.tif' \
  --exclude='*.tiff' \
  --exclude='*.nc' \
  -czf "$archive_path" \
  -C "$(dirname "$project_root")" "$(basename "$project_root")"

echo "Created secret-safe competition source archive: $archive_path"
