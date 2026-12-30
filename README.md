# AI 搜索助手

一句话提问 → 自动拆解 → 联网搜索 → 带引用的汇总答案。
Flutter 双端 App + Python FastAPI 后端。

## 当前进度

- [x] Day 1：Python 环境 + 语法基础 + 10 道练习 + 「读 JSON 统计词频」
- [x] Day 2：推导式/切片/异常/class/装饰器概念
- [x] Day 3：async/await + httpx 并发请求（并发 3.1s vs 串行 5.3s）
- [x] Day 4：FastAPI `/chat` 接口 + DeepSeek API 打通链路（curl 全链路通，延迟 2-3s）
- [x] Day 5：SSE 流式输出 + SQLite 调用日志
- [x] Day 6：Pydantic 结构化输出 + 解析失败重试与降级
- [x] Day 7：代码分层整理（router / service / client）
- [x] Day 9：手写 agent 循环（规划 → 搜索 → 反思，限 3 轮）
- [x] Day 10：引用编号合法性校验（防幻觉引用）
- [x] Day 11：多轮追问（记忆 = 历史摘要 + 最近 5 轮原文 + token 截断）
- [x] Day 12：缓存（相同问题 24h 命中，重复问题零 LLM 调用）
- [x] Day 13：20 条日常问题评测集 + 逐条跑分脚本（eval 表格 v1）
- [x] Day 14：缓冲日——修 eval 暴露的三处问题，重跑 eval 出 v2 表对比

## 本周进展（每周日更新）

-Day 6（12-21）：结构化输出上线，100 次真实调用失败率 0%（标准 <5%）；system prompt + response_format 双保险有效。
-Day 14(12.30): 表格v1修复至v2，修复了直答问题误捕、预期调整（不搜索也能答对的问题不强制搜索）、prompt添加搜索词时间硬规则、异常情况记录异常类型。v1发现的问题在v2上均已修复。

### Week 1（进行中）

- Day 1（12-11）：项目目录建好，开始语法学习。

## 遇到的问题与解决方式

（每周日记录）

## 目录结构

```
app/                  FastAPI 后端（D4 起）
├── main.py           入口：组装 app、挂路由
├── api/chat.py       路由层：HTTP 接口定义
├── services/         业务层
│   ├── chat_service.py   对话业务（LLM 调用、流式、落库）
│   └── planner.py        搜索规划（结构化输出 + 重试降级，D6）
├── clients/          客户端层：与外部 API 通信
│   ├── llm.py            DeepSeek 客户端
│   └── search.py         搜索客户端（D8 实现）
├── schemas.py        数据契约：Pydantic 请求/响应模型
└── database.py       数据层：SQLite 调用日志
exercises/            第 1 周 Python 练习
requirements.txt      依赖清单
```

启动：`uvicorn app.main:app --reload`（项目根目录）
