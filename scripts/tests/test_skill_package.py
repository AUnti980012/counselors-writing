"""维护者检查：校验已提交的安装包，不要求在测试时重新编译前端。"""
import gzip
import re
import unittest
from zipfile import ZipFile

from package_skill import DEST, ROOT, LIMIT, VIEW, allowed


class SkillPackageTests(unittest.TestCase):
    def test_runtime_and_budget(self):
        with ZipFile(DEST) as archive:
            self.assertIsNone(archive.testzip())
            self.assertLess(DEST.stat().st_size, LIMIT)
            self.assertLess(sum(i.file_size for i in archive.infolist()), LIMIT)
            names = set(archive.namelist())
            for path in ["SKILL.md", "scripts/kb.py", "scripts/core/audit.py", "scripts/core/draft_import.py",
                         "scripts/database_check.py", "scripts/bootstrap.py", "scripts/library_transfer.py",
                         "scripts/core/repo.py", "data/knowledge/styles/seed.json", "LICENSE", VIEW]:
                self.assertIn(path, names)
            for path in names:
                if not path.startswith("visualization/portable/"):
                    self.assertTrue(allowed(path), path)
                    self.assertEqual(archive.read(path), (ROOT / path).read_bytes(), path)
            for ref in re.findall(r'\]\(([^)]+)\)', archive.read("SKILL.md").decode()):
                self.assertIn(ref, names)

    def test_private_data_and_development_files_excluded(self):
        for path in ("data/index.db", "data/knowledge/cases/one.json", "data/knowledge/styles/me.json",
                     "cache/tasks/output.md", "data/artifacts/story.md", "visualization/rhinelab/content/archives.json",
                     "distribution/counselors-writing.zip", ".env", "scripts/__pycache__/kb.pyc"):
            self.assertFalse(allowed(path), path)

    def test_viewer_empty_until_requested(self):
        with ZipFile(DEST) as archive:
            html = gzip.decompress(archive.read(VIEW))
            self.assertEqual(html.count(b"__CW_LOCAL_DATA__"), 1)
            self.assertNotIn(b'"records":[{', html)
            for asset in (b"archive-cassette.glb", b"archive-assembly.glb", b"draco_decoder.wasm"):
                self.assertIn(asset, html)
            self.assertFalse(any(n.endswith((".html", ".ogg", ".glb")) for n in archive.namelist()))
