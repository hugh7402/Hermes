#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P7 建设内容及分工（4 列形态 · 层级压缩进内容列）

按用户要求：回到最初的「序号｜内容｜功能描述｜分类」四列形态，
内容列 = 叶名大字 + 一/二/三级缩成下方小灰字。

源表《建设内容-20261201-1556.xlsx》sheet「10.8」：
  A=序号  B/C/D/E=四级建设名称  F=分类  G=建设内容(功能描述)

层级压缩规则：先把相邻同值合并（B==C 这类重复只留一个），
最后剩下的最深一级作「叶名」大字，其余作父路径小字。
  例 [前置仓,前置仓,国家回流,国家回流] → 叶名 国家回流 / 父路径 前置仓
     [归集仓,归集仓,部门数据归集,部门归集] → 叶名 部门归集 / 父路径 归集仓 / 部门数据归集

用法: python3 build_p7_scope4.py <源xlsx> <输出pptx> [--dry]
"""
import math
import sys
from collections import Counter

from openpyxl import load_workbook
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

PW, PH = 13.333, 7.5
TX, TW = 0.41, 12.51
TY = 1.05
NAV_H = 6.02

COL = [('序号', 0.50), ('内容', 3.05), ('功能描述', 7.76), ('分类', 1.20)]
assert abs(sum(w for _, w in COL) - TW) < 1e-6, sum(w for _, w in COL)
CW = [w for _, w in COL]
NCOL = len(COL)
DESC_C, CAT_C = 2, 3

FS_DESC = 8.8
FS_NAME = 9.5
FS_PATH = 7.5
LINE_K = 1.20
PAD_V = 0.11
HEAD_H = 0.40

RED = RGBColor(0xC0, 0x00, 0x00)
RED_DEEP = RGBColor(0xA3, 0x00, 0x00)
RED_MID = RGBColor(0xE4, 0xC2, 0xC5)
FRAME = RGBColor(0xD9, 0xD9, 0xD9)
BAR_BG = RGBColor(0xFA, 0xFA, 0xFA)
SEP = RGBColor(0xBF, 0xBF, 0xBF)
HEADTXT = RGBColor(0xFF, 0xFF, 0xFF)
DARK = RGBColor(0x33, 0x33, 0x33)
NAME_TXT = RGBColor(0x1A, 0x1A, 0x1A)
PATH_TXT = RGBColor(0x8C, 0x8C, 0x8C)
BAR_TXT = RGBColor(0x8C, 0x8C, 0x8C)
FONT = '微软雅黑'


def cnfont(run, size, bold=False, color=DARK, name=FONT):
    run.font.size = Pt(size); run.font.bold = bold
    run.font.color.rgb = color; run.font.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {}); rPr.append(el)
        el.set('typeface', name)


def cpl(width_in, size_pt):
    return max(1, int(width_in / (size_pt / 72.0)))


def need_lines(text, width_in, size_pt):
    return max(1, math.ceil(len(text) / cpl(width_in, size_pt)))


def set_borders(cell, edges, color=RED_MID, width=6350):
    tcPr = cell._tc.get_or_add_tcPr()
    for e in ['L', 'R', 'T', 'B']:
        for old in tcPr.findall(qn(f'a:ln{e}')):
            tcPr.remove(old)
    for i, e in enumerate(['L', 'R', 'T', 'B']):
        ln = tcPr.makeelement(qn(f'a:ln{e}'),
                              {'w': str(width if e in edges else 0),
                               'cap': 'flat', 'cmnd': 'sng', 'algn': 'ctr'})
        if e in edges:
            f = ln.makeelement(qn('a:solidFill'), {})
            f.append(f.makeelement(qn('a:srgbClr'), {'val': f'{color}'}))
            ln.append(f)
        else:
            ln.append(ln.makeelement(qn('a:noFill'), {}))
        tcPr.insert(i, ln)


def compress(lv):
    """相邻同值只留一个"""
    out = []
    for v in lv:
        if not out or out[-1] != v:
            out.append(v)
    return [v for v in out if v]


def read_source(path):
    ws = load_workbook(path)['10.8']
    mg = {}
    for rng in ws.merged_cells.ranges:
        v = ws.cell(rng.min_row, rng.min_col).value
        for r in range(rng.min_row, rng.max_row + 1):
            for c in range(rng.min_col, rng.max_col + 1):
                mg[(r, c)] = v

    def val(r, c):
        v = mg.get((r, c), ws.cell(r, c).value)
        return '' if v is None else str(v).strip()

    rows = []
    for r in range(3, ws.max_row + 1):
        if not val(r, 1) and not val(r, 2):
            continue
        lv = compress([val(r, 2), val(r, 3), val(r, 4), val(r, 5)])
        rows.append({'序号': val(r, 1), 'lv': lv, 'group': lv[0] if lv else '',
                     'leaf': lv[-1] if lv else '',
                     'path': ' / '.join(lv[:-1]),
                     '分类': val(r, 6), 'desc': val(r, 7)})
    return rows


def row_height(x):
    hd = need_lines(x['desc'], CW[DESC_C] - 0.16, FS_DESC) * FS_DESC * LINE_K / 72 + PAD_V
    hn = need_lines(x['leaf'], CW[1] - 0.16, FS_NAME) * FS_NAME * LINE_K / 72
    if x['path']:
        hn += need_lines(x['path'], CW[1] - 0.16, FS_PATH) * FS_PATH * LINE_K / 72
    return max(hd, hn + PAD_V)


def paginate(rows):
    pages, cur, h = [], [], 0.0
    for x in rows:
        hh = row_height(x)
        if cur and h + hh > NAV_H:
            pages.append(cur); cur, h = [], 0.0
        cur.append((x, hh)); h += hh
    if cur:
        pages.append(cur)
    return pages


def build(rows, out):
    prs = Presentation()
    prs.slide_width = Emu(int(PW * 914400))
    prs.slide_height = Emu(int(PH * 914400))
    blank = prs.slide_layouts[6]
    pages = paginate(rows)

    for pi, page in enumerate(pages, 1):
        sl = prs.slides.add_slide(blank)

        tb = sl.shapes.add_textbox(Inches(TX), Inches(0.32), Inches(8.4), Inches(0.50))
        r = tb.text_frame.paragraphs[0].add_run(); r.text = '建设内容及分工'
        cnfont(r, 24, True, RED_DEEP)
        tb2 = sl.shapes.add_textbox(Inches(TX + TW - 1.70), Inches(0.44), Inches(1.70), Inches(0.30))
        tb2.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
        r2 = tb2.text_frame.paragraphs[0].add_run(); r2.text = f'{pi} / {len(pages)}'
        cnfont(r2, 10, False, BAR_TXT)
        bar = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(TX), Inches(0.898),
                                  Inches(TW), Inches(0.022))
        bar.fill.solid(); bar.fill.fore_color.rgb = RED
        bar.line.fill.background(); bar.shadow.inherit = False

        nrow = len(page) + 1
        gt = sl.shapes.add_table(nrow, NCOL, Inches(TX), Inches(TY), Inches(TW),
                                 Inches(HEAD_H + sum(h for _, h in page)))
        tbl = gt.table
        tblPr = tbl._tbl.find(qn('a:tblPr'))
        tblPr.set('firstRow', '0'); tblPr.set('bandRow', '0')
        for i, w in enumerate(CW):
            tbl.columns[i].width = Inches(w)
        tbl.rows[0].height = Inches(HEAD_H)
        for i, (_, hh) in enumerate(page, 1):
            tbl.rows[i].height = Inches(hh)

        # 表头
        for c, (name, _) in enumerate(COL):
            cell = tbl.cell(0, c)
            cell.fill.solid(); cell.fill.fore_color.rgb = RED
            cell.margin_left = Inches(0.10); cell.margin_right = Inches(0.05)
            cell.margin_top = Inches(0.02); cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.text_frame.word_wrap = True
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c == DESC_C else PP_ALIGN.CENTER
            r = p.add_run(); r.text = name
            cnfont(r, 10.5, True, HEADTXT)
            set_borders(cell, edges=('B',), color=RED, width=15875)
            if c < NCOL - 1:
                tcPr = cell._tc.get_or_add_tcPr()
                for old in tcPr.findall(qn('a:lnR')):
                    tcPr.remove(old)
                lnr = tcPr.makeelement(qn('a:lnR'), {'w': '9525', 'cap': 'flat',
                                                     'cmpd': 'sng', 'algn': 'ctr'})
                f = lnr.makeelement(qn('a:solidFill'), {})
                f.append(lnr.makeelement(qn('a:srgbClr'), {'val': 'FFFFFF'}))
                lnr.append(f); tcPr.insert(1, lnr)

        # 分类列：连续同值纵向合并
        cat_runs = []
        i = 1
        while i <= len(page):
            v = page[i - 1][0]['分类']
            j = i
            while j + 1 <= len(page) and page[j][0]['分类'] == v:
                j += 1
            cat_runs.append((i, j, v))
            i = j + 1
        for (a, b, _v) in cat_runs:
            if b > a:
                tbl.cell(a, CAT_C).merge(tbl.cell(b, CAT_C))

        # 数据行
        for i, (x, hh) in enumerate(page, 1):
            c0 = tbl.cell(i, 0)
            c0.text_frame.word_wrap = True
            p = c0.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
            r = p.add_run(); r.text = x['序号']
            cnfont(r, 8.5, True, BAR_TXT)

            cn = tbl.cell(i, 1)
            cn.text_frame.word_wrap = True
            p = cn.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
            r = p.add_run(); r.text = x['leaf']            # 叶名：大字
            cnfont(r, FS_NAME, True, NAME_TXT)
            if x['path']:                                   # 一/二/三级：下方小灰字
                p2 = cn.text_frame.add_paragraph(); p2.alignment = PP_ALIGN.LEFT
                r2 = p2.add_run(); r2.text = x['path']
                cnfont(r2, FS_PATH, False, PATH_TXT)

            cd = tbl.cell(i, DESC_C)
            cd.text_frame.word_wrap = True
            p = cd.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
            r = p.add_run(); r.text = x['desc']
            cnfont(r, FS_DESC, False, DARK)

            for c in range(NCOL):
                cell = tbl.cell(i, c)
                cell.fill.solid()
                cell.fill.fore_color.rgb = BAR_BG if c == CAT_C else RGBColor(0xFF, 0xFF, 0xFF)
                cell.margin_left = Inches(0.10); cell.margin_right = Inches(0.05)
                cell.margin_top = Inches(0.03); cell.margin_bottom = Inches(0.03)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                set_borders(cell, edges=('B',))

        # 分类列文字（合并区只写一次）
        for (a, b, v) in cat_runs:
            cell = tbl.cell(a, CAT_C)
            cell.text_frame.word_wrap = True
            p = cell.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
            r = p.add_run(); r.text = v
            cnfont(r, 8, False, BAR_TXT)

        for c in range(NCOL):
            set_borders(tbl.cell(nrow - 1, c), edges=('B',), color=FRAME, width=12700)

        # 外框收口
        tot_h = HEAD_H + sum(h for _, h in page)
        box = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(TX), Inches(TY),
                                  Inches(TW), Inches(tot_h))
        box.fill.background()
        box.line.color.rgb = FRAME; box.line.width = Pt(1.0)
        box.shadow.inherit = False

        # 一级分组变化处加一条中性灰分隔线
        acc = 0.0
        for k in range(1, len(page)):
            acc += page[k - 1][1]
            if page[k][0]['group'] != page[k - 1][0]['group']:
                yy = TY + HEAD_H + acc - 0.007
                st = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(TX), Inches(yy),
                                         Inches(TW), Inches(0.014))
                st.fill.solid(); st.fill.fore_color.rgb = SEP
                st.line.fill.background(); st.shadow.inherit = False

    prs.save(out)
    return pages


def main():
    src, out = sys.argv[1], sys.argv[2]
    rows = read_source(src)
    pages = paginate(rows)
    print('══ 源表 ══')
    print(f'  数据行 {len(rows)}   功能描述 {sum(len(x["desc"]) for x in rows)} 字')
    dup = [x['leaf'] for x in rows]
    print(f'  叶名去重后 {len(set(dup))} 个 / {len(dup)} 行' +
          ('（有重名，需靠父路径区分）' if len(set(dup)) < len(dup) else '（全部唯一）'))
    rep = [k for k, v in Counter(dup).items() if v > 1]
    if rep:
        print(f'  重名叶：{rep}')
    print()
    for k, n in Counter(x['分类'] for x in rows).most_common():
        print(f'  {k:10s} {n:3d} 条')
    print()
    print(f'══ 分页：{len(pages)} 页 ══')
    for i, pg in enumerate(pages, 1):
        print(f'  P{i}  {len(pg):>2d} 行  序号 {pg[0][0]["序号"]}-{pg[-1][0]["序号"]:>3s}  '
              f'高 {sum(h for _, h in pg):.2f}in')
    print('\n══ 层级压缩样例 ══')
    for x in rows[:3] + rows[10:13] + rows[16:18]:
        print(f'  序{x["序号"]:>3}  叶名「{x["leaf"]}」  父路径「{x["path"]}」')
    if '--dry' in sys.argv:
        print('\n  (dry-run)'); return
    build(rows, out)
    print(f'\n  已写出 → {out}')


if __name__ == '__main__':
    main()
