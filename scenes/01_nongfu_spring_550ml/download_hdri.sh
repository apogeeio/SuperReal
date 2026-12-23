#!/usr/bin/env bash
set -euo pipefail

# Download the CC0 "Chinese Garden" HDRI from Poly Haven (https://polyhaven.com/a/chinese_garden).
# Usage:
#   ./download_hdri.sh        # 16K EXR (default, ~363 MB, matches final renders)
#   ./download_hdri.sh 8k     # 8K EXR (~99 MB, linked as chinese_garden_16k.exr)
#   ./download_hdri.sh 4k     # 4K EXR (~26 MB, linked as chinese_garden_16k.exr)

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ASSETS_DIR="${SCRIPT_DIR}/assets"
RES="${1:-16k}"

mkdir -p "${ASSETS_DIR}"

case "${RES}" in
  16k)
    URL="https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/16k%2B/chinese_garden_16k.exr"
    OUT="chinese_garden_16k.exr"
    ;;
  8k)
    URL="https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/8k/chinese_garden_8k.exr"
    OUT="chinese_garden_8k.exr"
    ;;
  4k)
    URL="https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/4k/chinese_garden_4k.exr"
    OUT="chinese_garden_4k.exr"
    ;;
  *)
    echo "Unsupported resolution: ${RES} (expected: 16k, 8k, or 4k)" >&2
    exit 1
    ;;
esac

TARGET="${ASSETS_DIR}/${OUT}"
echo "Downloading ${URL} -> ${TARGET}"
curl -fL --progress-bar -o "${TARGET}.part" "${URL}"
mv "${TARGET}.part" "${TARGET}"

# Keep the default filename resolvable for the Lite .blend and build script.
if [[ "${RES}" != "16k" ]]; then
  ln -sf "${OUT}" "${ASSETS_DIR}/chinese_garden_16k.exr"
  echo "Linked assets/chinese_garden_16k.exr -> ${OUT}"
fi

echo "Done: $(ls -lh "${TARGET}")"
