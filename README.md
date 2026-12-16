# Open Service Requests Export

A small Python command-line script that reads a paginated mock API and exports
the open service requests to a CSV file.

## Requirements

- Python 3
- No external dependencies (standard library only)

## How the mock API works

`mock_get(path)` is a local function that stands in for an HTTP GET. It returns
a `(status_code, data)` pair and makes no network calls.

- `/requests` returns HTTP 200 with two items (R1 open, R2 closed) and
  `"next": "/requests?page=2"`.
- `/requests?page=2` returns HTTP 200 with two items (R1 open with a different
  title, R3 open) and `"next": null`.
- Any other path returns HTTP 404.

The script starts at `/requests` and follows each `next` path until it is
`null`. It keeps only records whose status is exactly `"open"` (case-sensitive),
then keeps the first open occurrence of each `id`, in original order.

## Run the export

```
python3 main.py
```

This writes `open_requests.csv` in the current directory and prints
`Wrote 2 open requests to open_requests.csv`.

Expected `open_requests.csv`:

```
id,title
R1,Check meter
R3,"Review pump, then log"
```

R1 keeps its first title ("Check meter"), R2 is excluded because it is closed,
and the title containing a comma is quoted.

## Simulate HTTP 503 on page 2

```
python3 main.py --fail-page-2
```

Expected behavior:

- stderr shows `Error: GET /requests?page=2 returned HTTP 503`.
- The exit code is nonzero (1).
- The CSV is only opened after every page has been fetched successfully, so
  an existing `open_requests.csv` is left untouched, and no CSV is created if
  there was none.

## Run the automated tests

```
python3 -m unittest -v
```

The tests run the real `main.py` with `subprocess`, each in a temporary
directory, so they never touch a CSV in the project folder. They cover:

1. Successful export (exit code, header, two records, order, quoting).
2. Page 2 HTTP 503 (nonzero exit code, stderr message, existing CSV unchanged).
3. Page 2 HTTP 503 with no existing CSV (no CSV created).

## Manual verification

1. Run `python3 main.py`, then `echo $?` (expect `0`).
2. Run `cat open_requests.csv` and compare it with the expected content above.
3. Save a copy of the CSV: `cp open_requests.csv expected.csv`.
4. Run `python3 main.py --fail-page-2`, then `echo $?` (expect `1`) and check
   that stderr names `/requests?page=2` and `503`.
5. Run `diff open_requests.csv expected.csv` (expect no output, meaning the
   file is unchanged).
6. Run `rm open_requests.csv expected.csv`, then `python3 main.py --fail-page-2`
   again, then `ls open_requests.csv` (expect "No such file").

## Files

- `main.py`: the script and mock API
- `test_main.py`: automated tests
- `.gitignore`: ignores generated CSV files, `__pycache__/` and `.DS_Store`

## AI assistance

I used Claude Code within Visual Studio Code as my implementation assistant and ChatGPT as my development guide. One of my prompts to Claude Code was, "Collect all results before opening or writing the CSV." I verified this approach by simulating an HTTP 503 response on the second page and confirming that the existing CSV remained unchanged. I also reviewed the generated code and ran automated tests to verify the expected output and error-handling behavior.

_To be written by the author._
