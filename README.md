# STYLEOS

**Your wardrobe. Reimagined by intelligence.**

STYLEOS is a fashion workspace for collecting garments, styling outfits from pieces you own, planning when to wear them and measuring reuse. This repository contains the first local implementation checkpoint. See [implementation status](IMPLEMENTATION_STATUS.md) for the rest of the 10-phase brief.

## Start on Windows PowerShell

Use Node.js 22.13 or newer on the 22 LTS line, npm and Python 3.12. Run these commands from the repository root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r apps/api/requirements.txt
npm.cmd --prefix apps/web ci
```

Start the API in one terminal.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.server:app --app-dir apps/api --host 127.0.0.1 --port 8000
```

Start the frontend in another.

```powershell
npm.cmd --prefix apps/web run dev
```

Open [STYLEOS locally](http://localhost:3000) and create a local account. Add a clean shirt and trousers or a one-piece garment to try the Stylist. Save a look, open it in Outfit Studio, schedule it in Calendar and mark it worn to update Analytics. Local API documentation is at [OpenAPI](http://127.0.0.1:8000/docs).

The API reads process environment variables. Set them in your current PowerShell session using `$env:NAME = "value"` when overriding defaults. Set `STYLEOS_API_URL` before the frontend build to override its default API target of `http://127.0.0.1:8000`. Use `http://localhost:3000` in the browser, or change `STYLEOS_ORIGIN` to match the actual frontend origin. SQLite initializes under `data/` relative to the API process working directory. Keep that directory when restarting.

This checkpoint targets loopback development. Registration creates a local account without verifying the email address. Account deletion removes associated SQLite rows and photos. The Supabase migration is separate and requires integration before hosted use.

## Repository guide

- [Architecture](docs/ARCHITECTURE.md)
- [Database](docs/DATABASE.md)
- [API](docs/API.md)
- [AI services](docs/AI_SERVICES.md)
- [Security](docs/SECURITY.md)
- [Deployment](docs/DEPLOYMENT.md)
- [Testing](docs/TESTING.md)

Landing photography was generated for this project. Local recommendation scores are configurable product heuristics.
