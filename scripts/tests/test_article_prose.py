"""两条写作入口与文章审校共用完整稿要求，短任务保持独立。"""
from pathlib import Path
import unittest
from core.audit import build_audit_prompt_with_budget, draft_fulltext
from core.output import render_draft
from core.schema import DraftRecord
from core.writer import build_generic_write_prompt, build_write_prompt


class ArticleProseTests(unittest.TestCase):
    def prompts(self, mode, model_mode="economy"):
        options = dict(mode=mode, model_mode=model_mode, style={
            "paragraph_features": ["由经过转到原因"], "narrative_patterns": ["回到纸条"]})
        return (build_write_prompt(mapping={}, profile={}, cases=[], **options),
                build_generic_write_prompt(topic={}, sources=[], **options))

    def test_article_both_routes_include_style_and_length_override(self):
        for mode in ("article", "commentary"):
            for model_mode in ("economy", "standard", "deep"):
                for prompt in self.prompts(mode, model_mode):
                    for term in ("1200～1800", "1800～3000", "用户指定", "由经过转到原因", "回到纸条"):
                        self.assertIn(term, prompt)
                    self.assertNotIn("简洁作答", prompt)

    def test_non_articles_do_not_inherit_the_article_budget(self):
        for mode in ("guide", "outline", "topic_proposal", "report"):
            for prompt in self.prompts(mode):
                self.assertNotIn("1200～1800", prompt)
                self.assertNotIn("1800～3000", prompt)

    def test_full_article_is_preserved_in_review_and_rendering(self):
        original = (Path(__file__).resolve().parents[2] / "assets/article-example.md").read_text(encoding="utf-8")
        title, *paragraphs = original.strip().split("\n\n")
        draft = DraftRecord(draft_id="drf-article", title=title[2:],
                            sections=[{"content": t} for t in paragraphs])
        body = draft_fulltext(draft)
        prompt, truncated, covered = build_audit_prompt_with_budget(body, draft.title)
        self.assertFalse(truncated)
        self.assertEqual(covered, len(body))
        self.assertIn(body, prompt)
        self.assertEqual(render_draft(draft), original)
        self.assertTrue(1200 <= len("".join(paragraphs)) <= 1800)
        self.assertGreater(sum(len(p) >= 80 for p in paragraphs), len(paragraphs) // 2)
