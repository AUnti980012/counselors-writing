# 安装与正式出稿

日常写作只需[首页提示词](../../README.md)或 [SKILL.md](../../SKILL.md)。想保存可核对的来源、正式审核和 Markdown 时再用下面的流程。

## 准备一次

将当前分支的 ZIP 解压至独立目录，用终端进入该目录。已有本地数据时不要覆盖旧目录。

```bash
python -m pip install "pydantic>=2"
python scripts/kb.py db init
```

使用 Python 3.10 或更高版本。脚本负责处理文件和检查记录，写作和语义审核由 Agent 或外部模型完成。在能读写文件和运行命令的 Agent 中打开仓库即可试用。

> 请读 SKILL.md。把附件里的公开报名通知写成办事指南，按正式流程出稿。直接使用你的模型，保留材料出处，审核通过后给我 Markdown 路径和需要核对的地方。

以下命令给维护者和 Agent 使用。把尖括号中的 ID 换成上一步返回值。`<LLM_COMMAND>` 表示可从标准输入读提示词、从标准输出返回 JSON 的现有命令。没有该命令时用下文的 Agent 模式。

## 选一条路径

**公开通知、指南和政策**

```bash
python scripts/kb.py ingest --file 通知.txt
python scripts/kb.py extract <document_id> --extractor topic_signal --llm-cmd "<LLM_COMMAND>"
python scripts/kb.py write --topic <topic_id> --mode guide --llm-cmd "<LLM_COMMAND>"
```

若来自热榜，先核对原始来源，在写作前用 `kb.py hot link --topic <topic_id> --hot <ref>` 绑定筛查结果。详见[热点规则](../../references/hot-trend.md)。

**已匿名的真实案例**

先执行 `python scripts/kb.py profile dump`。画像为空时，用实际读者情况替换示例后执行一次 `python scripts/kb.py profile set student_profile "本校主要面向大一新生开展入学教育"`。不要覆盖已有画像或猜测校情。

```bash
python scripts/kb.py ingest --student --file 已匿名案例.txt
python scripts/kb.py extract <document_id> --extractor case_facts --llm-cmd "<LLM_COMMAND>"
python scripts/kb.py mapping --case <case_id> --profile pro-school --llm-cmd "<LLM_COMMAND>"
python scripts/kb.py write --mapping <mapping_id> --llm-cmd "<LLM_COMMAND>"
```

普通 `ingest` 会在本地存原文。`--student` 在存储前处理标题和正文中的常见学号、手机号、身份证号、邮箱等，不能与 `--url` 同用。姓名和事件组合要提前人工处理。长数字也可能被误判，核对必要的日期和编号。旧数据不会自动清理。

## 审核和导出

```bash
python scripts/kb.py audit --draft <draft_id> --render --llm-cmd "<LLM_COMMAND>"
```

审核包含八项自查、标点和去 AI 痕迹检查。成功后看 `output.path`。有警告时先读审核记录，作者仍须核对来源、隐私和最终文字。仅审核可省略 `--render`。已有当前稿件的有效审核时，可用 `kb.py output render --draft <draft_id> --audit <audit_id>` 再次导出。

**Agent 模式**适用于提取、映射、写作和审核。以审核为例，先取请求，再由 Agent 根据提示词填写结果文件。

```bash
python scripts/kb.py audit --draft <draft_id> --prompt-only
python scripts/kb.py audit --draft <draft_id> --result 审核.json --render
```

结果文件须包含 `operation`、原样复制的 `input_digest` 和装有本次模型答复的 `result`。改稿后重取请求并重审。审核失败、正文截断或摘要不匹配时停止导出。[接入详情](../integration/agent-integration.md) · [故障排查](troubleshooting.md)
