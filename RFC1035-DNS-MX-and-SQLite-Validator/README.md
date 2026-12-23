# Zero-Dependency RFC 1035 Binary UDP DNS-MX & SQLite WAL Hygiene Engine

**Target Roles:** OT / Network Systems Analyst, Test Automation Technician, IT / Cybersecurity & Data Operations Specialist  
**Atlas Traceability:** [Engineering_Competency_Atlas_2027.md](../Engineering_Competency_Atlas_2027.md) — **Section 10** (*SQLite WAL / Cloudflare D1 SQL Pipelines, Schema Constraints*) & **Section 11** (*Binary Wire-Protocol Parsing, Packet Security, Decompression-Loop Defense*).

---

## 1. Engineering Problem: Wire-Level Mail-Exchanger Verification Without SaaS Dependencies
In automated B2B entity pipelines ([summitb2bdata.com](https://summitb2bdata.com)), syntax-only regex checks pass dead domains (`NXDOMAIN`) and parked corporate domains publishing **RFC 7505 "Null MX" (`0 .`)** records, while third-party verification APIs add per-record latency and external dependencies.

This module implements a **pure-Python standard-library RFC 1035 UDP DNS client and WAL-mode SQLite caching engine** (`0` third-party packages):

1. **Bitwise RFC 1035 Header & QNAME Packing (`struct.pack(">HHHHHH", ...)`):** Serializes big-endian 12-byte DNS headers (`RD=1`), length-prefixed ASCII/IDNA labels (`<= 63` octets/label, `<= 253` octets total), and `QTYPE=15` (`MX`) / `QCLASS=1` (`IN`) questions directly onto raw `AF_INET` `SOCK_DGRAM` sockets.
2. **RFC 1035 Sec. 4.1.4 Pointer-Compression Decoder with Loop Defense:** Recursively resolves `0xC0` (`11xxxxxx`) 14-bit message-compression offsets while tracking visited byte offsets and enforcing a strict `16`-hop ceiling—blocking malformed circular-pointer decompression bombs.
3. **RFC 7505 Null-MX & RCODE Classification + `O(U)` SQLite WAL Deduplication:** Distinguishes active prioritized MX hosts (`VALID_MX_ACTIVE`) from `RFC 7505` Null-MX (`0 .`), `RCODE=3` (`NXDOMAIN`), and A-only non-mail hosts (`REJECT_NO_MX_RECORD`), caching domain results inside a `WAL`-mode SQLite ledger with foreign-key and `CHECK` constraints.

~~~mermaid
flowchart LR
    BATCH["Raw Contact Batch (SQLite / CSV Ingress)"] --> NORM["RFC 5322 Syntax + IDNA Label Bounds Check"]
    NORM --> CACHE{"Domain Cached in SQLite WAL Ledger?"}
    CACHE -->|Hit| LEDGER["Commit Contact Disposition (0 Extra UDP Packets)"]
    CACHE -->|Miss| UDP["Pack 12-Byte RFC 1035 Header + QTYPE=15 UDP Query"]
    UDP --> PARSE["0xC0 Pointer Decompressor (16-Hop Loop Guard)"]
    PARSE --> CLASS["Classify Active MX vs RFC 7505 Null-MX vs NXDOMAIN"]
    CLASS --> LEDGER
~~~

---

## 2. Run the Offline Loopback UDP & SQLite WAL Verification Suite
~~~bash
python3 rfc1035_mx_sqlite_validator.py
~~~
