"""LLM 客户端：封装对 DeepSeek API 的调用。

D2 你写过的 SearchResult 是第一个 class，这是第二个，也是项目里最重要的 class 之一。
D8 封装搜索客户端、D9 的 agent 循环，都会反复调用这里的 ask()。
"""
from email import header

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