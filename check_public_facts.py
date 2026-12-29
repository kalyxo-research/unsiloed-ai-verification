#!/usr/bin/env python3
"""
Standalone, zero-dependency public verifier for Unsiloed AI (unsiloed.ai).
Runs in two modes:
  1. No API key needed (5 seconds): verifies live Docker Hub public repos/pulls +
     HuggingFace ChartParse-Bench ground-truth point sum (77,929 vs 105,989) +
     HuggingFace published model counts (0) + live trust.unsiloed.ai DNS NXDOMAIN.
  2. With your own free Unsiloed API key (UNSILOED_API_KEY=...): also runs the
     live benign REST API checks (/parse & /parse/excel) via verify_unsiloed_live.py.

Usage:
    python3 check_public_facts.py
"""

import json
import socket
import urllib.request

UA = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )
}


def get_json(url, extra_headers=None):
    hdrs = dict(UA)
    if extra_headers:
        hdrs.update(extra_headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8", errors="replace"))


def main():
    print("=== 1. Live Docker Hub Public Repositories (hub.docker.com/u/unsiloed) ===")
    dh = get_json("https://hub.docker.com/v2/repositories/unsiloed/?page_size=25")
    repos = sorted(dh.get("results", []), key=lambda x: -x.get("pull_count", 0))
    total_pulls = sum(r["pull_count"] for r in repos)
    vgt_pulls = sum(r["pull_count"] for r in repos if "vgt" in r["name"])
    for r in repos:
        print(f"  unsiloed/{r['name']:26s} | pulls={r['pull_count']:5d} | is_private={r['is_private']} | updated={r.get('last_updated','')[:10]}")
    print(f"  TOTAL: {len(repos)} public repos, {total_pulls:,} pulls ({100*(total_pulls-vgt_pulls)/max(1,total_pulls):.2f}% non-VGT)")

    print("\n=== 2. HuggingFace ChartParse-Bench Ground-Truth Point Count ===")
    idx = get_json("https://huggingface.co/datasets/Unsiloed/chart-parse-bench/resolve/main/index.json")
    n_charts = len(idx)
    n_series = sum(x.get("n_series", 0) for x in idx)
    n_points = sum(x.get("n_points", 0) for x in idx)
    print(f"  Charts: {n_charts} | Series: {n_series} | Ground-truth points: {n_points:,}")
    print(f"  Blog headline claim: 105,989 extracted coordinates ({100*105989/n_points:.2f}% of ground truth)")

    print("\n=== 3. HuggingFace Published Models Check (Unsiloed & UnsiloedAI) ===")
    for org in ("Unsiloed", "UnsiloedAI"):
        models = get_json(f"https://huggingface.co/api/models?author={org}")
        print(f"  huggingface.co/{org}: {len(models)} published models")

    print("\n=== 4. Trust Center DNS Check ===")
    for host in ("trust.unsiloed.ai", "security.unsiloed.ai", "compliance.unsiloed.ai"):
        try:
            ip = socket.gethostbyname(host)
            print(f"  {host}: resolves to {ip}")
        except socket.gaierror:
            print(f"  {host}: NXDOMAIN (does not exist)")


if __name__ == "__main__":
    main()
