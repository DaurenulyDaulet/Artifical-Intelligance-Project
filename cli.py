import argparse
import json
import sys
import time

import httpx

p = argparse.ArgumentParser()
p.add_argument("project", choices=["weak", "strong"])
p.add_argument("--minimum", type=float)
args = p.parse_args()
if args.minimum is not None and not 0 <= args.minimum <= 100:
    p.error("Expected 0 to 100")
with httpx.Client(base_url="http://127.0.0.1:8000/api/", trust_env=False) as client:
    key = (
        client.post("jobs", json={"project": args.project})
        .raise_for_status()
        .json()["id"]
    )
    while True:
        result = client.get("jobs/" + key).raise_for_status().json()
        if result["status"] not in ("pending", "running"):
            break
        time.sleep(1)
print(json.dumps(result, indent=2))
score = result.get("report", {}).get("score")
sys.exit(2 if score is None else int(args.minimum is not None and score < args.minimum))
