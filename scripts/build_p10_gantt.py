#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P10 项目建设详细里程碑（甘特图）—— 从《里程碑计划-定稿.xlsx》生成

源表结构：Sheet1，第 2 行表头（序号/工作分类/工作任务），第 3 行为每周起始日，
第 4 列起是 32 个周列（2026-10-26 → 2027-05-31），第 1 行是月份合并带。
条形＝任务行在该周列上的合并单元格范围。

⚠️ 必须展开合并单元格取条形长度：不展开只能读到原点格，会把跨 6 周的任务画成 1 周。

设计：
  · 39 项任务 × 32 周，全部保留，不合并、不省略
  · 左侧「工作分类」纵向合并 + 交替浅粉底，红色只用在条形上
  · 甘特区纯白 + 每周发丝竖线、月份边界加深，不加隔行底纹（会和条形打架）
  · 周起始日字号受列宽物理限制（0.258in 放不下 "10/26"），故表头只做月份带，
    周数在副标题说明；月份带与竖线共同承担时间定位

用法: python3 build_p10_gantt.py <源xlsx> <输出pptx>
"""
import datetime
import sys

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

PW, PH = 13.333, 7.5
TX = 0.55
COL_CAT, COL_NO, COL_TASK = 0.92, 0.30, 2.75
WEEK_W = 0.2582
NCOL_DATA = 32
TW = COL_CAT + COL_NO + COL_TASK + WEEK_W * NCOL_DATA

# 阶段配色：同一条任务多阶段时由浅到深，最后一段（终验/验收）恒定最深
PHASE_LIGHT = RGBColor(0xE8, 0xA9, 0xAC)
PHASE_MID = RGBColor(0xD9, 0x6C, 0x6C)
PHASE_DEEP = RGBColor(0xC0, 0x00, 0x00)
PHASE_TXT_LIGHT = RGBColor(0x7A, 0x1A, 0x1A)   # 浅底上用深红字，白字对比不够
RED = RGBColor(0xC0, 0x00, 0x00)
RED_DEEP = RGBColor(0xA3, 0x00, 0x00)
RED_MID = RGBColor(0xE4, 0xC2, 0xC5)
HEAD_BG = RGBColor(0xF2, 0xD0, 0xD3)
GRP_A = RGBColor(0xFD, 0xF2, 0xF3)
GRP_B = RGBColor(0xFF, 0xFF, 0xFF)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK = RGBColor(0x33, 0x33, 0x33)
GRAY = RGBColor(0x59, 0x59, 0x59)
LGRAY = RGBColor(0x8C, 0x8C, 0x8C)
GRID = RGBColor(0xEF, 0xEF, 0xEF)
ROWLINE = RGBColor(0xDC, 0xDC, 0xDC)   # 行分隔线：EFEFEF 在投影/渲染上几乎不可见
MONTH_LINE = RGBColor(0xD9, 0xD9, 0xD9)
FONT = '微软雅黑'

EPOCH = datetime.date(1899, 12, 30)
ROW_H = 0.1452
HEAD_H = 0.36
BODY_TOP = 1.50
FS_TASK = 7.2
FS_CAT = 7.2
FS_NO = 6.8
BAR_H = 0.102


def cnfont(run, size, bold=False, color=DARK, name=FONT):
    run.font.size = Pt(size); run.font.bold = bold
    run.font.color.rgb = color; run.font.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {}); rPr.append(el)
        el.set('typeface', name)


def seg_style(idx, total):
    """返回 (填充色, 文字色)。最后一段恒为深红＝验收节点。"""
    if total == 1 or idx == total - 1:
        return PHASE_DEEP, WHITE
    if total == 2:
        return PHASE_LIGHT, PHASE_TXT_LIGHT
    return (PHASE_LIGHT, PHASE_TXT_LIGHT) if idx == 0 else (PHASE_MID, WHITE)


def fit_font(txt, avail_in, hi=6.0, lo=5.2, step=0.2):
    """在可用宽度内选最大字号（中文按 字宽≈字号 折算）"""
    f = hi
    while f >= lo - 1e-9:
        if len(txt) * f / 72 <= avail_in:
            return round(f, 2)
        f -= step
    return None


def rect(sl, x, y, w, h, fill=None, line=None, lw=0.75, shape=MSO_SHAPE.RECTANGLE):
    s = sl.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid(); s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line; s.line.width = Pt(lw)
    s.shadow.inherit = False
    return s


def text(sl, x, y, w, h, txt, size, bold=False, color=DARK,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, wrap=True):
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = wrap
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]; p.alignment = align
    r = p.add_run(); r.text = txt
    cnfont(r, size, bold, color)
    return tb


def read_plan(path):
    wb = load_workbook(path); ws = wb[wb.sheetnames[0]]

    def dd(v):
        return EPOCH + datetime.timedelta(days=int(v)) if isinstance(v, (int, float)) else None

    weeks = {}
    for c in range(4, ws.max_column + 1):
        d = dd(ws.cell(3, c).value)
        if d:
            weeks[c] = d
    cols = sorted(weeks)

    mg = {}
    for rng in ws.merged_cells.ranges:
        v = ws.cell(rng.min_row, rng.min_col).value
        for r in range(rng.min_row, rng.max_row + 1):
            for c in range(rng.min_col, rng.max_col + 1):
                mg[(r, c)] = (v, rng.min_col, rng.max_col)

    tasks, cur = [], ''
    for r in range(4, ws.max_row + 1):
        cv = ws.cell(r, 2).value
        if cv:
            cur = str(cv).replace('\n', '')
        task = ws.cell(r, 3).value
        if not task:
            continue
        segs = []
        for c in cols:
            cell = mg.get((r, c))
            val = cell[0] if cell else ws.cell(r, c).value
            if val in (None, ''):
                continue
            txt = str(val).strip()
            if segs and segs[-1][2] == txt and segs[-1][1] == c - 1:
                segs[-1][1] = c
            else:
                segs.append([c, c, txt])
        tasks.append({'no': ws.cell(r, 1).value, 'cat': cur, 'task': str(task).strip(),
                      'segs': segs})
    # 月份带
    months = []
    for rng in ws.merged_cells.ranges:
        if rng.min_row == 1 and rng.min_col >= 4:
            d = dd(ws.cell(1, rng.min_row and rng.min_col).value)
            months.append((rng.min_col, rng.max_col, d))
    single = [c for c in cols if not any(m[0] <= c <= m[1] for m in months)]
    for c in single:
        months.append((c, c, dd(ws.cell(1, c).value)))
    months.sort()
    return cols, weeks, tasks, months


def build(src, out):
    cols, weeks, tasks, months = read_plan(src)
    n = len(tasks)
    chart_x = TX + COL_CAT + COL_NO + COL_TASK
    body_top = BODY_TOP
    total_h = ROW_H * n

    prs = Presentation()
    prs.slide_width = Emu(int(PW * 914400))
    prs.slide_height = Emu(int(PH * 914400))
    sl = prs.slides.add_slide(prs.slide_layouts[6])

    # 标题
    text(sl, TX, 0.30, 8.0, 0.48, '项目建设详细里程碑', 24, True, RED_DEEP)
    cats = list(dict.fromkeys(t['cat'] for t in tasks))
    d0, d1 = weeks[cols[0]], weeks[cols[-1]] + datetime.timedelta(days=6)
    text(sl, TX, 0.80, 11.6, 0.26,
         f'{d0:%Y-%m-%d} — {d1:%Y-%m-%d} · {len(cats)} 个工作分类 · {n} 项工作任务 · '
         f'按周排布（{len(cols)} 周）', 10, False, LGRAY)
    text(sl, TX + TW - 1.2, 0.34, 1.2, 0.26, '联通', 10, False, LGRAY, PP_ALIGN.RIGHT)
    rect(sl, TX, 1.10, TW, 0.022, fill=RED)

    # ── 左侧表头
    rect(sl, TX, BODY_TOP - HEAD_H, COL_CAT + COL_NO + COL_TASK, HEAD_H, fill=HEAD_BG)
    text(sl, TX + 0.06, BODY_TOP - HEAD_H, COL_CAT - 0.10, HEAD_H, '工作分类',
         9, True, RED_DEEP, PP_ALIGN.CENTER)
    text(sl, TX + COL_CAT, BODY_TOP - HEAD_H, COL_NO, HEAD_H, '序',
         9, True, RED_DEEP, PP_ALIGN.CENTER)
    text(sl, TX + COL_CAT + COL_NO + 0.06, BODY_TOP - HEAD_H,
         COL_TASK - 0.10, HEAD_H, '工作任务', 9, True, RED_DEEP)

    # ── 月份带
    for k, (c0, c1, d) in enumerate(months):
        x = chart_x + (cols.index(c0)) * WEEK_W
        w = (cols.index(c1) - cols.index(c0) + 1) * WEEK_W
        rect(sl, x, BODY_TOP - HEAD_H, w, HEAD_H, fill=HEAD_BG,
             line=MONTH_LINE, lw=0.6)
        if d:
            full = f'{d.year}年{d.month}月'
            short = f'{d.month}月'
            label = full if len(full) * 8.5 / 72 <= w - 0.05 else short
        else:
            label = ''
        text(sl, x, BODY_TOP - HEAD_H + 0.02, w, 0.19, label, 8.5, True, RED_DEEP, PP_ALIGN.CENTER)
        wd = weeks.get(c0)          # 该月带首周的真实起始日（不是 R1 的月份起始日）
        if wd:
            dl = f'{wd.month}/{wd.day}起'
            if len(dl) * 6.5 / 72 <= w - 0.03:      # 带太窄（如 10 月只占 1 周）就不写，副标已给起止日
                text(sl, x, BODY_TOP - HEAD_H + 0.20, w, 0.15,
                     dl, 6.5, False, LGRAY, PP_ALIGN.CENTER)

    # ── 甘特区背景（白）+ 周竖线 + 月边界
    rect(sl, chart_x, BODY_TOP, WEEK_W * len(cols), total_h, fill=WHITE)
    for i in range(1, len(cols)):
        x = chart_x + i * WEEK_W
        rect(sl, x, BODY_TOP, 0.008, total_h, fill=GRID)
    for (c0, _c1, _d) in months:
        i = cols.index(c0)
        if i > 0:
            rect(sl, chart_x + i * WEEK_W, BODY_TOP, 0.011, total_h, fill=MONTH_LINE)

    # 甘特区每行横向发丝线（在条形之前画，条形压在它上面）
    for i in range(1, n):
        rect(sl, chart_x, body_top + i * ROW_H - 0.004, WEEK_W * len(cols), 0.008, fill=ROWLINE)

    # ── 任务行
    for i, t in enumerate(tasks):
        y = body_top + i * ROW_H
        # 分类列交替底色
        ci = cats.index(t['cat'])
        rect(sl, TX, y, COL_CAT, ROW_H, fill=GRP_A if ci % 2 == 0 else GRP_B)
        rect(sl, TX + COL_CAT, y, COL_NO + COL_TASK, ROW_H, fill=WHITE)
        rect(sl, TX, y + ROW_H - 0.004, COL_CAT + COL_NO + COL_TASK, 0.008, fill=ROWLINE)

        text(sl, TX + COL_CAT, y, COL_NO, ROW_H,
             str(t['no']) if t['no'] is not None else '', FS_NO, False, LGRAY, PP_ALIGN.CENTER)
        text(sl, TX + COL_CAT + COL_NO + 0.06, y, COL_TASK - 0.10, ROW_H,
             t['task'], FS_TASK, False, DARK)

        # 条形：多阶段分色 + 条内文字（照抄源表单元格原文）
        nseg = len(t['segs'])
        for si, (c0, c1, stxt) in enumerate(t['segs']):
            i0, i1 = cols.index(c0), cols.index(c1)
            x = chart_x + i0 * WEEK_W + 0.014
            w = (i1 - i0 + 1) * WEEK_W - 0.028
            if w < 0.04:
                w = 0.04
            fillc, txtc = seg_style(si, nseg)
            edgec = {PHASE_LIGHT: RGBColor(0xC9, 0x7C, 0x80),
                     PHASE_MID: RGBColor(0xB0, 0x4A, 0x4A),
                     PHASE_DEEP: RGBColor(0x8F, 0x00, 0x00)}[fillc]
            bar = rect(sl, x, y + (ROW_H - BAR_H) / 2, w, BAR_H,
                       fill=fillc, line=edgec, lw=0.5)
            fs = fit_font(stxt, w - 0.035)
            if fs:
                tf = bar.text_frame
                tf.word_wrap = False
                tf.margin_left = 0; tf.margin_right = 0
                tf.margin_top = 0; tf.margin_bottom = 0
                tf.vertical_anchor = MSO_ANCHOR.MIDDLE
                pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.CENTER
                rr = pp.add_run(); rr.text = stxt
                cnfont(rr, fs, False, txtc)
            else:
                # 条内放不下 → 紧贴条形右侧写，字号固定 5.8pt（末段右侧通常为空）
                room = (len(cols) - 1 - i1) * WEEK_W - 0.02
                if room > 0.30:
                    nw = min(room, len(stxt) * 5.8 / 72 + 0.08)
                    rect(sl, x + w + 0.018, y + (ROW_H - BAR_H) / 2, nw, BAR_H,
                         fill=RGBColor(0xFD, 0xEC, 0xEC),
                         line=RGBColor(0xE4, 0xC2, 0xC5), lw=0.5)
                    text(sl, x + w + 0.042, y, max(nw - 0.05, 0.2), ROW_H,
                         stxt, 5.8, False, RED_DEEP)
                else:
                    tf = bar.text_frame
                    tf.word_wrap = False
                    tf.margin_left = 0; tf.margin_right = 0
                    tf.margin_top = 0; tf.margin_bottom = 0
                    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
                    pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.CENTER
                    rr = pp.add_run(); rr.text = stxt
                    cnfont(rr, 5.2, False, txtc)

    # 分类列纵向合并（文字居中）
    i = 0
    while i < n:
        j = i
        while j + 1 < n and tasks[j + 1]['cat'] == tasks[i]['cat']:
            j += 1
        cy = body_top + i * ROW_H
        ch = (j - i + 1) * ROW_H
        rect(sl, TX + 0.02, cy + 0.012, COL_CAT - 0.04, ch - 0.024,
             fill=None, line=RED_MID, lw=0.75)
        text(sl, TX + 0.03, cy, COL_CAT - 0.06, ch, tasks[i]['cat'],
             FS_CAT, True, RED_DEEP, PP_ALIGN.CENTER)
        i = j + 1

    # 外框
    rect(sl, TX, BODY_TOP - HEAD_H, TW, HEAD_H + total_h, fill=None, line=MONTH_LINE, lw=1.0)

    # 底部说明
    note = ('阶段色阶：浅红＝前置阶段 · 中红＝推进阶段 · 深红＝验收节点（终验/初验）；'
            '文字照抄源表单元格原文。数据资源建设中 15 项任务按「年底—初验—终验」三阶段同步推进，'
            '各阶段成效目标值见《项目建设成效指标》。')
    text(sl, TX, body_top + total_h + 0.05, TW, 0.22, note, 8, False, LGRAY)

    prs.save(out)
    return n, len(cols), len(months), body_top + total_h + 0.30


def main():
    src, out = sys.argv[1], sys.argv[2]
    n, nc, nm, bottom = build(src, out)
    print('══ P10 项目建设详细里程碑（甘特图）══')
    print(f'  任务 {n} 项 × 周列 {nc} 个 × 月份带 {nm} 个')
    print(f'  行高 {ROW_H}in  条高 {BAR_H}in  标签 {FS_TASK}pt')
    print(f'  版面底部 {bottom:.2f}in  {"✅" if bottom < 7.5 else "❌ 越界"}')
    print(f'  已写出 → {out}')


if __name__ == '__main__':
    main()
