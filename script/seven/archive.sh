#!/bin/sh
# Archive / restore the Seven render data in Cloudflare R2 (bucket shichimi-seven). Additive only: no --delete flags, ever.
# usage: script/seven/archive.sh push|pull|ls [clip]
#   push  upload per-clip sam.npz, fit*/ caches, final mp4/webp, QA sheets, and the cropped clips
#   pull  download them back (before re-rendering or re-fitting on a new machine)
#   ls    list what is in the bucket
# Credentials: ~/.config/seven-r2.env (never in the repo), see "Cloud archive (R2)" in script/seven/README.md.
set -e
cd "$(dirname "$0")/../.."
set -a; . "${SEVEN_R2_ENV:-$HOME/.config/seven-r2.env}"; set +a   # export, or aws falls back to ~/.aws/credentials
: "${R2_ACCOUNT_ID:?} ${AWS_ACCESS_KEY_ID:?} ${AWS_SECRET_ACCESS_KEY:?}"
export AWS_DEFAULT_REGION=auto AWS_EC2_METADATA_DISABLED=true
S3="aws s3 --endpoint-url https://$R2_ACCOUNT_ID.r2.cloudflarestorage.com"
B="s3://${SEVEN_BUCKET:-shichimi-seven}/seven"
X='--exclude *.png --exclude *.exr --exclude */ren/* --exclude */ren_female/* --exclude */ren_style*/*'   # render frames: regenerable, huge
case "$1" in
  push)
    $S3 sync --no-progress tmp/seven${2:+/$2} "$B/tmp${2:+/$2}" $X
    [ -n "$2" ] || $S3 sync --no-progress seven-minute-workout-excercise-catalog/cropped "$B/cropped" ;;
  pull)
    $S3 sync --no-progress "$B/tmp${2:+/$2}" tmp/seven${2:+/$2}
    [ -n "$2" ] || $S3 sync --no-progress "$B/cropped" seven-minute-workout-excercise-catalog/cropped ;;
  ls) $S3 ls --human-readable --summarize "$B/${2:-}" ;;
  *) sed -n 2,7p "$0"; exit 2 ;;
esac
