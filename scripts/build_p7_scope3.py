#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P7 建设内容及分工（多页·完整四级层级）

源表《建设内容-20261201.xlsx》sheet「10.8」的真实列结构：
  A=序号  B=一级  C=二级  D=三级  E=四级  F=分类  G=建设内容(功能描述)

⚠️ 上一版 bug：只读了 B/C/D 三级，漏掉 E 列（83 行全部有值），
   导致「归集仓/部门数据归集」下的 部门归集·电子证照归集·信用归集 没展示出来。

呈现方式：四个层级列做树状合并
  每行先算「从第 k 级起后几级同值」，得到水平跨度 [k,3]；
  再按 (跨度, 值) 找连续同值行做纵向合并；
  文字只写在合并区域的起始格，其余留空。
  例：数据可视化系统（四级同名）→ 一行内横向合并成 1 格
      数据建设服务/前置仓/国家回流  → 一级纵合5行、二级纵合5行、三四级横合
      数据建设服务/归集仓/部门数据归集/部门归集 → 四级各占独立格

用法: python3 build_p7_scope2.py <源xlsx> <输出pptx> [--dry]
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

# 列：序号 | 一级 | 二级 | 三级 | 四级 | 功能描述 | 分类
COL = [('序号', 0.42), ('一级', 1.05), ('二级', 0.92), ('三级', 1.05),
       ('四级', 1.50), ('功能描述', 6.47), ('分类', 1.10)]
assert abs(sum(w for _, w in COL) - TW) < 1e-6, sum(w for _, w in COL)
CW = [w for _, w in COL]
NCOL = len(COL)
DESC_C = 5
LV_COLS = [1, 2, 3, 4]

FS_DESC = 8.5
FS_LV = 8.0
FS_LV1 = 8.5
FS_LEAF = 8.5
LINE_K = 1.20
PAD_V = 0.10
HEAD_H = 0.40

RED = RGBColor(0xC0, 0x00, 0x00)
RED_DEEP = RGBColor(0xA3, 0x00, 0x00)
RED_MID = RGBColor(0xE4, 0xC2, 0xC5)
HEAD_BG = RED                       # 表头改实心深红 + 白字，压住整表
ROW_A = RGBColor(0xFF, 0xFF, 0xFF)  # 取消隔行底纹：合并块会把条纹打断，显脏
ROW_B = RGBColor(0xFF, 0xFF, 0xFF)
GRAY = RGBColor(0x59, 0x59, 0x59)
DARK = RGBColor(0x33, 0x33, 0x33)
LV1_TXT = RGBColor(0x1A, 0x1A, 0x1A)   # 一级：最重，近黑加粗
LV2_TXT = RGBColor(0x40, 0x40, 0x40)   # 二级：中性灰
LV3_TXT = RGBColor(0x6B, 0x6B, 0x6B)   # 三级：浅一档
LEAF_TXT = RED_DEEP                     # 四级叶名：全表唯一的红，语义＝建设内容本体
BAR_TXT = RGBColor(0x8C, 0x8C, 0x8C)    # 分类：最轻
GREY_TXT = RGBColor(0x7F, 0x7F, 0x7F)
SEP = RGBColor(0xBF, 0xBF, 0xBF)        # 组间分隔线（中性灰，红不参与分组）
FRAME = RGBColor(0xD9, 0xD9, 0xD9)      # 外框中性灰
BAR_BG = RGBColor(0xFA, 0xFA, 0xFA)     # 分类列极浅灰底，作为元数据列
GRP_BG = RGBColor(0xFD, 0xF2, 0xF3)     # 一级分组极浅粉底 —— 全表浅红只服务「一级分组」这一个语义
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


# ── 读取真实四级 ─────────────────────────────────────────────────────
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
        lv = [val(r, 2), val(r, 3), val(r, 4), val(r, 5)]     # B C D E —— 四级全读
        lv = [x or (lv[i - 1] if i else '') for i, x in enumerate(lv)]
        rows.append({'序号': val(r, 1), 'lv': lv, '分类': val(r, 6), 'desc': val(r, 7)})
    return rows


# ── 每行的水平跨度 ───────────────────────────────────────────────────
def hspans(lv):
    """把四级名称按「相邻同值合并」压成若干横跨段 [(起始级, 结束级, 值), ...]

    例 [前置仓, 前置仓, 国家回流, 国家回流] → [(0,1,前置仓), (2,3,国家回流)]
       [数据可视化系统]*4                    → [(0,3,数据可视化系统)]
       [归集仓, 归集仓, 部门数据归集, 部门归集]  → [(0,1,归集仓),(2,2,部门数据归集),(3,3,部门归集)]
    """
    runs, start = [], 0
    for i in range(1, 4):
        if lv[i] != lv[i - 1]:
            runs.append((start, i - 1, lv[start]))
            start = i
    runs.append((start, 3, lv[start]))
    return runs


# ── 分页 ─────────────────────────────────────────────────────────────
def row_height(x):
    hd = need_lines(x['desc'], CW[DESC_C] - 0.16, FS_DESC) * FS_DESC * LINE_K / 72 + PAD_V
    hl = max(need_lines(v, CW[1 + s] - 0.10, FS_LV)
             for s, e, v in hspans(x['lv']))
    hh = hl * FS_LV * LINE_K / 72 + PAD_V
    return max(hd, hh)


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


# ── 合并计划：把「水平跨度 → 连续同值行」做成矩形 ─────────────────────
def merge_plan(page):
    """把「横跨段」按连续同值行做纵向合并，产出矩形列表 (r0,c0,r1,c1,text)"""
    rects = []
    n = len(page)
    keys = set()
    for x, _ in page:
        for cs, ce, _v in hspans(x['lv']):
            keys.add((cs, ce))
    for cs, ce in sorted(keys):
        i = 0
        while i < n:
            cur = {(a, b): vv for a, b, vv in hspans(page[i][0]['lv'])}
            if (cs, ce) not in cur:
                i += 1
                continue
            v = cur[(cs, ce)]
            j = i
            while j + 1 < n:
                nx = {(a, b): vv for a, b, vv in hspans(page[j + 1][0]['lv'])}
                if (cs, ce) in nx and nx[(cs, ce)] == v:
                    j += 1
                else:
                    break
            rects.append((i + 1, 1 + cs, j + 1, 1 + ce, v))
            i = j + 1
    # 分类列：连续同值纵向合并，去掉每行复读
    i = 0
    while i < n:
        v = page[i][0]['分类']
        j = i
        while j + 1 < n and page[j + 1][0]['分类'] == v:
            j += 1
        rects.append((i + 1, NCOL - 1, j + 1, NCOL - 1, v))
        i = j + 1
    return rects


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

        # 表头：实心深红 + 白字，收口下沿加粗红线
        for c, (name, _) in enumerate(COL):
            cell = tbl.cell(0, c)
            cell.fill.solid(); cell.fill.fore_color.rgb = HEAD_BG
            cell.margin_left = Inches(0.07); cell.margin_right = Inches(0.05)
            cell.margin_top = Inches(0.02); cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.text_frame.word_wrap = True
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if c != DESC_C else PP_ALIGN.LEFT
            r = p.add_run(); r.text = name
            cnfont(r, 10.5, True, RGBColor(0xFF, 0xFF, 0xFF))
            set_borders(cell, edges=('B',), color=RED, width=15875)
            if c < NCOL - 1:      # 白色细竖分隔，红底上帮读者分列
                tcPr = cell._tc.get_or_add_tcPr()
                for old in tcPr.findall(qn('a:lnR')):
                    tcPr.remove(old)
                lnr = tcPr.makeelement(qn('a:lnR'), {'w': '9525', 'cap': 'flat',
                                                     'cmpd': 'sng', 'algn': 'ctr'})
                f = lnr.makeelement(qn('a:solidFill'), {})
                f.append(f.makeelement(qn('a:srgbClr'), {'val': 'FFFFFF'}))
                lnr.append(f); tcPr.insert(1, lnr)

        # 合并（必须在写文字之前：python-pptx 的 merge 会把被合并格的文字拼进起点格）
        plan = merge_plan(page)
        for (r0, c0, r1, c1, _v) in plan:
            if r0 == r1 and c0 == c1:
                continue
            tbl.cell(r0, c0).merge(tbl.cell(r1, c1))

        # 写文字：只写合并区起点
        for (r0, c0, r1, c1, v) in plan:
            cell = tbl.cell(r0, c0)
            cell.text_frame.word_wrap = True
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run(); r.text = v
            if c1 == 4:                      # 落在第四级 → 叶名，唯一用红
                cnfont(r, FS_LEAF, True, LEAF_TXT)
            elif c0 == 1:                    # 一级
                cnfont(r, FS_LV1, True, LV1_TXT)
            elif c0 == 2:                    # 二级
                cnfont(r, FS_LV, False, LV2_TXT)
            else:                            # 三级
                cnfont(r, FS_LV, False, LV3_TXT)

        for i, (x, hh) in enumerate(page, 1):
            c0 = tbl.cell(i, 0)
            c0.text_frame.word_wrap = True
            p = c0.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
            r = p.add_run(); r.text = x['序号']
            cnfont(r, 8.5, True, BAR_TXT)

            cd = tbl.cell(i, DESC_C)
            cd.text_frame.word_wrap = True
            p = cd.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
            r = p.add_run(); r.text = x['desc']
            cnfont(r, FS_DESC, False, DARK)

            # 分类列文字统一由合并计划写入，这里不再写（否则会重复追加到合并原点格）

            for c in range(NCOL):
                cell = tbl.cell(i, c)
                cell.fill.solid()
                cell.fill.fore_color.rgb = BAR_BG if c == NCOL - 1 else ROW_A
                cell.margin_left = Inches(0.07); cell.margin_right = Inches(0.05)
                cell.margin_top = Inches(0.03); cell.margin_bottom = Inches(0.03)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                set_borders(cell, edges=('B',))

        # 一级分组铺极浅粉底（必须在数据行填色之后，否则被覆盖）
        for (r0, c0, r1, c1, _v) in plan:
            if c0 == 1:
                gcell = tbl.cell(r0, c0)
                gcell.fill.solid(); gcell.fill.fore_color.rgb = GRP_BG

        for c in range(NCOL):
            set_borders(tbl.cell(nrow - 1, c), edges=('B',), color=FRAME, width=12700)

        # 外框收口（用无填充矩形，零宽零高连接线在预览器里画不出来）
        tot_h = HEAD_H + sum(h for _, h in page)
        box = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(TX), Inches(TY),
                                  Inches(TW), Inches(tot_h))
        box.fill.background()
        box.line.color.rgb = FRAME; box.line.width = Pt(1.0)
        box.shadow.inherit = False

        # 组间分隔线：一级名称变化处，细矩形填充（中性灰，红不参与分组语义）
        acc = 0.0
        for k in range(1, len(page)):
            acc += page[k - 1][1]
            if page[k][0]['lv'][0] != page[k - 1][0]['lv'][0]:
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
    print('══ 源表（真实四级）══')
    print(f'  数据行 {len(rows)}   功能描述 {sum(len(x["desc"]) for x in rows)} 字')
    n4 = sum(1 for x in rows if x['lv'][3] != x['lv'][2])
    print(f'  第四级与第三级不同的行：{n4} 行（这些是上一版被吞掉的层级）')
    for x in rows:
        if x['lv'][3] != x['lv'][2]:
            print(f'    序{x["序号"]:>3} {" / ".join(x["lv"])}')
    print()
    for k, n in Counter(x['分类'] for x in rows).most_common():
        print(f'  {k:10s} {n:3d} 条')
    print()
    print(f'══ 分页：{len(pages)} 页 ══')
    for i, pg in enumerate(pages, 1):
        print(f'  P{i}  {len(pg):>2d} 行  序号 {pg[0][0]["序号"]}-{pg[-1][0]["序号"]:>3s}  '
              f'高 {sum(h for _, h in pg):.2f}in')
    if '--dry' in sys.argv:
        print('  (dry-run)'); return
    build(rows, out)
    print(f'  已写出 → {out}')


if __name__ == '__main__':
    main()
