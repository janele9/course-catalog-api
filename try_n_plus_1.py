import httpx

URL = "http://localhost:8000/graphql"

QUERIES = {
    "courses": "{ courses { id title } }",
    "courses + level": "{ courses { id title level } }",
    "student enrollments": "{ student(id: 1) { enrollments { course { id } } } }",
    "nested two students": (
        "{ a: student(id: 1) { enrollments { course { id } } } "
        "  b: student(id: 2) { enrollments { course { id } } } }"
    ),
}

for title, query in QUERIES.items():
    r = httpx.post(URL, json={"query": query})
    print(f"{title:<25} {r.status_code}  X-SQL-Queries={r.headers.get('x-sql-queries')}")