# TFT Helpers

A web app for Teamfight Tactics statistics (Diamond+ EUW).

## Project Structure

```
backend/          Python FastAPI backend
  crawler/        Riot API crawler
  api/            REST API endpoints
  db/             Database models and migrations
  config.py       Configuration (env vars)
frontend/         React + Vite frontend
docker-compose.yml
```

## Key Design Decisions

- **Patch-specific stats**: ALL queries must filter by patch. Never mix data across patches.
- **Comp identity**: Primary carry (unit with most items) + core active traits. Variants shown underneath.
- **Region**: EUW only (platform: euw1, region: europe)
- **Elo**: Diamond+ only
- **Current set**: Set 16 (moving to Set 17 ~mid April 2026)

## Development

- Backend: `cd backend && pip install -r requirements.txt && uvicorn main:app --reload`
- Frontend: `cd frontend && npm install && npm run dev`
- Full stack: `docker compose up`

## Environment

Copy `.env.example` to `.env` and fill in your Riot API key.
