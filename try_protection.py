import httpx

URL = "http://localhost:8000/graphql"

QUERIES = {
    "too deep": "{ courses { id } " * 10 + "}" * 10,
    "too many aliases": "{ " + " ".join(f"c{i}: courses {{ id }}" for i in range(20)) + " }",
    "introspection": "{ __schema { types { name } } }",
}

for title, q in QUERIES.items():
    r = httpx.post(URL, json={"query": q})
    try:
        body = r.json()
        if body.get("errors"):
            err = body["errors"][0].get("message", "-")
        else:
            err = "OK (no errors)"
        print(f"{title:<22} status={r.status_code} | {err}")
    except Exception:
        print(f"{title:<22} status={r.status_code} | RAW TEXT: {r.text[:100]}")