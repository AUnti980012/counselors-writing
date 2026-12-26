"""检查可直接上传的技能包，防止夹带运行数据或遗漏更新。"""
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from package_skill import DEST, ROOT, package_bytes


class SkillPackageTests(unittest.TestCase):
    def test_uploaded_files_match_source_and_size_budget(self):
        with ZipFile(DEST) as package, ZipFile(BytesIO(package_bytes())) as source:
            self.assertIsNone(package.testzip())
            self.assertEqual(sorted(package.namelist()), ["LICENSE", "SKILL.md"])
            self.assertLess(DEST.stat().st_size, 3_000_000)
            self.assertLess(sum(f.file_size for f in package.infolist()), 3_000_000)
            for name in package.namelist():
                self.assertEqual(package.read(name), source.read(name))
            skill = package.read("SKILL.md").decode("utf-8")
            self.assertNotIn("scripts/", skill)
            self.assertNotIn("repository-only", skill)

    def test_runtime_files_never_packaged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("SKILL.md", "LICENSE"):
                (root / name).write_bytes((ROOT / name).read_bytes())
            clean = package_bytes(root)
            (root / "data").mkdir()
            (root / "data/index.db").write_bytes(b"private")
            (root / "notes.md").write_text("private")
            self.assertEqual(package_bytes(root), clean)

    def test_missing_boundary_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "SKILL.md").write_text("broken")
            with self.assertRaises(ValueError):
                package_bytes(root)
