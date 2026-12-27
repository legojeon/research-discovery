"""Deterministic offline checks. All successful evidence below is synthetic."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/research-discovery/scripts"
sys.path.insert(0, str(SCRIPTS))
import discovery
import evidence


def cli(*args):
    return subprocess.check_output([sys.executable, "-B", SCRIPTS / "discovery.py", *args],
                                   text=True).strip()


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = discovery.start(Path(work.name), 3)
        self.path = self.root / "evidence.json"
        self.data = json.loads(self.path.read_text())
        self.rows = self.data["candidates"]
        self.text = self.root / "paper.txt"
        self.text.write_text("A synthetic sensor paper\n\fFig. 3. Motion ceases under occlusion.")
        self.paper = dict(id="2401.00001v1", title="A synthetic sensor paper",
                          access="full_text", decisive=True, locator="Fig. 3", text="paper.txt",
                          excerpt="Motion ceases under occlusion.", claim="Motion can be obscured.",
                          registry=dict(status="verified", checked="2025-01-01",
                                        identifier="2401.00001v1", title="A synthetic sensor paper",
                                        source="https://export.arxiv.org/api/query?id_list=2401.00001v1",
                                        text_digest=hashlib.sha256(self.text.read_bytes()).hexdigest()))

    def test_independent_runs(self):
        other = Path(cli("start", "--work", self.root.parent, "--count", "1"))
        self.assertNotEqual(self.root, other)
        self.assertEqual({p.name for p in other.iterdir()}, {"survey", "c01", "evidence.json"})
        self.assertEqual([p.name for p in (other / "c01").iterdir()], ["scoop"])
        self.assertEqual(len(self.rows), 3)
        with self.assertRaises(ValueError):
            discovery.start(self.root.parent, 0)

    def test_evidence_only(self):
        self.assertEqual(set(self.rows[0]), {"id", "title", "question", "mechanism", "spark",
                         "scoop", "search", "papers", "overlap", "delta", "venue_context"})
        for name in ["backtest.py", "compare.py", "../references/decision.md", "../references/benchmark.md"]:
            self.assertFalse((SCRIPTS / name).exists())
        for script, option in [("discovery.py", "rank"), ("install_models.py", "--benchmark")]:
            proc = subprocess.run([sys.executable, "-B", SCRIPTS / script, option],
                                  text=True, capture_output=True)
            self.assertEqual(proc.returncode, 2)
            self.assertIn(option, proc.stderr)

    def test_report_is_read_only_and_preserves_order(self):
        a, b, c = self.rows
        a.update(title="Zebra", priority=3, verdict="Park")
        b.update(title="Alpha", priority=1, venue_context="MobiSys", delta="새로운 차이",
                 papers=[self.paper], scoop="완료", spark="완료")
        b["search"]["status"] = "found"
        c.update(title="C | D")
        self.path.write_text(json.dumps(self.data))
        original = self.path.read_bytes()
        report = cli("report", self.path)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertLess(report.index("Zebra"), report.index("Alpha"))
        self.assertLess(report.index("Alpha"), report.index(r"C \| D"))
        for term in ("Fig. 3", "2401.00001v1", "MobiSys", "새로운 차이"):
            self.assertIn(term, report)
        self.assertNotIn("Park", report)
        self.assertEqual(report.count("근거 확인 필요"), 2)

    def test_missing_coverage(self):
        for row, status in zip(self.rows, ["failed", "no_hits", "partial"]):
            row["search"].update(status=status, limitations="source offline")
        self.path.write_text(json.dumps(self.data))
        report = discovery.report(self.path)
        for term in ["조회 실패", "검색 결과 없음", "일부만 조회", "source offline"]:
            self.assertIn(term, report)
        self.assertEqual(report.count("자료가 부족"), 3)

    def test_reject_invalid_format_and_status(self):
        for key, value in [("schema", 2), ("candidates", [])]:
            self.path.write_text(json.dumps(dict(self.data, **{key:value})))
            with self.assertRaises(ValueError):
                discovery.report(self.path)
        self.rows[0]["search"]["status"] = "typo"
        self.path.write_text(json.dumps(self.data))
        with self.assertRaises(ValueError):
            discovery.report(self.path)

    def test_duplicate_and_abstract(self):
        self.assertFalse(evidence.issues([self.paper], self.root))
        self.assertIn("unverified or duplicate citation", evidence.issues([self.paper]*2, self.root))
        abstract = dict(self.paper, access="abstract", decisive=False)
        self.assertIn("no decisive comparison", evidence.issues([abstract], self.root))

    def test_invalid_evidence_and_path_escape(self):
        for k, v in [("id", "https://example.invalid/xyz"), ("registry", {}),
                     ("locator", "Fig. 5"), ("text", "../other.txt"), ("access", "abstract"),
                     ("excerpt", "An invented sentence."), ("decisive", False)]:
            self.assertTrue(evidence.issues([dict(self.paper, **{k:v})], self.root), k)
        self.assertTrue(evidence.anchor(dict(self.paper, locator="PDF page 2"), self.root))
        self.assertFalse(evidence.anchor(dict(self.paper, locator="PDF page 1"), self.root))
        self.text.write_text(self.text.read_text() + " altered extraction")
        self.assertIn("missing or changed full-text support", evidence.issues([self.paper], self.root))


class RegistryTests(unittest.TestCase):
    def test_crossref_title_and_id(self):
        raw = json.dumps(dict(message=dict(DOI="10.1234/Example", title=["A useful test"])))
        self.assertEqual(evidence.verify("https://doi.org/10.1234/example", "A Useful Test!", lambda u:raw)["status"],"verified")
        self.assertEqual(evidence.verify("10.1234/example", "Wrong title", lambda u:raw)["status"],"mismatch")
        self.assertEqual(evidence.verify("10.1234/different", "A useful test", lambda u:raw)["status"],"mismatch")

    def test_arxiv_version_pinning(self):
        feed = "<feed><entry><id>https://arxiv.org/abs/2311.00001v2</id><title>One study</title></entry></feed>"
        for query, expected in [("2311.00001", "verified"), ("2311.00001v1", "mismatch")]:
            self.assertEqual(evidence.verify(query, "One study", lambda u:feed)["status"], expected)
        self.assertEqual(evidence.verify("2311.00001", "One study", lambda u:"<feed/>")["status"],"not_found")

    def test_invalid_target_never_fetched(self):
        for query in ["https://example.invalid/xyz","http://localhost/", "https://doi.org.evil/10.1234/a"]:
            self.assertEqual(evidence.verify(query, "One study", self.fail)["status"],"invalid")

    def test_connectivity_is_not_absence(self):
        with patch("evidence.fetch", side_effect=TimeoutError) as http:
            self.assertEqual(evidence.verify("10.1234/ex", "One study", http)["status"],"unavailable")
