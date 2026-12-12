# SWE 4538 — Lab 03: ParcelDock

JWT Authentication and Authorization

## 1. Before the lab

Use Python 3.10 or newer and a running Docker installation. Extract this folder and open a terminal inside it. Use a fresh project; no Lab 02 files are needed.

Create a virtual environment:

```bash
python -m venv .venv
```

On Windows PowerShell, activate it with:

```powershell
.\.venv\Scripts\Activate.ps1
```

On Windows Command Prompt, use `.venv\Scripts\activate.bat`. On Linux/macOS, use `source .venv/bin/activate` (use `python3` to create the environment if necessary).

Install the supplied dependencies:

```bash
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` (including the leading dot). On PowerShell use `Copy-Item .env.example .env`, on Command Prompt use `copy .env.example .env`, and on Linux/macOS use `cp .env.example .env`.

Edit `.env`:

- Replace `replace_me` in `POSTGRES_PASSWORD` and in `DATABASE_URL` with the same local password (letters and digits only for this example).
- Keep `DEFAULT_ROLE=student`.
- Generate your own JWT secret using the command below and replace the `JWT_SECRET` placeholder with the result. Do not put the generated secret in `.env.example`.

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Start PostgreSQL:

```bash
docker compose up -d
docker compose exec db pg_isready -U lab03_user -d lab03
```

Repeat the readiness check until it accepts connections. If startup fails, run `docker compose logs db`. Use only one project on port 5433 at a time; if you change the host port, update both `docker-compose.yml` and `DATABASE_URL`. Use `docker compose down` to stop the database while preserving records. Do not use `docker compose down -v` unless you intend to erase them.

## 2. During the lab

The files `requirements.txt`, `docker-compose.yml`, `.env.example`, `.gitignore`, `database.py`, `models.py` and `schemas.py` are already supplied. You do not need to retype them in Part B of the common guide. The supplied model and schemas cover the common authentication tasks only.

1. Follow Parts A–F of the common guide. Create `auth.py` and `main.py` in Parts C and D.
2. After creating both files, start the server with `fastapi dev main.py` and open http://127.0.0.1:8000/docs to test registration, login and `/me`.
3. Continue with the ParcelDock handout. Append the project-specific models and schemas in Task A1; do not replace the existing authentication definitions.
4. Complete the guided routes and three independent routes, then fill in the test table below.

## 3. Test accounts

Register the following accounts using Swagger (reuse Alice from the common guide). All initially receive the student role. With PostgreSQL running, run `python seed.py` in a second terminal with the virtual environment active. This updates the existing privileged account only and preserves its password. Use Swagger Logout and Authorize to switch users; verify identity and role through `/me`. Do not implement a public promotion endpoint.

| Email | Final test role |
|---|---|
| alice@example.com | Student A |
| bob@example.com | Student B |
| lab3staff@example.com | Staff |

## 4. Project test results (complete during the lab)

| Test | Expected HTTP status | Actual HTTP status |
|---|---:|---:|
| Staff registers a parcel for student A (Task A3) | 201 | |
| Student A views their parcel by ID | 200 | |
| Student B attempts to view A's parcel by ID | 403 | |
| Staff edits the parcel details | 200 | |
| Student A attempts to change parcel status | 403 | |
| Staff changes parcel status | 200 | |

## 5. Submission

Submit the completed `main.py`, `auth.py`, `models.py`, `schemas.py`, `database.py`, `docker-compose.yml`, `requirements.txt`, `.env.example`, `.gitignore` and this README with actual test results. Demonstrate your routes in Swagger. Keep the supplied `seed.py` for local testing.

Do not submit `.env`, `.venv`, passwords, JWT tokens or database backups. No frontend is required.
