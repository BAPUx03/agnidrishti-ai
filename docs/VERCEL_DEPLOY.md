# Vercel deployment

Deploy this repository as **two Vercel projects**. The browser dashboard and the
FastAPI service have different build systems and secrets.

## 1. Create a managed PostgreSQL database

Use a publicly reachable PostgreSQL/PostGIS provider. A Vercel Function cannot
reach the `localhost` database in `docker-compose.yml`. Copy its SSL-enabled
connection string for `DATABASE_URL`.

Run migrations from a machine that can reach that database before the first API
deployment:

```powershell
cd AgniDrishti-AI
py -m alembic upgrade head
```

## 2. Deploy the backend

In Vercel, import the same Git repository and set **Root Directory** to
`backend`. The `backend/api/index.py` file is the FastAPI serverless entry
point.

Set these Production environment variables in the Vercel dashboard:

```text
DATABASE_URL=postgresql+psycopg://...
CORS_ORIGINS=https://YOUR-FRONTEND.vercel.app
FIRMS_MAP_KEY=your_nasa_firms_key
AI_PROVIDER=gemini
GEMINI_API_KEY=your_server_side_gemini_key
GEMINI_MODEL=gemini-2.0-flash
DEEPSEEK_API_KEY=your_server_side_deepseek_key
DEEPSEEK_MODEL=deepseek-v4-flash
DEEPSEEK_BASE_URL=https://api.deepseek.com
```

`FIRMS_MAP_KEY`, `GEMINI_API_KEY`, and `DEEPSEEK_API_KEY` are optional for
routes that do not use them, but must never be prefixed with `VITE_` or added to
the frontend project. Add the remaining non-secret values from `.env.example`
when needed.

Deploy, then check `https://YOUR-API.vercel.app/docs` and
`https://YOUR-API.vercel.app/api/system/data-sources`.

## 3. Deploy the frontend

Import the repository again as a second Vercel project with **Root Directory**
`frontend`. Add this Production environment variable, then redeploy:

```text
VITE_API_BASE_URL=https://YOUR-API.vercel.app
```

Open the deployed dashboard and verify System Health, the map, an event detail,
and the review submission.

## Important operating limits

Vercel Functions have an ephemeral filesystem. FIRMS raw-response files and
WorldCover tile caches are therefore not persistent between invocations. The
database remains the source of truth. WorldCover downloads and a full FIRMS sync
can also exceed a serverless request's duration; run heavy sync/enrichment work
from a scheduled worker or a persistent backend service for production use.

After changing a Vercel environment variable, redeploy the relevant project.
