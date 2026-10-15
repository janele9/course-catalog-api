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