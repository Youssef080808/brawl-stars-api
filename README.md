# Brawl Stars Stats API

A REST API that tracks Brawl Stars players over time.

Supercell's API only returns a snapshot: current trophies, and roughly the last 25 battles before the log rolls over. This service polls on a schedule and stores what it sees, so it can answer questions the official API can't — win rates over longer windows, per-brawler performance filtered by map and mode, and trophy progression over time.

Built to be used by a [Telegram bot](https://github.com/Youssef080808/Telegram-py-bot), but usable on its own.

**Status:** deployed and running on AWS EC2, polling every 30 minutes.

## Endpoints

```
GET    /health                   Liveness check
GET    /players/{tag}            Tracking info and latest snapshot
GET    /players/{tag}/record     Win/draw/loss counts, filtered
GET    /players/{tag}/brawlers   Per-brawler breakdown, ranked
GET    /players/{tag}/trophies   Trophy and ranked elo history
GET    /players/{tag}/battles    Stored battles, paginated
POST   /players                  Register a player for tracking
DELETE /players/{tag}            Stop tracking
```

Interactive documentation is generated automatically at `/docs`.

`POST /players` verifies the tag against the upstream API before storing it, so a typo doesn't create a row the poller then fails on every cycle.

## Usage examples

```
GET /players/GPR920P/record?mode=soloShowdown&brawler=WENDY&last=50
GET /players/GPR920P/brawlers?type=soloRanked&min_matches=10
```

`record` and `brawlers` take filters as query parameters (`last`, `mode`, `map`, `type`, `brawler`, `top`, `min_matches`) that combine, so one endpoint covers every question rather than needing one per combination. `last` means the player's last N battles overall, then filtered — not the last N matching the filter — so narrow filters can return small samples; counts are returned rather than a percentage so the caller can judge sample size. `brawlers` sorts by win rate with match count as a tiebreak, and `min_matches` filters out brawlers with too few games to be meaningful.

Tags are accepted with or without `#` and in any case.

## Data model

Three tables (`players`, `battles`, `snapshots`), defined in `db.py`. `battles` is keyed on `(player_tag, battle_time)` — a player can only be in one battle at a given second — which combined with `INSERT OR IGNORE` makes re-polling safe, since each poll returns an overlapping window of recent battles.

## Parsing

Battles come back in three shapes, normalised into one row format:

| Variant | Players | Outcome field | `trophyChange` | `starPlayer` |
|---|---|---|---|---|
| Showdown | flat list | `rank` | present | absent |
| 3v3 trophy | nested by team | `result` | present | present |
| 3v3 competitive | nested by team | `result` | absent | present |

Win/draw/loss means different things per mode (top 4 wins a solo Showdown, top 2 wins a duo), so a normalised `outcome` is derived on insert while the raw `rank`/`result` are kept alongside it. Fields that are legitimately absent (e.g. `star_player` in Showdown, which has no star player) are stored as null rather than defaulted, since that's a different thing from the player not being it.

## Setup

```bash
python3 -m venv myenv && source myenv/bin/activate
pip install -r requirements.txt
export BRAWL_API_KEY="your_key_here"
python3 db.py          # creates the tables
python3 poller.py      # polls every tracked player once
uvicorn api:app --reload
```

### Environment variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `BRAWL_API_KEY` | Yes | — | Supercell developer key |
| `DATA_DIR` | No | `.` | Where `brawl.db` is written |

Requests are routed through [RoyaleAPI's proxy](https://docs.royaleapi.com/proxy), since Supercell locks keys to whitelisted IPs and this runs on infrastructure whose IP can change. The poller runs once and exits rather than looping, so scheduling stays outside the program (cron, in this deployment).

## Deployment

The API and its poller run as two containers from the same image — the API long-running, the poller invoked by cron every 30 minutes and removed on exit — sharing a host-mounted data directory:

```bash
# API
docker run -d --name brawl-api --restart unless-stopped \
  -p 127.0.0.1:8000:8000 --env-file /etc/brawl-api.env \
  -v /home/ec2-user/brawl-data:/data ghcr.io/youssef080808/brawl-api:latest

# Poller
docker run --rm --env-file /etc/brawl-api.env \
  -v /home/ec2-user/brawl-data:/data \
  ghcr.io/youssef080808/brawl-api:latest python3 poller.py
```

The port binds to `127.0.0.1` only, so the API is reachable from the instance itself but nothing is exposed publicly — the only consumer is a bot running on the same host.

Every push to `main` builds the image, publishes it to GitHub Container Registry, and redeploys via AWS Systems Manager — no SSH keys in CI, no inbound ports opened. The instance is provisioned by the [Telegram bot repository's Terraform](https://github.com/Youssef080808/Telegram-py-bot), since both services share one host.

## Project structure

- `config.py` — settings and secrets, read from the environment
- `db.py` — schema, connection helper, and storage functions
- `poller.py` — fetches from the upstream API and stores results
- `parser.py` — turns raw battle JSON into rows
- `api.py` — HTTP endpoints
- `.github/workflows/build.yml` — builds and publishes on every push to `main`

## Known limitations

- History only accumulates from when a player is registered — earlier matches are already gone upstream
- A player who plays more than ~25 matches between polls will have gaps
- A poll that fails partway leaves a snapshot written but no battles, since the two are stored separately
- Stored data lives on the instance's root volume, so replacing the instance means copying the database across by hand

## Tech stack

Python, FastAPI, SQLite, Docker, AWS (EC2, SSM), GitHub Actions
