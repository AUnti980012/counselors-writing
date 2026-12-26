"""用虚构的班会记录验证保存、审校、查档和迁移。"""
import gzip
import json
import tempfile
import unittest
from pathlib import Path

from core import db
from core.audit import _anchors, build_audit_grounding, _apply_factual_gate
from core.cache import CacheManager
from core.draft_import import save_text
from core.output import render_draft
from core.repo import Repository
from core.schema import CaseRecord, ChunkRecord, SourceRecord
from database_check import portable_view
from library_transfer import export_library, restore_library


class CounselorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = self.root / "data"
        conn = db.connect(self.data / "index.db")
        self.addCleanup(conn.close)
        db.init_db(conn)
        self.repo = Repository(conn, self.data / "knowledge",
                               case_mirror_path=self.data / "case_library/cases.mirror.jsonl")

    def test_five_revisions_and_repetition(self):
        ids = set()
        for i in range(6):
            text = f"# 提醒\n\n改到第{i}版。"
            saved = save_text(self.repo, text)
            key = saved["draft_id"]
            self.assertEqual(Path(saved["file"]).read_text(encoding="utf-8").strip(), text)
            ids.add(key)
            self.assertTrue(save_text(self.repo, text)["reused"])
            self.assertEqual(render_draft(self.repo.get_draft(key)).strip(), text)
        self.assertEqual(len(ids), 6)

    def test_draft_keeps_sensitive_material_out(self):
        with self.assertRaises(ValueError):
            save_text(self.repo, "# 咨询\n学号2026123401，demo@example.invalid")
        self.assertFalse((self.data / "knowledge/articles").exists())

    def test_unrelated_source_cannot_approve_statistics(self):
        self.repo.save_source(SourceRecord(source_id="src-test", url="https://example.org/test", status="success"))
        self.repo.save_chunk(ChunkRecord(chunk_id="chk-one", document_id="doc-one",
                                        source_id="src-test", sequence=0, text="班会讨论提前一天提醒。"))
        for text in ("90%的同学", "5000元", "周五17:30"):
            draft = save_text(self.repo, "# 新生\n" + text, sources=["src-test"])
            grounding = build_audit_grounding(self.repo, self.repo.get_draft(draft["draft_id"]))
            issues = [{"check":"factual", "verdict":"pass"}]
            self.assertEqual(_apply_factual_gate(issues, grounding)[0]["verdict"], "fail")

    def test_numbers_and_days_normalized(self):
        self.assertEqual(_anchors("星期五 17：30，90％，500 元"), _anchors("周五17:30，90%，500元"))
        self.assertNotIn("90%", _anchors("190%"))

    def test_seed_search_fresh_database(self):
        for name in ("人民日报", "光明日报", "中国青年报"):
            self.assertEqual(self.repo.search_styles(name)[0]["origin"], "seed")

    def test_case_ranking_and_dedup(self):
        for cid,title in (("case-1","选课班会"), ("case-2","选课")):
            self.repo.save_case(CaseRecord(case_id=cid, title=title, background="选课系统"))
        self.repo.save_case(CaseRecord(case_id="case-2", title="选课", background="选课系统"))
        self.assertEqual(self.repo.search_cases("选课")[0]["case_id"],"case-2")
        self.assertEqual(len(self.repo.case_mirror_path.read_text(encoding="utf-8").splitlines()), 2)

    def test_account_transfer_without_cache_or_overwrite(self):
        key = save_text(self.repo, "# 班会\n还书")["draft_id"]
        (self.data / "cache").mkdir()
        target = self.root / "file.zip"
        export_library(target, self.data)
        other = self.root / "moved"
        restore_library(target, other)
        self.assertTrue((other / "knowledge/articles" / (key+".json")).is_file())
        self.assertFalse((other / "cache").exists())
        with self.assertRaises(FileExistsError):
            restore_library(target, other)

    def test_cache_trim_preserves_recent_cache(self):
        cache = CacheManager(self.root / "cache")
        for key in ("old", "new"):
            cache.put("tasks", "analysis:"+key, b"a"*700000)
        self.assertEqual(cache.trim(1)["deleted"], 1)
        self.assertEqual(sum(f.exists() for f in cache.ns_dirs['tasks'].glob("*.bin")), 2)
        cache.trim(1, dry_run=False)
        self.assertIsNotNone(cache.get("tasks", "analysis:new")[0])
        self.assertIsNone(cache.get("tasks", "analysis:old")[0])

    def test_portable_content_is_text(self):
        template = self.root / "viewer.html.gz"
        template.write_bytes(gzip.compress(b"__CW_LOCAL_DATA__"))
        data = {"title": "标题中有 </script> 字样"}
        path = portable_view(template, self.root / "view.html", data)
        self.assertNotIn(b"</script>",path.read_bytes())
        self.assertEqual(json.loads(path.read_bytes()), data)
