#!/usr/bin/env bash
set -euo pipefail

VER="${1:-}"
VER="${VER#v}"
if [[ ! "$VER" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  echo "Usage: $0 <major.minor.patch>  (e.g. $0 0.16.1)" >&2
  exit 2
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

python3 - "$VER" <<'PY'
import pathlib, re, sys
ver = sys.argv[1]
for path, pat, rep in [
    ("middle_agentic/__init__.py", r'__version__\s*=\s*"[^"]+"', f'__version__ = "{ver}"'),
    ("pyproject.toml", r'^version\s*=\s*"[^"]+"', f'version = "{ver}"'),
]:
    p = pathlib.Path(path)
    p.write_text(re.sub(pat, rep, p.read_text(), count=1, flags=re.M))
PY

git add middle_agentic/__init__.py pyproject.toml
git commit -m "chore(release): bump version to v${VER}"
git tag "v${VER}"
git push origin main --tags
echo "Released v${VER}"
