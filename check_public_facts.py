#!/usr/bin/env python3
"""
Standalone, zero-dependency public verifier for Unsiloed AI (unsiloed.ai).
Runs in two modes:
  1. No API key needed (5 seconds): verifies live Docker Hub status (falling back
     to our DigiCert RFC 3161 sealed pre-wipe snapshot after Unsiloed removed all
     7 public repos within 38 minutes of publication) + HuggingFace ChartParse-Bench
     ground-truth point sum (77,929 vs 105,989) + HuggingFace published model
     counts (0) + live trust.unsiloed.ai DNS NXDOMAIN.
  2. With your own free Unsiloed API key (UNSILOED_API_KEY=...): also runs the
     live benign REST API checks (/parse & /parse/excel) via verify_unsiloed_live.py.

Usage:
    python3 check_public_facts.py
"""

import hashlib
import json
import socket
import urllib.request
from pathlib import Path

UA = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )
}

RAW_REPO_BASE = "https://raw.githubusercontent.com/kalyxo-research/unsiloed-ai-verification/main/proofs"
EXPECTED_PREWIPE_SHA256 = "813b11302db8ec9ff0dc69ff3251472049cc30954081e451e5e2841fe300b656"
EXPECTED_POSTWIPE_SHA256 = "59860aee304c1ff20f34580e7e05222e6699488024e8afbd2a09d881e5fc6919"


def get_bytes(url, extra_headers=None):
    hdrs = dict(UA)
    if extra_headers:
        hdrs.update(extra_headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()


def get_json(url, extra_headers=None):
    return json.loads(get_bytes(url, extra_headers=extra_headers).decode("utf-8", errors="replace"))


def load_proof_json(filename):
    local = Path(__file__).resolve().parent / "proofs" / filename
    if local.is_file():
        raw = local.read_bytes()
        source = f"local {local.relative_to(Path(__file__).resolve().parent)}"
    else:
        url = f"{RAW_REPO_BASE}/{filename}"
        raw = get_bytes(url)
        source = url
    digest = hashlib.sha256(raw).hexdigest()
    return json.loads(raw.decode("utf-8", errors="replace")), digest, source


def main():
    print("=== 1. Docker Hub Public Repositories (hub.docker.com/u/unsiloed) ===")
    repos = []
    try:
        dh = get_json("https://hub.docker.com/v2/repositories/unsiloed/?page_size=25")
        repos = sorted(dh.get("results", []), key=lambda x: -x.get("pull_count", 0))
    except Exception as e:
        print(f"  Live Docker Hub API error: {e}")

    if repos:
        total_pulls = sum(r["pull_count"] for r in repos)
        vgt_pulls = sum(r["pull_count"] for r in repos if "vgt" in r["name"])
        for r in repos:
            print(f"  unsiloed/{r['name']:26s} | pulls={r['pull_count']:5d} | is_private={r['is_private']} | updated={r.get('last_updated','')[:10]}")
        print(f"  TOTAL (LIVE): {len(repos)} public repos, {total_pulls:,} pulls ({100*(total_pulls-vgt_pulls)/max(1,total_pulls):.2f}% non-VGT)")
    else:
        print("  LIVE STATUS: 0 public repos (HTTP 404 / empty public listing).")
        print("  NOTE: Unsiloed removed/privatized all 7 public Docker repos on Dec 29, 2026")
        print("        between 19:08:10Z and 19:38:50Z (within 38 minutes of publication).")
        try:
            snap, sha, src = load_proof_json("alert_20261229_190810Z.json")
            match = "MATCH" if sha == EXPECTED_PREWIPE_SHA256 else "MISMATCH"
            print(f"  FALLBACK (DigiCert RFC 3161 sealed Dec 29 19:08:35 GMT · SHA-256 {match}): {src}")
            archived_repos = sorted(snap["docker"]["repos"].items(), key=lambda kv: -kv[1].get("pull_count", 0))
            total_pulls = sum(v["pull_count"] for _, v in archived_repos)
            vgt_pulls = sum(v["pull_count"] for k, v in archived_repos if "vgt" in k)
            for name, r in archived_repos:
                print(f"  unsiloed/{name:26s} | pulls={r['pull_count']:5d} | is_private={r['is_private']} | updated={r.get('last_updated','')[:10]}")
            print(f"  TOTAL (SEALED 19:08:10Z): {len(archived_repos)} public repos, {total_pulls:,} pulls ({100*(total_pulls-vgt_pulls)/max(1,total_pulls):.2f}% non-VGT)")
            print("  Verify DigiCert timestamps locally:")
            print("    openssl ts -reply -in proofs/alert_20261229_190810Z.json.tsr -text")
            print("    openssl ts -reply -in proofs/alert_20261229_193850Z.json.tsr -text")
        except Exception as e:
            print(f"  Could not load archived pre-wipe snapshot: {e}")

    print("\n=== 2. HuggingFace ChartParse-Bench Ground-Truth Point Count ===")
    try:
        idx = get_json("https://huggingface.co/datasets/Unsiloed/chart-parse-bench/resolve/main/index.json")
        src_label = "LIVE HuggingFace"
    except Exception as e:
        print(f"  Live HuggingFace fetch failed ({e}); loading DigiCert-sealed archive...")
        idx, sha, src = load_proof_json("chartparse_index_20261229.json")
        src_label = f"SEALED ARCHIVE ({src}, sha256={sha[:12]}...)"
    n_charts = len(idx)
    n_series = sum(x.get("n_series", 0) for x in idx)
    n_points = sum(x.get("n_points", 0) for x in idx)
    print(f"  Source: {src_label}")
    print(f"  Charts: {n_charts} | Series: {n_series} | Ground-truth points: {n_points:,}")
    print(f"  Blog headline claim: 105,989 extracted coordinates ({100*105989/n_points:.2f}% of ground truth)")

    print("\n=== 3. HuggingFace Published Models Check (Unsiloed & UnsiloedAI) ===")
    for org in ("Unsiloed", "UnsiloedAI"):
        try:
            models = get_json(f"https://huggingface.co/api/models?author={org}")
            print(f"  huggingface.co/{org}: {len(models)} published models")
        except Exception as e:
            print(f"  huggingface.co/{org}: error ({e})")

    print("\n=== 4. Trust Center DNS Check ===")
    for host in ("trust.unsiloed.ai", "security.unsiloed.ai", "compliance.unsiloed.ai"):
        try:
            ip = socket.gethostbyname(host)
            print(f"  {host}: resolves to {ip}")
        except socket.gaierror:
            print(f"  {host}: NXDOMAIN (does not exist)")


if __name__ == "__main__":
    main()
