"""从独立工作目录运行真实 CLI，验证简化流程不跳过审核。"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from core.schema import DraftRecord
from tests.test_audit import VALID_AUDIT


class ShortWorkflowTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        scripts = Path(__file__).resolve().parents[1]
        shutil.copytree(scripts / "core", self.root / "scripts/core",
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(scripts / "kb.py", self.root / "scripts")
        self.cli("db", "init")
        self.draft = self.root / "data/knowledge/articles/drf-demo.json"
        self.draft.parent.mkdir(parents=True, exist_ok=True)
        self.save_draft("这次班会讨论了选课。")

    def save_draft(self, text):
        draft = DraftRecord(draft_id="drf-demo", title="选课说明",
                            sections=[{"heading": "", "content": text}])
        self.draft.write_text(draft.model_dump_json(), encoding="utf-8")

    def cli(self, *args, stdin="", code=0):
        r = subprocess.run([sys.executable, "scripts/kb.py", *args], cwd=self.root, env={**os.environ, "CW_HOME": str(self.root)},
                           input=stdin, capture_output=True, encoding="utf-8", timeout=30)
        self.assertEqual(r.returncode, code, r.stderr + r.stdout)
        return json.loads(r.stdout) if r.stdout else None

    def prepare(self, fail=False):
        prompt = self.cli("audit", "--draft", "drf-demo", "--prompt-only", "--render")
        result = json.loads(json.dumps(VALID_AUDIT))
        if fail:
            next(i for i in result["issues"] if i["check"] == "privacy")["verdict"] = "fail"
        wrapper = dict(operation="audit", input_digest=prompt["input_digest"], result=result)
        (self.root / "review.json").write_text(json.dumps(wrapper), encoding="utf-8")
        self.assertFalse(list(self.root.glob("data/knowledge/audits/*.json")))

    def render(self, code=0):
        return self.cli("audit", "--draft", "drf-demo", "--render",
                        "--result", "review.json", code=code)

    def test_render_after_pass(self):
        self.prepare()
        data = self.render()
        self.assertEqual(data["output"]["audit_id"], data["audit_id"])
        self.assertFalse(data["output"]["forced"])
        self.assertTrue(data["output"]["path"].endswith(".md"))
        self.assertIn("选课说明", (self.root / data["output"]["path"]).read_text(encoding="utf-8"))
        self.assertEqual(json.loads(self.draft.read_text(encoding="utf-8"))["status"], "final")
        self.assertTrue(self.render()["output"]["reused"])

    def test_submitted_failure_wins_over_earlier_pass(self):
        self.prepare()
        self.render()
        path = self.root / "review.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["result"]["issues"][0]["verdict"] = "fail"
        path.write_text(json.dumps(data), encoding="utf-8")
        self.assertNotIn("output", self.render(code=2))
        self.assertEqual(json.loads(self.draft.read_text(encoding="utf-8"))["status"], "draft")

    def test_hot_topic_blocked_before_preview(self):
        from core.schema import TopicRecord
        topic = TopicRecord(topic_id="top-test", title="示例选题",
                            hot_id="hot-000000000001", hot_review_status="needs_review")
        path = self.root / "data/knowledge/topics/top-test.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(topic.model_dump_json(), encoding="utf-8")
        self.assertIsNone(self.cli("write", "--topic", "top-test", "--prompt-only", code=2))

    def test_local_command_mode(self):
        model = self.root / "review.py"
        model.write_text("print(" + repr(json.dumps(VALID_AUDIT)) + ")", encoding="utf-8")
        data = self.cli("audit", "--draft", "drf-demo", "--render",
                        "--llm-cmd", f'"{Path(sys.executable).as_posix()}" review.py')
        self.assertEqual(data["output"]["status"], "success")

    def test_no_output_on_privacy_failure(self):
        self.prepare(fail=True)
        data = self.render(code=2)
        self.assertFalse(data["passed"])
        self.assertNotIn("output", data)
        self.assertEqual(json.loads(self.draft.read_text(encoding="utf-8"))["status"], "draft")

    def test_changed_body_or_unbound_review_is_rejected(self):
        self.prepare()
        self.save_draft("内容已经改过。")
        self.render(code=2)
        (self.root / "review.json").write_text(json.dumps(VALID_AUDIT), encoding="utf-8")
        self.render(code=2)
        self.assertFalse(list(self.root.glob("data/knowledge/audits/*.json")))

    def test_new_write_result_replaces_cached_text(self):
        from core.schema import TopicRecord
        topic = TopicRecord(topic_id="top-new", title="选课")
        path = self.root / "data/knowledge/topics/top-new.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(topic.model_dump_json(), encoding="utf-8")
        for title in ("原稿", "改后的标题"):
            value = {"title": title, "sections": [{"content": "给新生的选课提醒。"}]}
            (self.root / "write.json").write_text(json.dumps(value), encoding="utf-8")
            result = self.cli("write", "--topic", "top-new", "--result", "write.json")
            saved = self.draft.parent / (result["draft_id"] + ".json")
            self.assertEqual(json.loads(saved.read_text(encoding="utf-8"))["title"], title)

    def test_student_material_masked_before_storage(self):
        data = self.cli("ingest", "--student", "--title", "2026123401",
                        stdin="学号2026123401，邮箱demo@example.invalid，咨询选课。")
        text = (self.root / data["path"]).read_text(encoding="utf-8")
        self.assertIn("[学号]", text)
        self.assertIn("[邮箱]", text)
        for value in ["2026123401", "demo@example.invalid"]:
            self.assertNotIn(value, json.dumps(data))
            for f in (self.root / "data").rglob("*"):
                if f.is_file():
                    self.assertNotIn(value.encode(), f.read_bytes(), f.name)
