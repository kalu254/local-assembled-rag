"""Sends every question in a set to POST /query, one request each, in file order.

Scores are NOT read from the response (the API does not return them). Each request carries
X-Correlation-Id = <question id>, so the per-request log can be joined to the labels later.
Responses are saved for the M5 judgement only.

Usage: python eval/run_set.py eval/calibration_m4.json out.jsonl [base_url]
Reads RAG_API_TOKEN from the environment.
"""
import json
import os
import sys
import time

import httpx


def main() -> None:
    set_path, out_path = sys.argv[1], sys.argv[2]
    base = sys.argv[3] if len(sys.argv) > 3 else "http://127.0.0.1:8001"
    token = os.environ["RAG_API_TOKEN"]
    items = json.load(open(set_path))["items"]
    with httpx.Client(base_url=base, timeout=180.0) as client, open(out_path, "w") as out:
        for item in items:
            t0 = time.perf_counter()
            r = client.post(
                "/query",
                json={"query": item["question"]},
                headers={"Authorization": f"Bearer {token}", "X-Correlation-Id": item["id"]},
            )
            elapsed = time.perf_counter() - t0
            out.write(json.dumps({"id": item["id"], "status": r.status_code,
                                  "seconds": round(elapsed, 3), "response": r.json()}) + "\n")
            print(f"{item['id']} {r.status_code} {elapsed:.2f}s", flush=True)


if __name__ == "__main__":
    main()
