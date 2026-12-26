---
description: 按需打开高校辅导员本机的三维档案，展示五类资料
argument-hint: 可选其他可视化项目目录
---

只有请求查看三维档案时才执行 `python scripts/database_check.py`。上传包内置压缩模板，首次查看时解包，以后查看时刷新本地快照。浏览器直接打开本机 HTML，无需 Node.js。没有图形环境可加 `--no-open`，把本机路径交给老师。普通检索只用 kb.py，不解压查看器。

完整源码开发版使用 `visualization/rhinelab` 下的 Vite 项目，首次运行需 `npm ci --prefix visualization/rhinelab`。需要其他兼容副本时显式指定 `--rhinelab-dir <目录>`。

资料只读取本地知识库。快照含私有信息，请勿上传或转发。
