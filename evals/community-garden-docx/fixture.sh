#!/bin/bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
python3 "$root/evals/fixtures/make_docx.py" "$root/examples/05-community-garden.txt" garden.docx
