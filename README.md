# Unsiloed AI: Public Architecture & Live API Verification Kit

Standalone, zero-dependency Python verification scripts and DigiCert RFC 3161 cryptographic timestamp proofs accompanying Kalyxo Research Report #004: **[Unsiloed AI (YC F25)](https://kalyxo.ai/research/unsiloed-ai)**.

Every check runs against public endpoints (with DigiCert-sealed archive fallbacks where Unsiloed has removed public evidence) or your own standard Unsiloed developer API key using benign synthetic files and Unsiloed's own CC-BY-4.0 benchmark chart (`A01`). No credentials, private keys, or non-public endpoints are included.

> **Post-Rebuttal Live API Verification (Dec 30, 2026 · 17:25:08 GMT, DigiCert RFC 3161 sealed):** Five hours after CEO Aman Mishra's Dec 30 X reply claiming the public Docker images were not used in production, we re-ran our benign synthetic Excel & static PDF checks against live `prod.visionapi.unsiloed.ai`. Live `POST /parse/excel` (`job_id=ab740062-f17f-489a-9530-a665b62f278f`) **still matched public `excel-pipeline:prod-9b4a681f` 4-for-4**, including leaking the raw unstripped ```` ```markdown ```` fence from `image_handler.py:50`'s Gemini prompt. Live `GET /parse` (`41bc252f` & `e2679a16`) **still echoed `"html_dom": true`, `"model_id": "luna"`, `"cross_check_model_id": "astra"`, and `"markdown": "VLM"`**, and returned two differently worded outputs (`1,220` vs `1,167` chars, `22` diff lines) 2 seconds apart on the exact same static PDF. Full sanitized raw JSON logs & DigiCert `.tsr` proof: [`proofs/post_rebuttal_dec30/`](proofs/post_rebuttal_dec30/).
>
> **Post-Publication Removals Logged (Dec 29, 2026):** Within 38 minutes of publication at `11:00 AM PST` (`19:00 UTC`), Unsiloed removed all seven repositories from public Docker Hub (`hub.docker.com/u/unsiloed`, dropping from 7 public repos / `16,204` combined pulls at `19:08:10Z` to `0` repos / HTTP 404 at `19:38:50Z`). Two hours later (`1:07 -> 1:08 PM PST` / `21:08:40Z`), founding engineer Mubashir Shariq also privatized all three model repos on HuggingFace (`huggingface.co/mubashiross`, now `HTTP 401` / `0` public models across all Unsiloed accounts). Every snapshot is preserved in `proofs/` and independently sealed with DigiCert RFC 3161 timestamps.

---

## 1. Five-Second Check (Zero API Key Required)

Verify live Docker Hub status (with automatic SHA-256-verified fallback to the DigiCert-sealed `19:08:10Z` pre-wipe snapshot showing all 7 public repos and `16,204` pulls), the exact HuggingFace `ChartParse-Bench` ground-truth point total (`77,929` points across 58 charts vs. `105,989` claimed, with DigiCert-sealed fallback), published model counts across `Unsiloed` and `UnsiloedAI` on HuggingFace (`0`), and live Trust Center DNS records (`trust.unsiloed.ai` NXDOMAIN):

```bash
python3 check_public_facts.py
```

Requires only Python 3 standard library (`urllib`, `json`, `socket`, `hashlib`). Runs in under 5 seconds.

---

## 2. Reproducible Live API Verification (`prod.visionapi.unsiloed.ai`)

Using any standard free or trial Unsiloed API key from `app.unsiloed.ai`, run all 9 benign black-box API checks (`POST /parse`, `POST /parse/excel`, `GET /parse/{job_id}`):

```bash
UNSILOED_API_KEY="unsiloed_your_own_key_here" python3 verify_unsiloed_live.py
```

What this script tests and logs (with SHA-256 hashes of every input and raw response):

1. **Public Docker `excel-pipeline` live match (`POST /parse/excel`):** Uploads `inputs/03_benign_quarterly_sales.xlsx` (2 synthetic sheets, 1 bar chart, 1 embedded diagram) and checks for `pipeline.py`'s zero-bbox sheet titles (`0,0,0,0`), `cell_references`, S3-unset inline base64 `<figure><figcaption>` fallback, and raw unstripped ```` ```markdown ```` fences from `image_handler.py:48`'s Gemini prompt (`generativelanguage.googleapis.com`). Also tests `table_clustering="off"`.
2. **Server-side model routing echo (`GET /parse/{job_id}`):** Records the live `configuration.segment_analysis` object echoed by `prod.visionapi.unsiloed.ai` (`"Formula": {"markdown": "VLM", "model_id": "luna"}`, `"Picture": {"markdown": "VLM", "model_id": "luna"}`, `"KeyValuePair": {"cross_check_model_id": "astra"}`, `"html_dom": true`).
3. **Static PDF determinism check (`mode="fast"`):** Submits byte-identical `inputs/04_benign_report_page.pdf` twice, 5 seconds apart, and outputs a unified diff of the returned Markdown.
4. **Public `ChartParse-Bench` Chart `A01` + synthetic control (`mode="agentic"`):** Runs Unsiloed's own CC-BY-4.0 `A01.png` (`8` series, `3,200` ground-truth points) alongside a clean 2-series 20-point synthetic line chart (`inputs/02_synthetic_20pt_line.png`).
5. **Feature-flag gates:** Checks documented API options `extract_charts="advanced"` and `data_retention="delete_after_5m"`.

---

## 3. Archived Docker Hub Manifests & Image Digests (Pre-Wipe)

Before Unsiloed privatized all seven repositories on December 29, 2026 (`19:08:10Z` to `19:38:50Z`), the full tag list, pull counts, `is_private: false` flags, and `sha256:` image digests were captured and sealed in `proofs/alert_20261229_190810Z.json` (SHA-256 `813b11302db8ec9ff0dc69ff3251472049cc30954081e451e5e2841fe300b656`):

- `unsiloed/unsiloed-chart-agent:prod-8c43b3dac1075cbf90ca700d56fed64c995659ec` (`5,330` pulls at `19:08:10Z`)
  - `app/orchestrator/roles.py` (lines 21-30: `claude-sonnet-5-5-high` & `claude-opus-5-5-high-fast` via `cursor-agent`)
  - `app/batch.py` (lines 44-50: `LIMIT_MARKERS = ("usage limit", "ActionRequiredError", "Spend Limit")` and `macOS keychain` collision comment)
  - `app/service/api.py` (lines 5-7: `extract_charts_batch` in `core/src/utils/services/chart_extraction.rs`; lines 66-83: 40-minute timeout and shared-key `/health` decoupling)
  - `app/service/test_api.py` (lines 105-108: `"falls through to the real cursor-agent and spends actual money. That has happened twice"`)
- `unsiloed/unsiloed-ontology` (`3,579` pulls at `19:08:10Z`, `dev-*` tags)
  - `app/src/ontology/models/catalogue.yaml` (line 9: `# The Azure OpenAI resource the parser's own GPT models run on.`)
- `unsiloed/excel-pipeline:prod-9b4a681f77549fe371fca6529d52beba29db5d13` (`1,393` pulls at `19:08:10Z`)
  - `app/planner_agent.py` (line 4: `# Mirrors gemini_segmentation.rs`)
  - `app/image_handler.py` (line 48: Gemini ` ```markdown ` prompt)
- `unsiloed/vgt:unified14-large-v1` (`220` pulls at `19:08:10Z`)
  - `app/object_detection/README.md` & `LICENSE.md` (upstream Alibaba Research ICCV 2023 Vision Grid Transformer)

---

## 4. Cryptographic Timestamp Verification (DigiCert RFC 3161)

Four independent DigiCert RFC 3161 Time-Stamp Protocol (`.tsr`) tokens are included in `proofs/`:

| Proof File | DigiCert RFC 3161 Timestamp | Proves |
| --- | --- | --- |
| `proofs/SHA256SUMS.tsr` | `Dec 28 08:42:29 2026 GMT` | Full Dec 28 live REST API verification run (`run_20261228_084049Z`) |
| `proofs/alert_20261229_190810Z.json.tsr` | `Dec 29 19:08:35 2026 GMT` | All 7 Docker Hub repos still public (`16,204` pulls, `is_private: false`) 8 min after launch |
| `proofs/alert_20261229_193850Z.json.tsr` | `Dec 29 19:39:09 2026 GMT` | All 7 Docker Hub repos removed (`0` repos, `0` pulls) 38 min after launch |
| `proofs/chartparse_index_20261229.json.tsr` | `Dec 29 20:07:15 2026 GMT` | Verbatim HuggingFace `ChartParse-Bench/index.json` (`58` charts, `77,929` GT points) |

Inspect any timestamp token and verify its SHA-256 hash matches the JSON file locally with OpenSSL:

```bash
shasum -a 256 proofs/alert_20261229_190810Z.json proofs/alert_20261229_193850Z.json
openssl ts -reply -in proofs/alert_20261229_190810Z.json.tsr -text
openssl ts -reply -in proofs/alert_20261229_193850Z.json.tsr -text
openssl ts -reply -in proofs/SHA256SUMS.tsr -text
```

---

## Repository Contents

| Path | Description |
| --- | --- |
| `check_public_facts.py` | 5-second zero-key public verifier (Docker Hub + sealed pre-wipe fallback, HuggingFace, DNS) |
| `verify_unsiloed_live.py` | Standalone live REST API verifier (requires your own `UNSILOED_API_KEY`) |
| `inputs/01_chart_A01_public.png` | Public CC-BY-4.0 Chart `A01` from `Unsiloed/chart-parse-bench` (`8` series, `3,200` GT pts) |
| `inputs/02_synthetic_20pt_line.png` | Clean 2-series 20-point synthetic line chart control |
| `inputs/03_benign_quarterly_sales.xlsx` | Synthetic 2-sheet workbook with bar chart and embedded process diagram |
| `inputs/04_benign_report_page.pdf` | Synthetic 1-page business report PDF with table and embedded diagram |
| `proofs/FINGERPRINT_SUMMARY.json` | Machine-readable summary of our Dec 28, 2026 live run (`run_20261228_084049Z`) |
| `proofs/SHA256SUMS.txt` & `.tsr` & `.ots` | SHA-256 hashes + DigiCert RFC 3161 & OpenTimestamps seals of the Dec 28 live API run |
| `proofs/alert_20261229_190810Z.json` & `.tsr` | DigiCert-sealed Docker Hub & web snapshot 8 minutes after launch (`7` repos, `16,204` pulls) |
| `proofs/alert_20261229_193850Z.json` & `.tsr` | DigiCert-sealed Docker Hub & web snapshot 38 minutes after launch (`0` repos — wiped) |
| `proofs/post_rebuttal_dec30/` | Full sanitized raw JSON logs & DigiCert `.tsr` (`Dec 30 17:25:08 GMT`) from our post-rebuttal live API re-test |
| `proofs/hf_mubashiross_wiped_20261229_2109Z.json` & `.tsr` | DigiCert-sealed proof of founding engineer `mubashiross` privatizing all 3 HuggingFace repos (`Dec 29 21:08:40 GMT`) |
| `proofs/chartparse_index_20261229.json` & `.tsr` | DigiCert-sealed HuggingFace `ChartParse-Bench/index.json` (`77,929` GT points) |

Full forensic report: **[https://kalyxo.ai/research/unsiloed-ai](https://kalyxo.ai/research/unsiloed-ai)**
Raw Markdown edition: **[https://kalyxo.ai/research/unsiloed-ai.md](https://kalyxo.ai/research/unsiloed-ai.md)**

*Veritas nihil veretur nisi abscondi. Nunc non est.*
