import httpx

URL = "http://localhost:8000/graphql"

body = " ".join(
    f'l{i}: likeCourse(courseId: "ai-integration") {{ course {{ likes }} userErrors {{ code }} }}'
    for i in range(12)
)
query = "mutation { " + body + " }"
r = httpx.post(URL, json={"query": query})

try:
    body_data = r.json()
    if body_data.get("errors"):
        print(r.status_code, "|", body_data["errors"][0].get("message", "ok"))
    else:
        print(r.status_code, "| OK (no errors)")
except Exception:
    print(r.status_code, "| RAW TEXT:", r.text[:100])