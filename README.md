# 校园服务问答助手（Campus FAQ RAG Assistant）

一个基于 Markdown 知识库的检索增强生成（RAG）问答系统，支持多用户会话历史、管理后台和自动化评测。

系统会读取知识文档、按标题切块、根据问题检索最相关资料，再调用通义千问模型基于资料回答并标注出处。资料不足时明确拒答，所有问答记录保存到 PostgreSQL，刷新页面或重新打开浏览器后仍可查看历史。

## 功能特点

### RAG 问答核心

- 按 Markdown 二级标题（`## `）切分知识块
- 使用 `@cache` 缓存知识块，避免重复读取和切分
- 关键词检索与 Embedding 语义检索
- API 默认使用 Embedding 语义检索
- 语义检索异常时自动降级到本地关键词检索
- 只把检索到的资料交给模型，减少幻觉
- 回答标注出处
- 资料不足时返回固定拒答内容
- 区分 `answered`、`no_match`、`insufficient_info`、`error` 四种状态

### 持久化与历史记录

- 使用 Docker 运行 PostgreSQL 16
- 通过 SQLAlchemy 2.x ORM + psycopg 3 访问数据库
- 三张表：`users`、`conversations`、`qa_records`
- 每次提问自动保存问题、回答、来源、分数、状态、开始时间和完成时间
- 前端支持切换演示用户、查看历史会话、新建会话
- 刷新页面后自动恢复上次选择的用户和会话

### 管理后台

- `/admin` 可视化查看所有未解决问题
- 按未匹配资料、资料不足、系统异常分类统计
- 对应 JSON 接口 `/admin/unresolved`

### 工程化

- FastAPI 接口 + Swagger 文档
- 36 个单元测试，使用 `unittest.mock.patch` 隔离数据库、模型和检索调用
- 10 道题的端到端评测脚本，包含可回答题和不可回答题
- 独立的 SQL 建表和种子数据脚本
- Git 版本管理

## 技术栈

| 分类 | 技术 |
| --- | --- |
| 语言 | Python 3.13 |
| Web 框架 | FastAPI、Pydantic |
| 大模型 | 通义千问 `qwen-plus`（阿里云百炼 OpenAI 兼容接口） |
| 数据库 | PostgreSQL 16（Docker 容器） |
| ORM | SQLAlchemy 2.1 |
| 数据库驱动 | psycopg 3 |
| 配置管理 | python-dotenv |
| 测试 | unittest、unittest.mock |
| 前端 | 原生 HTML / CSS / JavaScript |

## 系统架构

```text
浏览器（聊天页 / 管理后台）
        │
        ▼
FastAPI  api.py
        │
        ├── 用户与会话接口 ──→ history_service.py ──→ SQLAlchemy Session
        │                                              │
        ├── /ask 问答接口                               ▼
        │      ├── retrieve_with_fallback          检索入口
        │      │      ├── semantic_retrieve.py     语义检索（优先）
        │      │      └── retrieve.py              关键词检索（降级）
        │      ├── answer.py                        调用 qwen-plus
        │      │                                        │
        │      │                                        ▼
        │      │                               PostgreSQL 16（Docker）
        │      └── 保存问答记录 ───────────────────────┘
        │
        └── /admin/unresolved 未解决问题查询
```

### 一次 /ask 的执行流程

```text
用户提问
  ↓
校验问题非空
  ↓
校验 conversation_id 存在，不存在返回 404
  ↓
记录开始时间 started_at
  ↓
调用 retrieve_with_fallback
  ├─ 语义检索成功 → 使用语义结果
  └─ 语义检索异常 → 改用关键词检索
                    ├─ 关键词检索成功 → 使用关键词结果
                    └─ 关键词检索也异常 → 保存 status=error → 返回 503
  ↓
调用 qwen-plus
  ├─ 模型异常 → 保存 status=error、answer=None、answered_at=None → 返回 502
  └─ 模型正常 → 记录完成时间 finished_at
               判断状态 answered / no_match / insufficient_info
               保存 qa_records
               返回 record_id、answer、source、score、status
```

## 项目结构

```text
doc-qa-assistant/
├── knowledge/
│   └── campus_faq.md          练习用校园知识文档
├── sql/
│   ├── 001_create_tables.sql  三张表的建表脚本
│   ├── 002_seed_data.sql      演示数据
│   └── 003_change_score_to_decimal.sql
├── static/
│   ├── index.html             聊天界面（用户、会话历史、问答）
│   └── admin.html             未解决问题管理台
├── answer.py                  提示词、模型调用、检索降级、命令行入口
├── api.py                     FastAPI 接口
├── chunk_docs.py              Markdown 切块
├── retrieve.py                检索与打分
├── semantic_retrieve.py       Embedding 语义检索
├── database.py                数据库引擎和 Session 工厂
├── models.py                  ORM 模型：User / Conversation / QaRecord
├── history_service.py         会话与问答记录的增删查业务函数
├── evaluate.py                10 题端到端评测
├── test_retrieval.py          切块与检索单元测试（9 个）
├── test_api.py                API 单元测试（20 个）
├── test_semantic_retrieve.py  语义检索单元测试（5 个）
├── test_fallback.py           检索降级单元测试（2 个）
├── compare_retrieval.py       关键词与语义检索对比脚本
├── embedding_check.py         Embedding 接口验证脚本
├── threshold_check.py         相似度阈值观察脚本
├── semantic_answer_check.py   语义检索回答验证脚本
├── db_check.py                数据库连接验证脚本
├── orm_check.py               ORM 映射验证脚本
├── history_check.py           ORM 新增/删除/级联验证脚本
├── smoke_test.py              最小模型调用验证脚本
├── read_docs.py               读取 Markdown 的练习脚本
├── .env.example               环境变量模板
├── .gitignore
├── requirements.txt
└── README.md
```

## 数据库设计

### users：用户表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | `BIGINT` 自增主键 | 用户唯一编号 |
| `username` | `VARCHAR(50)` 唯一非空 | 用户名 |
| `created_at` | `TIMESTAMPTZ` 默认 `NOW()` | 创建时间 |

### conversations：会话表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | `BIGINT` 自增主键 | 会话编号 |
| `user_id` | `BIGINT` 外键 → `users.id` | 属于哪个用户，级联删除 |
| `title` | `VARCHAR(200)` 默认“新对话” | 会话标题 |
| `created_at` | `TIMESTAMPTZ` | 创建时间 |

### qa_records：问答记录表

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | `BIGINT` 自增主键 | 记录编号 |
| `conversation_id` | `BIGINT` 外键 → `conversations.id` | 属于哪个会话，级联删除 |
| `question` | `TEXT` 非空 | 用户问题 |
| `answer` | `TEXT` 可空 | 模型回答，异常时为 `NULL` |
| `source` | `VARCHAR(100)` 可空 | 检索来源标题 |
| `score` | `NUMERIC(8, 4)` 默认 0 | 关键词分数或语义相似度 |
| `status` | `VARCHAR(30)` 带 `CHECK` | 回答状态 |
| `created_at` | `TIMESTAMPTZ` 默认 `NOW()` | 提问开始时间 |
| `answered_at` | `TIMESTAMPTZ` 可空 | 回答完成时间 |

关系：

```text
users 1 ── N conversations 1 ── N qa_records
```

`qa_records` 不重复保存 `user_id`，通过 `conversation_id → conversations.user_id` 关联得到，遵循数据规范化原则。

### 回答状态说明

| 状态 | 含义 | 判断依据 |
| --- | --- | --- |
| `answered` | 模型生成了非拒答回答 | 检索到资料且模型正常返回 |
| `no_match` | 没有匹配到资料 | 检索最高分为 0 |
| `insufficient_info` | 有相关资料但资料中没有答案 | 检索有资料，模型回答“资料中没有相关信息” |
| `error` | 系统异常 | 模型调用抛出异常，`answer` 为 `NULL` |

注意：`answered` 只表示模型正常生成了回答，不代表答案一定正确。这也是管理后台和用户反馈存在的意义。

## 快速开始

### 1. 准备 Python 虚拟环境

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. 配置环境变量

```powershell
Copy-Item .env.example .env
```

编辑 `.env`：

```env
DASHSCOPE_API_KEY=你的阿里云百炼API密钥
DATABASE_URL=postgresql+psycopg://docqa:你的数据库密码@localhost:5432/doc_qa
```

`.env` 已被 `.gitignore` 忽略，不会被提交。`.env.example` 只是模板。

### 3. 启动 PostgreSQL 容器

首次启动：

```powershell
docker run --name doc-qa-postgres -e POSTGRES_USER=docqa -e POSTGRES_PASSWORD=docqa_dev_password -e POSTGRES_DB=doc_qa -p 5432:5432 -d postgres:16
```

以后电脑重启后只需要：

```powershell
docker start doc-qa-postgres
```

如果本机 `5432` 已被其他项目占用，可以把映射改成 `-p 5433:5432`，并同步修改 `.env` 里的 `DATABASE_URL` 端口为 `5433`。

### 4. 初始化数据库

把建表脚本和演示数据复制进容器并执行：

```powershell
docker cp sql\001_create_tables.sql doc-qa-postgres:/tmp/001_create_tables.sql
docker exec doc-qa-postgres psql -U docqa -d doc_qa -f /tmp/001_create_tables.sql

docker cp sql\002_seed_data.sql doc-qa-postgres:/tmp/002_seed_data.sql
docker exec doc-qa-postgres psql -U docqa -d doc_qa -f /tmp/002_seed_data.sql
```

`002_seed_data.sql` 只对空表执行一次。需要重置演示数据时：

```powershell
docker exec doc-qa-postgres psql -U docqa -d doc_qa -c "TRUNCATE qa_records, conversations, users RESTART IDENTITY CASCADE;"
```

然后重新执行 `002_seed_data.sql`。

### 5. 验证数据库连接

```powershell
.venv\Scripts\python.exe db_check.py
```

预期看到 PostgreSQL 版本、`users: 3`、`qa_records: 5`。

### 6. 启动 Web 服务

```powershell
.venv\Scripts\python.exe -m uvicorn api:app --reload
```

打开：

- 聊天页面：<http://127.0.0.1:8000/>
- 管理后台：<http://127.0.0.1:8000/admin>
- Swagger 文档：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/health>

### 7. 命令行运行（不保存历史）

```powershell
.venv\Scripts\python.exe answer.py
```

输入 `exit` 或 `quit` 退出。

## API 一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/health` | 健康检查 |
| `GET` | `/` | 聊天页面 |
| `GET` | `/admin` | 管理后台页面 |
| `GET` | `/users` | 获取演示用户列表 |
| `POST` | `/conversations` | 新建会话 |
| `GET` | `/users/{user_id}/conversations` | 查询某用户的会话列表 |
| `GET` | `/conversations/{id}/records` | 查询某会话的全部问答记录 |
| `POST` | `/ask` | 提问并保存问答记录 |
| `GET` | `/admin/unresolved` | 查询所有未解决问题 |

### POST /ask

请求：

```json
{
  "question": "图书馆周末几点开门？",
  "conversation_id": 5
}
```

响应示例：

```json
{
  "record_id": 7,
  "conversation_id": 5,
  "question": "图书馆周末几点开门？",
  "answer": "图书馆周末 9:00–18:00 开放。\n出处：图书馆",
  "source": "图书馆",
  "score": 0.8130,
  "status": "answered"
}
```

错误情况：

- 问题为空：`400`
- 缺少 `question` 或 `conversation_id`：`422`
- 会话不存在：`404`
- 模型服务异常：`502`，同时数据库中保存一条 `status="error"` 的记录
- 检索服务整体不可用：`503`，同时数据库中保存一条 `status="error"`、`answer=NULL`、`source=NULL`、`score=0` 的记录

## 检索方案

项目目前支持两种检索方式。

### 关键词检索

`retrieve.py` 使用可解释的轻量检索基线：

1. 将问题和知识块切成相邻两字的二元组；
2. 统计共有二元组数量作为字面得分；
3. 使用 `TOPIC_KEYWORDS` 识别主题，同一主题加 10 分；
4. 取总分最高的知识块。

优点是简单、透明、无额外费用，并且可以离线运行。

### Embedding 语义检索

`semantic_retrieve.py` 使用阿里云百炼 `text-embedding-v3`：

1. 将问题和知识块分别转换为向量；
2. 使用余弦相似度计算问题与知识块的语义相关性；
3. 按相似度从高到低排序；
4. API 默认使用排名第一的知识块作为参考资料。

语义检索可以理解“借书可以借多久”和“借阅期限”等不同说法，但相似度高不代表资料一定包含答案。因此最终是否拒答，仍由模型根据参考资料判断。

当前 API 流程为：

```text
用户问题
  ↓
优先调用 Embedding 语义检索
  ├─ 成功 → 取最相关知识块
  └─ 异常 → 改用本地关键词检索
              ├─ 成功 → 取最相关知识块
              └─ 异常 → 保存 error 记录并返回 503
  ↓
交给 qwen-plus 判断并回答
  ↓
资料不足时返回“资料中没有相关信息”
```

## 评测

`evaluate.py` 包含 10 道固定题：

- 8 道可回答题：检查检索来源、答案关键信息和出处；
- 2 道不可回答题：检查模型是否拒答。

运行评测会真实调用模型 10 次：

```powershell
.venv\Scripts\python.exe evaluate.py
```

### 迭代记录

| 阶段 | 检索命中 | 回答通过 | 主要改动 |
| --- | --- | --- | --- |
| 初始基线 | 8/10 | 7/10 | 二元组字面检索 + 初版提示词 |
| 强化提示词 | 8/10 | 8/10 | 要求保留完整时间范围，修复漏答 18:00 |
| 增加主题检索 | 10/10 | 10/10 | 将“借书、还书、续借”等映射到图书馆主题 |
| 接入语义检索 | 10/10 | 10/10 | 使用 `text-embedding-v3`，API 默认切换为语义检索 |

V2 的数据库改造保留了原有检索逻辑；后续 V3 接入 Embedding 语义检索，API 默认使用语义检索。

注意：评测集规模很小且由作者自建，且部分失败案例参与了后续调优，它只能说明这 10 道题的表现，不代表模型泛化准确率。

## 单元测试

```powershell
.venv\Scripts\python.exe -m unittest discover -v
```

当前共 36 个测试全部通过：

- `test_retrieval.py`：9 个，覆盖 Markdown 切块、二元组、主题识别、排序、无关问题 0 分；
- `test_api.py`：20 个，覆盖健康检查、提问与保存、状态判断、错误处理、用户列表、会话创建、历史查询、管理接口和异常状态码。
- `test_semantic_retrieve.py`：5 个，覆盖余弦相似度、零向量、语义排序和浮点数比较。
- `test_fallback.py`：2 个，覆盖语义检索成功时不降级，以及语义检索异常时自动切换到关键词检索。

单元测试不依赖真实数据库、模型和检索接口：通过 `unittest.mock.patch` 替换数据库函数、模型调用和检索调用，运行时间约 0.1 秒。

## 开发辅助脚本

以下脚本用于开发阶段的手动验证，不会被 `unittest discover` 自动执行：

- `embedding_check.py`：验证百炼 Embedding 接口是否可用；
- `compare_retrieval.py`：比较关键词检索和语义检索的命中情况；
- `threshold_check.py`：观察无关问题的语义相似度；
- `semantic_answer_check.py`：验证模型能否正确回答或拒答。

## 已知限制

- 尚未实现登录认证：前端通过演示下拉框切换用户，后端信任请求参数，不适用于真实多用户生产环境；
- 管理后台和 `/admin/unresolved` 接口目前没有管理员权限控制；
- 知识库只有一份虚构文档，不能代表真实企业文档规模；
- 关键词检索依赖人工主题词表；语义检索仍可能把相似但无答案的问题判为相关；
- 当前降级记录只通过控制台打印，尚未接入结构化日志和监控告警；
- 只取 Top-1 知识块交给模型；
- 尚无数据库迁移工具（如 Alembic），表结构由 SQL 脚本手动管理；
- 数据保存在本地 Docker 容器中，删掉容器会丢失数据（可用 SQL 脚本重建）；
- 评测集较小，自动判定规则简单；
- 未实现流式输出、多轮上下文记忆、文件上传和公网部署。

## 后续规划

- 登录注册与 JWT 身份认证，历史记录严格按当前登录用户隔离
- 管理员角色权限控制
- 混合检索与重排序
- 多文档上传、解析与管理
- 扩充评测集，区分开发集和独立测试集
- Docker Compose 一键启动、Linux 部署与 CI 自动测试
