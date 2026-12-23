# Serverless Edge SQL Entity Deduplication & Rate-Limited Hopper Syndication Engine

**Target Roles:** Data Operations / ETL Specialist, Backend & Cloud Edge Technician, Technical Operations Analyst  
**Atlas Traceability:** [Engineering_Competency_Atlas_2027.md](../Engineering_Competency_Atlas_2027.md) — **Section 10** (*Cloudflare D1 Edge SQL, SHA-256 Entity UID Locking, Rolling Hopper Queues, JSON-LD Schema Governance*).

---

## 1. Production Architecture (`summitb2bdata.com` / Edge D1 Pipeline)
Public multi-vertical B2B registry harvesters ingest noisy, overlapping state/municipal records while downstream API endpoints ([summitb2bdata.com](https://summitb2bdata.com)) must serve clean, deduplicated delta feeds and `25-row` evaluation previews without tripping upstream rate limits.

`edge_d1_hopper_etl_engine.py` implements the three core data-engineering primitives powering this pipeline in pure Python + `SQLite`:
1. **Canonical Entity Normalization & Deterministic `SHA-256` Primary-Key Locking:** Strips corporate punctuation/suffix variance (`LLC`, `INC`, `CORP`) and hashes `(jurisdiction, license_number, canonical_name)` into an immutable 24-hex `entity_uid` so recurring nightly scrapes perform idempotent `UPSERT` delta updates rather than duplicating rows.
2. **Hard `25-Row` Evaluation Preview vs. Full Production Partitioning:** Generates public schema-verified `25-row` preview slices alongside `JSON-LD` (`schema.org/Dataset`) catalog metadata while keeping full production tables isolated.
3. **Rate-Limited Rolling-Hopper Dispatch Queue:** Enforces daily syndication caps and deterministic exponential backoff (`base * 2^attempt`) so batch publishing daemons remain resilient across transient HTTP `429`/`503` upstream faults.

~~~mermaid
flowchart LR
    RAW["Multi-Source Registry Scrape (Raw JSON / CSV)"] --> UID["Canonical Name Normalizer + SHA-256 UID Lock"]
    UID --> D1[("SQLite / Cloudflare D1 Ledger (Idempotent UPSERT)")]
    D1 --> PREV["25-Row Evaluation Slice + JSON-LD Dataset Schema"]
    D1 --> HOP["Rolling-Hopper Release Queue (Daily Cap + 2^n Backoff)"]
~~~

---

## 2. Run the Edge ETL & Rolling-Hopper Verification Suite
~~~bash
python3 edge_d1_hopper_etl_engine.py
~~~
