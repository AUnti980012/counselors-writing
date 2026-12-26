---
description: 文章修订：压缩/文风/逻辑/降AI痕迹
argument-hint: 修改目标 + 文章文件 / draft id
---

按修改目标修订文章，保留事实与有效信息。

**输入**：$ARGUMENTS（修改目标 + 文章文件路径或 draft id）

**步骤**
1. 机械项（确定性）：`kb.py deai --fix <file>` + `kb.py punctuation --fix <file>`
2. 语义项：读 draft 全文做有界修订（保留事实依据，不无条件全文重写）
3. 正式稿有改动 → 对当前版本重新 `kb.py audit --draft <id>`

**输出**：修订后正文 + 修改摘要/差异

**铁律**：事实变化必须重审；变更的事实须重新核验证据，不得复用旧审核结论；降 AI 痕迹/标点用确定性门禁，语义修订不脱离事实依据。
