# HW1 - The Faulty Server

# How to run the client?

Set BASE_URL on client.py, defaults to `http://127.0.0.1:8000`. Then run

```bash
uv run python client_threads.py
```

---

## How does the client work?

A ThreadPoolExecutor with 10 workers submits 1000 fetch_item tasks
concurrently, each making an HTTP GET request to the API.
Each worker handles retries for network errors, 429 rate limits (respecting Retry-After),
and 5xx errors up to 5 attempts before giving up.
When all the futures are complete, successful results are written to a CSV file.
As an extra rows are sorted before being stored.
