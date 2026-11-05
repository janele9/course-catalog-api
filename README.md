# Course Catalog API

backend for the course catalog (lab 4), built with FastAPI + Pydantic.

This is the API for Lab 5: it serves course data, accepts likes, and
accepts enrollments. It has CORS enabled for the Next.js frontend, and
emits JSON in camelCase.

## Run

```bash
python3 -m venv .venv
source  .venv\Scripts\Activate.ps1
pip install -r requirements.txt
fastapi dev main.py

### breakage 1: CORS disabled entirely

- what i did: commented out the whole `app.add_middleware(CORSMiddleware, ...)` block in `main.py`.
console's answer: 
- filter page:
`/filter`: `Access to fetch at 'http://localhost:8000/courses' from origin 'http://localhost:3000' has been blocked by CORS policy: No 'Access-Control-Allow-Origin' header is present on the requested resource.`
- when like button pressed: 
`Access to fetch at 'http://localhost:8000/courses/ai-integration/like' from origin 'http://localhost:3000' has been blocked by CORS policy: No 'Access-Control-Allow-Origin' header is present on the requested resource.`
- when try to enroll:
`Access to fetch at 'http://localhost:8000/enrollments' from origin 'http://localhost:3000' has been blocked by CORS policy: Response to preflight request doesn't pass access control check: No 'Access-Control-Allow-Origin' header is present on the requested resource.`
- network: 
    - `courses` -> CORS error (`net::ERR_FAILED 200 (OK)` - server executed but browser blocked)
    - `POST .../like` -> CORS error, backend log shows 200 OK, likes were actually incremented on the server

### Breakage 2: trailing slash in allow_origins

- what i did: changed `allow_origins=["http://localhost:3000"]` to `allow_origins=["http://localhost:3000/"]`
- console: same as breakage 1 for /filter; for form: `Response to preflight request doesn't pass access control check: No 'Access-Control-Allow-Origin' header is present on the requested resource.`
- network: OPTIONS `enrollments` -> 400; body says `Disallowed CORS origin`
- cause: an origin with a trailing slash matches no real origin.

### breakage 3: allow_methods removed

- what i did: removed `allow_methods=["*"]` from CORSMiddleware
- console: `Response to preflight request doesn't pass access control check: It does not have HTTP ok status.`
- network: OPTIONS `enrollments` -> 400 (`Disallowed CORS method`). GET /courses and POST /like keep working.
- cause: default allowed methods are GET/HEAD/OPTIONS only, POST is not allowed for preflighted requests.

### breakage 4: opening the frontend as 127.0.0.1

- what i did: added `allowedDevOrigins: ["127.0.0.1"]` to next.config.ts, restarted dev server, opened http://127.0.0.1:3000/filter
- console: `Access to fetch at 'http://localhost:8000/courses' from origin 'http://127.0.0.1:3000' has been blocked by CORS policy: No 'Access-Control-Allow-Origin' header is present on the requested resource.`
- network: `courses` -> CORS error; /courses still works (server-to-server)
- cause: to the browser, `localhost` and `127.0.0.1` are different origins; only `http://localhost:3000` is in allow_origins.

### breakage 5: python error that pretends to be CORS

- what i did: type in `list_courses` — `p["offest"]` instead of `p["offset"]`
- console: `Access to fetch at 'http://localhost:8000/courses' from origin 'http://localhost:3000' has been blocked by CORS policy: No 'Access-Control-Allow-Origin' header is present on the requested resource.`
- network: `courses` → CORS error; form /enrollments still works; /courses shows error.tsx
- cause: unhandled KeyError → 500 response, produced outside CORSMiddleware → no CORS headers → browser shows the same CORS message as a genuine CORS problem.


# course-catalog-api

Backend of the course catalog: FastAPI, SQLAlchemy 2.1, PostgreSQL, and Alembic migrations (Labs 4-7 of "Advanced Web Technologies").

## How to run

You need Python 3.11 or newer and PostgreSQL 16 or newer.

Once, as the `postgres` superuser, create the role and the database:

```sql
CREATE ROLE catalog_app LOGIN PASSWORD 'change-me';
CREATE DATABASE course_catalog OWNER catalog_app;
```

Then, from the project folder, run the following commands:

```bash
# 1. Environment and dependencies
python -m venv .venv
source .venv/bin/activate  # On Windows use: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Environment variables
# Copy the example file (on Windows use: copy .env.example .env)
cp .env.example .env

# 3. Migrations and seed data
alembic upgrade head
psql -h localhost -U catalog_app -d course_catalog -v ON_ERROR_STOP=1 -f seed.sql

# 4. Run the server
fastapi dev main.py
```

API documentation: http://localhost:8000/docs. 
The password '1234' is for teaching; in a real project, passwords are never put into the repository.

## What changed in the API

- **Data storage:** Data is now stored in a PostgreSQL database and survives server restarts (unlike the in-memory lists from Lab 5).
- **Enrollment contract:** `POST /enrollments` now requires `studentId` (an integer) instead of `studentName`. A student must be created first via `POST /students`.
- **New routes:** 
  - `POST /students` — creates a new student.
  - `GET /enrollments` — returns the list of enrollments with student names and course titles using a JOIN.
  - `GET /stats/courses` — shows how many students are enrolled in each course, including courses with zero enrollments.
- **Course level:** Added a `level` field to courses (beginner, intermediate, advanced) and a `?level=` query parameter to the `GET /courses` filter.
- **Error handling:** Database constraint violations are now caught and mapped to HTTP 409 (Conflict) or 404 (Not Found) instead of returning 500 Internal Server Error.

## Migrations

| Command | What it does |
|---|---|
| `alembic upgrade head` | applies all the missing migrations |
| `alembic downgrade -1` | rolls back the last migration |
| `alembic current` | shows the version of the database |
| `alembic history` | shows the chain of migrations |
| `alembic revision --autogenerate -m "text"` | writes a draft from models vs. database |
| `alembic check` | reports whether the models and the database have diverged |
| `alembic upgrade 0001:0002 --sql` | prints the SQL of a migration without running it |
| `alembic stamp head` | marks the database as up to date without running migrations |

## Experiment log

| # | Experiment | What I saw | Cause | How I fixed it |
|---|---|---|---|---|
| 1 | The `uq` template in naming convention changed | `check_models.py` showed different names (e.g., `students_email_unique` instead of `students_email_key`). | The naming convention template in `db.py` didn't match the actual database constraint names. | Restored the original template `%(table_name)s_%(column_0_N_name)s_key`. |
| 2 | Min length removed from `StudentIn`, name "N" | Server returned 500 Internal Server Error. Traceback showed `CheckViolation` on `students_name_check`. | The request passed Pydantic validation but was rejected by the database `CHECK` constraint. The constraint was not in our error dictionary. | Restored `Field(min_length=2)` in `schemas.py`. |
| 3 | A typo in a constraint name in the dictionary | Server returned 500 Internal Server Error. Traceback showed the real name was `students_email_key`. | The key in `CONSTRAINT_ERRORS` didn't exactly match the database constraint name. | Fixed the key back to `students_email_key`. |
| 4 | `title` without NOT NULL in the database, `alembic check` | `alembic check` failed with `Detected NOT NULL on column 'courses.title'`. | Someone manually altered the database schema, making it different from the model. | Ran `ALTER TABLE courses ALTER COLUMN title SET NOT NULL;` in psql. |
| 5 | Automatic migration 0002 on existing data | `alembic upgrade` failed with `NotNullViolation: column "level" contains null values`. | Alembic tried to add a non-nullable column to a table that already had rows, so it didn't know what value to put. | Split the migration into 3 steps: add as nullable, fill with `UPDATE`, then alter to `NOT NULL`. |
| 6 | `import models` commented out in `env.py` | `alembic revision --autogenerate` generated a migration to drop all tables (`op.drop_table...`). | Without importing `models`, SQLAlchemy metadata was empty, so Alembic thought the database had extra tables. | Uncommented `import models` in `env.py` and deleted the bad migration file. |
| 7 | A `phone` field in the model without a migration | `alembic check` failed with `Detected added column 'students.phone'`. | The model was updated, but no migration was generated to reflect the change in the database. | Removed the `phone` field from the model for this experiment. |
| 8 | Two migrations from one revision | `alembic upgrade head` failed with `Multiple head revisions are present`. | Two developers created migrations from the same base revision (`0002`), creating two parallel heads. | Ran `alembic merge heads -m "..."` to create a merge migration. |

## Decisions

- **Why is the API response chosen by the constraint name rather than by SQLSTATE?** 
  SQLSTATE only shows the *type* of error (e.g., 23505 for uniqueness). But we have two unique constraints (email and enrollment). The constraint name is unique and tells us exactly *which* rule was violated.
- **Why is it better to catch the error after `commit()` than to check with a `SELECT` in advance?** 
  Checking in advance (e.g., "does this email exist?") creates a race condition: between the check and the insert, another request might take the same email. It's better to try the insert and handle the database's rejection (EAFP principle).
- **Why is a like incremented with `UPDATE courses SET likes = likes + 1` rather than by reading the number into the program?** 
  If two users like a course at the same time, reading the value, incrementing it in Python, and saving it back can cause a "lost update". The database engine handles `likes + 1` atomically, preventing lost updates.
- **Why is migration 0002 split into three steps?** 
  Because the table already had data. We can't add a `NOT NULL` column without a default value to a table with rows. We add it as nullable, fill it with data, and then make it `NOT NULL`.

## Migration 0002 self-check

| What to check | Result |
|---|---|
| **Goal and steps** | Yes. The goal is to add `level`. Steps: add nullable, fill data, make NOT NULL. |
| **Data** | Existing rows were filled with 'beginner'/'intermediate' based on `is_elective`. |
| **Renames and drops** | No renames or drops in this migration. |
| **Rollback** | Yes, `downgrade` drops the `level` column. Acceptable for this training project. |
| **Verification** | SQL from `--sql` was read. Upgrade -> downgrade -> upgrade cycle tested. `alembic check` is clean. |
| **History** | Single head. Migration is committed together with the model changes. |
| **Application** | `CourseOut` schema and `seed.sql` updated. Filter `?level=` added. |