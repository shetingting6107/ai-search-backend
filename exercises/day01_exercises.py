"""Day 1 练习：Python 语法基础。

用法：每写完一题，把文件底部的注释去掉，运行
    python3 day01_exercises.py
看输出是否符合预期。

注意：所有题目都不许用现成高级函数偷懒（每题单独说明），
语法可以查，但思路先自己想 10 分钟。
"""
import json


# ---------------------------------------------------------------------------
# 第 1 题：打印 1 到 100 里的所有偶数
# 要求：用 for + if；体会 range() 的用法
# ---------------------------------------------------------------------------


def print_evens():
    # TODO: 在这里写代码
    for num in range(2, 101, 2):
        print(num)
    pass


# ---------------------------------------------------------------------------
# 第 2 题：字符串反转
# 示例: reverse_string("hello") -> "olleh"
# 要求：用切片一行搞定；切片语法 s[开始:结束:步长] 和 Java 的 substring 很不一样
# ---------------------------------------------------------------------------


def reverse_string(s: str) -> str:
    # TODO
    return s[::-1]


# ---------------------------------------------------------------------------
# 第 3 题：统计列表里每个元素出现的次数
# 示例: count_items(["a", "b", "a"]) -> {"a": 2, "b": 1}
# 要求：用字典做计数器；不许用 collections.Counter
# ---------------------------------------------------------------------------


def count_items(items: list) -> dict:
    # TODO
    count = {}
    for item in items:
        count[item] = count.get(item, 0) + 1
    return count

# ---------------------------------------------------------------------------
# 第 4 题：判断回文（正着读和反着读一样）
# 示例: is_palindrome("level") -> True; is_palindrome("python") -> False
# 提示：可以调用第 2 题的函数
# ---------------------------------------------------------------------------


def is_palindrome(s: str) -> bool:
    # TODO
    reverse = s[::-1]
    return reverse == s


# ---------------------------------------------------------------------------
# 第 5 题：列表去重，并保持原来的顺序
# 示例: dedup([3, 1, 3, 2, 1]) -> [3, 1, 2]
# 提示：dict 在 Python 3.7+ 里保持插入顺序，这个特性很常用
# ---------------------------------------------------------------------------


def dedup(items: list) -> list:
    # TODO
    return list(dict.fromkeys(items))

# ---------------------------------------------------------------------------
# 第 6 题：合并两个字典，遇到相同 key 后者覆盖前者
# 示例: merge_dicts({"a": 1, "b": 2}, {"b": 9, "c": 3}) -> {"a": 1, "b": 9, "c": 3}
# ---------------------------------------------------------------------------


def merge_dicts(d1: dict, d2: dict) -> dict:
    # TODO
    #res = d1.copy()
    #for key in d2:
     #   res[key] = d2[key]
    #return res
    #第二种解法
    #return d1|d2
    #第三种解法
    return {**d1, **d2}

# ---------------------------------------------------------------------------
# 第 7 题：读文本文件，返回行数
# 要求：用 with open(...) as f: 的写法（会自动关闭文件，面试常问）
# 文件不存在时返回 0，不许让程序崩溃——想想 try/except
# ---------------------------------------------------------------------------


def count_lines(filepath: str) -> int:
    # TODO
    try:
        with open(filepath) as f:
            count = 0
            for _ in f:
                count += 1
            return count
    except FileNotFoundError:
        return 0


# ---------------------------------------------------------------------------
# 第 8 题：返回列表的最大值和最小值（不许用 max/min/sorted）
# 示例: min_max([4, 1, 9, -2]) -> (-2, 9)
# 提示：返回值是一个元组 tuple，想想怎么"一次返回两个值"
# ---------------------------------------------------------------------------


def min_max(nums: list):
    # TODO
    if not nums:
        return 0, 0
    min_val = nums[0]
    max_val = nums[0]
    for num in nums:
        if num < min_val:
            min_val = num
        elif num > max_val:
            max_val = num
    return min_val, max_val

# ---------------------------------------------------------------------------
# 第 9 题：把嵌套列表拍平
# 示例: flatten([[1, 2], [3], [4, 5]]) -> [1, 2, 3, 4, 5]
# 提示：双层 for 循环，或用列表推导式一行写完（推导式今天先接触一下）
# ---------------------------------------------------------------------------


def flatten(nested: list) -> list:
    # TODO
    res = []
    for sub in nested:
        for item in sub:
            res.append(item)
    return res

# ---------------------------------------------------------------------------
# 第 10 题：解析 JSON 字符串，取出指定字段
# 示例: extract_name('{"user": {"name": "Tom", "age": 20}}') -> "Tom"
# 提示：用内置的 json 模块，JSON 和 Python 的 dict/list 几乎一一对应
# ---------------------------------------------------------------------------


def extract_name(json_str: str) -> str:
    # TODO
    dic = json.loads(json_str)
    return dic["user"]["name"]

# ===========================================================================
# 验收程序：读 articles.json，统计所有 content 里词频最高的前 10 个词
#
# 要求：
#   1. 用 json.load 读文件（文件和本脚本在同一目录）
#   2. 把所有 content 拼成一个长字符串，按空白切分成单词列表
#   3. 统计每个单词出现次数（统一转小写；标点需要处理，
#      提示：str.replace 或 str.strip 可以把 ", . ? !" 之类去掉）
#   4. 按次数从高到低排序，取前 10 个，打印成 "词: 次数" 的格式
#
# 说明：这里用的是英文文章，因为按空格切词最简单。
# 中文文本没法直接按空格切词（需要 jieba 分词），这个坑第 3 周 RAG 时会遇到。
# ===========================================================================


def top_10_words() -> list:
    """返回 [(词, 次数), ...] 按次数降序的前 10 个。"""
    # TODO: 这是今天最重要的任务，独立完成
    try:
        with open("articles.json") as f:
            text = ""
            r = json.load(f)
            count = {}
            for item in r:
                text += item["content"].lower().rstrip() + " "
            words = text.split()
            for w in words:
                count[w] = count.get(w, 0) + 1
            result = sorted(count.items(), key=lambda x: x[1], reverse=True)
            return result[:10]
    except FileNotFoundError:
        return []


if __name__ == "__main__":
    # 写完一题就取消对应行的注释，运行验证

    # print_evens()
    # print(reverse_string("hello"))
    # print(count_items(["a", "b", "a"]))
    # print(is_palindrome("level"), is_palindrome("python"))
    # print(dedup([3, 1, 3, 2, 1]))
    # print(merge_dicts({"a": 1, "b": 2}, {"b": 9, "c": 3}))
    # print(count_lines("some_file.txt"))
    # print(min_max([4, 1, 9, -2]))
    # print(flatten([[1, 2], [3], [4, 5]]))
    # print(extract_name('{"user": {"name": "Tom", "age": 20}}'))

    # 验收：全部 10 题做完后再跑这个
    # for word, n in top_10_words():
    #     print(f"{word}: {n}")
    pass
