"""把老师已经选定的文字保存为独立草稿。只入库，不调用模型或标成终稿。"""
import hashlib
import json

from core.extract import _redact_pii
from core.output import render_draft
from core.atomic import atomic_write_text
from core.hotreview import require_reviewed_hot_topic
from core.schema import DraftRecord


def save_text(repo, text, *, sources=(), mode="article", topic_id=None):
    text = text.strip().removeprefix("\ufeff").replace("\r\n", "\n")
    title, _, body = text.partition("\n")
    title, body = title.removeprefix("# ").strip(), body.strip()
    if not title or not body:
        raise ValueError("请把标题单独放在第一行，下面是正文。")
    if _redact_pii(text) != text:
        raise ValueError("疑似含个人标识或长编号。先去掉学号、联系方式等，再保存。")
    if len(title) > 200 or len(body) > 10000:
        raise ValueError("标题限 200 字，正文过长请分篇处理。")
    ids = list(dict.fromkeys(sources))
    if topic_id:
        topic = repo.get_topic(topic_id)
        if not topic:
            raise ValueError("未找到选题。")
        require_reviewed_hot_topic(topic)
        ids = list(dict.fromkeys(ids + topic.source_basis.source_ids))
    if len(ids) > 50:
        raise ValueError("来源过多，请筛选后再保存。")
    for sid in ids:
        source = repo.get_source(sid)
        if not source or source.status != "success":
            raise ValueError("请先导入可读取的原始素材。")
        if source.domain in {"weibo.com", "s.weibo.com", "tophub.today"}:
            raise ValueError("热榜不能作为原始材料，请先核对原始报道并绑定审核选题。")
    # 优先在段落边界拆分，保证按默认模板渲染后内容不变。
    sections = [body]
    if len(body) > 5000:
        cut = body.rfind("\n\n", 0, 5002)
        if cut < 1 or len(body) - cut - 2 > 5000:
            raise ValueError("单段过长，请在正文中间分段后再保存。")
        sections = [body[:cut], body[cut+2:]]
    lineage = {"source_ids": ids, "topic_id": topic_id}
    key = json.dumps([title, body, mode, lineage], ensure_ascii=False).encode()
    draft_id = "drf-" + hashlib.sha256(key).hexdigest()[:24]
    draft = repo.get_draft(draft_id)
    reused = draft is not None
    if not reused:
        draft = DraftRecord(draft_id=draft_id, title=title, mode=mode, lineage=lineage,
                            sections=[{"content": part} for part in sections], word_count=len(body))
        repo.save_draft(draft)
    # 内部记录交给审核使用，老师拿到可以直接阅读的 Markdown 草稿。
    preview = repo.knowledge_root.parent / "drafts" / f"草稿-{draft_id}.md"
    content = render_draft(draft)
    if not preview.exists():
        atomic_write_text(preview, content)
    elif preview.read_text(encoding="utf-8") != content:
        raise ValueError("本机草稿已在外部改动。请把编辑后的文件作为新版本保存，原文件未覆盖。")
    return {"draft_id": draft_id, "status": draft.status, "reused": reused,
            "source_ids": ids, "file": str(preview)}
