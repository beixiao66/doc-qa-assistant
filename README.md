# 校园服务问答助手（Campus FAQ RAG Assistant）

一个基于 Markdown 知识资料的检索增强生成（RAG）问答项目。

程序会读取知识文档，按标题切分成知识块，根据用户问题检索最相关的段落，再调用通义千问模型基于资料回答，并标注出处。资料中没有答案时，程序会明确拒答，而不是让模型自由发挥。

## 功能特点

- 按 Markdown 二级标题（`## `）切分知识块
- 缓存知识块，避免每次提问重复读取和切分文件
- 使用字符二元组 + 主题关键词进行检索
- 只把检索到的资料交给模型，减少幻觉
- 回答末尾标注出处
- 资料不足时返回“资料中没有相关信息”
- 支持命令行连续问答
- 提供 FastAPI 接口和 Swagger 文档
- 提供简单网页聊天界面
- 包含 10 道题的评测脚本和 15 个单元测试

## 技术栈

- Python 3.13
- FastAPI + Pydantic
- OpenAI Python SDK（阿里云百炼 OpenAI 兼容接口）
- 通义千问 `qwen-plus`
- python-dotenv
- unittest
- 原生 HTML / CSS / JavaScript

## 工作流程

```text
knowledge/campus_faq.md
        │
        ▼
split_into_chunks()          按 ## 标题切块
        │
        ▼
load_chunks()                使用 @cache 缓存
        │
        ▼
rank_chunks()                二元组匹配 + 主题关键词加权
        │
        ▼
answer_question()            把最相关的一块资料交给 qwen-plus
        │
        ▼
回答 + 出处                   命令行 / API / 网页展示
```

## 项目结构

```text
doc-qa-assistant/
├── knowledge/
│   └── campus_faq.md          练习用校园资料
├── static/
│   └── index.html             网页聊天界面
├── answer.py                  提示词、模型调用、命令行入口
├── api.py                     FastAPI 接口
├── chunk_docs.py              Markdown 切块
├── retrieve.py                检索与打分
├── evaluate.py                10 题端到端评测
├── test_retrieval.py          切块与检索单元测试
├── test_api.py                API 单元测试
├── smoke_test.py              最小模型调用验证脚本
├── read_docs.py               读取 Markdown 的练习脚本
├── .env.example               环境变量模板
├── .gitignore
├── requirements.txt
└── README.md
```

## 快速开始

### 1. 创建并准备虚拟环境

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. 配置 API Key

复制模板：

```powershell
Copy-Item .env.example .env
```

打开 `.env`，填入自己的阿里云百炼 API Key：

```env
DASHSCOPE_API_KEY=你的真实密钥
```

`.env` 已被 `.gitignore` 忽略，不会被提交到 Git。

### 3. 命令行运行

```powershell
.venv\Scripts\python.exe answer.py
```

输入问题即可，例如：

```text
请输入问题：图书馆周末几点开门？
检索结果：图书馆（14 分）
问题：图书馆周末几点开门？
周末 9:00–18:00 开放。
出处：图书馆
```

输入 `exit` 或 `quit` 退出。

### 4. 启动 API 和网页

```powershell
.venv\Scripts\python.exe -m uvicorn api:app --reload
```

- 网页界面：<http://127.0.0.1:8000/>
- Swagger 文档：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/health>

## API 说明

### GET /health

响应：

```json
{"status": "ok"}
```

### POST /ask

请求体：

```json
{"question": "图书馆周末几点开门？"}
```

响应示例：

```json
{
  "question": "图书馆周末几点开门？",
  "answer": "周末 9:00–18:00 开放。\n出处：图书馆",
  "source": "图书馆",
  "score": 14
}
```

- 空问题返回 `400`
- 缺少 `question` 字段返回 `422`
- 没有匹配资料时 `source` 为 `null`，`score` 为 `0`

## 检索方案

当前使用一个可解释的轻量检索基线：

1. 把问题和知识块切成相邻两字的二元组，例如“图书馆”切成“图书”“书馆”。
2. 计算问题和知识块共有的二元组数量，作为字面得分。
3. 使用 `TOPIC_KEYWORDS` 主题词表识别问题与知识块所属主题，同一主题加 10 分。
4. 按总分从高到低排序，取第一名作为参考资料。

示例：

```text
问题：借的书最晚多久要还？
字面得分：0
主题匹配：命中“图书馆”主题，+10 分
最终找到：图书馆
```

这种方法简单、透明、可离线运行，不依赖向量数据库。但它依赖手工维护的主题词表，对词表之外的全新说法可能失效。

## 评测

`evaluate.py` 内置 10 道题：

- 8 道可回答题：检查检索来源、答案关键信息、出处
- 2 道不可回答题：检查模型是否拒答

运行评测会真实调用模型 10 次：

```powershell
.venv\Scripts\python.exe evaluate.py
```

### 迭代记录

| 阶段 | 检索命中 | 回答通过 | 主要改动 |
| --- | --- | --- | --- |
| 初始基线 | 8/10 | 7/10 | 二元组字面检索 + 初版提示词 |
| 强化提示词 | 8/10 | 8/10 | 要求保留完整时间范围和原句，修复漏答 18:00 |
| 增加主题检索 | 10/10 | 10/10 | 将“借书、还书、续借”等映射到图书馆主题 |

当前 10 道固定评测题全部通过。

注意：评测集很小，且由项目作者自建，结果只说明当前这 10 道题通过，不代表对所有问题都准确。

## 单元测试

```powershell
.venv\Scripts\python.exe -m unittest discover -v
```

当前共 15 个测试，全部通过：

- `test_retrieval.py`：9 个，覆盖 Markdown 切块、二元组、主题识别、排序、无关问题 0 分
- `test_api.py`：6 个，覆盖健康检查、空问题、缺少字段、正常回答、无关问题和空格清理

单元测试使用 `unittest.mock.patch` 替代真实模型调用，不消耗 API 额度。

## 已知限制

- 知识库只有一份虚构资料，共 4 个知识块，规模很小
- 主题检索依赖手工编写的关键词表，换到新领域需要补充词表
- 只取检索分数最高的一块资料，跨多个章节的问题可能回答不全
- 评测集只有 10 题，关键词判定规则较简单
- 未实现多轮对话记忆、流式输出、文档上传和用户鉴权
- 目前只适合本地演示，还没有部署到公网

## 后续改进方向

- 引入文本向量模型和向量检索，与现有主题检索做混合检索对比
- 扩充知识文档和评测集，增加改写问法、同义问法和跨章节问题
- 增加文档上传与自动切分
- 增加流式输出和多轮对话
- 添加 Dockerfile 和云端部署配置