#!/usr/bin/env bash
# Daily job for the Raspberry Pi: fetch Cảng vụ Hải Phòng plans, commit, push.
set -euo pipefail
cd "$(dirname "$0")/../.."
git pull -q --rebase origin main
python3 scripts/cangvu-hp/fetch_cangvu_hp.py "$@"
git add data/cangvu-hp
if git diff --cached --quiet; then
  echo "no change"; exit 0
fi
git commit -q -m "data(cangvu-hp): update $(date +%Y-%m-%d)"
for i in 1 2 3; do
  git push -q origin main && exit 0
  sleep 20; git pull -q --rebase origin main
done
exit 1
