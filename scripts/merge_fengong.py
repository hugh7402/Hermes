#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""把「平台建设分工表」「运营分工表」合并成单表

两表列结构并不一致（运营表无「是否成品软件」，其后各列左移一位），
所以按**列名**取，不按列位置硬套。

输出 8 列：来源 / 序号 / 分类 / 模块 / 系统 / 子系统 / 建设内容 / 分工
  - 表里原列名是「板块」，按用户口径输出为「模块」
  - **序号保留原表编号，不重排**：两表序号各自从 1 起，靠「来源」列区分
  - 分工列原样照抄，不拆「数重+阿里（联通+川数）」这类复合值
  - 合并单元格先拆再向下填充（序号/分类/模块/系统），子系统是叶子层不填

用法: python3 merge_fengong.py <src.xlsx> <out.xlsx> [--preview]
"""
import sys
from collections import OrderedDict

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

SHEETS = [
    # (sheet名, 来源标记, 列名→原列字母)
    ('平台建设分工表', '平台建设', {
        '序号': 'A', '分类': 'B', '模块': 'C', '系统': 'D',
        '子系统': 'E', '建设内容': 'L', '分工': 'J'}),
    ('运营分工表', '运营', {
        '序号': 'A', '分类': 'B', '模块': 'C', '系统': 'D',
        '子系统': 'E', '建设内容': 'K', '分工': 'I'}),
]
FIELDS = ['序号', '分类', '模块', '系统', '子系统', '建设内容', '分工']
HEADERS = ['来源'] + FIELDS


def read_sheet(ws, colmap):
    """返回 dict 列表；合并单元格的值按范围向下填充"""
    expanded = {}
    for rng in ws.merged_cells.ranges:
        tl = ws.cell(rng.min_row, rng.min_col).value
        for r in range(rng.min_row, rng.max_row + 1):
            for c in range(rng.min_col, rng.max_col + 1):
                expanded[(r, c)] = tl

    def val(row, letter):
        col = ord(letter) - 64
        v = ws.cell(row, col).value
        if v is None:
            v = expanded.get((row, col))
        if v is None:
            return ''
        # 原表在层级列里用换行把括号说明另起一行；合并成单行记录后换行会撑高行距，
        # 这里把连续空白（含换行）压成单空格，文字一个字都不丢
        return ' '.join(str(v).split())

    rows = []
    for r in range(3, ws.max_row + 1):
        rec = {h: val(r, colmap[h]) for h in FIELDS}
        if not any(rec.values()):
            continue
        rows.append(rec)

    # 向下填充层级列（按层级分段，不能跨段漏填）
    # 🚨 踩过：单纯一路 fill-down 会让「系统」越过「模块」边界，
    #    运营表末尾「商密改造」两行系统本为空，却被填成上一模块的「标准规范体系」。
    #    规则：分类/模块 变更时，下层的「系统」清零，绝不跨段继承。
    last = {'序号': '', '分类': '', '模块': '', '系统': ''}
    for rec in rows:
        if rec['分类'] and rec['分类'] != last['分类']:
            last['分类'] = rec['分类']
            last['模块'] = last['系统'] = ''
        if rec['模块'] and rec['模块'] != last['模块']:
            last['模块'] = rec['模块']
            last['系统'] = ''                      # 换模块 → 系统不继承
        for c in ('序号', '分类', '模块', '系统'):
            if rec[c]:
                last[c] = rec[c]
            else:
                rec[c] = last[c]
    return rows


def as_cell(rec, h):
    """序号写成数字：文本排序会把 10 排在 2 前面；其余列原样"""
    v = rec[h]
    if h == '序号' and v.isdigit():
        return int(v)
    return v


def main():
    src, out = sys.argv[1], sys.argv[2]
    preview = '--preview' in sys.argv

    wb = load_workbook(src, data_only=True)
    blocks = []
    for name, tag, colmap in SHEETS:
        rows = read_sheet(wb[name], colmap)
        for rec in rows:
            rec['_来源'] = tag
        blocks.append((name, tag, rows))

    allrows = [rec for _, _, rows in blocks for rec in rows]

    print('══ 读取结果（序号保留原表编号）══')
    for name, tag, rows in blocks:
        nums = [r['序号'] for r in rows if r['序号']]
        print(f'  {name}: {len(rows)} 行，原序号 {min(nums, key=int)}–{max(nums, key=int)}')
    print(f'  合计: {len(allrows)} 行')

    print('\n══ 层级构成 ══')
    for name, tag, rows in blocks:
        print(f'  ── {name}（来源={tag}）')
        mods = OrderedDict()
        for rec in rows:
            key = rec['模块'] or '(空)'
            mods[key] = mods.get(key, 0) + 1
        for m, n in mods.items():
            print(f'      · 模块「{m[:44]}」{n} 行')

    if preview:
        print('\n══ 前 10 行 / 运营段前 10 行 ══')
        for rec in allrows[:10] + allrows[64:74]:
            print(f'  {rec["_来源"]:4s} 序{rec["序号"]:>3s} | {rec["模块"][:18]:18s} | '
                  f'{rec["系统"][:15]:15s} | {rec["子系统"][:13]:13s} | {rec["分工"][:18]}')
        print('\n══ 空值统计（仍为空 = 原表就没值）══')
        for h in FIELDS:
            n = sum(1 for r in allrows if not r[h])
            print(f'  {h}: {n} 行为空')
        return

    wbo = Workbook()
    ws = wbo.active
    assert ws is not None
    ws.title = '分工表（合并）'
    RED = 'C00000'
    thin = Side(style='thin', color='BFBFBF')
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws.append(HEADERS)
    for c in range(1, len(HEADERS) + 1):
        cell = ws.cell(1, c)
        cell.font = Font(name='微软雅黑', size=11, bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor=RED)
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = border

    for rec in allrows:
        ws.append([rec['_来源']] + [as_cell(rec, h) for h in FIELDS])

    for r in range(2, ws.max_row + 1):
        for c in range(1, len(HEADERS) + 1):
            cell = ws.cell(r, c)
            cell.font = Font(name='微软雅黑', size=10, color='333333')
            cell.border = border
            cell.alignment = Alignment(
                horizontal='center' if c <= 3 else 'left',
                vertical='top', wrap_text=(c >= 7))

    widths = [10, 6, 30, 30, 26, 22, 60, 18]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = f'A1:{get_column_letter(len(HEADERS))}{ws.max_row}'
    ws.row_dimensions[1].height = 26

    wbo.save(out)
    print(f'\n已写出 → {out}')


if __name__ == '__main__':
    main()
