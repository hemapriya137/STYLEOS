# API

FastAPI publishes OpenAPI at `/docs`. Application routes use the `/api/v1` prefix.

| Resource | Operations |
| --- | --- |
| /health | Health |
| /auth | Register, login, logout |
| /me | Read and save preferences, delete account |
| /garments | Create, browse, search, update, delete and archive |
| /garments/{id}/image | Upload and privately retrieve a sanitized image |
| /recommendations | Rank combinations |
| /outfits | Create, list and update outfit canvas state |
| /moodboards and /lookbooks | Create, list, update and delete private collections |
| /calendar and /wears | Schedule, remove schedules and log wears |
| /analytics | Current wardrobe and utilization metrics |

Protected routes use the HttpOnly session cookie. Local web requests go through the Next.js same-origin rewrite. Authenticated responses disable shared caches. Pagination on garments accepts `limit` and `offset`.
