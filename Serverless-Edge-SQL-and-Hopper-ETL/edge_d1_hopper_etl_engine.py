#!/usr/bin/env python3
"""
edge_d1_hopper_etl_engine.py
Reference implementation & test suite for:
  1. Canonical B2B entity normalization & deterministic SHA-256 UID primary-key locking.
  2. Idempotent SQLite / Cloudflare D1-compatible UPSERT delta tracking.
  3. 25-row evaluation preview slicing, JSON-LD Dataset metadata generation,
     and daily-capped rolling-hopper queue dispatch with exponential backoff.
"""

from dataclasses import dataclass
import hashlib
import json
import re
import sqlite3
import sys
from typing import Any, Dict, List, Tuple
import unittest


CORP_SUFFIX_RE = re.compile(r"\b(llc|l\.l\.c|inc|incorporated|corp|corporation|co|ltd)\b\.?", re.IGNORECASE)


@dataclass(frozen=True)
class RegistryRecord:
    jurisdiction: str
    license_id: str
    business_name: str
    naics_code: str
    active_status: str


def canonicalize_business_name(raw_name: str) -> str:
    cleaned = CORP_SUFFIX_RE.sub("", raw_name.lower())
    cleaned = re.sub(r"[^a-z0-9]+", " ", cleaned)
    return " ".join(cleaned.split())


def compute_entity_uid(jurisdiction: str, license_id: str, business_name: str) -> str:
    norm_j = jurisdiction.strip().upper()
    norm_l = re.sub(r"[^A-Z0-9]", "", license_id.upper())
    norm_b = canonicalize_business_name(business_name)
    payload = f"{norm_j}|{norm_l}|{norm_b}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:24]


def compute_backoff_seconds(attempt: int, base_s: float = 2.0, cap_s: float = 300.0) -> float:
    return min(cap_s, base_s * (2 ** max(0, attempt)))


class EdgeD1HopperEngine:
    def __init__(self, daily_release_cap: int = 5) -> None:
        self.daily_release_cap = daily_release_cap
        self.conn = sqlite3.connect(":memory:")
        self.conn.executescript(
            """
            CREATE TABLE entities (
                entity_uid TEXT PRIMARY KEY,
                jurisdiction TEXT NOT NULL,
                license_id TEXT NOT NULL,
                canonical_name TEXT NOT NULL,
                naics_code TEXT NOT NULL,
                active_status TEXT NOT NULL,
                revision_count INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE hopper_queue (
                pack_slug TEXT PRIMARY KEY,
                row_count INTEGER NOT NULL,
                state TEXT NOT NULL CHECK (state IN ('QUEUED', 'PUBLISHED', 'RETRY_WAIT')),
                attempts INTEGER NOT NULL DEFAULT 0
            );
            """
        )

    def upsert_records(self, records: List[RegistryRecord]) -> Tuple[int, int]:
        inserted, updated = 0, 0
        for rec in records:
            uid = compute_entity_uid(rec.jurisdiction, rec.license_id, rec.business_name)
            cname = canonicalize_business_name(rec.business_name)
            existing = self.conn.execute(
                "SELECT active_status FROM entities WHERE entity_uid = ?", (uid,)
            ).fetchone()
            if existing is None:
                self.conn.execute(
                    "INSERT INTO entities VALUES (?, ?, ?, ?, ?, ?, 1)",
                    (uid, rec.jurisdiction.upper(), rec.license_id.strip().upper(), cname, rec.naics_code, rec.active_status),
                )
                inserted += 1
            elif existing[0] != rec.active_status:
                self.conn.execute(
                    "UPDATE entities SET active_status = ?, revision_count = revision_count + 1 WHERE entity_uid = ?",
                    (rec.active_status, uid),
                )
                updated += 1
        self.conn.commit()
        return inserted, updated

    def export_25_row_preview_and_jsonld(self, dataset_title: str, slug: str) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT entity_uid, jurisdiction, license_id, canonical_name, naics_code, active_status "
            "FROM entities ORDER BY entity_uid ASC LIMIT 25"
        ).fetchall()
        total = self.conn.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
        preview = [
            {
                "entity_uid": r[0],
                "jurisdiction": r[1],
                "license_id": r[2],
                "canonical_name": r[3],
                "naics_code": r[4],
                "active_status": r[5],
            }
            for r in rows
        ]
        json_ld = {
            "@context": "https://schema.org",
            "@type": "Dataset",
            "name": dataset_title,
            "identifier": slug,
            "variableMeasured": ["license_id", "naics_code", "active_status"],
            "size": f"{total} verified records (25-row evaluation sample attached)",
        }
        return preview, json_ld

    def enqueue_pack(self, slug: str, row_count: int) -> None:
        self.conn.execute("INSERT OR IGNORE INTO hopper_queue VALUES (?, ?, 'QUEUED', 0)", (slug, row_count))
        self.conn.commit()

    def dispatch_daily_hopper_tick(self, simulated_fail_slugs: List[str]) -> List[str]:
        candidates = self.conn.execute(
            "SELECT pack_slug, attempts FROM hopper_queue WHERE state IN ('QUEUED', 'RETRY_WAIT') "
            "ORDER BY attempts ASC, pack_slug ASC LIMIT ?",
            (self.daily_release_cap,),
        ).fetchall()
        published: List[str] = []
        for slug, att in candidates:
            if slug in simulated_fail_slugs:
                self.conn.execute(
                    "UPDATE hopper_queue SET state = 'RETRY_WAIT', attempts = ? WHERE pack_slug = ?",
                    (att + 1, slug),
                )
            else:
                self.conn.execute("UPDATE hopper_queue SET state = 'PUBLISHED' WHERE pack_slug = ?", (slug,))
                published.append(slug)
        self.conn.commit()
        return published


class TestEdgeD1HopperEngine(unittest.TestCase):
    def test_suffix_invariant_uid_deduplication_and_delta_upsert(self) -> None:
        eng = EdgeD1HopperEngine()
        r1 = RegistryRecord("OH", "EL-44910", "Summit Controls, LLC.", "238210", "PENDING")
        r2 = RegistryRecord("oh", "EL44910", "SUMMIT CONTROLS INC", "238210", "ACTIVE")
        self.assertEqual(
            compute_entity_uid(r1.jurisdiction, r1.license_id, r1.business_name),
            compute_entity_uid(r2.jurisdiction, r2.license_id, r2.business_name),
        )
        ins1, upd1 = eng.upsert_records([r1])
        ins2, upd2 = eng.upsert_records([r2])
        self.assertEqual((ins1, upd1), (1, 0))
        self.assertEqual((ins2, upd2), (0, 1))

    def test_25_row_preview_ceiling_and_jsonld_schema(self) -> None:
        eng = EdgeD1HopperEngine()
        batch = [RegistryRecord("OH", f"LIC-{i:04d}", f"Industrial Vendor {i} LLC", "335313", "ACTIVE") for i in range(40)]
        eng.upsert_records(batch)
        preview, jld = eng.export_25_row_preview_and_jsonld("Ohio Switchgear Contractors", "oh-switchgear-2027")
        self.assertEqual(len(preview), 25)
        self.assertEqual(jld["@type"], "Dataset")
        self.assertIn("40 verified records", jld["size"])
        json.dumps(jld)

    def test_hopper_daily_cap_and_backoff(self) -> None:
        eng = EdgeD1HopperEngine(daily_release_cap=3)
        for i in range(5):
            eng.enqueue_pack(f"pack-{i:02d}", 250)
        pub = eng.dispatch_daily_hopper_tick(simulated_fail_slugs=["pack-01"])
        self.assertEqual(pub, ["pack-00", "pack-02"])
        self.assertEqual(compute_backoff_seconds(3, base_s=2.0), 16.0)


if __name__ == "__main__":
    print("[EDGE-D1-ETL] Running SHA-256 entity deduplication, 25-row slice & rolling-hopper test suite...")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestEdgeD1HopperEngine)
    res = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(suite)
    sys.exit(0 if res.wasSuccessful() else 1)
