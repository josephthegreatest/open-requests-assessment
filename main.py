import argparse
import csv
import sys

START_PATH = "/requests"
OUTPUT_FILE = "open_requests.csv"

# Exact mock API responses, keyed by path.
MOCK_PAGES = {
    "/requests": {
        "items": [
            {"id": "R1", "title": "Check meter", "status": "open"},
            {"id": "R2", "title": "Close ticket", "status": "closed"},
        ],
        "next": "/requests?page=2",
    },
    "/requests?page=2": {
        "items": [
            {"id": "R1", "title": "Updated title", "status": "open"},
            {"id": "R3", "title": "Review pump, then log", "status": "open"},
        ],
        "next": None,
    },
}


def mock_get(path, fail_page_2=False):
    """Pretend GET request: returns (status_code, json_data)."""
    if fail_page_2 and path == "/requests?page=2":
        return 503, {"error": "Service Unavailable"}
    if path in MOCK_PAGES:
        return 200, MOCK_PAGES[path]
    return 404, {"error": "Not Found"}


def fetch_open_requests(get):
    """Follow the pages and return unique open records in order.

    Returns (rows, error). On failure rows is None and error is (path, status).
    """
    rows = []
    seen_ids = set()
    path = START_PATH

    while path is not None:
        status, data = get(path)
        if status != 200:
            return None, (path, status)

        for item in data["items"]:
            if item["status"] == "open" and item["id"] not in seen_ids:
                seen_ids.add(item["id"])
                rows.append((item["id"], item["title"]))

        path = data["next"]

    return rows, None


def write_csv(rows, filename):
    """Write the rows to a CSV file with an id,title header."""
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "title"])
        writer.writerows(rows)


def parse_args():
    parser = argparse.ArgumentParser(description="Export open service requests to CSV.")
    parser.add_argument(
        "--fail-page-2",
        action="store_true",
        help="simulate HTTP 503 on the second page",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    def get(path):
        return mock_get(path, fail_page_2=args.fail_page_2)

    # Collect everything first so a failure never touches the CSV.
    rows, error = fetch_open_requests(get)
    if error is not None:
        path, status = error
        print(f"Error: GET {path} returned HTTP {status}", file=sys.stderr)
        return 1

    write_csv(rows, OUTPUT_FILE)
    print(f"Wrote {len(rows)} open requests to {OUTPUT_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
