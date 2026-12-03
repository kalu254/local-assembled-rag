"""`make check-assistant`: health, no token, wrong token, right token.

It asks no question and calls no model: the right-token step posts an empty body, which the
host refuses with 400 before anything else happens. Expect 200, 401, 401, 400. A 400 on
"no token" would mean auth is not enforced.
"""
import os
import sys

import httpx2

HOST = os.getenv("ASSIST_URL", "http://127.0.0.1:8003")


def main() -> int:
    token = os.getenv("ASSIST_API_TOKEN", "")
    failed = 0
    with httpx2.Client(timeout=5.0, trust_env=False) as http:
        def report(name: str, got: int, want: int) -> None:
            nonlocal failed
            failed += got != want
            print(f"{name:<13}{got:<6}(want {want}){'' if got == want else '   FAILED'}")

        def post(headers: dict[str, str]) -> int:
            return http.post(f"{HOST}/v1/assist/turns", content=b"{}", headers=headers).status_code

        try:
            report("health", http.get(f"{HOST}/health").status_code, 200)
            report("no token", post({}), 401)
            report("wrong token", post({"authorization": "Bearer wrong"}), 401)
            if not token:
                print("right token  not run: ASSIST_API_TOKEN is not set")
                return 1 if failed else 3
            report("right token", post({"authorization": f"Bearer {token}"}), 400)
        except httpx2.HTTPError as exc:
            print(f"the host did not answer at {HOST} ({type(exc).__name__}); nothing more was checked")
            return 2
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
