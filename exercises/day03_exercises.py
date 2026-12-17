"""Day 3 练习：async/await + httpx（今天新概念最多，预计 2-3 小时）

今日目标（对照计划 D3 验收标准）：
  1. 理解 async/await 的思维方式：等待的时候去干别的
  2. 会用 asyncio.gather 并发执行
  3. 用 httpx 并发请求 3 个 URL 并计时

开始前先装 httpx（在项目 .venv 里，终端执行一次即可）：
    source .venv/bin/activate
    pip install httpx
"""

import asyncio
import time

# httpx 还没装的话先装（见文件顶部说明），装完取消下面注释
import httpx
from httpx import AsyncClient


# ===========================================================================
# 第一部分：同步 vs 异步的思维差异（不用网络，先把脑子掰过来）
#
# 场景设定：你要烧两壶水（每壶 3 秒），烧完才能泡茶。
# 同步：站着等第一壶 → 泡第一杯 → 站着等第二壶 → 泡第二杯。共 6 秒。
# 异步：两壶同时烧 → 哪壶开泡哪杯。共 3 秒。
# ===========================================================================


# 第 1 题：先写同步版，跑出"烧水"的总耗时
def brew_sync():
    """模拟：串行烧两壶水，各 3 秒。返回总耗时（秒）。"""
    start = time.time()
    time.sleep(3)
    time.sleep(3)
    return time.time() - start


# 第 2 题：异步版烧水
async def heat_pot(name: str, seconds: int):
    """烧水：等待 seconds 秒，期间 CPU 可以去做别的事
    （对比 time.sleep，这里要用 asyncio.sleep，想想为什么）"""
    await asyncio.sleep(seconds)
    print(f"{name}烧好了")
    pass


async def brew_async():
    """并发烧两壶水：总耗时应该接近 3 秒，而不是 6 秒。
    用 asyncio.gather 同时启动两个 heat_pot 任务。"""
    start = time.time()
    await asyncio.gather(heat_pot("pot1", 3), heat_pot("pot2", 3))
    return time.time() - start


# 第 3 题：运行入口
# 为什么 brew_async() 不能像普通函数那样直接调用？
# 试试直接 print(brew_async()) 会发生什么，把现象和原因写在注释里。
# 现象：报错，RuntimeWarning: coroutine 'brew_async' was never awaited
# 原因：brew_async()有async修饰，说明这是一个清单，需要统一调度
# 正确姿势：
# if __name__ == "__main__":
#     print(f"同步烧水: {brew_sync():.1f} 秒")
#     print(f"异步烧水: {asyncio.run(brew_async()):.1f} 秒")
#     pass


# ===========================================================================
# 第二部分：httpx 实战（计划的验收标准）
# ===========================================================================


# 第 4 题：单个请求
async def fetch_one(client, url: str) -> str:
    """用 client.get(url) 发请求，返回响应文本的前 100 字符。
    httpx 的 AsyncClient 用法：
        async with httpx.AsyncClient() as client:
            resp = await client.get(url)
            resp.status_code / resp.text
    """

    resp = await client.get(url)
    print(f"状态码：{resp.status_code} + 文本长度：{len(resp.text)}")
    return f"状态码：{resp.status_code} + " + resp.text[:100]
    pass


# 第 5 题：并发请求 3 个 URL 并计时（D3 验收程序）
async def fetch_three() -> float:
    """并发请求下面 3 个网址，返回总耗时（秒）。
    要求：
      1. 创建一个 AsyncClient（async with 包住整个过程）
      2. 用 asyncio.gather 并发发起 3 个 fetch_one
      3. 打印每个网址的状态码和文本长度
      4. 打印总耗时
    """
    urls = [
        "https://example.com",
        "https://www.baidu.com",
        "https://httpbin.org/get",
    ]
    start = time.time()
    async with AsyncClient() as client:
        # result = await asyncio.gather(
        #     *[fetch_one(client, u) for u in urls]
        # )
        for url in urls:
            resp = await fetch_one(client, url)
    return time.time() - start

if __name__ == "__main__":
    print(f"运行时长{asyncio.run(fetch_three()):.1f}秒")
    pass


# 第 6 题（对比实验，面试素材）：把第 5 题改成串行（一个 await 完再下一个），
# 对比两种方式的耗时，把数据写在注释里——这就是 D17"对比实验"的雏形。
# 写 fetch_three_serial()，记录结果：
#   并发耗时: 3.1 秒
#   串行耗时: 5.3 秒
#   结论：并发会同时执行任务，并按照放入任务的顺序返回结果、当执行耗时任务到await时，将此任务挂起，执行下一个任务。当结果返回时，自动执行await后到内容；而串行会等待任务完成之后再执行下一个任务

# ===========================================================================
# 思考题（不用写代码，能用自己的话回答就算掌握）：
# 1. asyncio.sleep 和 time.sleep 的差别是什么？（提示：一个"占着CPU死等"，一个"让出控制权"）
# asyncio.sleep会让出CPU资源，给其它方法调用；time.sleep会占用资源，直到sleep时间结束
# 2. await 关键字到底在等什么？等的时候线程在干什么？
# awiat在等待async函数返回结果；等待的时候线程将资源分配给其它等待CPU资源的函数
# 3. asyncio.gather 返回的结果顺序和传入的任务顺序一致吗？
# 返回结果和传入任务的顺序是一致的
# 4. async def 的函数直接调用会返回什么？为什么需要 asyncio.run？
# 直接调用相当于只有一份清单，而不会被执行；因为需要放在统一调度中被调用
# ===========================================================================
