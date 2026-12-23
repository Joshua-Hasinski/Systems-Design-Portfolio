#!/usr/bin/env python3
"""
rfc1035_mx_sqlite_validator.py
Zero-Dependency RFC 1035 Binary UDP DNS-MX Wire-Protocol Client & SQLite WAL Hygiene Engine.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
import re
import socket
import sqlite3
import struct
import sys
import threading
from typing import Dict, List, Optional, Tuple
import unittest


QTYPE_MX = 15
QCLASS_IN = 1

EMAIL_SYNTAX_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$")


@dataclass(frozen=True)
class MxRecord:
    preference: int
    exchange: str


@dataclass(frozen=True)
class DomainAuditResult:
    domain: str
    disposition: str
    rcode: int
    primary_mx: str
    primary_pref: int
    mx_count: int


def normalize_and_validate_domain(raw_domain: str) -> Optional[str]:
    cleaned = raw_domain.strip().rstrip(".").lower()
    if not cleaned:
        return None
    try:
        ascii_dom = cleaned.encode("idna").decode("ascii")
    except UnicodeError:
        return None
    if len(ascii_dom) > 253 or "." not in ascii_dom:
        return None
    for lbl in ascii_dom.split("."):
        if not (1 <= len(lbl) <= 63):
            return None
        if lbl.startswith("-") or lbl.endswith("-") or not re.match(r"^[a-z0-9-]+$", lbl):
            return None
    return ascii_dom


def encode_qname(domain: str) -> bytes:
    buf = bytearray()
    for label in domain.split("."):
        raw = label.encode("ascii")
        if len(raw) > 63:
            raise ValueError(f"DNS label exceeds 63 octets: {label}")
        buf.append(len(raw))
        buf.extend(raw)
    buf.append(0)
    return bytes(buf)


def build_rfc1035_mx_query(domain: str, tx_id: int) -> bytes:
    header = struct.pack(">HHHHHH", tx_id & 0xFFFF, 0x0100, 1, 0, 0, 0)
    question = encode_qname(domain) + struct.pack(">HH", QTYPE_MX, QCLASS_IN)
    return header + question


def decode_dns_name(packet: bytes, offset: int, max_jumps: int = 16) -> Tuple[str, int]:
    labels: List[str] = []
    cur = offset
    next_offset: Optional[int] = None
    jumps = 0
    visited_offsets = set()

    while True:
        if cur >= len(packet):
            raise ValueError("Truncated DNS packet inside domain name")
        length = packet[cur]
        if length == 0:
            cur += 1
            break
        if (length & 0xC0) == 0xC0:
            if cur + 1 >= len(packet):
                raise ValueError("Truncated DNS compression pointer")
            ptr = ((length & 0x3F) << 8) | packet[cur + 1]
            if ptr in visited_offsets or jumps >= max_jumps:
                raise ValueError("Circular or excessive DNS compression pointer detected")
            visited_offsets.add(ptr)
            if next_offset is None:
                next_offset = cur + 2
            cur = ptr
            jumps += 1
        elif (length & 0xC0) == 0x00:
            cur += 1
            if cur + length > len(packet):
                raise ValueError("Truncated DNS label payload")
            labels.append(packet[cur:cur + length].decode("ascii", errors="replace").lower())
            cur += length
        else:
            raise ValueError(f"Reserved DNS label flag bits: 0x{length:02X}")

    return ".".join(labels), (next_offset if next_offset is not None else cur)


def parse_rfc1035_mx_response(packet: bytes, expected_tx_id: int, domain: str) -> DomainAuditResult:
    if len(packet) < 12:
        raise ValueError("DNS packet shorter than 12-byte RFC 1035 header")

    tx_id, flags, qdcount, ancount, _nscount, _arcount = struct.unpack(">HHHHHH", packet[:12])
    if tx_id != (expected_tx_id & 0xFFFF):
        raise ValueError(f"DNS TXID mismatch: expected 0x{expected_tx_id:04X}, got 0x{tx_id:04X}")
    if not (flags & 0x8000):
        raise ValueError("DNS QR bit is 0 (query packet received instead of response)")

    rcode = flags & 0x000F
    if rcode == 3:
        return DomainAuditResult(domain, "REJECT_NXDOMAIN", rcode, "", -1, 0)
    if rcode != 0:
        return DomainAuditResult(domain, f"RETRY_DNS_RCODE_{rcode}", rcode, "", -1, 0)

    offset = 12
    for _ in range(qdcount):
        _, offset = decode_dns_name(packet, offset)
        if offset + 4 > len(packet):
            raise ValueError("Truncated DNS question section")
        offset += 4

    mx_records: List[MxRecord] = []
    for _ in range(ancount):
        _, offset = decode_dns_name(packet, offset)
        if offset + 10 > len(packet):
            raise ValueError("Truncated DNS resource record header")
        rtype, rclass, _ttl, rdlength = struct.unpack(">HHIH", packet[offset:offset + 10])
        offset += 10
        rdata_end = offset + rdlength
        if rdata_end > len(packet):
            raise ValueError("Truncated DNS RDATA payload")

        if rtype == QTYPE_MX and rclass == QCLASS_IN:
            if rdlength < 3:
                raise ValueError("Invalid MX RDATA length (<3 octets)")
            pref = struct.unpack(">H", packet[offset:offset + 2])[0]
            exch, _ = decode_dns_name(packet, offset + 2)
            mx_records.append(MxRecord(pref, exch))
        offset = rdata_end

    if not mx_records:
        return DomainAuditResult(domain, "REJECT_NO_MX_RECORD", rcode, "", -1, 0)

    if any(r.exchange == "" for r in mx_records):
        return DomainAuditResult(domain, "REJECT_RFC7505_NULL_MX", rcode, ".", 0, 0)

    mx_records.sort(key=lambda r: (r.preference, r.exchange))
    best = mx_records[0]
    return DomainAuditResult(domain, "VALID_MX_ACTIVE", rcode, best.exchange, best.preference, len(mx_records))


def query_udp_mx(domain: str, server_host: str, server_port: int = 53, timeout_s: float = 2.0, tx_id: int = 0x4A48) -> DomainAuditResult:
    norm = normalize_and_validate_domain(domain)
    if norm is None:
        return DomainAuditResult(domain, "REJECT_SYNTAX_INVALID", -1, "", -1, 0)
    payload = build_rfc1035_mx_query(norm, tx_id)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(timeout_s)
        sock.sendto(payload, (server_host, server_port))
        resp, _ = sock.recvfrom(4096)
    return parse_rfc1035_mx_response(resp, tx_id, norm)


class SqliteEntityHygieneVault:
    def __init__(self, db_path: str = ":memory:") -> None:
        self.conn = sqlite3.connect(db_path)
        self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.execute("PRAGMA foreign_keys=ON;")
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS domain_mx_cache (
                domain TEXT PRIMARY KEY,
                disposition TEXT NOT NULL CHECK (
                    disposition IN (
                        'VALID_MX_ACTIVE',
                        'REJECT_RFC7505_NULL_MX',
                        'REJECT_NXDOMAIN',
                        'REJECT_NO_MX_RECORD',
                        'REJECT_SYNTAX_INVALID'
                    ) OR disposition LIKE 'RETRY_DNS_RCODE_%'
                ),
                rcode INTEGER NOT NULL,
                primary_mx TEXT NOT NULL,
                primary_pref INTEGER NOT NULL,
                mx_count INTEGER NOT NULL,
                audited_utc TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS contact_hygiene_ledger (
                email TEXT PRIMARY KEY,
                domain TEXT NOT NULL,
                contact_status TEXT NOT NULL,
                FOREIGN KEY (domain) REFERENCES domain_mx_cache(domain)
            );
            """
        )
        self.dns_queries_issued = 0

    def audit_email_batch(self, emails: List[str], dns_host: str, dns_port: int) -> Dict[str, str]:
        cache: Dict[str, DomainAuditResult] = {}
        outcomes: Dict[str, str] = {}
        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        for raw_email in emails:
            addr = raw_email.strip().lower()
            if not EMAIL_SYNTAX_RE.match(addr):
                outcomes[addr] = "REJECT_EMAIL_SYNTAX"
                continue
            dom = addr.split("@", 1)[1]
            if dom not in cache:
                res = query_udp_mx(dom, dns_host, dns_port, tx_id=0x2700 + self.dns_queries_issued)
                self.dns_queries_issued += 1
                cache[dom] = res
                self.conn.execute(
                    "INSERT OR REPLACE INTO domain_mx_cache VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (res.domain, res.disposition, res.rcode, res.primary_mx, res.primary_pref, res.mx_count, now_str),
                )
            dom_res = cache[dom]
            self.conn.execute(
                "INSERT OR REPLACE INTO contact_hygiene_ledger VALUES (?, ?, ?)",
                (addr, dom_res.domain, dom_res.disposition),
            )
            outcomes[addr] = dom_res.disposition

        self.conn.commit()
        return outcomes


class _MockRfc1035UdpServer:
    def __init__(self) -> None:
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.port = self.sock.getsockname()[1]
        self._stop = False
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self.thread.start()

    def _serve(self) -> None:
        self.sock.settimeout(0.04)
        while not self._stop:
            try:
                data, addr = self.sock.recvfrom(2048)
            except socket.timeout:
                continue
            except OSError:
                break
            if len(data) < 12:
                continue
            tx_id = struct.unpack(">H", data[:2])[0]
            qname, q_end = decode_dns_name(data, 12)
            question_slice = data[12:q_end + 4]

            if qname == "automation-mfg.example":
                hdr = struct.pack(">HHHHHH", tx_id, 0x8180, 1, 2, 0, 0)
                rdata1 = struct.pack(">H", 20) + b"\x03mx2\xc0\x0c"
                rr1 = b"\xc0\x0c" + struct.pack(">HHIH", QTYPE_MX, QCLASS_IN, 300, len(rdata1)) + rdata1
                rdata2 = struct.pack(">H", 10) + b"\x03mx1\xc0\x0c"
                rr2 = b"\xc0\x0c" + struct.pack(">HHIH", QTYPE_MX, QCLASS_IN, 300, len(rdata2)) + rdata2
                self.sock.sendto(hdr + question_slice + rr1 + rr2, addr)
            elif qname == "parked-nullmx.example":
                hdr = struct.pack(">HHHHHH", tx_id, 0x8180, 1, 1, 0, 0)
                rdata = struct.pack(">H", 0) + b"\x00"
                rr = b"\xc0\x0c" + struct.pack(">HHIH", QTYPE_MX, QCLASS_IN, 300, len(rdata)) + rdata
                self.sock.sendto(hdr + question_slice + rr, addr)
            elif qname == "dead-zone.invalid":
                hdr = struct.pack(">HHHHHH", tx_id, 0x8183, 1, 0, 0, 0)
                self.sock.sendto(hdr + question_slice, addr)
            else:
                hdr = struct.pack(">HHHHHH", tx_id, 0x8180, 1, 0, 0, 0)
                self.sock.sendto(hdr + question_slice, addr)

    def close(self) -> None:
        self._stop = True
        self.sock.close()
        self.thread.join(timeout=0.5)


class TestRfc1035MxValidatorSuite(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = _MockRfc1035UdpServer()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.close()

    def test_compressed_multi_mx_priority_selection(self) -> None:
        res = query_udp_mx("automation-mfg.example", "127.0.0.1", self.server.port)
        self.assertEqual(res.disposition, "VALID_MX_ACTIVE")
        self.assertEqual(res.primary_pref, 10)
        self.assertEqual(res.primary_mx, "mx1.automation-mfg.example")
        self.assertEqual(res.mx_count, 2)

    def test_rfc7505_null_mx_quarantined(self) -> None:
        res = query_udp_mx("parked-nullmx.example", "127.0.0.1", self.server.port)
        self.assertEqual(res.disposition, "REJECT_RFC7505_NULL_MX")
        self.assertEqual(res.primary_mx, ".")

    def test_nxdomain_and_no_mx_classified(self) -> None:
        nx = query_udp_mx("dead-zone.invalid", "127.0.0.1", self.server.port)
        self.assertEqual(nx.disposition, "REJECT_NXDOMAIN")
        nomx = query_udp_mx("web-only.example", "127.0.0.1", self.server.port)
        self.assertEqual(nomx.disposition, "REJECT_NO_MX_RECORD")

    def test_circular_pointer_compression_bomb_blocked(self) -> None:
        malicious_pkt = struct.pack(">HHHHHH", 0x1234, 0x8180, 1, 0, 0, 0) + b"\xc0\x0c\x00\x0f\x00\x01"
        with self.assertRaises(ValueError):
            parse_rfc1035_mx_response(malicious_pkt, 0x1234, "evil.example")

    def test_sqlite_wal_domain_deduplication(self) -> None:
        vault = SqliteEntityHygieneVault(":memory:")
        batch = [
            "qa.lead@automation-mfg.example",
            "controls.mgr@automation-mfg.example",
            "ops@automation-mfg.example",
            "info@parked-nullmx.example",
            "ghost@dead-zone.invalid",
            "malformed@@bad..syntax",
        ]
        outcomes = vault.audit_email_batch(batch, "127.0.0.1", self.server.port)
        self.assertEqual(vault.dns_queries_issued, 3)
        self.assertEqual(outcomes["qa.lead@automation-mfg.example"], "VALID_MX_ACTIVE")
        self.assertEqual(outcomes["info@parked-nullmx.example"], "REJECT_RFC7505_NULL_MX")
        self.assertEqual(outcomes["ghost@dead-zone.invalid"], "REJECT_NXDOMAIN")
        self.assertEqual(outcomes["malformed@@bad..syntax"], "REJECT_EMAIL_SYNTAX")


if __name__ == "__main__":
    print("[RFC1035-AUDIT] Running binary UDP DNS-MX & SQLite WAL verification suite...")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestRfc1035MxValidatorSuite)
    res = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(suite)
    sys.exit(0 if res.wasSuccessful() else 1)
