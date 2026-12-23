#!/usr/bin/env python3
"""
ast_zmq_topology_auditor.py
Static Python AST & Markdown Specification Code-Fence Analyzer for:
  1. ZeroMQ / TCP IPC endpoint extraction (`bind` vs `connect`) & duplicate-bind collision detection.
  2. Unrouted / orphaned subscriber port detection across multi-daemon architectures.
  3. ISO C99 / MISRA 63-character significant identifier length enforcement.
"""

import ast
from dataclasses import dataclass
import re
import sys
from typing import Dict, List, Set, Tuple
import unittest


ENDPOINT_RE = re.compile(r"^(?:tcp|ipc|udp)://[^:]+:(\d{2,5})$")
FENCE_PY_RE = re.compile(r"(?:```+|~~~+)python\s*\n(.*?)(?:```+|~~~+)", re.DOTALL)
C99_MAX_IDENT_LEN = 63


@dataclass(frozen=True)
class SocketBinding:
    source_name: str
    lineno: int
    action: str      # "bind" or "connect"
    endpoint: str
    port: int


@dataclass
class TopologyAuditReport:
    bindings: List[SocketBinding]
    bind_collisions: List[str]
    orphan_connect_ports: List[int]
    oversized_identifiers: List[Tuple[str, str, int]]


class _ZmqAstVisitor(ast.NodeVisitor):
    def __init__(self, source_name: str) -> None:
        self.source_name = source_name
        self.bindings: List[SocketBinding] = []
        self.oversized: List[Tuple[str, str, int]] = []

    def _check_ident(self, name: str, lineno: int) -> None:
        if len(name) > C99_MAX_IDENT_LEN:
            self.oversized.append((self.source_name, name, len(name)))

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._check_ident(node.name, node.lineno)
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._check_ident(node.name, node.lineno)
        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign) -> None:
        for t in node.targets:
            if isinstance(t, ast.Name):
                self._check_ident(t.id, node.lineno)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        if isinstance(node.func, ast.Attribute) and node.func.attr in ("bind", "connect"):
            if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                ep = node.args[0].value.strip()
                m = ENDPOINT_RE.match(ep)
                if m:
                    self.bindings.append(
                        SocketBinding(self.source_name, node.lineno, node.func.attr, ep, int(m.group(1)))
                    )
        self.generic_visit(node)


def extract_python_blocks_from_markdown(md_text: str) -> List[str]:
    return [m.group(1) for m in FENCE_PY_RE.finditer(md_text)]


def audit_sources(sources: Dict[str, str]) -> TopologyAuditReport:
    all_bindings: List[SocketBinding] = []
    all_oversized: List[Tuple[str, str, int]] = []

    for src_name, raw_text in sorted(sources.items()):
        snippets = (
            extract_python_blocks_from_markdown(raw_text)
            if src_name.lower().endswith(".md")
            else [raw_text]
        )
        for idx, code in enumerate(snippets):
            tag = f"{src_name}#block{idx + 1}" if src_name.lower().endswith(".md") else src_name
            tree = ast.parse(code, filename=tag)
            visitor = _ZmqAstVisitor(tag)
            visitor.visit(tree)
            all_bindings.extend(visitor.bindings)
            all_oversized.extend(visitor.oversized)

    bind_by_port: Dict[int, List[str]] = {}
    connected_ports: Set[int] = set()
    for b in all_bindings:
        if b.action == "bind":
            bind_by_port.setdefault(b.port, []).append(f"{b.source_name}:L{b.lineno}")
        else:
            connected_ports.add(b.port)

    collisions = [
        f"Port :{port} bound by multiple producers: {', '.join(owners)}"
        for port, owners in sorted(bind_by_port.items())
        if len(owners) > 1
    ]
    orphans = sorted(p for p in connected_ports if p not in bind_by_port)
    return TopologyAuditReport(all_bindings, collisions, orphans, all_oversized)


class TestAstZmqTopologyAuditor(unittest.TestCase):
    def test_clean_topology_passes(self) -> None:
        sources = {
            "daq_publisher.py": "import zmq\nsock = zmq.Context().socket(zmq.PUB)\nsock.bind('tcp://127.0.0.1:5501')\n",
            "ICD_Spec.md": "# Spec\n```python\nsub = ctx.socket(zmq.SUB)\nsub.connect('tcp://127.0.0.1:5501')\n```\n",
        }
        rep = audit_sources(sources)
        self.assertEqual(len(rep.bindings), 2)
        self.assertEqual(rep.bind_collisions, [])
        self.assertEqual(rep.orphan_connect_ports, [])
        self.assertEqual(rep.oversized_identifiers, [])

    def test_duplicate_bind_collision_caught(self) -> None:
        sources = {
            "node_a.py": "s.bind('tcp://127.0.0.1:5005')\n",
            "node_b.py": "s.bind('tcp://127.0.0.1:5005')\n",
        }
        rep = audit_sources(sources)
        self.assertEqual(len(rep.bind_collisions), 1)
        self.assertIn(":5005", rep.bind_collisions[0])

    def test_orphan_subscriber_port_caught(self) -> None:
        sources = {
            "node_a.py": "s.bind('tcp://127.0.0.1:5005')\n",
            "consumer.py": "s.connect('tcp://127.0.0.1:6504')\n",
        }
        rep = audit_sources(sources)
        self.assertEqual(rep.orphan_connect_ports, [6504])

    def test_c99_63_char_identifier_violation_caught(self) -> None:
        long_name = "telemetry_ring_buffer_bipartite_window_synchronization_guardian_v2"
        self.assertGreater(len(long_name), 63)
        rep = audit_sources({"bad_ident.py": f"def {long_name}():\n    return 1\n"})
        self.assertEqual(len(rep.oversized_identifiers), 1)


if __name__ == "__main__":
    print("[AST-TOPOLOGY] Running ZeroMQ IPC port-collision & C99 63-char identifier audit suite...")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestAstZmqTopologyAuditor)
    res = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(suite)
    sys.exit(0 if res.wasSuccessful() else 1)
