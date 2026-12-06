"""Verify the built Next.js server can route authenticated requests to FastAPI."""
import os
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path
from uuid import uuid4

import httpx

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "http://127.0.0.1:3127"
BACKEND = "http://127.0.0.1:8000"


def stop(process):
    if process.poll() is None:
        process.terminate()
        process.wait(timeout=10)


def start(stack, args, cwd, environment):
    process = subprocess.Popen(args, cwd=cwd, env=environment,
                               creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
    stack.callback(stop, process)
    return process


def main():
    with tempfile.TemporaryDirectory() as directory, ExitStack() as stack:
        environment = {**os.environ, "STYLEOS_DATA_DIR": directory, "STYLEOS_ORIGIN": ORIGIN,
                       "STYLEOS_API_URL": BACKEND}
        api = start(stack, [sys.executable, "-m", "uvicorn", "app.server:app", "--app-dir", "apps/api",
                            "--host", "127.0.0.1", "--port", "8000"], ROOT, environment)
        web = start(stack, ["node", "node_modules/next/dist/bin/next", "start", "--hostname", "127.0.0.1",
                            "--port", "3127"], ROOT / "apps/web", environment)
        with httpx.Client(base_url=ORIGIN, timeout=3, headers={"Origin": ORIGIN}) as client:
            for _ in range(35):
                try:
                    if client.get("/api/v1/health").status_code == 200:
                        break
                except httpx.ConnectError:
                    pass
                if api.poll() is not None or web.poll() is not None:
                    raise RuntimeError("Preview process exited before readiness")
                time.sleep(.4)
            else:
                raise RuntimeError("The frontend could not reach the API")
            landing = client.get("/")
            assert landing.status_code == 200 and "A better way" in landing.text
            assert client.get("/atelier.webp").status_code == 200
            assert client.get("/register").status_code == 200
            assert client.get("/api/v1/me").status_code == 401
            response = client.post("/api/v1/auth/register", json={
                "email": f"{uuid4()}@example.test", "password": "local smoke passphrase",
            })
            assert response.status_code == 201, response.text
            assert "HttpOnly" in response.headers["set-cookie"]
            assert client.get("/api/v1/me").status_code == 200
            assert client.post("/api/v1/lookbooks", json={"title": "Preview"}).status_code == 201
            assert client.delete("/api/v1/me").status_code == 200
            assert client.get("/api/v1/me").status_code == 401
        print("Frontend and same-origin API smoke checks passed.")


if __name__ == "__main__":
    main()
