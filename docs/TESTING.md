# Testing

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m pip install pytest httpx
Push-Location apps/api
..\..\.venv\Scripts\python.exe -m pytest -q
Pop-Location
npm.cmd --prefix apps/web run typecheck
npm.cmd --prefix apps/web run lint
npm.cmd --prefix apps/web run build
```

With development servers stopped and a build that targets the default API port, run the loopback smoke test from the repository root.

```powershell
.\.venv\Scripts\python.exe scripts/smoke.py
```

It starts temporary servers on ports 8000 and 3127, uses a disposable database and closes both servers when it finishes.

The API tests use isolated temporary SQLite databases. They cover authentication, preference persistence, image conversion and MIME rejection, wardrobe search, owned-garment recommendations, outfit edits, creative persistence, scheduling, idempotent wear logging, dashboard analytics, cross-account access and account deletion. Browser accessibility and responsive suites, PostgreSQL policy tests and provider integration suites are future work.
