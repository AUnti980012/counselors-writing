---
description: 按读者写群通知、初稿或正式成稿
argument-hint: 材料 + 发给谁 + 希望拿到什么
---

按 SKILL.md 处理 $ARGUMENTS。日常通知、改稿、问答与文章初稿直接交付文字。保留例外和期限，疑点单列，不自动入库。

正式出稿按 docs/user/quickstart.md 执行。学生案例先人工匿名化，再用 `kb.py ingest --student`。政策与指南用通用路径。热点必须核对原始来源并绑定审核状态。最后用 `kb.py audit --draft <id> --render` 配合模型命令或带摘要的结果文件。未通过则给修改建议，不强制导出。
