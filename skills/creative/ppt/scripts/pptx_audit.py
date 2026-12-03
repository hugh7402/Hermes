#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""成品 PPT 审阅探针（只读，不修改文件）

用法：
    python3 pptx_audit.py <file.pptx> [--old-terms 数据运营,运营任务] [--new-term 数据资源]

输出六块，对应人工评审要看的东西：
  ① 占位符与编辑痕迹     ② 重复标点 / 半角混入 / 编号标点混用
  ③ 引号与括号全半角     ④ 跨页重复整段（复制粘贴事故）
  ⑤ 各页「N 项」汇总     ⑥ 标题体例

一并 dump 每页文字＋坐标（--dump）。

🚨 GROUP 子元素的 left/top 是组内子坐标系的值（大量 y0.00 x0.00），
   报位置时只能用顶层形状的坐标；本脚本对组内元素只给文字、不给坐标。
"""
import argparse
import re
import sys
from collections import defaultdict

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

CJK = r'\u4e00-\u9fff'


def walk(shapes):
    """递归展开：yield (shape, in_group)"""
    for sh in shapes:
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            for x in walk(sh.shapes):
                yield x[0], True
        else:
            yield sh, False


def page_texts(slide):
    """返回 [(text, top_in, left_in, in_group)]，按 y,x 排序"""
    items = []
    for sh, in_grp in walk(slide.shapes):
        if not sh.has_text_frame:
            continue
        t = sh.text_frame.text
        if not t or not t.strip():
            continue
        top = round((sh.top or 0) / 914400, 2)
        left = round((sh.left or 0) / 914400, 2)
        items.append((t, top, left, in_grp))
    items.sort(key=lambda r: (r[1], r[2]))
    return items


def flat(items):
    return '\n'.join(t for t, *_ in items)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pptx')
    ap.add_argument('--old-terms', default='数据运营',
                    help='逗号分隔的旧称，检查是否还有残留')
    ap.add_argument('--new-term', default='数据资源', help='统一后的新称')
    ap.add_argument('--dump', action='store_true', help='额外 dump 每页全文')
    a = ap.parse_args()

    prs = Presentation(a.pptx)
    n = len(prs.slides)
    pages = [page_texts(s) for s in prs.slides]
    texts = [flat(p) for p in pages]
    print(f'文档 {n} 页    {a.pptx}')

    # ── ① 占位符与编辑痕迹 ──
    print('\n══ ① 占位符与编辑痕迹 ══')
    ph = [r'X{2,}', r'待定', r'这里要写', r'加入.{0,6}截图', r'--\s*修改',
          r'\bTODO\b', r'【待补】', r'XX\s*个']
    hit = False
    for i, t in enumerate(texts, 1):
        for p in ph:
            for m in re.finditer(p, t):
                hit = True
                s = max(0, m.start() - 16)
                print(f'  P{i:<2d} 「{m.group()}」 … {t[s:m.end() + 20].replace(chr(10), "|")} …')
    if not hit:
        print('  无')

    # ── ② 重复标点 / 半角混入 / 编号标点混用 ──
    print('\n══ ② 标点异常 ══')
    rules = [
        (r'[。，、；！？]{2,}', '连续重复标点'),
        (r'[%s][;,)(:?!][%s]' % (CJK, CJK), '正文里夹半角标点'),
        (rf'(?:^|\n)\s*\d[。、]', '编号后用了句号/顿号（应为「.」或统一体例）'),
        (r'--', '双连字符（易与破折号混淆）'),
        (rf'[“「]\s', '引号内多了前导空格'),
        (r'、\s*）', '顿号后接右括号'),
        (rf'[，、]\s*\n', '行末悬空顿号/逗号'),
    ]
    hit = False
    for i, t in enumerate(texts, 1):
        for p, desc in rules:
            for m in re.finditer(p, t):
                hit = True
                s = max(0, m.start() - 18)
                print(f'  P{i:<2d} 【{desc}】 … {t[s:m.end() + 18].replace(chr(10), "|")} …')
    if not hit:
        print('  无')

    # ── ③ 引号 / 括号全半角 ──
    print('\n══ ③ 引号与括号全半角 ══')
    for i, t in enumerate(texts, 1):
        dq, cq, half_p, full_p = t.count('"'), t.count('“'), t.count('('), t.count('（')
        if dq or cq or half_p or full_p:
            flag = []
            if dq:
                flag.append(f'直引号 {dq}')
            if cq:
                flag.append(f'全角“ {cq}')
            if half_p:
                flag.append(f'半角( {half_p}')
            if full_p:
                flag.append(f'全角（ {full_p}')
            print(f'  P{i:<2d} ' + ' / '.join(flag))
    half_only = [i for i, t in enumerate(texts, 1) if t.count('(') and not t.count('（')]
    if half_only:
        print(f'  ⚠ 全篇仅半角括号的页：{half_only}')

    # ── ④ 跨页重复整段（复制粘贴事故）──
    print('\n══ ④ 跨页重复整段（≥60 字完全相同的段）══')
    seg = defaultdict(list)
    for i, t in enumerate(texts, 1):
        for para in set(t.split('\n')):
            p = para.strip()
            if len(p) >= 60:
                seg[p].append(i)
    dup = {k: v for k, v in seg.items() if len(v) > 1}
    if not dup:
        print('  无')
    for p, v in dup.items():
        print(f'  P{v} 同段：{p[:56]}…')
        print(f'       → 若这两页主题不同，几乎一定是复制后忘了改')

    # ── ⑤ 各页「N 项」汇总（供加总核对）──
    print('\n══ ⑤ 各页「N 项」清单（人工核对加总是否等于宣称总数）══')
    for i, t in enumerate(texts, 1):
        found = re.findall(r'(\d+)\s*项', t)
        if found:
            print(f'  P{i:<2d} {found}  合计 {sum(int(x) for x in found)}')

    # ── ⑥ 标题体例 ──
    print('\n══ ⑥ 标题体例（首行，看是否有一页跟其余不同构）══')
    for i, p in enumerate(pages, 1):
        top = next(((t, y) for t, y, x, g in p if not g and y < 0.6), None)
        if top:
            t = top[0].strip().split('\n')[0]
            print(f'  P{i:<2d} {t[:72]}')

    # ── ⑦ 旧称残留 ──
    olds = [x.strip() for x in a.old_terms.split(',') if x.strip()]
    if olds:
        print(f'\n══ ⑦ 旧称残留（应统一为「{a.new_term}」）══')
        hit = False
        for i, t in enumerate(texts, 1):
            for o in olds:
                if o in t:
                    hit = True
                    print(f'  P{i:<2d} 「{o}」×{t.count(o)}')
        if not hit:
            print(f'  无残留（全篇未出现 {"/".join(olds)}）')

    # ── dump ──
    if a.dump:
        print('\n══ 全文 dump ══')
        for i, p in enumerate(pages, 1):
            print(f'\n── 第 {i} 页 ──')
            for t, y, x, g in p:
                loc = 'group' if g else f'y{y:.2f} x{x:.2f}'
                print(f'  [{loc:>14s}] {t.replace(chr(10), "|")}')


if __name__ == '__main__':
    sys.exit(main())
