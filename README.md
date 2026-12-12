# ParcelDock

SWE 4538 Server Programming Lab Project, IUT

ParcelDock is a FastAPI service for managing campus parcels: registering parcels for students, tracking their status, and controlling who can see or change them. It uses PostgreSQL (in Docker) through SQLModel.

The project is built up lab by lab. Each lab is a self-contained folder with its own code, database, virtual environment and README.

| Folder | Lab | What it adds |
| --- | --- | --- |
| [lab2/](lab2/) | Lab 02 | Parcel CRUD API with PostgreSQL, plus a status workflow with event history (Part G) |
| [lab3/](lab3/) | Lab 03 | Password registration and login with JWT, and role-based access for students and staff |

## Requirements

- Python 3.10+
- Docker Desktop (engine running)

## Running a lab

Each lab's README has the full setup steps. In short, from inside the lab folder (PowerShell):

```powershell
copy .env.example .env          # then set your own password (and JWT secret for Lab 03)
docker compose up -d            # start the database
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install ...       # see the lab's README for the package list
fastapi dev main.py
```

Then open http://127.0.0.1:8000/docs.

The two labs use different database ports (Lab 02: 5432, Lab 03: 5433), so both databases can run at the same time. Both APIs default to port 8000, so run one at a time or start the second with `fastapi dev main.py --port 8001`.

## Lab 02: Parcel API

| Method | Path | Description |
| --- | --- | --- |
| POST | `/users` | Create a user |
| POST | `/parcels` | Register a parcel for an existing user |
| GET | `/parcels` | List parcels (optional `?status=` filter) |
| GET | `/parcels/{parcel_id}` | Get one parcel |
| PUT | `/parcels/{parcel_id}` | Update a parcel |
| DELETE | `/parcels/{parcel_id}` | Delete a parcel (not if collected or it has event history) |
| POST | `/parcels/{parcel_id}/status` | Move a parcel to its next status and record an event |
| GET | `/parcels/{parcel_id}/events` | Get a parcel's status history |

Status moves forward one step at a time: `registered → in_transit → ready → collected`.

Details: [lab2/README.md](lab2/README.md) and [lab2/docs/DOCS.md](lab2/docs/DOCS.md).

## Lab 03: Authentication and authorization

| Method | Path | Who | Description |
| --- | --- | --- | --- |
| POST | `/register` | Anyone | Create an account (always gets the `student` role) |
| POST | `/login` | Anyone | Get a JWT access token |
| GET | `/me` | Logged in | View your own profile and role |
| POST | `/parcels` | Staff | Register a parcel for a student |
| GET | `/parcels` | Logged in | Staff see all parcels; students see only their own |
| GET | `/parcels/{parcel_id}` | Logged in | Staff see any parcel; students only their own |
| PUT | `/parcels/{parcel_id}` | Staff | Edit courier and description |
| POST | `/parcels/{parcel_id}/status` | Staff | Change a parcel's status |

Staff accounts are not created through the API. Register `lab3staff@example.com` normally, then run `python seed.py` to promote it to staff.

Details: [lab3/README.md](lab3/README.md).

## Security

Each lab's `.env` holds real passwords (and the JWT secret in Lab 03). It is listed in `.gitignore` and must never be committed or submitted. Only `.env.example`, with placeholder values, is shared.
