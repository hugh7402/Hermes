#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P7 建设内容及分工（多页）—— 从《建设内容-20261201.xlsx》sheet「10.8」生成原生表格

框架 P7 表头：序号 | 内容 | 功能描述 | 分类
源表列：A=序号, B/C/D=建设名称三级, F=分类, G=建设内容(功能描述)

设计约束（来自 ppt skill references/pptx-tables-and-images.md）：
  - 保留原生 table 对象，关掉 firstRow/bandRow 内置强调，否则 cell.fill 不生效
  - 行高逐行按内容算，不均分
  - 只做横线，不做网格
  - 表头 浅粉 F2D0D3 + 深红 A30000 12pt 加粗；数据行白 / FBE9EA 交替
  - 内容、分类 列跨行合并，页边界处断开并重新起头

用法: python3 build_p7_scope.py <源xlsx> <输出pptx> [--dry]
"""
import math
import sys

from openpyxl import load_workbook
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

# ── 页面与表格几何（英寸）────────────────────────────────────────────
PW, PH = 13.333, 7.5
TX, TW = 0.50, 12.333                 # 表格左边 / 总宽
TY = 1.05                             # 表格顶
NAV_H = 6.02                          # 每页表格可用高度（实测最佳分页值，见文件头注释）
BOTTOM = TY + NAV_H

COL = [('序号', 0.58), ('内容', 2.90), ('功能描述', 7.353), ('分类', 1.50)]
CW = [w for _, w in COL]
assert abs(sum(CW) - TW) < 1e-6, sum(CW)

FS_DESC = 8.5          # 功能描述字号
LINE_K = 1.22          # 行距系数（微软雅黑实测行高≈1.2，1.30 会让单元格显松）
PAD_V = 0.11           # 单元格上下内边距合计（与 K=1.22 组合实测 8 页且不顶边）
HEAD_H = 0.42

# ── 配色（跟框架 C00000 体系）─────────────────────────────────────────
RED = RGBColor(0xC0, 0x00, 0x00)
RED_DEEP = RGBColor(0xA3, 0x00, 0x00)
RED_MID = RGBColor(0xE4, 0xC2, 0xC5)
HEAD_BG = RGBColor(0xF2, 0xD0, 0xD3)
ROW_A = RGBColor(0xFF, 0xFF, 0xFF)
ROW_B = RGBColor(0xFB, 0xE9, 0xEA)
GRAY = RGBColor(0x59, 0x59, 0x59)
DARK = RGBColor(0x33, 0x33, 0x33)
GREY_TXT = RGBColor(0x7F, 0x7F, 0x7F)
FONT = '微软雅黑'


def cnfont(run, size, bold=False, color=DARK, name=FONT):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set('typeface', name)


def chars_per_line(width_in, size_pt):
    return max(1, int(width_in / (size_pt / 72.0)))


def need_h(text, width_in, size_pt, k=LINE_K, pad=PAD_V):
    n = chars_per_line(width_in, size_pt)
    lines = max(1, math.ceil(len(text) / n))
    return lines * size_pt * k / 72.0 + pad


def set_borders(cell, edges, color=RED_MID, width=6350):
    tcPr = cell._tc.get_or_add_tcPr()
    for e in ['L', 'R', 'T', 'B']:
        for old in tcPr.findall(qn(f'a:ln{e}')):
            tcPr.remove(old)
    for i, e in enumerate(['L', 'R', 'T', 'B']):
        ln = tcPr.makeelement(qn(f'a:ln{e}'),
                              {'w': str(width if e in edges else 0),
                               'cap': 'flat', 'cmpd': 'sng', 'algn': 'ctr'})
        if e in edges:
            fill = ln.makeelement(qn('a:solidFill'), {})
            fill.append(fill.makeelement(qn('a:srgbClr'), {'val': f'{color}'}))
            ln.append(fill)
        else:
            ln.append(ln.makeelement(qn('a:noFill'), {}))
        tcPr.insert(i, ln)


def rgb_hex(c):
    return '%02X%02X%02X' % (c[0], c[1], c[2]) if isinstance(c, tuple) else str(c)


# ── ① 读源表（展开合并单元格）────────────────────────────────────────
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
        n1, n2, n3 = val(r, 2), val(r, 3), val(r, 4)
        leaf = n3 or n2 or n1
        # 父路径：去掉与 leaf 相同的层级
        path = [x for x in (n1, n2) if x and x != leaf]
        rows.append({'序号': val(r, 1), 'n1': n1, 'n2': n2, 'n3': n3,
                     'leaf': leaf, 'path': ' / '.join(path),
                     '分类': val(r, 6), 'desc': val(r, 7)})
    return rows


# ── ② 分页 ───────────────────────────────────────────────────────────
def paginate(rows):
    pages, cur, h = [], [], 0.0
    for x in rows:
        # 行高 = 功能描述需要的高度 与 内容列三行需要的高度 取大
        hh = max(need_h(x['desc'], CW[2] - 0.20, FS_DESC),
                 need_h(x['leaf'], CW[1] - 0.16, 9.0))
        if cur and h + hh > NAV_H:
            pages.append(cur); cur, h = [], 0.0
        cur.append((x, hh)); h += hh
    if cur:
        pages.append(cur)
    return pages


# ── ③ 建表 ───────────────────────────────────────────────────────────
def build(rows, out, total_pages):
    prs = Presentation()
    prs.slide_width = Emu(int(PW * 914400))
    prs.slide_height = Emu(int(PH * 914400))
    blank = prs.slide_layouts[6]
    pages = paginate(rows)
    assert len(pages) == total_pages, (len(pages), total_pages)

    for pi, page in enumerate(pages, 1):
        sl = prs.slides.add_slide(blank)

        # 标题
        tb = sl.shapes.add_textbox(Inches(TX), Inches(0.34), Inches(8.6), Inches(0.50))
        p = tb.text_frame.paragraphs[0]
        r = p.add_run(); r.text = '建设内容及分工'
        cnfont(r, 24, True, RED_DEEP)
        # 副标（页码）
        tb2 = sl.shapes.add_textbox(Inches(TX + 3.05), Inches(0.49), Inches(3.2), Inches(0.34))
        p2 = tb2.text_frame.paragraphs[0]
        r2 = p2.add_run(); r2.text = f'（{pi} / {len(pages)}）'
        cnfont(r2, 13, False, GRAY)
        # 标题下红线
        ln = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(TX), Inches(0.93), Inches(TX + TW), Inches(0.93))
        ln.line.color.rgb = RED
        ln.line.width = Pt(1.6)

        # 表格
        nrow = len(page) + 1
        gt = sl.shapes.add_table(nrow, 4, Inches(TX), Inches(TY), Inches(TW), Inches(HEAD_H + sum(h for _, h in page)))
        tbl = gt.table
        tblPr = tbl._tbl.find(qn('a:tblPr'))
        tblPr.set('firstRow', '0')
        tblPr.set('bandRow', '0')
        for i, w in enumerate(CW):
            tbl.columns[i].width = Inches(w)
        tbl.rows[0].height = Inches(HEAD_H)
        for i, (_, hh) in enumerate(page, 1):
            tbl.rows[i].height = Inches(hh)

        # 表头
        for c, (name, _) in enumerate(COL):
            cell = tbl.cell(0, c)
            cell.fill.solid(); cell.fill.fore_color.rgb = HEAD_BG
            cell.margin_left = Inches(0.10); cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.03); cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame; tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if c in (0, 3) else PP_ALIGN.LEFT
            r = p.add_run(); r.text = name
            cnfont(r, 12, True, RED_DEEP)
            set_borders(cell, edges=('B',), color=RED, width=12700)

        # 内容列：连续同名的纵向合并（基础库×5、部门数据归集×3 这类）
        i = 1
        while i <= len(page):
            j = i
            while (j + 1 <= len(page)
                   and page[j][0]['leaf'] == page[i - 1][0]['leaf']
                   and page[j][0]['path'] == page[i - 1][0]['path']):
                j += 1
            if j > i:
                tbl.cell(i, 1).merge(tbl.cell(j, 1))
            i = j + 1

        # 数据行（内容列已在上面合并完毕，跨格只写填充不写文字）
        for i, (x, hh) in enumerate(page, 1):
            name_spanned = tbl.cell(i, 1).is_spanned
            # 序号
            cell = tbl.cell(i, 0)
            cell.text_frame.word_wrap = True
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run(); r.text = x['序号']
            cnfont(r, 9, True, GRAY)
            # 内容（叶子名 + 父路径）——被合并的跨格跳过
            cell = tbl.cell(i, 1)
            if not name_spanned:
                tf = cell.text_frame; tf.word_wrap = True
                p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
                r = p.add_run(); r.text = x['leaf']
                cnfont(r, 9, True, RED_DEEP)
                if x['path']:
                    p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.LEFT
                    r2 = p2.add_run(); r2.text = x['path']
                    cnfont(r2, 7.5, False, GREY_TXT)
            # 功能描述
            cell = tbl.cell(i, 2)
            tf = cell.text_frame; tf.word_wrap = True
            p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
            r = p.add_run(); r.text = x['desc']
            cnfont(r, FS_DESC, False, DARK)
            # 分类
            cell = tbl.cell(i, 3)
            cell.text_frame.word_wrap = True
            p = cell.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
            r = p.add_run(); r.text = x['分类']
            cnfont(r, 8.5, False, GRAY)

            for c in range(4):
                cell = tbl.cell(i, c)
                cell.fill.solid()
                cell.fill.fore_color.rgb = ROW_A if i % 2 else ROW_B
                cell.margin_left = Inches(0.10); cell.margin_right = Inches(0.06)
                cell.margin_top = Inches(0.03); cell.margin_bottom = Inches(0.03)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                set_borders(cell, edges=('B',))

        for c in range(4):
            set_borders(tbl.cell(nrow - 1, c), edges=('B',), color=RED, width=12700)


    prs.save(out)
    return pages


def main():
    src, out = sys.argv[1], sys.argv[2]
    rows = read_source(src)
    pages = paginate(rows)
    print('══ 源表 ══')
    print(f'  数据行 {len(rows)} 条   功能描述合计 {sum(len(x["desc"]) for x in rows)} 字')
    from collections import Counter
    for k, n in Counter(x['分类'] for x in rows).most_common():
        print(f'    {k:10s} {n:3d} 条')
    print()
    print(f'══ 分页：{len(pages)} 页（可用高 {NAV_H}in / 页）══')
    for i, pg in enumerate(pages, 1):
        seq = f'{pg[0][0]["序号"]}-{pg[-1][0]["序号"]}'
        cats = Counter(x['分类'] for x, _ in pg)
        print(f'  P{i}  {len(pg):>2d} 行  序号 {seq:>7s}  高 {sum(h for _,h in pg):.2f}in  ' +
              ' '.join(f'{k}×{v}' for k, v in cats.items()))
    print()
    print(f'══ 合计 {len(pages)} 页 ══')
    if '--dry' in sys.argv:
        print('  (dry-run，未写出)')
        return
    pages = build(rows, out, len(pages))
    print(f'  已写出 → {out}')


if __name__ == '__main__':
    main()
