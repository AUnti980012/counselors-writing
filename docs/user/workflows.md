# 按需使用的工作流

[日常通知、改稿和问答](../../使用说明.md)直接在对话中完成。[正式出稿](quickstart.md)包含素材导入、写作、审核与导出。以下步骤只在用户需要时执行。

## 1. 找角度

- `extract <document_id> --extractor topic_signal` 从原始素材生成选题卡。
- `analysis --case <case_id>` 解释案例中的学生需求、难点和可选角度。
- `search topic <关键词>` 检索已有选题。

## 2. 抓热点 → 选题桥接

```bash
python scripts/kb.py hotlist weibo --top 20    # 微博热搜
python scripts/kb.py hotlist tophub --top 20   # 聚合多榜
```

先查原始来源，确认热点与学生确实相关。使用 `kb.py hot link --topic <topic_id> --hot <ref>` 把筛查结果绑定到选题。通过的条目可继续，谨慎使用的条目要在选题中记录限制。方法见 `references/hot-trend.md`。

## 3. 传播复盘 → 沉淀

发布后回到 `references/dissemination-review.md`：**只有存在新的传播数据 / 用户反馈 / 有效写法 / 失败原因等增量时**，才用 `kb.py extract` / `kb.py case add` / `kb.py style add` 把经验写回案例库与风格库；无增量直接结束，不额外调用 LLM。

## 4. Agent 编排模式（跨平台）

Agent 不用 `--llm-cmd` 也可以驱动 Core：

```bash
python scripts/kb.py <command> ... --prompt-only   # A. 拿 prompt
# Agent 调用自身模型，产出 JSON 存文件
python scripts/kb.py <command> ... --result f.json # C. 回灌 → Python 校验/持久化
```

详见 `docs/integration/agent-integration.md`。
