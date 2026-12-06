#!/usr/bin/env python3
"""Retrieve web evidence for the extracted claims with Google Search, through Serper.

    python src/retrieve.py              # the claims of the annotated responses
    python src/retrieve.py --all        # the claims of all 70 responses
    python src/retrieve.py --limit 20   # at most 20 new searches
    python src/retrieve.py --extractor qwen3-8b   # the claims of a generator as the extractor

Follows VeriScore: the claim text is the search query, and the evidence is the
title, link, and snippet of the first ten results. A search costs one Serper
credit and its results change over time, so every search is saved and never
repeated:

    results/evidence/serper.jsonl   one line per distinct claim text of any extractor; what the verifiers read
    data/cache/serper_raw.jsonl     the complete API responses; not in git

The key is read from SERPER_KEY_PRIVATE, in the environment or in .env.

Standard library only.
"""
import argparse
import concurrent.futures
import datetime
import json
import os
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

CLAIMS = Path("results/claims")
ALIGNMENT = Path("results/alignment")
OUT = Path("results/evidence/serper.jsonl")
RAW = Path("data/cache/serper_raw.jsonl")
URL = "https://google.serper.dev/search"
RESULTS = 10
WORKERS = 4
INTERVAL = 0.25  # seconds between requests; the free plan allows five per second
ATTEMPTS = 4
RETRY = {429, 500, 502, 503, 504}


def serper_key():
    key = os.environ.get("SERPER_KEY_PRIVATE")
    if not key and Path(".env").exists():
        for line in Path(".env").read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "SERPER_KEY_PRIVATE":
                key = value.strip()
    if not key:
        raise SystemExit("Set SERPER_KEY_PRIVATE in the environment or in .env (see .env.example)")
    return key


class Throttle:
    """Space out the requests of all threads."""

    def __init__(self, interval):
        self.interval = interval
        self.lock = threading.Lock()
        self.next = 0.0

    def wait(self):
        with self.lock:
            now = time.monotonic()
            start = max(now, self.next)
            self.next = start + self.interval
        time.sleep(start - now)


def search(query, key, throttle):
    request = urllib.request.Request(
        URL,
        data=json.dumps({"q": query, "num": RESULTS}).encode("utf-8"),
        headers={"X-API-KEY": key, "Content-Type": "application/json", "User-Agent": "python-urllib"},
    )
    for attempt in range(1, ATTEMPTS + 1):
        throttle.wait()
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            if error.code not in RETRY or attempt == ATTEMPTS:
                message = error.read().decode("utf-8", "replace")[:200]
                raise SystemExit(f"Serper returned {error.code}: {message}")
        except (urllib.error.URLError, TimeoutError) as error:
            if attempt == ATTEMPTS:
                raise SystemExit(f"Serper could not be reached: {error}")
        time.sleep(2 ** attempt)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--all", action="store_true", help="every claim, not only those of annotated responses")
    parser.add_argument("--limit", type=int, help="at most N new searches")
    parser.add_argument("--extractor", default="veriscore", metavar="NAME",
                        help="whose claims: veriscore, or a generator used as the extractor")
    args = parser.parse_args()

    if args.all:
        path = CLAIMS / args.extractor / "new.jsonl"
        claims = [claim for line in path.open(encoding="utf-8") for claim in json.loads(line)["all_claims"]]
    else:
        name = "new" if args.extractor == "veriscore" else f"new_{args.extractor}"
        claims = [json.loads(line)["claim"] for line in (ALIGNMENT / f"{name}_claims.jsonl").open(encoding="utf-8")]
    queries = list(dict.fromkeys(claim.strip() for claim in claims))

    done = set()
    if OUT.exists():
        done = {json.loads(line)["query"] for line in OUT.open(encoding="utf-8")}
    todo = [query for query in queries if query not in done][: args.limit]
    print(f"{len(queries)} distinct claims, {len(queries) - len(set(queries) - done)} retrieved, "
          f"{len(todo)} to search", flush=True)
    if not todo:
        return

    key = serper_key()
    throttle = Throttle(INTERVAL)
    stop = threading.Event()
    write = threading.Lock()
    count = 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    RAW.parent.mkdir(parents=True, exist_ok=True)

    with OUT.open("a", encoding="utf-8") as out, RAW.open("a", encoding="utf-8") as raw:
        def fetch(query):
            # Each thread saves its own result at once, so a failure elsewhere loses no paid search.
            nonlocal count
            if stop.is_set():
                return
            try:
                body = search(query, key, throttle)
            except BaseException:
                stop.set()
                raise
            retrieved_at = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
            row = {
                "query": query,
                "retrieved_at": retrieved_at,
                "results": [
                    {name: item.get(name, "") for name in ("title", "link", "snippet")}
                    for item in body.get("organic", [])[:RESULTS]
                ],
            }
            with write:
                raw.write(json.dumps({"query": query, "retrieved_at": retrieved_at, "response": body},
                                     ensure_ascii=False) + "\n")
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
                raw.flush()
                out.flush()
                count += 1
                if count % 100 == 0 or count == len(todo):
                    print(f"[{count}/{len(todo)}]", flush=True)

        with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
            for _ in pool.map(fetch, todo):
                pass


if __name__ == "__main__":
    main()
