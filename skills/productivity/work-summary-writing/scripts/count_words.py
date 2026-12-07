#!/usr/bin/env python3
"""中式字数统计：同时报 Word 口径与含标点口径，并检查 ASCII 直引号残留。

为什么两个口径都要报：用户说"1500字以内"通常指 Word/WPS 的「字数」
（汉字逐字 + 数字串算1 + 英文单词算1，标点不计），但含标点的非空白字符数
会多 10–15%。按最严的那个压，才不会在对方换个方式数的时候露馅。

用法：
    python3 count_words.py 稿件.md --limit 1500
    python3 count_words.py 稿件.md            # 只报数，不判线
"""

import argparse
import re
import sys


def analyze(path: str, limit: int | None) -> int:
    t = open(path, encoding='utf-8').read()

    # 去掉 markdown 标记，只算正文
    body = re.sub(r'^#+\s*', '', t, flags=re.M)
    body = body.replace('**', '').strip()

    nows = re.sub(r'\s', '', body)
    han = re.findall(r'[\u4e00-\u9fff]', body)
    digits = re.findall(r'[0-9]+(?:[.,][0-9]+)*', body)
    latin = re.findall(r'[A-Za-z]+', body)
    word_count = len(han) + len(digits) + len(latin)

    print(f"  含标点非空白字符 : {len(nows)}")
    print(f"  汉字             : {len(han)}")
    print(f"  数字串           : {len(digits)}")
    print(f"  英文单词         : {len(latin)}")
    print(f"  ≈ Word 字数      : {word_count}   (汉字+数字串+英文)")

    # 引号检查：中文正文不应出现 ASCII 直引号
    ascii_q = body.count('"')
    left, right = body.count('\u201c'), body.count('\u201d')
    print(f"  ASCII 直引号     : {ascii_q}{'  ← 需替换为弯引号' if ascii_q else ''}")
    print(f"  弯引号 左/右     : {left} / {right}{'  ← 不成对' if left != right else ''}")

    rc = 0
    if limit is not None:
        strict_ok = len(nows) <= limit
        word_ok = word_count <= limit
        print()
        print(f"  上限 {limit}：含标点 {'✅' if strict_ok else '❌ 超 %d' % (len(nows)-limit)}  "
              f"| Word 口径 {'✅' if word_ok else '❌ 超 %d' % (word_count-limit)}")
        if not strict_ok:
            print(f"  还要再删 {len(nows)-limit} 个字符（按最严口径算）")
            rc = 1

    if ascii_q or left != right:
        rc = rc or 2
    return rc


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('path', help='稿件路径（md/txt）')
    ap.add_argument('--limit', type=int, default=None, help='字数硬上限')
    a = ap.parse_args()
    return analyze(a.path, a.limit)


if __name__ == '__main__':
    sys.exit(main())
