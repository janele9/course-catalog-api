import time
import httpx

API = "http://localhost:8000"
GQL = API + "/graphql"

REST_PATHS = [
    "/courses?limit=3",
    "/enrollments",
    "/stats/courses",
]

GQL_QUERY = """
query {
  student(id: 2) {
    name email
    enrollments { course { id title credits level likes } }
  }
}
"""


def measure_rest():
    t0 = time.perf_counter()
    total = 0
    queries = 0
    for p in REST_PATHS:
        r = httpx.get(API + p)
        total += len(r.content)
        queries += int(r.headers.get("x-sql-queries", 0))
    return {"requests": len(REST_PATHS), "bytes": total, "sql": queries,
            "ms": round((time.perf_counter() - t0) * 1000, 1)}


def measure_graphql():
    t0 = time.perf_counter()
    r = httpx.post(GQL, json={"query": GQL_QUERY})
    return {"requests": 1, "bytes": len(r.content),
            "sql": int(r.headers.get("x-sql-queries", 0)),
            "ms": round((time.perf_counter() - t0) * 1000, 1)}


print("REST   ", measure_rest())
print("GraphQL", measure_graphql())