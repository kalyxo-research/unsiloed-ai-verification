# Unsiloed AI: Public Architecture & Live API Verification Kit

Standalone, zero-dependency Python verification scripts and cryptographic timestamp proofs accompanying Kalyxo Research Report #004: **[Unsiloed AI (YC F25)](https://kalyxo.ai/research/unsiloed-ai)**.

Every check runs against public endpoints or your own standard Unsiloed developer API key using benign synthetic files and Unsiloed's own CC-BY-4.0 benchmark chart (`A01`). No credentials, private keys, or non-public endpoints are included.

---

## 1. Five-Second Check (Zero API Key Required)

Verify live Docker Hub repository visibility and pull counts (`hub.docker.com/u/unsiloed`), the exact HuggingFace `ChartParse-Bench` ground-truth point total (`77,929` points across 58 charts vs. `105,989` claimed), published model counts across `Unsiloed` and `UnsiloedAI` on HuggingFace (`0`), and live Trust Center DNS records (`trust.unsiloed.ai` NXDOMAIN):

```bash
python3 check_public_facts.py
```

Requires only Python 3 standard library (`urllib`, `json`, `socket`). Runs in under 5 seconds.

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

## 3. Inspecting Public Docker Images Directly

To inspect the verbatim files cited in the report directly from Docker Hub (assuming `hub.docker.com/u/unsiloed` remains public):

- `unsiloed/unsiloed-chart-agent:prod-8c43b3dac1075cbf90ca700d56fed64c995659ec`
  - `app/orchestrator/roles.py` (lines 21-30: `claude-sonnet-5-5-high` & `claude-opus-5-5-high-fast` via `cursor-agent`)
  - `app/batch.py` (lines 44-50: `LIMIT_MARKERS = ("usage limit", "ActionRequiredError", "Spend Limit")` and `macOS keychain` collision comment)
  - `app/service/api.py` (lines 5-7: `extract_charts_batch` in `core/src/utils/services/chart_extraction.rs`; lines 66-83: 40-minute timeout and shared-key `/health` decoupling)
  - `app/service/test_api.py` (lines 105-108: `"falls through to the real cursor-agent and spends actual money. That has happened twice"`)
- `unsiloed/unsiloed-ontology` (`dev-*` tags)
  - `app/src/ontology/models/catalogue.yaml` (line 9: `# The Azure OpenAI resource the parser's own GPT models run on.`)
- `unsiloed/excel-pipeline:prod-9b4a681f77549fe371fca6529d52beba29db5d13`
  - `app/planner_agent.py` (line 4: `# Mirrors gemini_segmentation.rs`)
  - `app/image_handler.py` (line 48: Gemini ` ```markdown ` prompt)
- `unsiloed/vgt:unified14-large-v1`
  - `app/object_detection/README.md` & `LICENSE.md` (upstream Alibaba Research ICCV 2023 Vision Grid Transformer)

---

## 4. Cryptographic Timestamp Verification (DigiCert RFC 3161)

Our December 28, 2026 live verification run (`run_20261228_084049Z`) is sealed with SHA-256 hashes in `proofs/SHA256SUMS.txt` and an independent DigiCert RFC 3161 Time-Stamp Protocol token in `proofs/SHA256SUMS.tsr` (`Dec 28 08:42:29 2026 GMT`).

Inspect the timestamp token locally with OpenSSL:

```bash
openssl ts -reply -in proofs/SHA256SUMS.tsr -text
```

---

## Repository Contents

| Path | Description |
| --- | --- |
| `check_public_facts.py` | 5-second zero-key public verifier (Docker Hub, HuggingFace, DNS) |
| `verify_unsiloed_live.py` | Standalone live REST API verifier (requires your own `UNSILOED_API_KEY`) |
| `inputs/01_chart_A01_public.png` | Public CC-BY-4.0 Chart `A01` from `Unsiloed/chart-parse-bench` (`8` series, `3,200` GT pts) |
| `inputs/02_synthetic_20pt_line.png` | Clean 2-series 20-point synthetic line chart control |
| `inputs/03_benign_quarterly_sales.xlsx` | Synthetic 2-sheet workbook with bar chart and embedded process diagram |
| `inputs/04_benign_report_page.pdf` | Synthetic 1-page business report PDF with table and embedded diagram |
| `proofs/FINGERPRINT_SUMMARY.json` | Machine-readable summary of our Dec 28, 2026 live run (`run_20261228_084049Z`) |
| `proofs/SHA256SUMS.txt` | SHA-256 hashes of all inputs and raw API responses |
| `proofs/SHA256SUMS.tsr` | DigiCert RFC 3161 cryptographic timestamp token (`Dec 28 08:42:29 2026 GMT`) |

Full forensic report: **[https://kalyxo.ai/research/unsiloed-ai](https://kalyxo.ai/research/unsiloed-ai)**
Raw Markdown edition: **[https://kalyxo.ai/research/unsiloed-ai.md](https://kalyxo.ai/research/unsiloed-ai.md)**

*Veritas nihil veretur nisi abscondi. Nunc non est.*
