"""Day 2 练习：推导式 / 切片 / 异常 / class / 装饰器概念。

今日目标（对照计划 D2 验收标准）：
  1. 会写列表推导式和字典推导式
  2. 理解 self 是什么
  3. 装饰器 = 包装函数（今天只看概念，能读懂即可）

运行方式同 Day 1。
"""

import functools
import json
import time

# ===========================================================================
# 第一部分：推导式（Comprehension）
#
# 语法：  [对x的表达式 for x in 来源 if 条件]
# 读法：  "我要一个列表，里面的每个元素是……，来自……，满足……"
# ===========================================================================


# 第 1 题：把下面的循环改写成列表推导式（一行）
def squares() -> list:
    """返回 1 到 10 的平方列表 [1, 4, 9, ..., 100]"""
    # result = []
    # for x in range(1, 11):
    #     result.append(x ** 2)
    return [x ** 2 for x in range(1, 11)]


# 第 2 题：带条件的推导式
def even_squares() -> list:
    """返回 1 到 20 中偶数的平方"""
    return list(x ** 2 for x in range(1, 21) if x % 2 == 0)


# 第 3 题：字典推导式
def word_lengths(words: list) -> dict:
    """示例: word_lengths(["ab", "c"]) -> {"ab": 2, "c": 1}
    把每个单词映射到它的长度"""
    return {word: len(word) for word in words}


# ===========================================================================
# 第二部分：切片（Day 1 第 2 题只用到 s[::-1]，今天系统练一遍）
# 回忆语法:  s[开始:结束:步长]，留空用默认值
# ===========================================================================


# 第 4 题：一组切片练习，全部用一行返回
def slice_practice(s: str):
    """对字符串 s 依次返回:
    前 3 个字符、后 3 个字符、反转、每隔 2 个取一个（从索引 0 开始）
    返回一个元组: (前三, 后三, 反转, 隔一个取)
    例如 s="abcdefghij" -> ("abc", "hij", "jihgfedcba", "acegi")
    """
    return s[:3],s[-3:],s[::-1],s[::2]

# 第 5 题：切片的"浅拷贝"陷阱（重要，面试偶尔会问）
def copy_trap():
    """先预测：下面代码打印什么？为什么？
    然后实际运行验证，把答案写在注释里。

    a = [1, 2, 3]
    b = a          # 这行和 b = a[:] 有什么区别？
    b.append(4)
    print(a)

    c = [1, 2, 3]
    d = c[:]
    d.append(4)
    print(c)
    """
    # 预测：[1,2,3,4] [1,2,3]
    # 实际：[1, 2, 3, 4] [1, 2, 3]

# ===========================================================================
# 第三部分：异常（try / except / finally / raise）
#
# 今天写后端每天都会用：LLM 返回格式不对、网络超时、文件不存在……
# 原则：只捕获你预期会发生的异常类型，不要裸 except（会吞掉所有错误）
# ===========================================================================


# 第 6 题：容错解析
def parse_ints(items: list) -> list:
    """把列表里的元素转成 int，转不了的跳过
    示例: parse_ints(["1", "x", "3"]) -> [1, 3]
    提示: 用 try/except ValueError 包住 int(x) 的转换
    """
    result = []
    for item in items:
        try:
            result.append(int(item))
        except ValueError:
            continue
    return result

# 第 7 题：主动抛异常 + finally
def divide(a, b):
    """a / b，但 b 为 0 时 raise ValueError("除数不能为0")
    无论是否出错，都打印 "计算结束"（想想哪个关键字保证一定执行）
    """
    try:
        if b == 0:
            raise ValueError("除数不能为0")
        return a / b
    finally:
        print("计算结束")

# ===========================================================================
# 第四部分：class（今天重头戏，D2 验收核心：理解 self）
#
# 为什么后端要写 class？第 4 天起你会写 "SearchClient"、"LLMClient"，
# 它们都是 class：把"数据 + 操作数据的函数"打包在一起。
# ===========================================================================


# 第 8 题：定义你的第一个类
class SearchResult:
    """一条搜索结果：标题、链接、摘要。

    #   1. 写 __init__(self, title, url, snippet)，把三个参数存到 self 的属性上
    #   2. 写方法 summary(self)，返回 "《标题》 摘要(截断到30字) -> 链接" 格式的字符串
    #   3. 写 __repr__(self)，返回方便调试的字符串，如 SearchResult(标题=..., url=...)

    用法示例:
        r = SearchResult("FastAPI 教程", "https://example.com", "FastAPI 是一个现代框架……")
        print(r.summary())
    """

    def __init__(self, title, url, snippet):
        self.title = title
        self.url = url
        self.snippet = snippet

    def summary(self):
        return "《" + self.title + "》" + self.snippet[:30] + "->" + self.url

    def __repr__(self):
        return f"SearchResult(标题={self.title}, url={self.url})"

# 第 8 题的思考题（不用写代码，能答出来就算过）：
# self 到底是什么？为什么方法第一个参数必须是 self？
# self就是对象本身；因为python会自动把调用者塞进来
# 调用 r.summary() 时，r 去哪了？
# r就是self


# ===========================================================================
# 第五部分：装饰器（只看概念，读懂即可）
#
# 定义：装饰器 = 一个"接收函数、返回新函数"的函数，用来在不改原函数
# 代码的前提下给它加功能（日志、计时、缓存……）。
# 第 12 天做缓存、第 4 天 FastAPI 的路由 @app.get("/chat") 全是这个。
# ===========================================================================


# 下面是一个现成的装饰器，请先读懂它，再完成第 9 题
def log_time(func):
    """打印函数跑了多少毫秒的装饰器"""

    @functools.wraps(func)   # 保留原函数的名字等信息（现在不用深究）
    def wrapper(*args, **kwargs):   # *args, **kwargs = "任何参数原样转发"（先混眼熟）
        start = time.time()
        result = func(*args, **kwargs)   # 关键：在这里调用"被包装的函数"
        elapsed = (time.time() - start) * 1000
        print(f"{func.__name__} 耗时 {elapsed:.1f}ms")
        return result
    return wrapper


# 第 9 题：使用装饰器
@log_time
def slow_add(a, b):
    time.sleep(0.2)   # 假装这个函数很慢
    return a + b


# print(slow_add(1, 2))

# 然后回答（写注释）：
# 1. @log_time 写在 def 上面，实际上相当于 slow_add = ______(slow_add)？（填函数名）
# 相当于slow_add = log_time(slow_add)
# 2. wrapper 里的 func 指向谁？
# func指向原函数
# 3. 如果不写 @log_time，而是用普通赋值达到同样效果，该怎么写一行代码？


if __name__ == "__main__":
    # 写完一题取消对应注释验证

    # print(squares())
    # print(even_squares())
    # print(word_lengths(["ab", "c", "python"]))
    # print(slice_practice("abcdefghij"))
    # copy_trap()
    # print(parse_ints(["1", "x", "3", "10"]))
    # print(divide(10, 2))
    # print(divide(10, 0))
    # r = SearchResult("FastAPI 教程", "https://example.com", "FastAPI 是一个现代框架……")
    # print(r.summary())
    # print(r.__repr__())
    print(slow_add(1, 2))
    pass
