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

## 本周进展（每周日更新）

-Day 6（12-21）：结构化输出上线，100 次真实调用失败率 0%（标准 <5%）；system prompt + response_format 双保险有效。

### Week 1（进行中）

- Day 1（12-11）：项目目录建好，开始语法学习。

## 遇到的问题与解决方式

（每周日记录）

## 目录结构

- `app/` —— FastAPI 后端（D4 起）：`main.py` 接口入口，`llm.py` LLM 客户端，`database.py` SQLite 日志
- `exercises/` —— 第 1 周 Python 练习
- `requirements.txt` —— 依赖清单
