#!/usr/bin/env bash
# Build the deployable site into assets/ and regenerate the secondary pages.
#
# GA4 is opt-in at build time, so the measurement ID never lives in the repo:
#
#     GA4_MEASUREMENT_ID=G-XXXXXXXXXX npm run build
#
# With no ID (or an invalid one) analytics.js stays a no-op.
set -euo pipefail
cd "$(dirname "$0")/.."

ESBUILD="./node_modules/.bin/esbuild"
[ -x "$ESBUILD" ] || ESBUILD="npx --no-install esbuild"

"$ESBUILD" --minify src/css/style.css --outfile=assets/css/style.css    --log-level=warning
"$ESBUILD" --minify src/js/main.js    --outfile=assets/js/main.js       --log-level=warning
"$ESBUILD" --minify src/js/scene.js   --outfile=assets/js/scene.js      --log-level=warning

# analytics.js is copied verbatim, then the build-time token is replaced.
# Only a real GA4 ID is accepted; anything else leaves tracking disabled.
cp src/js/analytics.js assets/js/analytics.js
python3 - "${GA4_MEASUREMENT_ID:-}" <<'PY'
import re, sys
from pathlib import Path

path = Path("assets/js/analytics.js")
source = path.read_text(encoding="utf-8")
value = sys.argv[1].strip()
if not re.fullmatch(r"G-[A-Z0-9]{8,}", value):
    value = ""
path.write_text(source.replace("__GA4_MEASUREMENT_ID__", value), encoding="utf-8")
print("GA4: " + (value if value else "off (set GA4_MEASUREMENT_ID to enable)"))
PY

# Pages, sitemap and structured-data dates all come from one source of truth.
python3 tools/build_pages.py
python3 tools/update_dates.py

printf '%-26s %8s bytes\n' assets/css/style.css   "$(wc -c < assets/css/style.css)"
printf '%-26s %8s bytes\n' assets/js/main.js      "$(wc -c < assets/js/main.js)"
printf '%-26s %8s bytes\n' assets/js/scene.js     "$(wc -c < assets/js/scene.js)"
printf '%-26s %8s bytes\n' assets/js/analytics.js "$(wc -c < assets/js/analytics.js)"
