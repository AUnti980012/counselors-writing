# AGENTS.md（Coding Agent / Maintainer Instructions）

> 本文件是**开发/维护入口**，面向要改这个仓库的 Coding Agent。运行时 Agent 读 `SKILL.md`，人类用户读 `README.md`。三者职责分离，互不复述。

## 1. 当前状态

- M0→M9 已完成（2026-10-04），仓库已收敛为可迭代的 Agent Knowledge Pipeline。
- M10 产品化收口（Agent Adapter Contract：`--result` 回灌 + docs 分层）已落地。
- M10.1 最终运行时加固已落地：`--result` 误回灌保护（绑定 wrapper）、SQLite 连接生命周期修复、Audit 全文规则澄清、Retro 增量触发。
- M10.2 通用内容写作已落地：`write --topic`（无 mapping 的 Generic 路径）+ schema_summary 嵌套 $ref 展开 + audit mode 措辞。能力模型 = Case-based（Case→optional Analysis→Mapping→Writing）+ Generic（Topic→Sources→Writing），共同收口 Punctuation→Audit→Output。
- M11 去 AI 味确定性门禁已落地：`kb.py deai`（零 LLM，Humanizer-zh 31 模式机械子集规则化）+ audit 注入 `deai` 检查项。
- M12 Slash Command Layer 已落地：11 条 `/cw-*` 命令（`commands/cw-*.md` 命令文件 + `scripts/cw.py` 薄 CLI + `scripts/core/commands.py` 命令契约 + `scripts/core/hotspots.py` 多源热榜编排）。Claude Code 经 `~/.claude/commands/cw-*.md` 软链接线；Codex 走 skill 自然语言路由 + `cw.py`/`kb.py` CLI（无 slash commands）。
- M13 `/cw-hot` 内容风险筛查关卡已落地：`scripts/core/hotreview.py`（确定性规则 + 可选批量语义复核，三模式 LLM）+ `schema.py` 新增 `HotReviewItem`/`HotReviewRecord`（`extra="forbid"`，不新增 schema ENTITY/DB migration）+ 审核结果落独立 `hotlist_review` artifact（review_id 由快照 content_hash 稳定派生，复用不覆盖旧审核）。`fetch_status` 与 `review_status` 强制分离；硬风险标签（sensitive_event/politics_legal/privacy_minor/misleading_conclusion）语义复核最多 `caution` 不得 `approved`；LLM 不可用/未执行如实标记 `review_method`，绝不伪装 `approved`。下游 8 命令（research/topic/write/audit/revise/library/export/status/continue）统一质量门禁，读持久化审核状态，未筛查数据不得混入选题/写作/终稿。
- `/database-check` 可视化检查已落地：`commands/database-check.md` + `scripts/database_check.py`（导出 counselors-writing → RhineLabUI `archives.json` 并打开本地可视化档案阵列；内部调用 `scripts/export_rhinelab.py`）。可视化是只读导出，数据以 canonical JSON 为真相源，不修改知识库。
- M14 出稿/审核/热点门禁收口已落地（本次修复）：`output render` 强制 `--audit`（存在/属当前草稿/passed/内容摘要一致，否则 exit 2），`--force` 跳过但血缘留痕 `forced=true`；`kb.py hotlist` 与 `cw.py hot` 统一输出带审核状态的榜单，`kb.py hot link --topic --hot` 把热点审核状态绑定到 TopicRecord，`kb.py write --topic` 对未筛查/未通过热点 fail-closed；审核正文优先、来源先缩，截断即 `passed=false`；提取截断与热点溯源写入实体/ExtractionRecord；草稿状态机接通（audit 通过→reviewed，出稿→final）。
- 版本：Skill `4.1.1` / KB `1.4.0` / Schema `1.2.0` / DB `3`。
- 4.1.1 正式版。仅面向高校辅导员。日常文字请求不走知识库。正式稿用 `audit --render`，保留单独审核与导出。学生材料先人工匿名化，再用 `ingest --student`。

### 辅导员上传包

先执行 `npm ci --prefix visualization/rhinelab` 和 `npm run build:portable --prefix visualization/rhinelab`，再执行 `python scripts/package_skill.py` 生成 `distribution/counselors-writing.zip`。按 Git 索引筛选程序、方法、测试、契约和种子，加上未注入资料的离线模板与许可证。新增运行文件先纳入版本控制。禁止携带用户数据、缓存、音轨、开发依赖和原始大模型。ZIP 根目录必须直接包含 SKILL.md 与所有文件，禁止目录条目、嵌套路径和大小写重名。脚本和文档由打包程序改写引用，发布前分别在源码目录及干净解压目录跑全量测试。压缩前后均小于 3 MB。仅使用虚构材料测试。

## 2. 单一真相源

- **数据契约**：`scripts/core/schema.py`（Pydantic）是唯一真相源；`data/schemas/*.json` 是导出产物，禁止手改。
- **CLI**：`scripts/kb.py` 是唯一统一入口；`scripts/core/*.py` 是确定性核心。
- **方法规则**：`references/*.md` 是专项方法的唯一规则源。
- **命令层**：`scripts/core/commands.py`（COMMAND_SPECS）是 `/cw-*` 命令契约单一真相源；`commands/cw-*.md` 是其宿主无关命令文件；`scripts/cw.py` 是薄 CLI。

## 3. 修改代码前的安全规则

1. 先读 `docs/architecture/architecture.md` 与 `docs/architecture/data-contract.md` 了解目标结构与数据边界。
2. 不重构 M0–M9 核心架构（SQLite/FTS5、canonical 文件、四层 cache、Task/Resume、Backup/GC、Pydantic 单一真相源、fetch→…→output 流程），除非为修复明确的契约问题。
3. 不加无意义扩容：MySQL/Redis/Kafka/ES/向量库/独立模型服务/MCP 必选依赖/Agent 平台专属 API。
4. 事实/推断分离、PII 硬门槛、整库不进 LLM 上下文，这三条铁律改动必须同步更新测试。
5. 新增 CLI 接口必须三模式（`--llm-cmd`/`--prompt-only`/`--result`）互斥且可测试；不引入 `shell=True`。

## 4. 测试门禁

```bash
python scripts/kb.py test                                    # 全量测试（退出码透传）
python -m unittest discover -s scripts/tests -t scripts      # 等价原生命令
python scripts/kb.py schemas export --check                  # 契约零漂移（exit 1 = 漂移）
```

改动后**全量必须通过**；新增功能必须补最小必要测试（含回归锁）。

### 灰度/MTest 报告的 LLM 调用统计口径（P3-4）

- 统计单位 = **Physical LLM Invocation**（真正向 LLM provider / `--llm-cmd` 发起的一次模型调用；`--result` 回灌不产生模型调用）。
- Retry 是 Physical Invocation 的属性，不额外计数：`1 initial + 1 retry = 2 physical calls = 1 retry`。
- 分开统计 Physical / Retries / Cache Hits / Cache Misses；`TOTAL = Σ 各 scenario physical + Σ explicit extra/contract-smoke physical`。
- 不计入 Physical LLM：Python/SQLite/FTS5/文件/Pydantic/CLI 解析/cache lookup/MCP tool call/HTTP fetch/HTML parser。
- Token 必须区分 **Actual**（provider 报告）与 **Estimated**（字符估算，如 char/1.6），不得混写。

## 5. 版本与文档一致性要求

- 四种版本号语义分离，禁止无理由同步改：Skill（用户可见行为）/ KB（CLI 接口）/ Schema（数据契约）/ DB（SQLite migration）。
- 文档写了 `--result`，代码就必须支持；代码支持了，契约说明就必须写。禁止「文档有代码无」或「代码有契约无」的漂移。
- Runtime 文档（SKILL/README/references/integration）禁止出现平台专属命令（如外部 LLM 命令名、MCP 工具名、第二模型名）与用户专属绝对路径。

## 6. 本轮（P3 收口 + 正式版发布）任务范围

P3-1 ~ P3-4 已全部收口，随 Skill 3.0.0 / KB 1.0.0 发布为正式版（GA）：

1. **P3-1 schema_summary 约束**：`--prompt-only` 的字段摘要暴露 enum / minimum / maximum / required / array item / 一层 `$ref`，且不复制完整 JSON Schema（`topic` 摘要 < 1500 字符）。
2. **P3-2 output audit lineage**：标准 audited output 统一为 `output render --draft <id> --audit <audit_id>`，文档与代码一致。
3. **P3-3 binding-before-cache**：`--result` 的 operation/input_digest 绑定校验经 `preflight_binding` 钩子在 Cache Lookup **之前**执行；Cache HIT 无法绕过 binding validation（7 个 Gate 由 `test_result_roundtrip.BindingBeforeCacheTests` 锁定）。
4. **P3-4 LLM 统计口径**：Physical LLM Invocation 定义 + Retry 不重复计数 + MCP/脚本/校验不计入（见 §4）。
5. 全量回归 500/500、schema 18/18 零漂移、Release Gate 通过。

## 7. 历史文档路径说明

- `docs/history/` 存历史施工记录（milestone-pack、migration-plan、各类审计/报告）。**只在追溯设计决策或回归历史问题时才读，不要求每次任务先全文阅读。**
- `docs/architecture/` 存系统设计；`docs/user/` 存用户文档；`docs/integration/` 存 Agent 接入契约。
