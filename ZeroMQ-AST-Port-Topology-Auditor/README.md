# Static Python AST & Markdown ZeroMQ IPC Port-Topology Auditor

**Target Roles:** Embedded / OT Software Technician, Test Automation Specialist, Distributed Systems & DevOps Analyst  
**Atlas Traceability:** [Engineering_Competency_Atlas_2027.md](../Engineering_Competency_Atlas_2027.md) — **Section 3** (*ZeroMQ Asynchronous Pub/Sub Governance*), **Section 9** (*Port-Map Collision Prevention & C99/MISRA 63-Char Identifier Hygiene*), and **Section 10** (*AST Cross-Indexing*).

---

## 1. Engineering Problem: Silent Socket Collisions & Spec-to-Code Drift
In multi-process Linux telemetry architectures (`15+` local daemons communicating over `tcp://127.0.0.1:<port>`), two failure modes routinely break integration tests:
1. **Duplicate `bind()` Port Collisions & Orphaned Subscribers:** One microservice binds a port already claimed by another daemon, or a `SUB` socket listens to a port no `PUB` node ever binds.
2. **Cross-Language Identifier Truncation (`> 63` Characters):** Verbose symbol names exported across Python, C99/CUDA headers, and PLC tag tables violate the `ISO C99` `63-character` significant initial character limit.

Derived from my offline vault static-analysis tooling, `ast_zmq_topology_auditor.py` walks both **standalone `.py` modules (via Python's `ast` tree)** and **fenced Python blocks embedded inside `.md` ICD specifications** to build a complete IPC port-allocation ledger and block topology errors in CI prior to deployment.

~~~mermaid
flowchart LR
    PY["Standalone Python Daemons (.py)"] --> AST["Python ast.NodeVisitor (Socket + Identifier Scanner)"]
    MD["Markdown ICD Specs (Fenced Code Blocks)"] --> AST
    AST --> REG["Canonical Port-Map & Symbol Ledger"]
    REG --> C1{"Duplicate tcp:// BIND Collision?"}
    REG --> C2{"Orphaned SUB Without PUB?"}
    REG --> C3{"Symbol Exceeds 63-Char C99 Limit?"}
    C1 & C2 & C3 -->|0 Violations| PASS["CI Topology Gate PASS"]
~~~

---

## 2. Run the Automated AST Topology Self-Test Suite
~~~bash
python3 ast_zmq_topology_auditor.py
~~~
