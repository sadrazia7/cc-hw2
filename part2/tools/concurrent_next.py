"""Fill an empty queue, then ensure concurrent removals return each name once."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def post(url, route, payload=b""):
    request = Request(
        url.rstrip("/") + route, payload, {"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urlopen(request, timeout=60) as response:
            return response.status, response.read().decode()
    except HTTPError as error:
        return error.code, error.read().decode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--count", type=int, default=200)
    args = parser.parse_args()
    if args.count < 1:
        parser.error("--count must be positive")
    names = {f"next-{index:03d}" for index in range(args.count)}
    for index, name in enumerate(sorted(names), start=1):
        result = post(args.url, "/join", json.dumps({"name": name}).encode())
        if result != (200, str(index)):
            raise SystemExit(f"Fill failed at position {index}: {result}")
    start = Event()

    def take():
        start.wait()
        return post(args.url, "/next")

    with ThreadPoolExecutor(max_workers=min(200, args.count)) as pool:
        pending = [pool.submit(take) for _ in names]
        start.set()
        returned = [task.result() for task in pending]
    taken = [name for status, name in returned if status == 200]
    final = post(args.url, "/next")
    passed = len(taken) == len(names) and set(taken) == names and final == (404, "empty")
    print(json.dumps({
        "requested": len(names), "taken": len(taken), "unique": len(set(taken)),
        "missing": sorted(names - set(taken)), "final": final, "passed": passed,
    }, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
