# Deploying InvenTree Locally (Docker) — for Real-Time Test Execution

This gives you a disposable, real, running InvenTree instance so the API and UI
automation suites in `../api-tests` and `../ui-tests` can execute against a live
system instead of mocks.

## Prerequisites

- Docker Desktop with the **WSL2** backend enabled (Windows). If `docker info` fails
  with a message about `dockerDesktopLinuxEngine`, WSL2 is not fully installed:
  ```powershell
  wsl --install --no-distribution
  # Restart Windows when prompted, then re-launch Docker Desktop
  ```
- ~4 GB free disk space and network access to pull images from Docker Hub.

## 1. Review configuration

Everything is already configured in this folder:

| File | Purpose |
|---|---|
| `docker-compose.yml` | The 5-container stack (db, cache, server, worker, proxy) — mirrors InvenTree's official production compose file |
| `.env` | All environment variables (ports, credentials, tag). **This is a local test instance** — credentials here are disposable, not production secrets |
| `Caddyfile` | Reverse proxy / static file serving config |

By default the instance is published at **http://localhost:8080** (port 8080 is
used instead of 80 to avoid clashing with other local services — change
`INVENTREE_HTTP_PORT` / `INVENTREE_SITE_URL` in `.env` if you need a different port).

The admin account (`admin` / `TestAdmin123!` — see `.env`) is created automatically
during setup; no interactive `invoke superuser` step is required.

## 2. Pull images

```powershell
cd deployment
docker compose pull
```

## 3. Initialise the database (migrations + admin user)

```powershell
docker compose run --rm inventree-server invoke update
```

This installs Python dependencies inside the image, creates the Postgres schema,
runs migrations, and (because `INVENTREE_ADMIN_USER`/`PASSWORD`/`EMAIL` are set in
`.env`) creates the admin superuser automatically.

## 4. (Optional) Load the demo dataset

Useful so the Parts module already has categories/parts/parameters to test against:

```powershell
docker compose run --rm inventree-server invoke dev.setup-test -i
```

## 5. Start the stack

```powershell
docker compose up -d
docker compose ps
```

Visit **http://localhost:8080** and log in with `admin` / `TestAdmin123!`.
The REST API is available at **http://localhost:8080/api/**.

## 6. Point the automation suites at it

```powershell
# API tests
cd ../api-tests
copy .env.example .env       # INVENTREE_BASE_URL already defaults to http://localhost:8080
pip install -r requirements.txt
pytest -m smoke              # quick connectivity/schema check
pytest                        # full suite

# UI tests
cd ../ui-tests
copy .env.example .env
pip install -r requirements.txt
playwright install chromium
pytest -m crud
```

## Useful commands

```powershell
docker compose logs -f inventree-server     # tail server logs
docker compose down                          # stop everything (data persists in ./inventree-data)
docker compose down -v                       # stop AND wipe all data (fresh slate)
```

## Troubleshooting

- **`docker info` fails / "dockerDesktopLinuxEngine" pipe not found`"** → Docker Desktop
  isn't running or WSL2 isn't installed. Install WSL2 (`wsl --install --no-distribution`),
  restart Windows, then start Docker Desktop and retry.
- **Port 8080 already in use** → change `INVENTREE_HTTP_PORT` and `INVENTREE_SITE_URL`
  in `.env`, then re-run `docker compose up -d`.
- **`invoke update` fails on Postgres backup step** → append `--skip-backup` (only
  relevant on subsequent updates of an existing database, not first-time setup).
