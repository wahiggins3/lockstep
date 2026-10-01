#!/usr/bin/env bash
# Recolor one flat-color region of a finished render, leaving every other pixel untouched.
# Use this instead of a re-render when the only thing wrong is the color of a flat area
# (see CLAUDE.md, Iteration Rule 10). Requires ImageMagick (macOS: brew install imagemagick).
#
# 1. Find the region: prints the bounding box of pixels close to a color.
#      scripts/recolor_region.sh measure <image> <hex> [fuzz%]
#    e.g. scripts/recolor_region.sh measure render.png "#0F7083"
#      → x=103 y=97 w=783 h=109
#    The box can be a pixel short at soft edges: pad it by 1 px, and check whether the
#    corners are rounded (and which ones) by zooming in on the original.
#
# 2. Fill it: one color, or several colors as equal horizontal stripes (top to bottom).
#      scripts/recolor_region.sh fill <in> <out> <x> <y> <w> <h> [options] <hex> [hex ...]
#    Options:
#      --radius R       round the region's corners by R px (default 0)
#      --round top|all  which corners to round (default all)
#      --ring N         neutralize old anti-aliasing in an N px ring around the region
#                       (default 3; use 0 if the surroundings are colored, not black/gray/white)
#    e.g. scripts/recolor_region.sh fill v2.png v2_stripes.png 102 97 784 110 \
#           --radius 24 --round top "#FEC816" "#FE6812" "#FF1130" "#B10FD4" "#4D08B8"
#
# Always inspect the result zoomed in on the region's edges before calling it done.
set -euo pipefail

# ImageMagick 7 uses `magick`; ImageMagick 6 uses `convert` / `identify`.
if command -v magick >/dev/null 2>&1; then
  IM=magick; ID="magick identify"
else
  IM=convert; ID=identify
fi

usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0"; exit 1; }

cmd="${1:-}"; shift || true

if [[ "$cmd" == measure ]]; then
  [[ $# -ge 2 ]] || usage
  IMG="$1"; HEX="$2"; FUZZ="${3:-15}"
  BOX="$($IM "$IMG" -fuzz "${FUZZ}%" -fill black +opaque "$HEX" -fuzz "${FUZZ}%" -fill white -opaque "$HEX" \
    -colorspace gray -morphology Open Disk:2 -format "%@" info:)"
  # %@ gives WxH+X+Y
  if [[ "$BOX" =~ ^([0-9]+)x([0-9]+)\+([0-9]+)\+([0-9]+)$ ]]; then
    echo "x=${BASH_REMATCH[3]} y=${BASH_REMATCH[4]} w=${BASH_REMATCH[1]} h=${BASH_REMATCH[2]}"
  else
    echo "No region close to $HEX found (try a larger fuzz %)." >&2; exit 1
  fi
  exit 0
fi

[[ "$cmd" == fill && $# -ge 7 ]] || usage
IN="$1"; OUT="$2"; X="$3"; Y="$4"; W="$5"; H="$6"; shift 6
RADIUS=0; ROUND=all; RING=3; COLORS=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --radius) RADIUS="$2"; shift 2 ;;
    --round)  ROUND="$2";  shift 2 ;;
    --ring)   RING="$2";   shift 2 ;;
    *)        COLORS+=("$1"); shift ;;
  esac
done
[[ ${#COLORS[@]} -ge 1 ]] || usage
[[ "$IN" != "$OUT" ]] || { echo "Error: output must differ from input (never overwrite the original)" >&2; exit 1; }

DIMS="$($ID -format "%w %h" "$IN")"
read -r IW IH <<< "$DIMS"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# Region mask, drawn at 4x and downsampled for anti-aliased edges.
S=4
X0=$((X * S)); Y0=$((Y * S)); X1=$(((X + W) * S - 1)); Y1=$(((Y + H) * S - 1)); R=$((RADIUS * S))
if [[ "$ROUND" == top ]]; then
  # Round only the top corners: extend the shape down, then cut it at the region's bottom edge.
  $IM -size $((IW * S))x$((IH * S)) xc:black -fill white \
    -draw "roundrectangle $X0,$Y0 $X1,$((Y1 + 2 * R)) $R,$R" \
    -fill black -draw "rectangle 0,$((Y1 + 1)) $((IW * S - 1)),$((IH * S - 1))" \
    -filter Box -resize "${IW}x${IH}!" "$TMP/mask.png"
else
  $IM -size $((IW * S))x$((IH * S)) xc:black -fill white \
    -draw "roundrectangle $X0,$Y0 $X1,$Y1 $R,$R" \
    -filter Box -resize "${IW}x${IH}!" "$TMP/mask.png"
fi

# Fill layer: N equal horizontal stripes (one color = solid fill), with a few px of bleed.
N=${#COLORS[@]}
DRAW=()
for i in "${!COLORS[@]}"; do
  top=$((Y + i * H / N)); bot=$((Y + (i + 1) * H / N - 1))
  (( i == 0 )) && top=$((Y - 4))
  (( i == N - 1 )) && bot=$((Y + H + 4))
  DRAW+=(-fill "${COLORS[$i]}" -draw "rectangle $((X - 4)),$top $((X + W + 4)),$bot")
done
$IM -size "${IW}x${IH}" xc:none "${DRAW[@]}" "$TMP/fill.png"

if (( RING > 0 )); then
  # Ring just outside the region: desaturate the old color's anti-aliasing fringe.
  $IM "$TMP/mask.png" -threshold 1% -morphology Dilate "Disk:$RING" \
    \( "$TMP/mask.png" -threshold 99% -negate \) -compose Multiply -composite "$TMP/ring.png"
  $IM "$IN" "$TMP/fill.png" "$TMP/mask.png" -composite \
    \( +clone -colorspace gray -colorspace sRGB \) "$TMP/ring.png" -composite "$OUT"
else
  $IM "$IN" "$TMP/fill.png" "$TMP/mask.png" -composite "$OUT"
fi

echo "✅ Saved: $OUT"
