#!/usr/bin/env bash
# Collects the code and its libraries into build/, ready for AWS Lambda.
set -euo pipefail
cd "$(dirname "$0")"

rm -rf build
uv export --quiet --frozen --no-dev --no-emit-project --output-file build/requirements.txt
uv pip install --quiet --target build --requirements build/requirements.txt \
  --python-version 3.13 --python-platform x86_64-manylinux_2_28 --only-binary :all:
cp -r digest_agent config.toml build/
find build -name __pycache__ -type d -prune -exec rm -rf {} +
echo "Built build/ ($(du -sm build | cut -f1) MB; Lambda's limit is 250 MB)"
