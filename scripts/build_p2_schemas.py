#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P2「综合指标详细说明」三个版式方案对比稿

按用户要求：与 P1（通栏 + 2×2 卡片）风格拉开距离，主体按六个维度组织、每维度内写具体内容。
三个方案只在「主体区版式」不同，页头、导语、配色、字号体系完全一致，便于横向比较。

方案一 六柱纵列：六个纵向柱，每柱一个维度，指标在柱内竖排
方案二 树状展开：左侧根节点，横向展开六个维度节点，再展开到 18 项指标（带连接线）
方案三 横向中轴：中间一条横向主轴，上下各三个维度栏
"""
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

PW, PH = 13.333, 7.5
TX, TW = 0.62, 12.09
RULE_Y = 0.82
LEAD_Y = 0.94
BODY_TOP = 1.66
BODY_BOT = 7.10

RED = RGBColor(0xC0, 0x00, 0x00)
RED_DEEP = RGBColor(0x8F, 0x00, 0x00)
RED_MID = RGBColor(0xD9, 0x6C, 0x6C)
PINK_LT = RGBColor(0xFD, 0xF3, 0xF4)
PINK_MD = RGBColor(0xF2, 0xD0, 0xD3)
PINK_DP = RGBColor(0xE8, 0xA9, 0xAC)
BORDER = RGBColor(0xE4, 0xC2, 0xC5)
INK = RGBColor(0x1A, 0x1A, 0x1A)
GRAY = RGBColor(0x59, 0x59, 0x59)
LGRAY = RGBColor(0x8C, 0x8C, 0x8C)
BG = RGBColor(0xF7, 0xF7, 0xF7)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
WATERMARK = RGBColor(0xF4, 0xF4, 0xF4)
FONT = '微软雅黑'
LOGO = '/opt/data/.tmp_ppt/unicom_logo_big.png'


def cnfont(run, size, bold=False, color=INK, name=FONT):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {}); rPr.append(el)
        el.set('typeface', name)


def rect(sl, x, y, w, h, fill=None, line=None, lw=0.75,
         shape=MSO_SHAPE.RECTANGLE, adj=None, deco=False):
    s = sl.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if adj is not None:
        try:
            s.adjustments[0] = adj
        except Exception:
            pass
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid(); s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line; s.line.width = Pt(lw)
    s.shadow.inherit = False
    if deco:
        s.name = 'DECO'
    return s


def text(sl, x, y, w, h, txt, size, bold=False, color=INK, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=1.18, wrap=True):
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = wrap
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, ln in enumerate(txt.split('\n')):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_before = Pt(0); p.space_after = Pt(0)
        r = p.add_run(); r.text = ln
        cnfont(r, size, bold, color)
    return tb


def seg_para(sl, x, y, w, h, segs, fs=9, spacing=1.30):
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.TOP
    p = tf.paragraphs[0]
    p.line_spacing = spacing
    p.space_before = Pt(0); p.space_after = Pt(0)
    r0 = p.add_run(); r0.text = '■  '
    cnfont(r0, fs, True, RED)
    for txt, bold, col in segs:
        r = p.add_run(); r.text = txt
        cnfont(r, fs, bold, col or GRAY)
    return tb


def need_h(txt, w_in, fs, spacing=1.18):
    per = max(1, int(w_in / (fs / 72)))
    n = 0
    for ln in txt.split('\n'):
        n += max(1, -(-len(ln) // per))
    return n * fs * spacing / 72


def page_head(sl, chapter, title):
    for r_ in (1.45, 1.05, 0.68):
        rect(sl, 12.05 - r_, 7.32 - r_, r_ * 2, r_ * 2, fill=None, line=WATERMARK,
             lw=1.1, shape=MSO_SHAPE.OVAL, deco=True)
    tb = sl.shapes.add_textbox(Inches(TX), Inches(0.26), Inches(9.6), Inches(0.48))
    tf = tb.text_frame
    tf.word_wrap = False
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
    r1 = p.add_run(); r1.text = chapter + '-'
    cnfont(r1, 20, True, LGRAY)
    r2 = p.add_run(); r2.text = title
    cnfont(r2, 20, True, INK)
    try:
        sl.shapes.add_picture(LOGO, Inches(TX + TW - 1.30), Inches(0.28),
                              width=Inches(1.30), height=Inches(1.30 * 255 / 795))
    except Exception:
        pass
    rect(sl, TX, RULE_Y, TW, 0.018, fill=RED)


def badge(sl, x, y, cls, w=0.60, h=0.19, fs=6.5):
    own = (cls == '自主')
    rect(sl, x, y, w, h, fill=PINK_MD if own else BG, line=None,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.35)
    text(sl, x, y + 0.012, w, h, cls, fs, True, RED_DEEP if own else LGRAY, PP_ALIGN.CENTER)


# ── 六个维度的具体内容
DIMS = [
    ('标准规范', '规范体系是全项目统一依据', PINK_LT,
     [('技术规范与标准规范编制', '7 类技术规范 ＋ 3 套标准规范；五大基础库建设规范', '自主')]),
    ('数据汇聚', '汇聚水平决定成效上限', PINK_LT,
     [('数据资源归集覆盖率', '省直部门编目 ≥8000 类；省市目录 100% 级联', '外部'),
      ('基础库主体覆盖率、关联率', '自然人户籍 ≥99%、法人主体 ≥99%', '外部'),
      ('主题库专题库建成与场景覆盖', '主题库 5 个：数字经济、一人一档、一企一档、实有地址、川渝协同', '外部')]),
    ('数据治理', '治理质量决定数据可用', PINK_LT,
     [('「一数一源一标准」落地率', '1200 项数据元标准编制发布', '外部'),
      ('数据质量达标率', '基础库达标率 ≥92%、更新率 ≥99%', '自主'),
      ('数据共享开放效能', '共享申请审核响应率 ≥95%', '外部')]),
    ('应用赋能', '最终体现在场景与赋能', PINK_LT,
     [('「高效办成一件事」供数满足率', '≥90%', '外部'),
      ('辅助决策支撑能力', '数据驾驶舱覆盖 6 大专题', '外部'),
      ('跨区域跨层级赋能成效', '向重庆提供数据资源 200 个', '外部')]),
    ('数据安全', '安全是数据可用的前提', PINK_LT,
     [('数据分类分级与个人信息保护率', '按分类分级要求全覆盖', '自主'),
      ('安全风险监测处置闭环率', '监测—研判—处置—复盘全闭环', '自主'),
      ('第三方安全监管与实战检验', '拦截率 ≥80%、MTTD ≤2h、MTTR ≤4h', '自主'),
      ('数据服务相关安全', '数据服务调用安全可控', '自主')]),
    ('性能要求', '性能是上线运行的硬门槛', PINK_LT,
     [('业务响应与并发吞吐指标', '6000 条 / 秒', '自主'),
      ('可用性与高可用指标', '可用性 99.9%', '自主'),
      ('页面查询性能指标', '按初设性能指标执行', '自主'),
      ('数据容量与处理性能指标', '按初设性能指标执行', '自主')]),
]

STD_7 = ['数据编目', '数据归集', '数据治理', '数据共享', '数据开放', '授权运营', '安全管理']
STD_3 = '政务数据目录指南 · 数据质量提升指南 · 一数一源工作指引'

LEADS = [
    [('六个维度、18 项指标', True, RED),
     ('逐项明确指标内涵、核心量化目标与阶段性验收标准，是全项目唯一的验收与考核口径，不再另设标准。', False, GRAY)],
    [('其中', False, GRAY), ('10 项为第一类·平台自主、8 项为第二类·依赖外部', True, RED),
     ('，责任边界在指标层面就已划定，避免验收时争议。', False, GRAY)],
]


def leads(sl):
    seg_para(sl, TX, LEAD_Y, TW, 0.24, LEADS[0])
    seg_para(sl, TX, LEAD_Y + 0.30, TW, 0.24, LEADS[1])


# ═══════════ 方案一：六柱纵列 ═══════════
def schema1(sl):
    page_head(sl, '方案一 · 六柱纵列', '综合指标详细说明')
    leads(sl)
    gap = 0.09
    cw = (TW - 5 * gap) / 6
    avail = BODY_BOT - (BODY_TOP + 1.16)
    for i, (name, note, tint, items) in enumerate(DIMS):
        x = TX + i * (cw + gap)
        # 柱头：实心红
        rect(sl, x, BODY_TOP, cw, 0.82, fill=RED if i % 2 == 0 else RED_DEEP)
        text(sl, x, BODY_TOP + 0.10, cw, 0.30, name, 11.5, True, WHITE, PP_ALIGN.CENTER)
        text(sl, x, BODY_TOP + 0.44, cw, 0.24, f'{len(items)} 项', 8.5, False,
             RGBColor(0xF3, 0xD6, 0xD8), PP_ALIGN.CENTER)
        # 内涵
        rect(sl, x, BODY_TOP + 0.82, cw, 0.34, fill=PINK_LT)
        text(sl, x + 0.06, BODY_TOP + 0.86, cw - 0.12, 0.28, note, 7, False, LGRAY,
             PP_ALIGN.CENTER)
        # 柱体
        rect(sl, x, BODY_TOP + 1.16, cw, avail, fill=WHITE, line=BORDER, lw=0.8)
        n = len(items)
        ih = avail / n
        for j, (nm, tgt, cls) in enumerate(items):
            iy = BODY_TOP + 1.16 + j * ih
            if j > 0:
                rect(sl, x + 0.10, iy, cw - 0.20, 0.008, fill=BORDER)
            inner = cw - 0.24
            text(sl, x + 0.12, iy + 0.10, inner, need_h(nm, inner, 8.2), nm, 8.2, True, INK)
            nh = need_h(nm, inner, 8.2)
            text(sl, x + 0.12, iy + 0.14 + nh, inner, need_h(tgt, inner, 7.4) + 0.04,
                 tgt, 7.4, False, GRAY)
            badge(sl, x + 0.12, iy + 0.20 + nh + need_h(tgt, inner, 7.4) + 0.04,
                  cls, w=0.56, h=0.18, fs=6)
        # 标准规范只有 1 项，把 7 类技术规范与 3 套标准规范列出，填满柱体
        if n == 1:
            sy = BODY_TOP + 1.16 + 1.02
            text(sl, x + 0.12, sy, cw - 0.24, 0.20, '7 类技术规范', 7.5, True, RED_DEEP)
            cy2 = sy + 0.22
            for k2, sb in enumerate(STD_7):
                rect(sl, x + 0.12, cy2, cw - 0.24, 0.215, fill=PINK_LT)
                rect(sl, x + 0.12, cy2, 0.026, 0.215, fill=RED_MID)
                text(sl, x + 0.22, cy2, cw - 0.36, 0.215, sb, 7.5, False, GRAY,
                     anchor=MSO_ANCHOR.MIDDLE)
                cy2 += 0.235
            text(sl, x + 0.12, cy2 + 0.05, cw - 0.24, 0.20, '3 套标准规范', 7.5, True, RED_DEEP)
            text(sl, x + 0.12, cy2 + 0.25, cw - 0.24, 0.44, STD_3, 7, False, GRAY, spacing=1.14)


# ═══════════ 方案二：树状展开 ═══════════
def schema2(sl):
    page_head(sl, '方案二 · 树状展开', '综合指标详细说明')
    leads(sl)
    total = sum(len(d[3]) for d in DIMS)
    row_h = 0.26
    gap_g = 0.115
    y = BODY_TOP + 0.06
    # 根节点
    root_x, root_w = TX, 1.66
    dim_x, dim_w = TX + 1.86, 1.72
    item_x = dim_x + dim_w + 0.30
    item_w = TX + TW - item_x
    root_h = 1.50
    root_y = BODY_TOP + (BODY_BOT - BODY_TOP - root_h) / 2
    rect(sl, root_x, root_y, root_w, root_h, fill=RED)
    text(sl, root_x, root_y + 0.18, root_w, 0.28, '综合评价', 13, True, WHITE, PP_ALIGN.CENTER)
    text(sl, root_x, root_y + 0.50, root_w, 0.28, '指标体系', 13, True, WHITE, PP_ALIGN.CENTER)
    rect(sl, root_x + 0.30, root_y + 0.88, root_w - 0.60, 0.012, fill=RGBColor(0xE8, 0xA9, 0xAC))
    text(sl, root_x, root_y + 0.98, root_w, 0.22, '6 个维度', 8.5, False,
         RGBColor(0xF3, 0xD6, 0xD8), PP_ALIGN.CENTER)
    text(sl, root_x, root_y + 1.20, root_w, 0.22, f'{total} 项指标', 9.5, True, WHITE,
         PP_ALIGN.CENTER)

    for di, (name, note, tint, items) in enumerate(DIMS):
        n = len(items)
        gh = n * row_h + (n - 1) * 0.02
        # 维度节点
        dy = y + (gh - 0.62) / 2
        rect(sl, dim_x, dy, dim_w, 0.62, fill=PINK_MD)
        rect(sl, dim_x, dy, 0.040, 0.62, fill=RED)
        text(sl, dim_x + 0.12, dy + 0.06, dim_w - 0.20, 0.26, name, 10.5, True, RED_DEEP)
        text(sl, dim_x + 0.12, dy + 0.32, dim_w - 0.20, 0.22, f'{n} 项 · {note}', 7, False, GRAY)
        # 根 → 维度 连接线
        cy = dy + 0.31
        rect(sl, root_x + root_w, cy - 0.009, dim_x - (root_x + root_w), 0.018, fill=RED_MID)
        # 维度 → 指标 连接线（竖干 + 每行横线）
        stem_x = dim_x + dim_w
        rect(sl, stem_x + 0.005, y + row_h / 2 - 0.009, 0.018, gh - row_h, fill=RED_MID)
        for j, (nm, tgt, cls) in enumerate(items):
            ry = y + j * (row_h + 0.02)
            rect(sl, stem_x, ry + row_h / 2 - 0.009, 0.26, 0.018, fill=RED_MID)
            rect(sl, item_x, ry, item_w, row_h,
                 fill=WHITE if di % 2 == 0 else PINK_LT)
            text(sl, item_x + 0.10, ry, 0.32, row_h, f'{j+1:02d}', 6.8, False, LGRAY,
                 anchor=MSO_ANCHOR.MIDDLE)
            text(sl, item_x + 0.44, ry, 2.62, row_h, nm, 8.5, True, INK,
                 anchor=MSO_ANCHOR.MIDDLE, wrap=False)
            rect(sl, item_x + 3.10, ry + 0.05, 0.010, row_h - 0.10, fill=BORDER)
            text(sl, item_x + 3.22, ry, item_w - 4.14, row_h, tgt, 7.5, False, GRAY,
                 anchor=MSO_ANCHOR.MIDDLE, wrap=False)
            badge(sl, item_x + item_w - 0.66, ry + (row_h - 0.17) / 2, cls,
                  w=0.56, h=0.17, fs=6)
        y += gh + gap_g


# ═══════════ 方案三：横向中轴（上三下三） ═══════════
def schema3(sl):
    page_head(sl, '方案三 · 横向中轴', '综合指标详细说明')
    leads(sl)
    top_groups = DIMS[:3]
    bot_groups = DIMS[3:]
    gap = 0.14
    cw = (TW - 2 * gap) / 3
    band_h = 0.38
    avail = BODY_BOT - BODY_TOP - band_h - 0.16
    top_h = avail * 0.36
    bot_h = avail * 0.64
    # 上排
    for i, (name, note, tint, items) in enumerate(top_groups):
        x = TX + i * (cw + gap)
        y = BODY_TOP
        rect(sl, x, y, cw, top_h, fill=WHITE, line=BORDER, lw=0.9)
        rect(sl, x, y, cw, 0.045, fill=RED_MID)
        text(sl, x + 0.18, y + 0.10, cw - 0.90, 0.26, name, 11, True, RED_DEEP)
        text(sl, x + cw - 0.72, y + 0.10, 0.56, 0.26, f'{len(items)} 项', 9, True, RED,
             PP_ALIGN.RIGHT)
        text(sl, x + 0.18, y + 0.38, cw - 0.36, 0.22, note, 7.5, False, LGRAY)
        iy = y + 0.64
        ih = (top_h - 0.70) / max(len(items), 1)
        for j, (nm, tgt, cls) in enumerate(items):
            text(sl, x + 0.18, iy, cw - 1.00, 0.20, nm, 8.5, True, INK)
            badge(sl, x + cw - 0.78, iy, cls, w=0.56, h=0.18, fs=6)
            text(sl, x + 0.18, iy + 0.21, cw - 0.36, 0.20, tgt, 7.5, False, GRAY)
            iy += max(ih, 0.44)
    # 中轴
    by = BODY_TOP + top_h + 0.08
    rect(sl, TX, by, TW, band_h, fill=RED)
    text(sl, TX + 0.24, by, 4.2, band_h, '综合评价指标体系', 11.5, True, WHITE,
         anchor=MSO_ANCHOR.MIDDLE)
    text(sl, TX + 4.60, by, TW - 4.80, band_h,
         '6 个维度 · 18 项指标　｜　10 项平台自主 · 8 项依赖外部', 9, False,
         RGBColor(0xF3, 0xD6, 0xD8), anchor=MSO_ANCHOR.MIDDLE)
    # 下排
    for i, (name, note, tint, items) in enumerate(bot_groups):
        x = TX + i * (cw + gap)
        y = by + band_h + 0.08
        rect(sl, x, y, cw, bot_h, fill=WHITE, line=BORDER, lw=0.9)
        rect(sl, x, y, cw, 0.045, fill=RED)
        text(sl, x + 0.18, y + 0.10, cw - 0.90, 0.26, name, 11, True, RED_DEEP)
        text(sl, x + cw - 0.72, y + 0.10, 0.56, 0.26, f'{len(items)} 项', 9, True, RED,
             PP_ALIGN.RIGHT)
        text(sl, x + 0.18, y + 0.38, cw - 0.36, 0.22, note, 7.5, False, LGRAY)
        iy = y + 0.66
        ih = (bot_h - 0.72) / len(items)
        for j, (nm, tgt, cls) in enumerate(items):
            if j > 0:
                rect(sl, x + 0.18, iy - 0.03, cw - 0.36, 0.008, fill=BORDER)
            text(sl, x + 0.18, iy, cw - 1.00, 0.20, nm, 8.5, True, INK)
            badge(sl, x + cw - 0.78, iy, cls, w=0.56, h=0.18, fs=6)
            text(sl, x + 0.18, iy + 0.21, cw - 0.36, 0.20, tgt, 7.6, False, GRAY)
            iy += max(ih, 0.46)


def build(out):
    prs = Presentation()
    prs.slide_width = Emu(int(PW * 914400))
    prs.slide_height = Emu(int(PH * 914400))
    for fn in (schema1, schema2, schema3):
        fn(prs.slides.add_slide(prs.slide_layouts[6]))
    prs.save(out)


if __name__ == '__main__':
    build(sys.argv[1])
    print('  已写出 →', sys.argv[1])
