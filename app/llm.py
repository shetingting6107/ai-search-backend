"""LLM 客户端：封装对 DeepSeek API 的调用。

D2 你写过的 SearchResult 是第一个 class，这是第二个，也是项目里最重要的 class 之一。
D8 封装搜索客户端、D9 的 agent 循环，都会反复调用这里的 ask()。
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
          1. 构造 headers（字典）：
               Authorization: "Bearer " + self.api_key
               Content-Type: "application/json"
          2. 构造 json body（字典）：
               {"model": MODEL,
                "messages": [{"role": "user", "content": question}]}
          3. 发请求（回忆 D3 的 fetch_one，差别是 POST + 带参数）：
               async with httpx.AsyncClient(timeout=60) as client:
                   resp = await client.post(BASE_URL, headers=headers, json=body)
          4. 检查状态码不是 200 时抛出异常（先 raise RuntimeError(resp.text)）
          5. 解析返回的 JSON（D1 第 10 题的技能）：
               data = resp.json()
               答案在 data["choices"][0]["message"]["content"]
               返回它
        提示：官方文档 https://api-docs.deepseek.com/zh-cn/api/create-chat-completion
              （请求/响应参数说明页，左侧导航有各语言调用示例）
        """
        headers = {"Authorization": "Bearer " + self.api_key,
                  "Content-Type": "application/json"}
        body = {"model": MODEL, "messages": [{"role": "user", "content": question}]}
        async with httpx.AsyncClient(timeout=60) as client:
            reap = await client.post(BASE_URL, headers = headers, json=body)
            if reap.status_code != 200:
                raise RuntimeError(reap.text)
            data = reap.json()
            return data["choices"][0]["message"]["content"]

    async def ask_json(self, question: str, system: str) -> str:
        """结构化版 ask：强迫模型只输出 JSON（D6）。
        和 ask() 几乎一样，只有两处差别：
          1. body 里多一个键 "response_format": {"type": "json_object"}
             （DeepSeek 文档里有这个参数，保证输出是合法 JSON）
          2. messages 里加一条 system 消息，告诉模型该输出什么格式
        返回的是 JSON 字符串（还没解析），解析交给 structured.py。
        """
        headers = {"Authorization": "Bearer " + self.api_key,
                   "Content-Type": "application/json"}
        body = {"model": MODEL, "messages": [{"role": "system", "content": system},{"role": "user", "content": question}],
                "response_format": {"type": "json_object"}}
        async with httpx.AsyncClient(timeout=60) as client:
            reap = await client.post(BASE_URL, headers=headers, json=body)
            if reap.status_code != 200:
                raise RuntimeError(reap.text)
            data = reap.json()
            return data["choices"][0]["message"]["content"]

    async def stream_ask(self, question: str, stats: dict):
        """流式版 ask：让答案逐字往外蹦（D5 核心）。

        用法（异步生成器）：
            async for text in client.stream_ask(question, stats):
                ...把 text 发给前端...

        stream=True 时 DeepSeek 不再返回一个大 JSON，而是持续推送
        一行行的 SSE 数据，每行长这样：
            data: {"choices": [{"delta": {"content": "Python"}}], ...}
        结尾有一行：
            data: [DONE]
        传了 stream_options.include_usage=True 时，最后一个数据块还带 usage。
          1. body 在 ask() 的基础上加两个键：
               "stream": True
               "stream_options": {"include_usage": True}
          2. 用 httpx 的流式模式发 POST（和 ask 的关键区别）：
               async with httpx.AsyncClient(timeout=60) as client:
                   async with client.stream("POST", BASE_URL, headers=headers, json=body) as resp:
                       async for line in resp.aiter_lines():
          3. 对每一行 line：
               - 不以 "data:" 开头的行跳过
               - 去掉 "data:" 前缀后 strip()，如果是 "[DONE]" 就 break
               - json.loads() 解析（所以文件顶部加了 import json）
               - 如果这行有 chunk["usage"]：把 token 数字存进 stats（字典，
                 stats["prompt_tokens"] = ...），continue
               - 取出 chunk["choices"][0]["delta"] 里的 "content"
                 （注意可能为 None，用 (delta.get("content") or "") 兜底）
               - 有内容就 yield 它
        """
        headers = {"Authorization": "Bearer " + self.api_key,
                   "Content-Type": "application/json"}
        body = {"model": MODEL, "messages": [{"role": "user", "content": question}],
                "stream": True, "stream_options": {"include_usage": True}}
        async with httpx.AsyncClient(timeout=60) as client:
            async with client.stream("POST", BASE_URL, headers=headers, json=body) as resp:
                async for line in resp.aiter_lines():
                    if line is None or not line.startswith("data:"):
                        continue
                    payload = line[5:].strip()
                    if payload == '[DONE]':
                        break
                    chunk = json.loads(payload)
                    if chunk["usage"] is not None:
                        stats["prompt_tokens"] = chunk["usage"]["prompt_tokens"]
                        stats["completion_tokens"] = chunk["usage"]["completion_tokens"]
                        continue
                    content = chunk["choices"][0]["delta"]["content"] or ""
                    if content :
                        yield content

        pass