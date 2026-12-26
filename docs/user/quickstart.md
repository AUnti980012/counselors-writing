# 本地操作指南（由助手执行）

日常对话只需 SKILL.md。只在老师要求存档、查库、正式审核或调用数据工具时读本页。命令相对技能根目录执行，以下用 python 表示实际可用的 Python 3.10+。用户只看结果。

## 第一次启用

运行 `python scripts/bootstrap.py --prepare`。已有 pydantic 2 时会初始化本地库并返回解释器路径和资料目录。后续用返回的解释器。缺少依赖时说明所需下载，获同意再执行 `python scripts/bootstrap.py --prepare --install` 创建独立环境。无运行权限或环境不可用时可继续直接写稿和人工核对，说明哪些工作未完成。严禁宣称已审核或保存。

上传包默认在当前系统用户的应用数据目录中保存资料，程序更新不替换资料。可用 CW_HOME 明确选择另一个私有目录。源码开发版沿用项目目录。共享电脑按系统账号或独立目录隔离，不共享学生资料。

## 选最短路径

- **只存稿**。将已确认的 Markdown 从标准输入送给 `python scripts/kb.py draft save`，也可用 `--file 稿件.md`。首行是标题，后面是正文。返回的是草稿，不是审核记录。「再短一点」先改对话里的上一版。老师要求留存就再保存，原版本保留。
- **存为案例**。只把老师同意保存的匿名方法写入 `kb.py case add` 的标准输入，例如 `{"source_material":"班会演示提前一天设提醒","title_used":"班会提醒","tags":["新生"]}`。先用 `kb.py search case 提醒` 检查是否已有同类案例。不会默认把谈话、发言或名单入库。
- **正式出稿**。先用 `kb.py ingest --student` 从标准输入接收已经人工匿名化的原始事实。保留 source_id。把确认版用 `kb.py draft save --source <source_id>` 保存，热点稿还需 `--topic <已绑定的选题>`。用 `kb.py audit --draft <draft_id> --render` 做一次全稿审核和导出。不要把稿件本身作为证据。只审核就省略 --render。多份依据可重复使用 --source。已有依据完整的草稿直接审核。
- **从库里写**。需要复用已有案例时，`extract <doc> --extractor case_facts` → `mapping --case <id> --profile pro-school` → `write --mapping <id>`。画像为空时不要虚构校情，可按普通写作先写好再存稿。政策与指南用 `extract <doc> --extractor topic_signal` → `write --topic <id> --mode guide`，无须案例。热榜须核对原文并用 `hot link --topic <id> --hot <ref>` 绑定审核状态。

## 怎么处理模型步骤

语义命令都由助手用 `--prompt-only` 获取提示词，按要求生成 JSON。将返回的 operation、input_digest 与本次生成的 result 组成对象，暂存在私有目录，使用同一命令加 `--result <文件>` 提交后清理临时结果。已配置外部模型命令时也可用 `--llm-cmd`。只传必要片段和引用，不传整库。事实附 evidence_ids，推断附 basis。详见[接入契约](../integration/agent-integration.md)。

审核必须覆盖当前全文。校验缺失、草稿改动、正文截断、事实无依据或审核失败时停止出稿，阅读 fixes，指出最少的修改或补证要求。数字在原文中出现也要检查对象和上下文是否对应。改后重新取请求并审核。不自动使用 --force。通过后交付 output.file 指向的 Markdown，提示由辅导员复核。

## 查阅与维护

- 「以后按这个风格」仅保存明确同意的偏好，先查 `kb.py profile dump`，再用 `kb.py profile set student_profile <读者描述>` 或 `title_style_preference`，不写学生原话和身份信息。
- 「看我的档案」执行 `python scripts/database_check.py`。安装包只在此时解包本地 3D 页面，启动无需 Node.js，不开服务。无图形界面时用 --no-open，返回路径。页面包含私人资料，切勿对外转发。普通检索无需生成页面。
- 「备份资料」使用 `python scripts/library_transfer.py export <新文件.zip>`。先停止其他写入。仅从本人可信备份用 `restore <备份.zip>` 恢复至全新 CW_HOME 目录，不能覆盖旧库。备份未加密，不要上传。单独的 `kb.py backup create` 只备份 SQLite 索引。
- `kb.py cache trim --max-mb 100` 预览按过期及最近使用情况整理缓存的范围，用户确认后加 --apply。不会清理个人案例。纯文字查询不要启动可视化。
