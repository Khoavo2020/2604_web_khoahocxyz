# Cảng vụ Hải Phòng → PHP stats (runs on a Raspberry Pi)

`csdltau.cangvuhaiphong.gov.vn` only answers Vietnamese IPs, so GitHub Actions cannot fetch it.
A Raspberry Pi in Vietnam runs `run.sh` daily; it commits `data/cangvu-hp/` and pushes to `main`.

## Setup (once)

```bash
# 1. Deploy key with write access
ssh-keygen -t ed25519 -N "" -f ~/.ssh/khoahoc_deploy
cat ~/.ssh/khoahoc_deploy.pub
#    -> GitHub repo > Settings > Deploy keys > Add deploy key, paste, tick "Allow write access"

# 2. Use that key for this repo
cat >> ~/.ssh/config <<'CFG'
Host github-khoahoc
  HostName github.com
  User git
  IdentityFile ~/.ssh/khoahoc_deploy
  IdentitiesOnly yes
CFG

# 3. Clone + git identity
git clone git@github-khoahoc:Khoavo2020/2604_web_khoahocxyz.git ~/2604_web_khoahocxyz
cd ~/2604_web_khoahocxyz
git config user.name "rpi-cangvu-bot"
git config user.email "rpi-cangvu-bot@users.noreply.github.com"

# 4. First run with a longer backfill (the site may only keep ~a week)
./scripts/cangvu-hp/run.sh --from -60

# 5. Cron: every day 06:15 and 18:15
(crontab -l 2>/dev/null; echo '15 6,18 * * * $HOME/2604_web_khoahocxyz/scripts/cangvu-hp/run.sh >> $HOME/cangvu-hp.log 2>&1') | crontab -
```

Only Python 3 standard library is needed (Raspberry Pi OS ships it).

## Data

- `data/cangvu-hp/days/YYYY-MM-DD.json`: every movement of the day (all Hai Phong berths), last observation wins.
- `data/cangvu-hp/php-calls.json`: arrivals/departures at PHP berths (`PHP_BERTHS` in the script).
  Arrival = entering a PHP berth (from sea or shifting in); departure = leaving it. Craft with LOA < 50 m are skipped.
- These are the administration's *plans* for each day, not confirmed actual times.
