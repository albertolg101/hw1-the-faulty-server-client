import csv
import logging
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import httpx

MAX_RETRIES = 5
OUTPUT_FILE = "items_threads.csv"
COLUMNS = [
    "order_id",
    "account_id",
    "company",
    "status",
    "currency",
    "subtotal",
    "tax",
    "total",
    "created_at",
]
BASE_URL = "http://127.0.0.1:8000"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger(__name__)


def fetch_item(client, item_id):
    url = f"{BASE_URL}/item/{item_id}"

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            res = client.get(url, timeout=2.0)
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            log.warning(
                "item %d – network error (attempt %d/%d): %s",
                item_id,
                attempt,
                MAX_RETRIES,
                exc,
            )
            time.sleep(1.0)
            continue

        if res.status_code == 200:
            data = res.json()
            return {i: data[i] for i in COLUMNS}

        if res.status_code == 429:
            retry_after = float(res.headers.get("Retry-After", 1))
            log.warning(
                "item %d – 429 rate limited; sleeping %.1fs (attempt %d/%d)",
                item_id,
                retry_after,
                attempt,
                MAX_RETRIES,
            )
            time.sleep(retry_after)
            continue

        if res.status_code >= 500:
            log.warning(
                "item %d – %d server error (attempt %d/%d)",
                item_id,
                res.status_code,
                attempt,
                MAX_RETRIES,
            )
            time.sleep(1.0)
            continue

        log.error(
            "item %d – non-retryable HTTP %d; skipping",
            item_id,
            res.status_code,
        )
        return None

    log.error("item %d – exhausted %d retries; skipping", item_id, MAX_RETRIES)
    return None


def main():
    rows = []

    with httpx.Client() as client:
        with ThreadPoolExecutor(max_workers=10) as pool:
            futures = {
                pool.submit(fetch_item, client, item_id): item_id
                for item_id in range(1, 1001)
            }
            log.info("Submitted %d fetch tasks…", len(futures))

            for future in as_completed(futures):
                item_id = futures[future]
                try:
                    result = future.result()
                except Exception as exc:
                    log.error("item %d – unexpected error: %s", item_id, exc)
                    result = None

                if result is not None:
                    rows.append(result)

    rows.sort(key=lambda r: r["order_id"])
    log.info("Collected %d rows; writing %s", len(rows), OUTPUT_FILE)

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    log.info("Done. %s written with %d rows.", OUTPUT_FILE, len(rows))


if __name__ == "__main__":
    main()
