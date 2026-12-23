# Whenly

White is the default theme. Open Appearance in the navigation bar to switch to Parchment, Evergreen, Midnight or the system theme. The atlas illustration uses [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) land outlines from [world-atlas](https://github.com/topojson/world-atlas) with an original compass and sailing ship. Run `node scripts/atlas.mjs` inside frontend to regenerate the checked-in SVG.

**You know what happened. But when?**

Whenly is a single daily history puzzle shared worldwide. Read a free clue, choose categories and guess the year. A game ends on a correct guess, a fifth miss or the following midnight UTC for an unfinished daily attempt. Unranked practice and private links use the same interaction.

## Local setup

Use Python 3.11, Node 22, npm and Docker Compose. The database runs on loopback port 55432. No Redis, Google account, AI service or ad account is needed. In PowerShell from this directory, run the following for a new checkout.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.lock
.\.venv\Scripts\python.exe backend/init_local.py
docker compose up -d --wait
Set-Location backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe manage.py init
..\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8317 --reload
```

The local initializer creates a private root .env once and refuses to overwrite an existing one. Skip it here if .env already exists. Keep the password paired with the volume. Reuse the seed across restarts. Run migrations and initialization before first API startup. Subsequent starts need only Compose and the server commands.

In another terminal from the repository root, run the frontend.

```powershell
Set-Location frontend
npm ci
npm run dev
```

Open [Whenly](http://localhost:3217) using localhost so the browser Origin matches APP_URL. Use [FastAPI docs](http://127.0.0.1:8317/docs) to inspect the API. Mutations require an X-Whenly header equal to 1. The frontend supplies it. For an optimized local site stop Next dev and run `npm run build` and `npm start` in frontend. Avoid running dev and build against the same .next directory.

## Configuration

| Variable | Purpose |
|---|---|
| DATABASE_URL | Backend PostgreSQL SQLAlchemy URL with the postgresql+psycopg driver |
| POSTGRES_PASSWORD | Local Compose only. Generated with the matching URL |
| SEED | Private random value of at least 32 characters for scheduling and OAuth session signing |
| APP_URL | Exact external origin, with scheme and port |
| PRODUCTION | Set to 1 on HTTPS to require secure cookies |
| GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET | Optional Google OpenID Connect sign-in. Register APP_URL followed by /api/v1/callback |
| SITE_URL | Frontend public canonical origin |
| API_ORIGIN | Private FastAPI origin at frontend build and runtime |
| CONTACT_EMAIL | Optional public contact address |
| ANALYTICS, NEXT_PUBLIC_ANALYTICS | Set both to 1 to enable opt-in aggregate event counts |
| NEXT_PUBLIC_AD_URL | Optional HTTPS embed for a 300 × 250 placement below the game, results or archive summaries |
| NEXT_PUBLIC_AD_BANNER_URL | Optional HTTPS embed for a 728 × 90 banner below gameplay on screens at least 780px wide |
| NEXT_PUBLIC_AD_RAIL_URL | Optional HTTPS embed for a separate 160 × 600 right column on screens at least 1232px wide |
| NEXT_PUBLIC_AD_PREVIEW | Set to 1 for a staging build with labelled dimensions only. Leave off in production |

Use [local ad layout preview](http://localhost:3217/?adPreview=1) to inspect the available spaces without loading external content. The query option works only on localhost and 127.0.0.1. Slots with no configured URL disappear in ordinary play. Real embeds require opt-in on the Privacy page. Use an approved embeddable creative URL, not a publisher ID or a raw script. The setup does not include an ad network account.

Backend configuration comes from the root .env or the process environment. Next reads frontend/.env.local or its own process environment. Never prefix secrets with NEXT_PUBLIC_. Rebuild Next after changing public variables, canonical URLs or the API rewrite. Local defaults are in [.env.example](.env.example).

## Checks

For an existing database missing the annual event snapshot or using relative clues, back up PostgreSQL, then run `python manage.py expand` and `python manage.py validate` inside backend with the environment active. New installations get the full corpus from `manage.py init`. Restart the API and rebuild the frontend after upgrading. The upgrade converts today's clues in place, keeping the answer, attempts and scores. Past days retain their original clues.

From backend with the environment active, run `python -m pytest -q`, `python -m alembic check`, `python manage.py validate` and `python manage.py coverage`. Tests create and drop a randomly named schema in PostgreSQL. Use a disposable development database with schema creation privileges. Run `npm run build` from frontend for strict TypeScript and production compilation.

## Deploy

1. Provision private PostgreSQL, a separate migration role and volume backups. Install backend/requirements.lock in a clean Python environment. Set the production variables above. Keep the dataset, CLI, migration files and root .env outside the public web root.
2. Review [historical content](docs/content.md) and [operations](docs/operations.md) before launch. From backend run `python -m alembic upgrade head`, `python manage.py init` for the approved initial corpus, then `python manage.py validate`. Preserve the database and seed across releases.
3. Start `python -m uvicorn main:app --host 0.0.0.0 --port 8317` on a private network. Monitor /api/v1/health, schedule depth and maintenance errors. Use a service manager to restart on failure.
4. Set frontend variables, then run `npm ci`, `npm run build` and `npm start` from frontend. Put TLS termination in front of port 3217. Prefer routing /api/v1 directly to FastAPI on the same public origin with trusted forwarding headers and per-client rate limits. Never cache game responses. Limit access to /docs and /openapi.json.
5. Test a real OAuth redirect, sign-out, daily resume, practice, share downloads, a private link and a UTC rotation on staging. Review privacy, terms, attribution, retention, backups and consent with the operator before enabling optional services.

No live advertising, publishing, analytics or third-party sign-in is configured by default.

## Browser checks and production packaging

From frontend, run `npm run test:browser` against a running local build and the seeded local API. The test uses an isolated browser profile and creates guest rounds on localhost. Windows uses Microsoft Edge by default. Set BROWSER_CHANNEL to chrome or msedge for another installed Chromium browser. Screenshots and sample downloads go to the ignored .cache/audit directory. The practice test uses the current UTC year and requires that year to have playable hints.

For a separate single-host installation follow the [production runbook](docs/deployment.md). The production Compose file uses separate service names and storage from the local development project.
