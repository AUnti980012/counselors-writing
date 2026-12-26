"""维护者检查：校验已提交的安装包，不要求在测试时重新编译前端。"""
import gzip
import re
import unittest
from zipfile import ZipFile

from package_skill import DEST, EXTRA, LIMIT, VIEW, allowed, check_names, converted, source_names


class SkillPackageTests(unittest.TestCase):
    def test_runtime_and_budget(self):
        with ZipFile(DEST) as archive:
            self.assertIsNone(archive.testzip())
            self.assertLess(DEST.stat().st_size, LIMIT)
            self.assertLess(sum(i.file_size for i in archive.infolist()), LIMIT)
            names = archive.namelist()
            check_names(names)
            self.assertTrue(all(not item.is_dir() for item in archive.infolist()))
            self.assertIn("SKILL.md", names)
            self.assertIn("kb.py", names)
            self.assertIn("cw_core_paths.py", names)
            self.assertIn("database_check.py", names)
            mapping = source_names()
            self.assertEqual(set(names), set(mapping.values()) | set(EXTRA) | {VIEW})
            for path, member in mapping.items():
                self.assertEqual(archive.read(member), converted(path, mapping), member)
                if member.endswith(".md"):
                    for link in re.findall(r'\]\(([^)]+)\)', archive.read(member).decode()):
                        ref = link.split("#", 1)[0]
                        if ref and ":" not in ref:
                            self.assertIn(ref, names, member)

    def test_reject_directory_and_case_collisions(self):
        for invalid in (["scripts/kb.py"], ["scripts\kb.py"], ["a/"], ["kb.py", "KB.py"],
                        [".DS_Store"], [".."], ["SKILL.md", "SKILL.md"]):
            with self.assertRaises(ValueError):
                check_names(invalid)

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
