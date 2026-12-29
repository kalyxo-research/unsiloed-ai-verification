#!/usr/bin/env python3
"""
Independently reproducible, zero-dependency black-box verification harness for Unsiloed AI's
documented REST API (https://prod.visionapi.unsiloed.ai).

Uses ONLY ordinary, benign synthetic/public documents via Unsiloed's official documented
endpoints (/parse, /parse/excel, /parse/{job_id}), logs all raw responses and HTTP headers
(with the API key strictly redacted), checks deterministic Docker-container schema fingerprints,
and seals every artifact with SHA-256 + DigiCert RFC 3161 (.tsr) cryptographic timestamps.

Usage:
    UNSILOED_API_KEY="your-key-from-app.unsiloed.ai/developer" python3 verify_unsiloed_live.py
"""

import difflib
import hashlib
import json
import mimetypes
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

BASE_URL = os.environ.get("UNSILOED_BASE_URL", "https://prod.visionapi.unsiloed.ai").rstrip("/")
ROOT = Path(__file__).resolve().parent
INPUTS = ROOT / "inputs"
RUNS_DIR = ROOT / "runs"


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def encode_multipart(fields: dict[str, str], file_field: str, file_path: Path):
    boundary = f"----KalyxoVerify{uuid.uuid4().hex}"
    body = bytearray()
    for k, v in fields.items():
        body.extend(f"--{boundary}\r\n".encode())
        body.extend(f'Content-Disposition: form-data; name="{k}"\r\n\r\n'.encode())
        body.extend(f"{v}\r\n".encode())
    ctype = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    if file_path.suffix == ".xlsx":
        ctype = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    body.extend(f"--{boundary}\r\n".encode())
    body.extend(
        f'Content-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'.encode()
    )
    body.extend(f"Content-Type: {ctype}\r\n\r\n".encode())
    body.extend(file_path.read_bytes())
    body.extend(f"\r\n--{boundary}--\r\n".encode())
    return bytes(body), f"multipart/form-data; boundary={boundary}"


def http_json(method: str, url: str, api_key: str, body: bytes | None = None, content_type: str | None = None, timeout: int = 120):
    headers = {
        "accept": "application/json",
        "api-key": api_key,
        "User-Agent": "unsiloed-reproducible-audit/1.0",
    }
    if content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    t0 = time.monotonic()
    ts_start = utc_now()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            dt = round(time.monotonic() - t0, 3)
            resp_headers = dict(resp.headers.items())
            status = resp.status
    except urllib.error.HTTPError as e:
        raw = e.read()
        dt = round(time.monotonic() - t0, 3)
        resp_headers = dict(e.headers.items()) if e.headers else {}
        status = e.code
    ts_end = utc_now()
    try:
        parsed = json.loads(raw.decode("utf-8", errors="replace"))
    except Exception:
        parsed = {"_raw_text": raw.decode("utf-8", errors="replace")[:4000]}
    return {
        "method": method,
        "url": url,
        "ts_start_utc": ts_start,
        "ts_end_utc": ts_end,
        "elapsed_s": dt,
        "http_status": status,
        "response_headers": resp_headers,
        "raw_sha256": sha256_bytes(raw),
        "raw_bytes": len(raw),
        "json": parsed,
    }


def submit_and_poll(name: str, endpoint: str, file_path: Path, fields: dict[str, str], api_key: str, out_dir: Path, max_wait_s: int = 900):
    print(f"\n[{name}] Submitting {file_path.name} -> {endpoint} fields={fields}")
    body, ctype = encode_multipart(fields, "file", file_path)
    t_submit = time.monotonic()
    post_res = http_json("POST", f"{BASE_URL}{endpoint}", api_key, body=body, content_type=ctype)
    print(f"  POST HTTP {post_res['http_status']} ({post_res['elapsed_s']}s) -> keys={list(post_res['json'].keys())[:8]}")

    job_id = post_res["json"].get("job_id")
    polls = []
    final_res = None
    if job_id:
        print(f"  job_id={job_id} — polling GET /parse/{job_id} ...")
        poll_interval = 3.0
        while True:
            elapsed_total = round(time.monotonic() - t_submit, 2)
            res = http_json("GET", f"{BASE_URL}/parse/{job_id}", api_key)
            st = str(res["json"].get("status", "")).lower()
            polls.append({
                "ts_utc": res["ts_end_utc"],
                "elapsed_since_submit_s": elapsed_total,
                "http_status": res["http_status"],
                "job_status": res["json"].get("status"),
                "raw_bytes": res["raw_bytes"],
            })
            if st in ("succeeded", "completed", "done", "failed", "error") or res["http_status"] >= 400:
                final_res = res
                print(f"  FINAL status={res['json'].get('status')} total_wall_s={elapsed_total}s bytes={res['raw_bytes']:,} credit_used={res['json'].get('credit_used')}")
                break
            if elapsed_total >= max_wait_s:
                final_res = res
                print(f"  TIMEOUT after {elapsed_total}s (last status={st})")
                break
            time.sleep(poll_interval)
            poll_interval = min(10.0, poll_interval + 1.0)
    else:
        print(f"  No job_id returned! Body: {str(post_res['json'])[:300]}")

    wall_total_s = round(time.monotonic() - t_submit, 3)
    record = {
        "test_name": name,
        "endpoint": endpoint,
        "input_file": file_path.name,
        "input_sha256": sha256_file(file_path),
        "input_bytes": file_path.stat().st_size,
        "form_fields": fields,
        "post_response": post_res,
        "poll_timeline": polls,
        "final_response": final_res,
        "total_wall_s": wall_total_s,
    }
    out_file = out_dir / f"{name}.json"
    out_file.write_text(json.dumps(record, indent=2))
    return record


def analyze_fingerprints(results: dict, out_dir: Path):
    report = {"generated_utc": utc_now(), "checks": {}}

    # 1. Inspect chart tests against unsiloed-chart-agent adapter.py
    for cname, expected_gt in [("01_chart_A01_agentic", 3200), ("02_chart_20pt_agentic", 20)]:
        rec = results.get(cname)
        if not rec or not rec.get("final_response"):
            continue
        payload = rec["final_response"]["json"]
        chunks = payload.get("chunks") or []
        segs = [s for ch in chunks for s in (ch.get("segments") or [])]
        chart_hits = []
        total_emitted_pts = 0
        for s in segs:
            # Check any nested chart fields / metadata
            for k in ("chart_data", "chart", "charts", "metadata", "data"):
                v = s.get(k)
                if v:
                    chart_hits.append({"seg_type": s.get("segment_type"), "key": k, "sample": str(v)[:400]})
            # Count {x, y} dicts anywhere inside segment JSON
            def count_xy(obj):
                c = 0
                if isinstance(obj, dict):
                    if "x" in obj and "y" in obj and len(obj) <= 6:
                        c += 1
                    for vv in obj.values():
                        c += count_xy(vv)
                elif isinstance(obj, list):
                    for it in obj:
                        c += count_xy(it)
                return c
            total_emitted_pts += count_xy(s)
        raw_str = json.dumps(payload)
        adapter_markers = [
            m for m in [
                "chart_agent", "residual", "worst_median_px", "tolerance_px",
                "series_measured", "processing_time_s", "chart_type", "x_label", "y_label"
            ] if m in raw_str
        ]
        report["checks"][cname] = {
            "total_wall_s": rec["total_wall_s"],
            "status": payload.get("status"),
            "credit_used": payload.get("credit_used"),
            "configuration_echo": payload.get("configuration"),
            "segment_types": [s.get("segment_type") for s in segs],
            "expected_ground_truth_points": expected_gt,
            "emitted_xy_points_count": total_emitted_pts,
            "oversampling_ratio_pct": round((total_emitted_pts / expected_gt) * 100, 2) if expected_gt and total_emitted_pts else None,
            "adapter_py_markers_found": adapter_markers,
            "chart_field_samples": chart_hits[:4],
        }

    # 2. Inspect Excel test against excel-pipeline/app/pipeline.py & image_handler.py
    xl = results.get("03_excel_accurate")
    if xl and xl.get("final_response"):
        payload = xl["final_response"]["json"]
        chunks = payload.get("chunks") or []
        segs = [s for ch in chunks for s in (ch.get("segments") or [])]
        sheet_title_match = any(
            s.get("segment_type") == "Title"
            and s.get("bbox") == {"left": 0, "top": 0, "width": 0, "height": 0}
            and str(s.get("html", "")).startswith("<h1>")
            for s in segs
        )
        has_cell_refs = any(s.get("cell_references") for s in segs)
        img_segs = [s for s in segs if s.get("segment_type") == "Picture"]
        fig_html_match = any("<figure><img src=" in str(s.get("html", "")) and "<figcaption>" in str(s.get("html", "")) for s in img_segs)
        img_urls = [s.get("image") for s in img_segs if s.get("image")]
        report["checks"]["03_excel_accurate"] = {
            "total_wall_s": xl["total_wall_s"],
            "status": payload.get("status"),
            "credit_used": payload.get("credit_used"),
            "sheet_title_zero_bbox_match_pipeline_py": sheet_title_match,
            "cell_references_present_match_pipeline_py": has_cell_refs,
            "picture_figure_figcaption_match_image_handler_py": fig_html_match,
            "image_url_hosts": [u.split("/")[2] if isinstance(u, str) and u.startswith("http") else str(u)[:40] for u in img_urls],
            "picture_descriptions": [str(s.get("content", ""))[:300] for s in img_segs],
            "segment_types": [s.get("segment_type") for s in segs],
        }

    # 3. Probabilistic non-determinism test (Run A vs Run B on byte-identical PDF)
    ra = results.get("04_pdf_fast_runA")
    rb = results.get("05_pdf_fast_runB")
    if ra and rb and ra.get("final_response") and rb.get("final_response"):
        pa, pb = ra["final_response"]["json"], rb["final_response"]["json"]
        ea = "\n\n".join(c.get("embed", "") for c in (pa.get("chunks") or []))
        eb = "\n\n".join(c.get("embed", "") for c in (pb.get("chunks") or []))
        segs_a = [s for c in (pa.get("chunks") or []) for s in (c.get("segments") or [])]
        segs_b = [s for c in (pb.get("chunks") or []) for s in (c.get("segments") or [])]
        pics_a = [s.get("content", "") for s in segs_a if s.get("segment_type") == "Picture"]
        pics_b = [s.get("content", "") for s in segs_b if s.get("segment_type") == "Picture"]
        diff_lines = list(difflib.unified_diff(ea.splitlines(), eb.splitlines(), fromfile="runA", tofile="runB", lineterm=""))
        report["checks"]["pdf_determinism_fast_A_vs_B"] = {
            "runA_wall_s": ra["total_wall_s"],
            "runB_wall_s": rb["total_wall_s"],
            "embed_identical": ea == eb,
            "embed_sha256_runA": sha256_bytes(ea.encode()),
            "embed_sha256_runB": sha256_bytes(eb.encode()),
            "picture_captions_identical": pics_a == pics_b,
            "picture_caption_runA": pics_a,
            "picture_caption_runB": pics_b,
            "configuration_echo_runA": pa.get("configuration"),
            "segment_types_runA": [s.get("segment_type") for s in segs_a],
            "diff_line_count": len(diff_lines),
            "diff_preview": diff_lines[:30],
        }

    # 4. Agentic Lite comparison on same PDF
    al = results.get("06_pdf_agentic_lite")
    if al and al.get("final_response"):
        pal = al["final_response"]["json"]
        segs_al = [s for c in (pal.get("chunks") or []) for s in (c.get("segments") or [])]
        report["checks"]["06_pdf_agentic_lite"] = {
            "total_wall_s": al["total_wall_s"],
            "credit_used": pal.get("credit_used"),
            "configuration_echo": pal.get("configuration"),
            "segment_types": [s.get("segment_type") for s in segs_al],
            "picture_captions": [s.get("content", "") for s in segs_al if s.get("segment_type") == "Picture"],
        }

    summary_path = out_dir / "FINGERPRINT_SUMMARY.json"
    summary_path.write_text(json.dumps(report, indent=2))
    return report


def seal_immutable(out_dir: Path):
    """Create SHA256SUMS.txt + DigiCert RFC 3161 (.tsr) timestamp proof."""
    sums = []
    for p in sorted(out_dir.rglob("*")):
        if p.is_file() and p.name not in ("SHA256SUMS.txt", "SHA256SUMS.tsq", "SHA256SUMS.tsr"):
            sums.append(f"{sha256_file(p)}  {p.relative_to(out_dir)}")
    sums_path = out_dir / "SHA256SUMS.txt"
    sums_path.write_text("\n".join(sums) + "\n")
    print(f"\n[SEAL] Wrote {sums_path} ({len(sums)} files hashed)")

    # Mint DigiCert RFC 3161 timestamp (.tsr)
    tsq = out_dir / "SHA256SUMS.tsq"
    tsr = out_dir / "SHA256SUMS.tsr"
    try:
        subprocess.check_call(
            ["openssl", "ts", "-query", "-data", str(sums_path), "-sha256", "-cert", "-out", str(tsq)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        req = urllib.request.Request(
            "http://timestamp.digicert.com",
            data=tsq.read_bytes(),
            headers={"Content-Type": "application/timestamp-query"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            tsr.write_bytes(resp.read())
        txt = subprocess.check_output(["openssl", "ts", "-reply", "-in", str(tsr), "-text"], text=True)
        ts_line = [l.strip() for l in txt.splitlines() if "Time stamp:" in l]
        print(f"[SEAL] DigiCert RFC 3161 .tsr minted! {ts_line[0] if ts_line else ''}")
    except Exception as e:
        print(f"[SEAL] RFC 3161 warning: {e}")


def main():
    api_key = (os.environ.get("UNSILOED_API_KEY") or "").strip()
    if not api_key:
        print("ERROR: Set UNSILOED_API_KEY env var first (from https://app.unsiloed.ai/developer).")
        sys.exit(1)

    run_id = datetime.now(timezone.utc).strftime("run_%Y%m%d_%H%M%SZ")
    out_dir = RUNS_DIR / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"=== Unsiloed AI Live Black-Box Audit ({run_id}) ===")
    print(f"Base URL: {BASE_URL} | Output: {out_dir}")

    results = {}
    # 1. Fast PDF runs back-to-back (determinism / probabilistic LLM check) + Agentic Lite + Excel
    results["04_pdf_fast_runA"] = submit_and_poll(
        "04_pdf_fast_runA", "/parse", INPUTS / "04_benign_report_page.pdf",
        {"mode": "fast"}, api_key, out_dir, max_wait_s=180
    )
    results["05_pdf_fast_runB"] = submit_and_poll(
        "05_pdf_fast_runB", "/parse", INPUTS / "04_benign_report_page.pdf",
        {"mode": "fast"}, api_key, out_dir, max_wait_s=180
    )
    results["06_pdf_agentic_lite"] = submit_and_poll(
        "06_pdf_agentic_lite", "/parse", INPUTS / "04_benign_report_page.pdf",
        {"mode": "agentic_lite"}, api_key, out_dir, max_wait_s=240
    )
    results["03_excel_accurate"] = submit_and_poll(
        "03_excel_accurate", "/parse/excel", INPUTS / "03_benign_quarterly_sales.xlsx",
        {"table_clustering": "accurate"}, api_key, out_dir, max_wait_s=300
    )
    results["03b_excel_off"] = submit_and_poll(
        "03b_excel_off", "/parse/excel", INPUTS / "03_benign_quarterly_sales.xlsx",
        {"table_clustering": "off"}, api_key, out_dir, max_wait_s=300
    )

    # 2. Run the 2 chart jobs concurrently + verify feature-gated advanced charts & data_retention
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=2) as pool:
        f20 = pool.submit(
            submit_and_poll, "02_chart_20pt_agentic", "/parse", INPUTS / "02_synthetic_20pt_line.png",
            {"mode": "agentic", "extract_charts": "standard"}, api_key, out_dir, 900
        )
        fa01 = pool.submit(
            submit_and_poll, "01_chart_A01_agentic", "/parse", INPUTS / "01_chart_A01_public.png",
            {"mode": "agentic", "extract_charts": "standard"}, api_key, out_dir, 900
        )
        results["02_chart_20pt_agentic"] = f20.result()
        results["01_chart_A01_agentic"] = fa01.result()

    results["07_chart_A01_advanced_gate"] = submit_and_poll(
        "07_chart_A01_advanced_gate", "/parse", INPUTS / "01_chart_A01_public.png",
        {"mode": "agentic", "extract_charts": "advanced"}, api_key, out_dir, max_wait_s=900
    )
    results["08_data_retention_5m_gate"] = submit_and_poll(
        "08_data_retention_5m_gate", "/parse", INPUTS / "04_benign_report_page.pdf",
        {"mode": "fast", "data_retention": "delete_after_5m"}, api_key, out_dir, max_wait_s=180
    )

    summary = analyze_fingerprints(results, out_dir)
    seal_immutable(out_dir)
    print("\n=== FINGERPRINT SUMMARY ===")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
