"""LLM 客户端：封装对 DeepSeek API 的调用（从 llm.py 迁入 clients/ 层，D7）。

这一层的职责：只管"怎么和 DeepSeek 说话"——认证、请求格式、流式解析。
不关心问题从哪来、答案拿去干嘛（那是 service 层的事）。
"""

import json

import httpx

# DeepSeek 的接口地址（OpenAI 兼容格式）
BASE_URL = "https://api.deepseek.com/v1/chat/completions"
MODEL = "deepseek-flash"   # 官方当前可选: deepseek-flash(便宜快) / deepseek-v4-pro(强且贵)


class LLMClient:
    def __init__(self, api_key: str):
        self.api_key = api_key

    async def ask(self, question: str) -> str:
        """把用户问题发给 DeepSeek，返回答案文本。

        提示：官方文档 https://api-docs.deepseek.com/zh-cn/api/create-chat-completion
              （请求/响应参数说明页，左侧导航有各语言调用示例）
        """
        headers = {"Authorization": "Bearer " + self.api_key,
                   "Content-Type": "application/json"}
        body = {"model": MODEL, "messages": [{"role": "user", "content": question}]}
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(BASE_URL, headers=headers, json=body)
            if resp.status_code != 200:
                raise RuntimeError(resp.text)
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    async def ask_json(self, question: str, system: str) -> str:
        """结构化版 ask：强迫模型只输出 JSON（D6）。

        和 ask() 几乎一样，只有两处差别：
          1. body 里多一个键 "response_format": {"type": "json_object"}
          2. messages 里加一条 system 消息，告诉模型该输出什么格式
        返回的是 JSON 字符串（还没解析），解析交给 services/planner.py。
        """
        headers = {"Authorization": "Bearer " + self.api_key,
                   "Content-Type": "application/json"}
        body = {"model": MODEL, "messages": [{"role": "system", "content": system},
                                             {"role": "user", "content": question}],
                "response_format": {"type": "json_object"}}
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(BASE_URL, headers=headers, json=body)
            if resp.status_code != 200:
                raise RuntimeError(resp.text)
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    async def stream_ask(self, question: str, stats: dict):
        """流式版 ask：让答案逐字往外蹦（D5 核心）。

        用法（异步生成器）：
            async for text in client.stream_ask(question, stats):
                ...把 text 发给前端...

        stream=True 时 DeepSeek 持续推送一行行的 SSE 数据：
            data: {"choices": [{"delta": {"content": "Python"}}], ...}
        结尾是 "data: [DONE]"；传了 stream_options.include_usage=True 时，
        最后一个数据块还带 usage（token 用量）。
        """
        headers = {"Authorization": "Bearer " + self.api_key,
                   "Content-Type": "application/json"}
        body = {"model": MODEL, "messages": [{"role": "user", "content": question}],
                "stream": True, "stream_options": {"include_usage": True}}
        async with httpx.AsyncClient(timeout=60) as client:
            async with client.stream("POST", BASE_URL, headers=headers, json=body) as resp:
                async for line in resp.aiter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    payload = line[5:].strip()
                    if payload == "[DONE]":
                        break
                    chunk = json.loads(payload)
                    if chunk["usage"] is not None:
                        stats["prompt_tokens"] = chunk["usage"]["prompt_tokens"]
                        stats["completion_tokens"] = chunk["usage"]["completion_tokens"]
                        continue
                    content = chunk["choices"][0]["delta"]["content"] or ""
                    if content:
                        yield content
