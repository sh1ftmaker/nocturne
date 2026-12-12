#!/bin/bash
# share of pixels near black (<=10 % luma) and near white (>=95 %) per picture: tools/polish/hist.sh dir/*.jpg
for f in "$@"; do
  b=$(magick "$f" -colorspace Gray -threshold 10% -format '%[fx:100*(1-mean)]' info:)
  w=$(magick "$f" -colorspace Gray -threshold 95% -format '%[fx:100*mean]' info:)
  m=$(magick "$f" -colorspace Gray -format '%[fx:100*mean]' info:)
  printf '%5.1f %5.1f %5.1f  %s\n' "$b" "$w" "$m" "$(basename "$f")"
done
