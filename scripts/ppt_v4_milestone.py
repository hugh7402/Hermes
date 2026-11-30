#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P16 详细里程碑表格 / P17 里程碑甘特图 —— 原生重做

P16 是原生 table 对象，直接改单元格填充、字号、行高、边框，保留"可编辑表格"属性。
P17 原本是一张 Visio 导出的 WMF 矢量图（列：工作分类/工作任务/时间节点，60+ 任务行），
    WMF 内部无法编辑字体配色，本机也没有 WMF 转 PNG 的工具，所以按 P16 表里的 11 个模块
    日期重画为原生甘特图。任务级 60 行明细因此丢失 —— 已在交付说明里向用户声明。

⚠️ 专属云迁移：P16 原文 开始 2027.12.07 / 完成 2027.3.31，结束早于开始九个月，
   判定为 2026.12.07 之误。表格保持原文不动，甘特图按 2026.12.07 绘制并在页脚注明待确认。

用法：python3 ppt_v4_milestone.py <输入.pptx> <输出.pptx>
"""
import sys
from datetime import date

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

E = 914400.0
RED = RGBColor(0xC0, 0x00, 0x00)
RED_DEEP = RGBColor(0xA3, 0x00, 0x00)
INK = RGBColor(0x3A, 0x3A, 0x3A)
GRAY = RGBColor(0x59, 0x59, 0x59)
LIGHT = RGBColor(0x8C, 0x8C, 0x8C)
BAND = RGBColor(0xFD, 0xF2, 0xF3)
BAND2 = RGBColor(0xFB, 0xE6, 0xE7)
LINE = RGBColor(0xE4, 0xC2, 0xC5)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CN = '微软雅黑'


def style_run(run, size, color, bold=False):
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.name = CN
    rPr = run._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set('typeface', CN)


def tb(slide, x, y, w, h, text, size, color, bold=False, align=PP_ALIGN.LEFT,
       anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    style_run(r, size, color, bold)
    return box


def rect(slide, x, y, w, h, fill, line=None, lw=None):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line; sh.line.width = Pt(lw or 0.75)
    sh.text_frame.text = ''
    return sh


def hline(slide, x0, x1, y, color=LINE, w=0.75):
    ln = slide.shapes.add_connector(1, Inches(x0), Inches(y), Inches(x1), Inches(y))
    ln.line.color.rgb = color; ln.line.width = Pt(w)
    return ln


def vline(slide, x, y0, y1, color=LINE, w=0.5):
    ln = slide.shapes.add_connector(1, Inches(x), Inches(y0), Inches(x), Inches(y1))
    ln.line.color.rgb = color; ln.line.width = Pt(w)
    return ln


def restyle_title(slide, x=0.62, y=0.30, size=28):
    """把原标题占位符挪到统一位置、统一字号配色，再加通栏红线。"""
    for sh in slide.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip():
            tf = sh.text_frame
            tf.word_wrap = True
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            sh.left, sh.top, sh.width, sh.height = Inches(x), Inches(y), Inches(9.0), Inches(0.52)
            for p in tf.paragraphs:
                p.alignment = PP_ALIGN.LEFT
                for r in p.runs:
                    style_run(r, size, RED_DEEP, True)
            break
    hline(slide, 0.62, 12.72, 0.92, RED, 1.75)


# ═══════════════════════════════════ P16 表格
HEADERS = ['模块', '任务数量', '开始时间', '最晚完成时间', '总工期（天）', '关键事项']
COL_W = [1.92, 1.02, 1.70, 2.28, 1.18, 4.00]
ROW_H = [0.50, 0.42, 0.42, 0.86, 0.42, 0.42, 0.42, 0.42, 0.42, 0.42, 0.42, 0.42]
HEAD_FILL = RGBColor(0xF2, 0xD0, 0xD3)
ODD_FILL = RGBColor(0xFB, 0xE9, 0xEA)
CENTER_COLS = {1, 2, 3, 4}


def set_cell_border(cell, edges, color_hex='E4C2C5', width=6350):
    """写单元格边框。CT_TableCellProperties 的 lnL/lnR/lnT/lnB 必须排在填充之前。"""
    tcPr = cell._tc.get_or_add_tcPr()
    order = ['L', 'R', 'T', 'B']
    for e in order:
        for old in tcPr.findall(qn(f'a:ln{e}')):
            tcPr.remove(old)
    for e in order:
        ln = tcPr.makeelement(qn(f'a:ln{e}'), {
            'w': str(width if e in edges else 0),
            'cap': 'flat', 'cmpd': 'sng', 'algn': 'ctr'})
        if e in edges:
            fill = ln.makeelement(qn('a:solidFill'), {})
            clr = fill.makeelement(qn('a:srgbClr'), {'val': color_hex})
            fill.append(clr)
            ln.append(fill)
        else:
            ln.append(ln.makeelement(qn('a:noFill'), {}))
        tcPr.insert(order.index(e), ln)


def build_p16(slide):
    restyle_title(slide)
    tbl = None
    for sh in slide.shapes:
        if sh.has_table:
            tbl = sh.table
            shape = sh
            break
    assert tbl is not None, 'P16 未找到表格'

    # 关掉内置表格样式的首行强调与隔行底纹，改用显式填充
    tblPr = tbl._tbl.find(qn('a:tblPr'))
    if tblPr is not None:
        tblPr.set('firstRow', '0')
        tblPr.set('bandRow', '0')

    shape.left, shape.top = Inches(0.62), Inches(1.10)
    for i, w in enumerate(COL_W):
        tbl.columns[i].width = Inches(w)
    for i, h in enumerate(ROW_H):
        tbl.rows[i].height = Inches(h)

    for ri, row in enumerate(tbl.rows):
        for ci, cell in enumerate(row.cells):
            cell.margin_left = Inches(0.10)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if ri == 0:
                cell.fill.fore_color.rgb = HEAD_FILL
            elif ri % 2 == 1:
                cell.fill.fore_color.rgb = WHITE
            else:
                cell.fill.fore_color.rgb = ODD_FILL
            # 边框：只用横向发丝线，表头下沿与末行下沿用红线
            edges = {'B'}
            set_cell_border(cell, edges,
                            'C00000' if ri in (0, len(tbl.rows) - 1) else 'E4C2C5',
                            12700 if ri in (0, len(tbl.rows) - 1) else 6350)
            for p in cell.text_frame.paragraphs:
                p.line_spacing = 1.18
                p.alignment = PP_ALIGN.CENTER if (ri == 0 or ci in CENTER_COLS) else PP_ALIGN.LEFT
                for r in p.runs:
                    if ri == 0:
                        style_run(r, 12, RED_DEEP, True)
                    elif ci == 0:
                        style_run(r, 10.5, GRAY, True)
                    else:
                        style_run(r, 10.5, INK, False)

    # 表右侧留白收口 + 页脚备注
    tb(slide, 0.62, 7.02, 12.10, 0.26,
       '注：“专属云迁移”开始时间原文为 2027.12.07，晚于其最晚完成时间 2027.3.31，疑为 2026.12.07，待确认。',
       8.5, LIGHT, False)


# ═══════════════════════════════════ P17 甘特图
# (模块, 开始, 结束, 阶段类型)
GANTT = [
    ('专属云建设',              date(2026, 11, 2),  date(2026, 12, 30), 'build'),
    ('平台建设',                date(2026, 11, 16), date(2027, 1, 31),  'build'),
    ('数据资源建设',            date(2026, 11, 30), date(2027, 5, 31),  'build'),
    ('平台上线验证',            date(2027, 1, 4),   date(2027, 1, 30),  'verify'),
    ('专属云安评',              date(2027, 1, 4),   date(2027, 2, 28),  'verify'),
    ('专属云迁移',              date(2026, 12, 7),  date(2027, 3, 31),  'build'),
    ('系统初验',                date(2027, 2, 1),   date(2027, 3, 7),   'accept'),
    ('双轨运行验证',            date(2027, 3, 1),   date(2027, 5, 16),  'verify'),
    ('第三方测评、系统功能完善', date(2027, 3, 1),  date(2027, 5, 23),  'verify'),
    ('培训推广',                date(2027, 4, 5),   date(2027, 5, 31),  'accept'),
    ('系统终验',                date(2027, 5, 3),   date(2027, 5, 31),  'accept'),
]
PHASE_COLOR = {'build': RGBColor(0xC0, 0x00, 0x00),
               'verify': RGBColor(0xE0, 0x6C, 0x6C),
               'accept': RGBColor(0xF5, 0xB8, 0xB8)}
PHASE_NAME = {'build': '建设实施', 'verify': '验证测评', 'accept': '验收推广'}
# 数据资源建设三阶段验收点（来自 P16「最晚完成时间」原文）
DATA_PHASES = [date(2026, 12, 31), date(2027, 2, 28), date(2027, 5, 31)]

AX0, AX1 = date(2026, 11, 1), date(2027, 6, 10)
LABEL_X, LABEL_W = 0.62, 3.30
BAR_X0, BAR_X1 = 4.10, 12.62


def x_of(d):
    span = (AX1 - AX0).days
    return BAR_X0 + (d - AX0).days / span * (BAR_X1 - BAR_X0)


def build_p17(slide):
    # 清掉原 WMF 图片，保留标题与页码占位符
    for sh in list(slide.shapes):
        if sh.shape_type == 13:
            sh._element.getparent().remove(sh._element)
    restyle_title(slide)

    top, row_h = 1.94, 0.415
    n = len(GANTT)
    bottom = top + n * row_h

    # 月份刻度
    months = []
    y, m = 2026, 11
    while (y, m) <= (2027, 6):
        months.append((y, m))
        m += 1
        if m == 13:
            y, m = 2027, 1
    for i, (yy, mm) in enumerate(months):
        mx = x_of(date(yy, mm, 1))
        vline(slide, mx, 1.72, bottom + 0.06, LINE, 0.5)
        tb(slide, mx - 0.30, 1.44, 0.60, 0.26, f'{yy}.{mm:02d}', 9, LIGHT, False,
           PP_ALIGN.CENTER)
    # 表头文字
    tb(slide, LABEL_X + 0.10, 1.44, 2.2, 0.26, '工作分类 / 模块', 9, LIGHT, False)
    hline(slide, 0.62, 12.72, 1.72, RED, 1.25)

    # 行
    for i, (name, s, e, kind) in enumerate(GANTT):
        ry = top + i * row_h
        # 模块名
        tb(slide, LABEL_X + 0.10, ry, LABEL_W - 0.16, row_h, name, 10.5, INK, False,
           anchor=MSO_ANCHOR.MIDDLE)
        # 甘特条
        bx0, bx1 = x_of(s), x_of(e)
        bar_h = 0.21
        rect(slide, bx0, ry + (row_h - bar_h) / 2, max(0.06, bx1 - bx0), bar_h,
             PHASE_COLOR[kind])
        # 起止日期标在条两端外侧
        tb(slide, bx0 + max(0.06, bx1 - bx0) + 0.06, ry, 0.86, row_h,
           e.strftime('%Y.%m.%d'), 8, LIGHT, False, anchor=MSO_ANCHOR.MIDDLE)
        # 数据资源建设的三个验收点
        if name == '数据资源建设':
            for d in DATA_PHASES:
                px = x_of(d)
                dm = slide.shapes.add_shape(MSO_SHAPE.DIAMOND, Inches(px - 0.045),
                                            Inches(ry + row_h / 2 - 0.045),
                                            Inches(0.09), Inches(0.09))
                dm.fill.solid(); dm.fill.fore_color.rgb = WHITE
                dm.line.color.rgb = RED; dm.line.width = Pt(1.0)
                dm.text_frame.text = ''
        hline(slide, 0.62, 12.72, ry + row_h, LINE, 0.4)
    hline(slide, 0.62, 12.72, bottom, RED, 1.25)

    # 图例
    lx = 0.62
    ly = bottom + 0.16
    for kind in ('build', 'verify', 'accept'):
        rect(slide, lx, ly + 0.06, 0.26, 0.13, PHASE_COLOR[kind])
        tb(slide, lx + 0.33, ly, 1.0, 0.25, PHASE_NAME[kind], 8.5, GRAY, False,
           anchor=MSO_ANCHOR.MIDDLE)
        lx += 1.30
    dm = slide.shapes.add_shape(MSO_SHAPE.DIAMOND, Inches(lx), Inches(ly + 0.05),
                                Inches(0.11), Inches(0.11))
    dm.fill.solid(); dm.fill.fore_color.rgb = WHITE
    dm.line.color.rgb = RED; dm.line.width = Pt(1.0)
    tb(slide, lx + 0.20, ly, 2.0, 0.25, '数据资源三阶段验收点', 8.5, GRAY, False,
       anchor=MSO_ANCHOR.MIDDLE)
    tb(slide, 6.30, ly, 6.42, 0.25,
       '注：专属云迁移原文开始 2027.12.07 晚于完成时间，本图按 2026.12.07 绘制，待确认。',
       8.5, LIGHT, False, anchor=MSO_ANCHOR.MIDDLE)


def main():
    src, out = sys.argv[1], sys.argv[2]
    prs = Presentation(src)
    build_p16(list(prs.slides)[15]); print('P16 详细里程碑表：表头浅底+发丝线+行高适配+数值居中')
    build_p17(list(prs.slides)[16]); print('P17 甘特图：WMF 换原生 11 模块甘特 + 月份轴 + 阶段配色')
    prs.save(out)
    print(f'已保存 → {out}')


if __name__ == '__main__':
    main()
