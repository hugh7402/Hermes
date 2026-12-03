#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""建设成效综合评价指标体系汇报（8 页）

基线（2026-12-02 用户定稿的 P1）：
  · 标题一行：「章节名-页标题」，前段灰、后段近黑，同字号；下方一条通栏细红线
  · 导语 2 条，红色 ■ 起头，关键表述红色加粗，不加底色
  · 内容块：大号红数字 + 名称 + 灰色副行 + 描述段 + 红点要点
  · 右上角联通 logo（取自数智公司模板素材，非伪造）
  · 无页码、无页脚，章节名已并入标题前缀
  · 右下角浅灰同心圆弧水印装饰
"""
import sys

from openpyxl import load_workbook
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
         anchor=MSO_ANCHOR.TOP, pad=0.0, wrap=True, spacing=1.18):
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = wrap
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = Inches(pad); tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, ln in enumerate(txt.split('\n')):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_before = Pt(0); p.space_after = Pt(0)
        r = p.add_run(); r.text = ln
        cnfont(r, size, bold, color)
    return tb


def seg_para(sl, x, y, w, h, segs, fs=9, spacing=1.30, marker='■'):
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.TOP
    p = tf.paragraphs[0]
    p.line_spacing = spacing
    p.space_before = Pt(0); p.space_after = Pt(0)
    r0 = p.add_run(); r0.text = marker + '  '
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


def page_head(sl, chapter, title, logo=True):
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
    p.space_before = Pt(0); p.space_after = Pt(0)
    r1 = p.add_run(); r1.text = chapter + '-'
    cnfont(r1, 20, True, LGRAY)
    r2 = p.add_run(); r2.text = title
    cnfont(r2, 20, True, INK)
    if logo:
        try:
            sl.shapes.add_picture(LOGO, Inches(TX + TW - 1.30), Inches(0.28),
                                  width=Inches(1.30), height=Inches(1.30 * 255 / 795))
        except Exception:
            pass
    rect(sl, TX, RULE_Y, TW, 0.018, fill=RED)


def text2(sl, x, y, w, h, txt, size, bold=False, color=INK, align=PP_ALIGN.LEFT,
          anchor=MSO_ANCHOR.TOP, spacing=0.94):
    return text(sl, x, y, w, h, txt, size, bold, color, align, anchor, spacing=spacing)


def dot_item(sl, x, y, w, label, val, fs=8.5, h=0.26):
    rect(sl, x, y + 0.075, 0.052, 0.052, fill=RED_MID, shape=MSO_SHAPE.OVAL)
    tb = sl.shapes.add_textbox(Inches(x + 0.16), Inches(y), Inches(w - 0.16), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = 0; tf.margin_bottom = 0
    p = tf.paragraphs[0]; p.line_spacing = 1.18
    p.space_before = Pt(0); p.space_after = Pt(0)
    r1 = p.add_run(); r1.text = label
    cnfont(r1, fs, True, RED_DEEP)
    r2 = p.add_run(); r2.text = val
    cnfont(r2, fs, False, GRAY)
    return tb


def load(path):
    wb = load_workbook(path, data_only=True)
    wp = wb['目标成效详细指标-平台建设']
    sysnames, pairs, cur = [], [], None
    seen = set()
    for r in range(3, wp.max_row + 1):
        a = wp.cell(r, 2).value; b = wp.cell(r, 3).value
        a = str(a).replace('\n', '').strip() if a else ''
        b = str(b).replace('\n', '').strip() if b else ''
        if a:
            cur = a
            if a not in sysnames:
                sysnames.append(a)
        if a or b:
            disp = b if (b and b not in ('/', cur)) else cur
            if disp and disp not in seen:
                seen.add(disp); pairs.append(disp)
    wo = wb['目标成效详细指标-数据运营']
    lines, cur2 = [], None
    for r in range(4, wo.max_row + 1):
        a = wo.cell(r, 2).value; t = wo.cell(r, 3).value
        if a and str(a).strip():
            cur2 = str(a).replace('\n', '').strip()
            if cur2 and all(x[0] != cur2 for x in lines):
                lines.append([cur2, 0])
        if cur2 and t and str(t).strip() and lines:
            lines[-1][1] += 1
    return sysnames, pairs, lines


# ══════════ P1 ══════════
def p1(sl):
    page_head(sl, '成效指标体系', '建设“1+3+3+3+2”成效指标体系')
    seg_para(sl, TX, LEAD_Y, TW, 0.24,
             [('建设“1+3+3+3+2”成效指标体系，', True, INK),
              ('一个综合评价指标体系，三项详细指标（数据资源、平台建设、运维），三个评价阶段，'
               '三个评分细则，两类验收标准，为项目建设的总遵循、验收考核的总标尺。', False, GRAY)])
    seg_para(sl, TX, LEAD_Y + 0.30, TW, 0.24,
             [('按以“', False, GRAY),
              ('成效效果＋初步设计文件＋招标文件要求', True, RED),
              ('”三重对照为验收基准，一套指标体系', False, GRAY),
              ('贯通', True, RED),
              ('验收与考核两端，做到全程同标、口径统一。', False, GRAY)])

    y, h = 1.70, 1.20
    rect(sl, TX, y, TW, h, fill=WHITE, line=BORDER, lw=1.0)
    rect(sl, TX, y, 0.055, h, fill=RED)
    text2(sl, TX + 0.24, y + 0.10, 0.86, 0.66, '1', 40, True, RED)
    text(sl, TX + 1.12, y + 0.12, 4.4, 0.28, '个综合评价指标体系', 13.5, True, INK)
    text(sl, TX + 1.12, y + 0.42, 4.4, 0.22, '综合验收与考核口径', 9, False, LGRAY)
    text(sl, TX + 1.12, y + 0.68, 4.9, 0.46,
         '覆盖标准规范、数据汇聚、数据治理、应用赋能、数据安全、性能要求六个维度共 18 项指标，'
         '逐项明确指标内涵、核心量化目标与阶段性验收标准，是项目综合验收与考核口径。',
         8, False, GRAY, spacing=1.20)
    dims = [('标准规范', 1), ('数据汇聚', 3), ('数据治理', 3),
            ('应用赋能', 3), ('数据安全', 4), ('性能要求', 4)]
    bx0 = TX + 6.46
    bw = (TX + TW - 0.22 - bx0 - 5 * 0.07) / 6
    text(sl, bx0, y + 0.08, 6 * bw + 5 * 0.07, 0.20, '6 个维度·18 项指标', 8.5, True,
         RED_DEEP, PP_ALIGN.CENTER)
    for i, (nm, n) in enumerate(dims):
        bx = bx0 + i * (bw + 0.07)
        rect(sl, bx, y + 0.32, bw, 0.80, fill=PINK_LT, line=BORDER, lw=0.6)
        text2(sl, bx, y + 0.36, bw, 0.34, str(n), 18, True, RED, PP_ALIGN.CENTER)
        text(sl, bx, y + 0.70, bw, 0.20, nm, 7.5, False, GRAY, PP_ALIGN.CENTER)
        text(sl, bx, y + 0.88, bw, 0.18, '项', 7, False, LGRAY, PP_ALIGN.CENTER)

    blocks = [
        ('3', '项详细指标',
         '按平台建设、数据资源、运维管理，三项指标各自独立赋分、分别验收，形成从系统建成、到数据可用、再到长效运行的完整链条。',
         [('平台建设：', '56 个系统建设指标，按“完成初设、招标文件要求的所有功能的开发、对接、测试及安全测评，'
                         '具备上线运行条件”验收'),
          ('数据资源：', '16 条主线、59 项任务，逐条设定三阶段成效目标值'),
          ('运维：', '5 项 7×24 小时服务保障时限，叠加 2 个年度持续成效目标')], None),
        ('3', '个评价阶段',
         '以时间节点锚定成效，指标要求逐级抬升，从平台成型到初验、终验层层递进，每个阶段都有可核验的达标动作。',
         [('2026 年 12 月底：', '主体平台建成，53 项运营任务达到目标值'),
          ('2027 年 2 月底：', '全部平台建成，完成系统初验，57 项任务达标'),
          ('2027 年 5 月底：', '完成系统终验，60 项任务全覆盖')], None),
        ('3', '个评分细则',
         '把“达标与否”从定性判断变成可计算的分值，评价过程留痕、结果可追溯，避免验收靠印象、凭感觉。',
         [('数据治理评级细则：', '六性一级指标下设二级指标并赋权重，定量与定性评分相结合'),
          ('标准评分细则：', '从内容质量、可操作性、目录结构、合规一致性、编排规范性五个维度，加百分制扣分方式评分'),
          ('安全攻防演练评分细则：', '从流程覆盖率、攻击发现度、防守检验成效、整改闭环成效、能力沉淀成效五个维度赋权重评分')],
         None),
        ('2', '类验收标准',
         '按成效是否受外部条件制约划清责任边界：能自主兑现的不打折扣，需要中心协调的提前说清。',
         [('第一类·平台自主 10 项：', '功能建成即验收，无外部依赖，一次性验收不分期'),
          ('第二类·依赖外部 8 项：', '平台建成但成效依赖外部条件，未达成的报中心裁决')],
         '合计覆盖 10 项 + 8 项 = 18 项综合评价指标，无一项遗漏'),
    ]
    cw = (TW - 0.16) / 2
    rows = [3.02, 5.06]
    ch = 1.96
    for k, (num, cap, desc, items, foot) in enumerate(blocks):
        x = TX + (k % 2) * (cw + 0.16)
        yy = rows[k // 2]
        rect(sl, x, yy, cw, ch, fill=WHITE, line=BORDER, lw=1.0)
        rect(sl, x, yy, cw, 0.045, fill=RED if k < 2 else RED_DEEP)
        text2(sl, x + 0.24, yy + 0.10, 0.52, 0.42, num, 23, True, RED)
        text(sl, x + 0.78, yy + 0.16, cw - 1.02, 0.28, cap, 12, True, INK)
        text(sl, x + 0.24, yy + 0.52, cw - 0.48, 0.38, desc, 8.5, False, GRAY, spacing=1.20)
        iy = yy + 0.94
        for lbl, val in items:
            dot_item(sl, x + 0.24, iy, cw - 0.48, lbl, val, fs=8.5, h=0.26)
            iy += 0.28
        if foot:
            rect(sl, x + 0.24, iy + 0.01, cw - 0.48, 0.010, fill=BORDER)
            text(sl, x + 0.24, iy + 0.06, cw - 0.48, 0.20, foot, 8, False, LGRAY)


# ══════════ P2 ══════════
IND = [
    ('标准规范', '规范体系是全项目统一依据',
     [('技术规范与标准规范编制', '7 类技术规范 + 3 套标准规范；五大基础库建设规范', '自主')]),
    ('数据汇聚', '汇聚水平决定成效上限',
     [('数据资源归集覆盖率', '省直部门编目 ≥8000 类；省市目录 100% 级联', '外部'),
      ('基础库主体覆盖率、关联率', '自然人户籍 ≥99%、法人主体 ≥99%', '外部'),
      ('主题库专题库建成与场景覆盖', '主题库 5 个：数字经济、一人一档、一企一档、实有地址、川渝协同', '外部')]),
    ('数据治理', '治理质量决定数据可用',
     [('「一数一源一标准」落地率', '1200 项数据元标准编制发布', '外部'),
      ('数据质量达标率', '基础库达标率 ≥92%、更新率 ≥99%', '自主'),
      ('数据共享开放效能', '共享申请审核响应率 ≥95%', '外部')]),
    ('应用赋能', '最终体现在场景与赋能',
     [('「高效办成一件事」供数满足率', '≥90%', '外部'),
      ('辅助决策支撑能力', '数据驾驶舱覆盖 6 大专题', '外部'),
      ('跨区域跨层级赋能成效', '向重庆提供数据资源 200 个', '外部')]),
    ('数据安全', '安全是数据可用的前提',
     [('数据分类分级与个人信息保护率', '按分类分级要求全覆盖', '自主'),
      ('安全风险监测处置闭环率', '监测—研判—处置—复盘全闭环', '自主'),
      ('第三方安全监管与实战检验', '拦截率 ≥80%、MTTD ≤2h、MTTR ≤4h', '自主'),
      ('数据服务相关安全', '数据服务调用安全可控', '自主')]),
    ('性能要求', '性能是上线运行的硬门槛',
     [('业务响应与并发吞吐指标', '6000 条 / 秒', '自主'),
      ('可用性与高可用指标', '可用性 99.9%', '自主'),
      ('页面查询性能指标', '按初设性能指标执行', '自主'),
      ('数据容量与处理性能指标', '按初设性能指标执行', '自主')]),
]


def _cls_badge(sl, x, y, cls):
    own = (cls == '自主')
    w, h = 0.62, 0.19
    rect(sl, x, y, w, h, fill=PINK_MD if own else BG, line=None,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.35)
    text(sl, x, y + 0.012, w, h, cls, 7, True, RED_DEEP if own else LGRAY, PP_ALIGN.CENTER)


def p2(sl):
    page_head(sl, '成效指标体系', '综合指标详细说明')
    seg_para(sl, TX, LEAD_Y, TW, 0.24,
             [('六个维度、18 项指标', True, RED),
              ('逐项明确指标内涵、核心量化目标与阶段性验收标准，是全项目唯一的验收与考核口径，不再另设标准。',
               False, GRAY)])
    seg_para(sl, TX, LEAD_Y + 0.30, TW, 0.24,
             [('其中', False, GRAY), ('10 项为第一类·平台自主、8 项为第二类·依赖外部', True, RED),
              ('，责任边界在指标层面就已划定，避免验收时争议。', False, GRAY)])

    lab_w, gap = 1.66, 0.07
    top = BODY_TOP
    hh = (BODY_BOT - top - 5 * gap) / 6
    y = top
    for name, note, items in IND:
        rect(sl, TX, y, lab_w, hh, fill=PINK_LT, line=BORDER, lw=0.75)
        rect(sl, TX, y, 0.050, hh, fill=RED)
        text(sl, TX + 0.15, y + 0.07, lab_w - 0.26, 0.24, name, 11, True, RED_DEEP)
        text(sl, TX + 0.15, y + 0.30, lab_w - 0.26, 0.20, f'{len(items)} 项', 8.5, False, GRAY)
        text(sl, TX + 0.15, y + 0.50, lab_w - 0.26, hh - 0.56, note, 7, False, LGRAY,
             spacing=1.10)
        cx0 = TX + lab_w + 0.09
        cwav = TW - lab_w - 0.09
        n = len(items)
        cw = (cwav - (n - 1) * gap) / n
        if n == 1:
            nm, tgt, cls = items[0]
            rect(sl, cx0, y, cwav, hh, fill=WHITE, line=PINK_MD, lw=0.75)
            text(sl, cx0 + 0.16, y + 0.10, 2.60, 0.24, nm, 9.5, True, INK)
            subs = ['7 类技术规范', '3 套标准规范', '五大基础库建设规范']
            sx = cx0 + 2.90
            swd = (cwav - 2.90 - 1.05 - 2 * 0.10) / 3
            for k2, sb in enumerate(subs):
                bx = sx + k2 * (swd + 0.10)
                bh = 0.40
                rect(sl, bx, y + (hh - bh) / 2, swd, bh, fill=PINK_LT)
                rect(sl, bx, y + (hh - bh) / 2, 0.028, bh, fill=RED_MID)
                text(sl, bx + 0.13, y + (hh - bh) / 2, swd - 0.22, bh, sb, 9, False, GRAY,
                     anchor=MSO_ANCHOR.MIDDLE)
            _cls_badge(sl, cx0 + cwav - 0.84, y + hh - 0.27, cls)
            y += hh + gap
            continue
        for j, (nm, tgt, cls) in enumerate(items):
            cx = cx0 + j * (cw + gap)
            rect(sl, cx, y, cw, hh, fill=WHITE, line=PINK_MD, lw=0.75)
            inner = cw - 0.26
            fsn = 9.5 if n <= 3 else 9
            text(sl, cx + 0.13, y + 0.07, inner, need_h(nm, inner, fsn), nm, fsn, True, INK)
            text(sl, cx + 0.13, y + 0.10 + need_h(nm, inner, fsn), inner,
                 need_h(tgt, inner, 7.8) + 0.04, tgt, 7.8, False, GRAY)
            _cls_badge(sl, cx + cw - 0.82, y + hh - 0.26, cls)
        y += hh + gap


# ══════════ P3 ══════════
def p3(sl, pairs):
    page_head(sl, '成效指标体系', '分项指标一：平台建设')
    seg_para(sl, TX, LEAD_Y, TW, 0.24,
             [('56 个系统建设指标', True, RED),
              ('统一用一把尺子验收：功能建成即验收，全部为第一类·平台自主，不分期。', False, GRAY)])
    seg_para(sl, TX, LEAD_Y + 0.30, TW, 0.24,
             [('验收同时要求', False, GRAY),
              ('平台对应的运营成效指标同步达成', True, RED),
              ('，避免平台建好而数据没用起来。', False, GRAY)])

    y, h = 1.62, 0.56
    rect(sl, TX, y, TW, h, fill=PINK_LT, line=BORDER, lw=0.75)
    rect(sl, TX, y, 0.055, h, fill=RED)
    text(sl, TX + 0.20, y, 1.20, h, '统一验收标准', 9.5, True, RED_DEEP,
         anchor=MSO_ANCHOR.MIDDLE)
    text(sl, TX + 1.48, y, TW - 1.68, h,
         '完成初设、招标文件要求的所有功能的开发、对接、测试及安全测评，具备上线运行条件。',
         10.5, False, INK, anchor=MSO_ANCHOR.MIDDLE)

    gy = 2.30
    n = len(pairs)
    cols = 7 if n % 7 == 0 else 6      # 56 项按 7×8 正好排满，不留空尾
    rows = -(-n // cols)
    pitch = (6.28 - gy) / rows
    chh = min(0.32, pitch - 0.10)
    cw = (TW - (cols - 1) * 0.05) / cols
    for i, s in enumerate(pairs):
        c, r = i % cols, i // cols
        x = TX + c * (cw + 0.05)
        yy = gy + r * pitch
        rect(sl, x, yy, cw, chh, fill=WHITE, line=PINK_MD, lw=0.6)
        rect(sl, x, yy, 0.028, chh, fill=PINK_DP)
        text(sl, x + 0.07, yy, 0.22, chh, f'{i+1:02d}', 6, False, LGRAY,
             anchor=MSO_ANCHOR.MIDDLE)
        tw_ = cw - 0.30
        fsc = 6.4
        for cand in (7.5, 7.2, 7.0, 6.8, 6.6, 6.4):
            if len(s) * cand / 72 <= tw_:
                fsc = cand
                break
        text(sl, x + 0.28, yy, tw_, chh, s, fsc, False, INK, anchor=MSO_ANCHOR.MIDDLE)

    y = 6.42
    h = 0.50
    rect(sl, TX, y, 1.06, h, fill=PINK_MD)
    text(sl, TX, y, 1.06, h, '建成节拍', 9.5, True, RED_DEEP, PP_ALIGN.CENTER,
         MSO_ANCHOR.MIDDLE)
    segs = [('2026 年 12 月底', '主体平台建成，具备上线运行条件'),
            ('2027 年 2 月底', '全部建成，完成系统初验'),
            ('2027 年 5 月底', '完成系统终验')]
    sw = (TW - 1.06 - 0.08 - 2 * 0.08) / 3
    for i, (t1, t2) in enumerate(segs):
        x = TX + 1.06 + 0.08 + i * (sw + 0.08)
        rect(sl, x, y, sw, h, fill=WHITE, line=BORDER, lw=0.7)
        text(sl, x + 0.14, y + 0.05, sw - 0.28, 0.22, t1, 9, True, RED_DEEP)
        text(sl, x + 0.14, y + 0.26, sw - 0.28, 0.20, t2, 8, False, GRAY)


# ══════════ P4 ══════════
def p4(sl, lines):
    total = sum(x[1] for x in lines)
    page_head(sl, '成效指标体系', '分项指标二：数据资源')
    seg_para(sl, TX, LEAD_Y, TW, 0.24,
             [(f'{len(lines)} 条主线、{total} 项任务', True, RED),
              ('，是体量最大、也最依赖外部条件的一块，逐条设定三阶段成效目标值。', False, GRAY)])
    seg_para(sl, TX, LEAD_Y + 0.30, TW, 0.24,
             [('主线覆盖编目、归集、基础库、主题库、专题库、治理、共享、开放、供需、回流、公共数据、'
               '安全、场景、一件事、标准规范全链条。', False, GRAY)])

    gy = 1.66
    cols = 8
    cw = (TW - (cols - 1) * 0.08) / cols
    ch = 0.66
    for i, (nm, cnt) in enumerate(lines):
        c, r = i % cols, i // cols
        x = TX + c * (cw + 0.08)
        y = gy + r * (ch + 0.09)
        rect(sl, x, y, cw, ch, fill=WHITE, line=PINK_MD, lw=0.7,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.14)
        rect(sl, x + cw - 0.32, y + 0.05, 0.24, 0.20, fill=PINK_MD,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.4)
        text(sl, x + cw - 0.32, y + 0.06, 0.24, 0.18, str(cnt), 7.5, True, RED_DEEP,
             PP_ALIGN.CENTER)
        tw_ = cw - 0.46
        fs = 8.5 if need_h(nm, tw_, 8.5) <= 0.46 else 7.5
        text(sl, x + 0.09, y + 0.06, tw_, ch - 0.12, nm, fs, True, INK,
             anchor=MSO_ANCHOR.MIDDLE)

    base = 6.02
    steps = [
        ('2026 年 12 月底', '53', '项任务有目标值',
         ['省直部门编目 ≥7000 类', '7 类技术规范完成编制'], 1.40, PINK_LT, RED_MID),
        ('2027 年 2 月底（初验）', '57', '项任务有目标值',
         ['编目 ≥7500 类', '基础库/主题库/专题库编目率 60%', '3 套标准规范系统编制'], 1.98, PINK_MD, RED),
        ('2027 年 5 月底（终验）', f'{total}', '项任务全覆盖',
         ['编目 ≥8000 类', '三类库编目率 100%', '10 项规范完成征询与试用'], 2.56, PINK_DP, RED_DEEP),
    ]
    sw = (TW - 2 * 0.13) / 3
    for i, (t, num, cap, rows_, h, fill, accent) in enumerate(steps):
        x = TX + i * (sw + 0.13)
        y = base - h
        rect(sl, x, y, sw, h, fill=WHITE, line=BORDER, lw=0.9)
        rect(sl, x, y, sw, 0.048, fill=accent)
        text(sl, x + 0.18, y + 0.12, sw - 0.36, 0.24, t, 9.5, True, RED_DEEP)
        text2(sl, x + 0.18, y + 0.40, 0.82, 0.58, num, 27, True, RED)
        text(sl, x + 1.00, y + 0.52, sw - 1.18, 0.42, cap, 8.5, False, GRAY)
        ry = y + 1.04
        for r_ in rows_:
            rect(sl, x + 0.18, ry, sw - 0.36, 0.28, fill=fill)
            text(sl, x + 0.29, ry, sw - 0.56, 0.28, r_, 8, False, INK,
                 anchor=MSO_ANCHOR.MIDDLE)
            ry += 0.33
    rect(sl, TX, base + 0.08, TW, 0.012, fill=BORDER)
    for i in range(3):
        cx = TX + i * (sw + 0.13) + sw / 2
        rect(sl, cx - 0.045, base + 0.045, 0.09, 0.09, fill=RED, shape=MSO_SHAPE.OVAL)


# ══════════ P5 ══════════
def p5(sl):
    page_head(sl, '成效指标体系', '分项指标三：运维')
    seg_para(sl, TX, LEAD_Y, TW, 0.24,
             [('运维期指标不随建设阶段变化', True, RED),
              ('，是系统上线之后的长效约束，按 7×24 小时服务保障时限考核。', False, GRAY)])
    seg_para(sl, TX, LEAD_Y + 0.30, TW, 0.24,
             [('叠加 2 个年度持续成效目标', True, RED),
              ('，把交付期的达标要求延伸为运营期的常态化水平。', False, GRAY)])

    y, h = 1.64, 1.62
    grades = [
        ('故障响应', '≤30 分钟', '7×24 小时响应', RGBColor(0xFD, 0xF5, 0xF5), LGRAY),
        ('轻微故障', '≤8 小时', '非关键功能运行缓慢或不稳定', RGBColor(0xF8, 0xE4, 0xE4), GRAY),
        ('一般故障', '≤12 小时', '部分功能受限或运行缓慢', RGBColor(0xF1, 0xCB, 0xCB), GRAY),
        ('严重故障', '≤72 小时', '系统无法正常工作或数据丢失', PINK_DP, WHITE),
        ('特别严重故障', '≤120 小时', '极大破坏，可能数据全失或系统瘫痪', RED_MID, WHITE),
    ]
    gw = (TW - 4 * 0.09) / 5
    for i, (nm, t, desc, fill, tcol) in enumerate(grades):
        x = TX + i * (gw + 0.09)
        rect(sl, x, y, gw, h, fill=fill, line=BORDER if i < 3 else None, lw=0.7)
        text(sl, x + 0.13, y + 0.14, gw - 0.26, 0.22, nm, 9.5, True, tcol)
        text2(sl, x + 0.13, y + 0.46, gw - 0.26, 0.50, t, 18, True,
              tcol if i >= 3 else RED_DEEP)
        text(sl, x + 0.13, y + 1.06, gw - 0.26, 0.48, desc, 7.5, False, tcol)
        if i < 4:
            text(sl, x + gw - 0.01, y + h / 2 - 0.12, 0.14, 0.24, '›', 12, True,
                 PINK_DP, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    y = 3.44
    ch = BODY_BOT - y
    cw = (TW - 0.18) / 2
    for i, (yr, tag, cnt) in enumerate([('2027 年底', '运营首年', '8 万类'),
                                        ('2028 年底', '运营第二年', '14 万类')]):
        x = TX + i * (cw + 0.18)
        rect(sl, x, y, cw, ch, fill=WHITE, line=BORDER, lw=1.0)
        rect(sl, x, y, 0.055, ch, fill=RED)
        text(sl, x + 0.24, y + 0.14, cw - 0.48, 0.32, yr, 14, True, RED_DEEP)
        text(sl, x + 0.24, y + 0.48, cw - 0.48, 0.20, tag, 8.5, False, LGRAY)
        rect(sl, x + 0.24, y + 0.74, cw - 0.48, 0.010, fill=BORDER)
        ry = y + 0.86
        for lbl, val in [('数据编目', cnt), ('重点场景归集覆盖率', '100%'),
                         ('数据共享', '100%'), ('数据质量达标率', '≥90%'),
                         ('数据更新率', '≥99%')]:
            text(sl, x + 0.24, ry, cw * 0.54, 0.30, lbl, 9, False, GRAY,
                 anchor=MSO_ANCHOR.MIDDLE)
            text(sl, x + cw * 0.62, ry, cw * 0.32, 0.30, val, 10.5, True, INK,
                 anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.RIGHT)
            ry += 0.38


# ══════════ P6 ══════════
def p6(sl):
    page_head(sl, '成效指标体系', '三个评价阶段目标详细说明')
    seg_para(sl, TX, LEAD_Y, TW, 0.24,
             [('三个阶段各有一条验收主线', True, RED),
              ('，成效指标逐级抬升：53 项 → 57 项 → 60 项任务达标，从平台成型到初验、终验层层递进。',
               False, GRAY)])
    seg_para(sl, TX, LEAD_Y + 0.30, TW, 0.24,
             [('每个阶段都设定', False, GRAY), ('可核验的达标动作', True, RED),
              ('，未达标的当阶段即暴露，不等验收节点才发现差距。', False, GRAY)])

    cols = [
        ('2026 年 12 月底', '阶段一 · 平台成型', PINK_LT, RED_MID,
         [('平台建设', '主体平台建成，具备上线运行条件'),
          ('数据资源', '53 项任务达标；省直部门编目 ≥7000 类'),
          ('标准规范', '7 类技术规范完成编制'),
          ('运维', '—')]),
        ('2027 年 2 月底', '阶段二 · 系统初验', PINK_MD, RED,
         [('平台建设', '56 个系统建设指标全部建成，完成系统初验'),
          ('数据资源', '57 项任务达标；编目 ≥7500 类，三类库编目率 60%'),
          ('标准规范', '3 套标准规范系统编制'),
          ('运维', '—')]),
        ('2027 年 5 月底', '阶段三 · 系统终验', PINK_DP, RED_DEEP,
         [('平台建设', '完成系统终验，全部系统稳定运行'),
          ('数据资源', '60 项任务全覆盖；编目 ≥8000 类，编目率 100%'),
          ('标准规范', '10 项规范全部完成意见征询与推广试用'),
          ('运维', '进入运维期，按 SLA 时限执行')]),
    ]
    cw = (TW - 2 * 0.16) / 3
    ax = 1.74
    rect(sl, TX + cw / 2, ax, TW - cw, 0.014, fill=BORDER)
    for i, (t, tag, fill, accent, body) in enumerate(cols):
        cx = TX + i * (cw + 0.16)
        nx = cx + cw / 2
        text(sl, cx, 1.44, cw, 0.24, t, 11, True, accent, PP_ALIGN.CENTER)
        rect(sl, nx - 0.065, ax - 0.058, 0.13, 0.13, fill=accent, shape=MSO_SHAPE.OVAL)
        text(sl, cx, ax + 0.12, cw, 0.20, tag, 8.5, False, LGRAY, PP_ALIGN.CENTER)
        y = ax + 0.40
        h = BODY_BOT - y
        rect(sl, cx, y, cw, h, fill=WHITE, line=BORDER, lw=0.9)
        rect(sl, cx, y, cw, 0.045, fill=accent)
        ry = y + 0.14
        for lbl, val in body:
            bh = max(0.50, 0.28 + need_h(val, cw - 0.64, 8.5))
            rect(sl, cx + 0.13, ry, cw - 0.26, bh, fill=PINK_LT if i == 2 else fill)
            rect(sl, cx + 0.13, ry, 0.028, bh, fill=accent)
            text(sl, cx + 0.25, ry + 0.04, cw - 0.48, 0.20, lbl, 8.5, True, RED_DEEP)
            text(sl, cx + 0.25, ry + 0.24, cw - 0.48, bh - 0.28, val, 8.5, False, INK)
            ry += bh + 0.08


# ══════════ P7 ══════════
def p7(sl):
    page_head(sl, '评价细则', '怎么量：三套评分细则')
    seg_para(sl, TX, LEAD_Y, TW, 0.24,
             [('把“达标与否”从定性判断变成可计算的分值', True, RED),
              ('，评价过程留痕、结果可追溯，避免验收靠印象、凭感觉。', False, GRAY)])
    seg_para(sl, TX, LEAD_Y + 0.30, TW, 0.24,
             [('三套细则分别对应数据治理、标准规范、数据安全三类指标；运维期成效指标已并入运维分项考核。',
               False, GRAY)])

    cards = [
        ('01', '数据治理评级细则', '对应：数据治理',
         '六性一级指标下设二级指标并赋权重，定量评分与定性评分相结合，最终形成数据质量评级结论。',
         ['六性一级指标：规范性、完整性、准确性、一致性、时效性、可访问性',
          '一级指标下设二级指标，逐项赋权重',
          '支持定量评分与定性评分两种方式',
          '逐稽核表计算得分，加权汇总得出评级']),
        ('02', '标准评分细则', '对应：标准规范',
         '按五个维度加百分制扣分方式，对每一项标准逐条打分，标准质量好用不好用由此可量。',
         ['内容质量：标准内容是否完整、准确、可用',
          '可操作性：条款是否可落地、可检验',
          '目录结构：章节层级与要素编排是否规范',
          '合规一致性、编排规范性：与上位标准是否一致']),
        ('03', '安全攻防演练评分细则', '对应：数据安全',
         '按五个维度赋权重评分，以实战攻防演练结果检验安全能力，不看方案看实效。',
         ['流程覆盖率：演练覆盖的业务流程与数据链路',
          '攻击发现度：攻击拦截率 ≥80%、MTTD ≤2h',
          '防守检验成效：MTTR ≤4h、核心标的守住率 ≥80%',
          '整改闭环成效、能力沉淀成效：问题整改与能力固化']),
    ]
    cw = (TW - 2 * 0.16) / 3
    h = BODY_BOT - BODY_TOP
    for i, (no, name, obj, desc, items) in enumerate(cards):
        x = TX + i * (cw + 0.16)
        y = BODY_TOP
        rect(sl, x, y, cw, h, fill=WHITE, line=BORDER, lw=1.0)
        rect(sl, x, y, cw, 0.048, fill=[RED, RED_MID, RED_DEEP][i])
        text2(sl, x + 0.22, y + 0.14, 0.60, 0.44, no, 20, True, PINK_DP)
        text(sl, x + 0.86, y + 0.16, cw - 1.06, 0.26, name, 11, True, INK)
        text(sl, x + 0.86, y + 0.44, cw - 1.06, 0.20, obj, 8, False, LGRAY)
        rect(sl, x + 0.22, y + 0.72, cw - 0.44, 0.010, fill=BORDER)
        text(sl, x + 0.22, y + 0.80, cw - 0.44, 0.60, desc, 8.5, False, GRAY, spacing=1.20)
        iy = y + 1.52
        for it in items:
            ih = max(0.26, need_h(it, cw - 0.62, 8.5))
            rect(sl, x + 0.22, iy + 0.07, 0.048, 0.048, fill=RED_MID, shape=MSO_SHAPE.OVAL)
            text(sl, x + 0.36, iy, cw - 0.56, ih, it, 8.5, False, INK, spacing=1.18)
            iy += ih + 0.10


# ══════════ P8 ══════════
def p8(sl):
    page_head(sl, '风险与保障', '两个风险与两类验收标准')
    seg_para(sl, TX, LEAD_Y, TW, 0.24,
             [('两个风险，各配一套保障机制', True, RED),
              ('：一是建设任务里没有指标评价机制，二是部分指标成效依赖外部条件。', False, GRAY)])
    seg_para(sl, TX, LEAD_Y + 0.30, TW, 0.24,
             [('两类验收标准正是对第二个风险的应对', True, RED),
              ('，把责任边界提前划清，能自主兑现的不打折扣、需中心协调的提前说清。', False, GRAY)])

    cw = (TW - 0.18) / 2
    y = 1.64
    ch = 2.02
    risks = [
        ('风险一', '建设任务里没有指标评价机制',
         ['建设任务本身只约定建什么、建成什么标准', '缺少随建设过程滚动评价的机制', '差距往往到验收节点才暴露'],
         '建立常态化指标评价机制'),
        ('风险二', '部分指标成效依赖外部条件',
         ['8 项指标需外部单位供数、出台政策或协调部委', '平台建成不等于成效达成', '责任边界不清易导致验收争议'],
         '建立两类验收标准'),
    ]
    for i, (tag, title, causes, measure) in enumerate(risks):
        x = TX + i * (cw + 0.18)
        rect(sl, x, y, cw, ch, fill=WHITE, line=BORDER, lw=1.0)
        rect(sl, x, y, 0.055, ch, fill=RED)
        rect(sl, x + 0.22, y + 0.14, 0.64, 0.22, fill=PINK_MD,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.35)
        text(sl, x + 0.22, y + 0.155, 0.64, 0.20, tag, 8, True, RED_DEEP, PP_ALIGN.CENTER)
        text(sl, x + 0.96, y + 0.12, cw - 1.18, 0.26, title, 11.5, True, INK)
        ry = y + 0.50
        for c_ in causes:
            text(sl, x + 0.24, ry, cw - 0.48, 0.22, '· ' + c_, 8.5, False, GRAY)
            ry += 0.24
        rect(sl, x + 0.22, ry + 0.02, cw - 0.44, 0.52, fill=PINK_LT)
        rect(sl, x + 0.22, ry + 0.02, 0.032, 0.52, fill=RED_MID)
        text(sl, x + 0.36, ry + 0.05, cw - 0.72, 0.20, '保障措施', 7.5, True, RED_DEEP)
        text(sl, x + 0.36, ry + 0.25, cw - 0.72, 0.24, measure, 9.5, True, INK)

    y = 3.80
    text(sl, TX, y, 8.0, 0.24, '↓ 风险二的应对：两类验收标准详细说明', 10, True, RED_DEEP)
    y = 4.10
    ch = BODY_BOT - y
    kinds = [
        ('第一类 · 平台自主', '10 项', '功能建成即验收', PINK_LT, RED_MID, RED_DEEP,
         [('定义', '平台建成且成效达成，予以验收'),
          ('内涵', '功能建成即验收，无外部依赖'),
          ('验收方式', '一次性验收，不分期'),
          ('包含', '标准规范 1 项、数据质量达标率、数据安全 4 项、性能要求 4 项')]),
        ('第二类 · 依赖外部', '8 项', '未达成报中心裁决', BG, LGRAY, GRAY,
         [('定义', '平台建成，但成效依赖外部条件'),
          ('内涵', '需外部单位供数、出台政策、协调部委'),
          ('验收方式', '未达成的报中心裁决'),
          ('包含', '数据汇聚 3 项、一数一源、共享开放、应用赋能 3 项')]),
    ]
    for i, (name, cnt, tagline, fill, accent, tcol, rows_) in enumerate(kinds):
        x = TX + i * (cw + 0.18)
        rect(sl, x, y, cw, ch, fill=WHITE, line=accent, lw=1.25)
        rect(sl, x, y, cw, 0.56, fill=fill)
        text(sl, x + 0.22, y + 0.08, cw - 1.40, 0.24, name, 11, True, tcol)
        text(sl, x + 0.22, y + 0.31, cw - 1.40, 0.20, tagline, 8, False, GRAY)
        text(sl, x + cw - 1.36, y + 0.06, 1.16, 0.42, cnt, 16, True, tcol,
             PP_ALIGN.RIGHT, MSO_ANCHOR.MIDDLE)
        pitch = (ch - 0.66 - 0.12) / 4
        ry = y + 0.68
        for k, (lbl, val) in enumerate(rows_):
            if k == 3:
                rect(sl, x + 0.16, ry - 0.03, cw - 0.32, pitch - 0.04, fill=PINK_LT)
            text(sl, x + 0.22, ry, 0.90, 0.24, lbl, 8, True, LGRAY)
            text(sl, x + 1.16, ry, cw - 1.38, pitch - 0.08, val, 8.5, False, INK)
            ry += pitch


def build(src, out):
    sysnames, pairs, lines = load(src)
    prs = Presentation()
    prs.slide_width = Emu(int(PW * 914400))
    prs.slide_height = Emu(int(PH * 914400))
    blank = prs.slide_layouts[6]
    fns = [p1, p2, lambda s: p3(s, pairs), lambda s: p4(s, lines), p5, p6, p7, p8]
    for fn in fns:
        fn(prs.slides.add_slide(blank))
    prs.save(out)
    return len(sysnames), len(pairs), len(lines), sum(x[1] for x in lines)


if __name__ == '__main__':
    a, b, c, d = build(sys.argv[1], sys.argv[2])
    print(f'  源表：{a} 个顶层系统 · {b} 个系统建设指标 · {c} 条主线 · {d} 项任务')
    print(f'  已写出 → {sys.argv[2]}')


# ═══════════════════════════════════════════════════════════
# 总起点睛段（每页必备）
#   规格取自用户定稿：14pt、整段加粗、微软雅黑、白底无色块，
#   仅关键词用 #C00000 深红。段内最多 2 行（约 120 汉字）。
#   segs = [('普通文字', False), ('关键词', True), ...] 或纯字符串
# ═══════════════════════════════════════════════════════════
LEAD_FS = 14.0
LEAD_BASE = RGBColor(0x26, 0x26, 0x28)
LEAD_HI = RGBColor(0xC0, 0x00, 0x00)


def lead(sl, x, y, w, h, segs, fs=LEAD_FS, base=LEAD_BASE, hi=LEAD_HI, spacing=1.30):
    """总起点睛语句：全段加粗，关键词深红，无底色。返回文本总字数。"""
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    p.line_spacing = spacing
    p.space_before = Pt(0); p.space_after = Pt(0)
    n = 0
    for seg in segs:
        txt, is_hi = (seg if isinstance(seg, (tuple, list)) else (seg, False))
        if not txt:
            continue
        r = p.add_run(); r.text = txt
        cnfont(r, fs, True, hi if is_hi else base)
        n += len(txt)
    return n
