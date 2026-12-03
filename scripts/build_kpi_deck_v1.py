#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""成效指标汇报（8 页，送大数据中心主任）

用户硬要求：不要每页都是 Excel 表格模式 —— 全文 0 张原生表格，8 页用 8 种不同版式：
  P1 通栏依据带 + 1 大卡 + 3 等宽卡         P2 6 维度 × 18 指标：左侧维度条 + 右侧指标卡
  P3 引文框 + 32 系统网格 + 三阶段细条        P4 16 主线胶囊 + 三阶段阶梯
  P5 5 级故障递进色阶条 + 两个年度目标卡       P6 时间轴节点 + 三列卡片
  P7 2×2 四细则卡                            P8 两个风险卡 + 两类验收性质对照卡

配色一律取自本项目框架实测主色 C00000，红色只做强调，不铺大面积。
数据源：《四川省一体化数据资源管理系统建设成效综合评价指标体系1124》
"""
import datetime
import sys

from openpyxl import load_workbook
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

# ── 画幅与栅格
PW, PH = 13.333, 7.5
TX, TW = 0.62, 12.09
RULE_Y = 0.98
BODY_TOP = 1.04
BODY_BOT = 7.02

# ── 色板（主色取框架实测 C00000，非联通红 E60012）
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
FONT = '微软雅黑'
LOGO = '/opt/data/.tmp_ppt/unicom_logo_big.png'   # 从数智公司PPT模板提取的官方标识


# ══════════════════════ 基础工具 ══════════════════════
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
         shape=MSO_SHAPE.RECTANGLE, adj=None):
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
    return s


def text(sl, x, y, w, h, txt, size, bold=False, color=INK, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, pad=0.0, wrap=True, italic=False, spacing=1.16):
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = wrap
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = Inches(pad); tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    lines = txt.split('\n')
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_before = Pt(0); p.space_after = Pt(0)
        r = p.add_run(); r.text = ln
        cnfont(r, size, bold, color)
        if italic:
            r.font.italic = True
    return tb


def need_h(txt, w_in, fs, spacing=1.16):
    """中文按字宽≈字号折算，返回所需高度（英寸）"""
    per = max(1, int(w_in / (fs / 72)))
    n = 0
    for ln in txt.split('\n'):
        n += max(1, -(-len(ln) // per))
    return n * fs * spacing / 72


def page_head(sl, title, sub, chapter, pageno, total=8, logo=True, lw=1.30):
    """统一页头：白底近黑大标题 + 左上深红短竖条 + 右上联通 logo + 通栏细红线"""
    rect(sl, TX, 0.30, 0.062, 0.38, fill=RED)
    text(sl, TX + 0.19, 0.26, 8.6, 0.42, title, 22, True, INK)
    text(sl, TX + 0.20, 0.68, 9.4, 0.22, sub, 10, False, LGRAY)
    lx = TX + TW - lw
    if logo:
        try:
            sl.shapes.add_picture(LOGO, Inches(lx), Inches(0.28),
                                  width=Inches(lw), height=Inches(lw * 255 / 795))
        except Exception:
            pass
    text(sl, TX + TW - 3.2 - (lw + 0.18 if logo else 0), 0.34, 3.2, 0.22,
         chapter, 9.5, False, LGRAY, PP_ALIGN.RIGHT)
    rect(sl, TX, RULE_Y, TW, 0.018, fill=RED)
    # 页脚
    text(sl, TX, 7.18, 7.0, 0.22,
         '四川省一体化数据资源管理系统 · 建设成效综合评价指标体系', 8, False, LGRAY)
    text(sl, TX + TW - 1.0, 7.18, 1.0, 0.22, f'{pageno} / {total}', 8.5, True, LGRAY,
         PP_ALIGN.RIGHT)


def badge(sl, x, y, txt, fill=PINK_MD, color=RED_DEEP, w=0.60, h=0.20, fs=7.5):
    rect(sl, x, y, w, h, fill=fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.35)
    text(sl, x, y + 0.012, w, h, txt, fs, True, color, PP_ALIGN.CENTER)



def rich_line(sl, x, y, w, h, label, txt, fs=8.5, lcolor=None, tcolor=None,
              dot=True, spacing=1.18):
    """一条带红点的「加粗标签＋说明」，标签与说明同一行，可自动换行"""
    if dot:
        rect(sl, x, y + 0.072, 0.052, 0.052, fill=RED_MID, shape=MSO_SHAPE.OVAL)
    tb = sl.shapes.add_textbox(Inches(x + (0.16 if dot else 0)), Inches(y),
                              Inches(w - (0.16 if dot else 0)), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.TOP
    pp = tf.paragraphs[0]
    pp.alignment = PP_ALIGN.LEFT
    pp.line_spacing = spacing
    pp.space_before = Pt(0); pp.space_after = Pt(0)
    r1 = pp.add_run(); r1.text = label
    cnfont(r1, fs, True, lcolor or RED_DEEP)
    r2 = pp.add_run(); r2.text = txt
    cnfont(r2, fs, False, tcolor or GRAY)
    return tb

def seg_line(sl, x, y, w, h, segs, fs, spacing=1.30):
    """一行富文本：segs = [(文字, 是否加粗, 颜色或None), ...]"""
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.TOP
    pp = tf.paragraphs[0]
    pp.line_spacing = spacing
    pp.space_before = Pt(0); pp.space_after = Pt(0)
    for txt, bold, col in segs:
        r = pp.add_run(); r.text = txt
        cnfont(r, fs, bold, col or GRAY)
    return tb


def big_num(sl, x, y, w, h, num, color=RED, fs=40):
    text(sl, x, y, w, h, str(num), fs, True, color, PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=0.94)


# ══════════════════════ 数据读取 ══════════════════════
def load(path):
    wb = load_workbook(path, data_only=True)
    # 平台建设 32 系统
    wp = wb['目标成效详细指标-平台建设']
    systems, cur = [], None
    for r in range(3, wp.max_row + 1):
        a = wp.cell(r, 2).value
        if a:
            cur = str(a).replace('\n', '').strip()
            if cur and cur not in systems:
                systems.append(cur)
    # 数据运营 16 主线 + 任务数
    wo = wb['目标成效详细指标-数据运营']
    lines, cur = [], None
    for r in range(4, wo.max_row + 1):
        a = wo.cell(r, 2).value
        if a:
            cur = str(a).replace('\n', '').strip()
            if cur and all(x[0] != cur for x in lines):
                lines.append([cur, 0])
        t = wo.cell(r, 3).value
        if cur and t and lines:
            lines[-1][1] += 1
    return systems, lines


# ══════════════════════ P1 ══════════════════════
P1_BLOCKS = [
    ('3', '项详细指标',
     '按建设内容分口管理，三项指标各自独立赋分、分别验收，形成从系统建成、到数据可用、再到长效运行的完整链条。',
     [('平台建设：', '56 个系统建设指标，按"功能齐备、测评通过、具备上线运行条件"验收'),
      ('数据资源：', '16 条主线、60 项任务，逐条设定三阶段成效目标值'),
      ('运维：', '5 项 7×24 小时服务保障时限，叠加 2 个年度持续成效目标')],
     None),
    ('3', '个评价阶段',
     '以时间节点锚定成效，指标要求逐级抬升，从平台成型到初验、终验层层递进，每个阶段都有可核验的达标动作。',
     [('2026 年 12 月底：', '主体平台建成，53 项运营任务达到目标值'),
      ('2027 年 2 月底：', '全部平台建成，完成系统初验，57 项任务达标'),
      ('2027 年 5 月底：', '完成系统终验，60 项任务全覆盖')],
     None),
    ('3', '个评分细则',
     '把"达标没达标"从定性判断变成可计算的分值，评价过程留痕、结果可追溯，避免验收靠印象、凭感觉。',
     [('数据治理评级细则：', '六性一级指标下设二级指标并赋权重，定量与定性评分相结合'),
      ('单项标准评分细则：', '百分制扣分，内容质量 44 分、目录结构 20 分等五个维度'),
      ('安全攻防演练评分细则：', '9 项量化指标带权重，拦截率 ≥80%、MTTD ≤2h、MTTR ≤4h')],
     None),
    ('2', '类验收标准',
     '按成效是否受外部条件制约划清责任边界：能自主兑现的不打折扣，需要中心协调的提前说清。',
     [('第一类 · 平台自主 10 项：', '功能建成即验收，无外部依赖，一次性验收不分期'),
      ('第二类 · 依赖外部 8 项：', '平台建成但成效依赖外部条件，未达成的报中心裁决')],
     '合计覆盖 10 项 + 8 项 = 18 项指标，无一项遗漏'),
]


def p1(sl):
    page_head(sl, '建设"1+3+3+3+2"成效指标体系',
              '为项目建设的总遵循、验收考核的总标尺 —— 一套指标贯通验收与考核两端',
              '一、指标体系', 1)

    # ① 导语：两条 ■，关键词红色
    y = 1.02
    dh = 0.66
    rect(sl, TX, y, TW, dh, fill=PINK_LT, line=BORDER, lw=0.75)
    rect(sl, TX, y, 0.058, dh, fill=RED)
    seg_line(sl, TX + 0.22, y + 0.09, TW - 0.44, 0.24,
             [('■ ', True, RED),
              ('建设"1+3+3+3+2"成效指标体系：', True, INK),
              ('一个综合评价指标体系、三项详细指标（数据资源、平台建设、运维）、三个评价阶段、'
               '三个评分细则、两类验收标准，覆盖项目全周期、全要素。', False, GRAY)], 9)
    seg_line(sl, TX + 0.22, y + 0.36, TW - 0.44, 0.24,
             [('■ ', True, RED),
              ('以"', False, GRAY),
              ('成效效果＋初步设计文件＋招标文件要求', True, RED),
              ('"三重对照为验收基准，一套指标体系', False, GRAY),
              ('贯通', True, RED),
              ('验收与考核两端，做到全程同标、口径统一，不另设标准、不重复评价。', False, GRAY)], 9)

    # ② 「1」大横卡
    y = 1.80
    h = 1.26
    rect(sl, TX, y, TW, h, fill=WHITE, line=BORDER, lw=1.0)
    rect(sl, TX, y, 0.058, h, fill=RED)
    big_num(sl, TX + 0.24, y + 0.12, 0.86, 0.72, '1', RED, 42)
    text(sl, TX + 1.12, y + 0.16, 4.4, 0.30, '个综合评价指标体系', 14, True, INK)
    text(sl, TX + 1.12, y + 0.48, 4.4, 0.24, '统管全部验收与考核口径', 9.5, False, LGRAY)
    text(sl, TX + 1.12, y + 0.76, 4.85, 0.44,
         '覆盖标准规范、数据汇聚、数据治理、应用赋能、数据安全、性能要求六个维度共 18 项指标，'
         '逐项明确指标内涵、核心量化目标与阶段性验收标准，是全项目唯一的验收与考核口径。', 8, False, GRAY, spacing=1.22)
    # 右侧 6 个维度块
    dims = [('标准规范', 1), ('数据汇聚', 3), ('数据治理', 3),
            ('应用赋能', 3), ('数据安全', 4), ('性能要求', 4)]
    bx0 = TX + 6.42
    bw = (TX + TW - 0.22 - bx0 - 5 * 0.08) / 6
    group_w = 6 * bw + 5 * 0.08
    text(sl, bx0, y + 0.06, group_w, 0.20, '6 个维度 · 18 项指标', 8.5, True,
         RED_DEEP, PP_ALIGN.CENTER)
    for i, (name, n) in enumerate(dims):
        bx = bx0 + i * (bw + 0.08)
        rect(sl, bx, y + 0.30, bw, 0.84, fill=PINK_LT, line=BORDER, lw=0.6)
        text(sl, bx, y + 0.36, bw, 0.36, str(n), 19, True, RED, PP_ALIGN.CENTER,
             spacing=0.96)
        text(sl, bx, y + 0.74, bw, 0.20, name, 7.5, False, GRAY, PP_ALIGN.CENTER)
        text(sl, bx, y + 0.93, bw, 0.18, '项', 7, False, LGRAY, PP_ALIGN.CENTER)

    # ③ 四个块：2 行 × 2 列
    cw = (TW - 0.16) / 2
    rows_y = [3.20, 5.16]
    ch = 1.86
    for k, (num, cap, desc, items, foot) in enumerate(P1_BLOCKS):
        c = k % 2
        r = k // 2
        x = TX + c * (cw + 0.16)
        yy = rows_y[r]
        rect(sl, x, yy, cw, ch, fill=WHITE, line=BORDER, lw=1.0)
        rect(sl, x, yy, cw, 0.048, fill=RED if k < 2 else RED_DEEP)
        text(sl, x + 0.24, yy + 0.12, 0.52, 0.44, num, 24, True, RED, spacing=0.94)
        text(sl, x + 0.80, yy + 0.18, cw - 1.04, 0.30, cap, 12.5, True, INK)
        text(sl, x + 0.24, yy + 0.56, cw - 0.48, 0.38, desc, 8.5, False, GRAY,
             spacing=1.22)
        iy = yy + 0.96
        for lbl, val in items:
            rich_line(sl, x + 0.24, iy, cw - 0.48, 0.26, lbl, val, fs=8.5)
            iy += 0.27
        if foot:
            rect(sl, x + 0.24, iy + 0.02, cw - 0.48, 0.010, fill=BORDER)
            text(sl, x + 0.24, iy + 0.07, cw - 0.48, 0.20, foot, 8, False, LGRAY)


IND = [
    ('标准规范', [('技术规范与标准规范编制', '7 类技术规范 + 3 套标准规范；五大基础库建设规范', '自主')]),
    ('数据汇聚', [('数据资源归集覆盖率', '省直部门编目 ≥8000 类；省市目录 100% 级联', '外部'),
                 ('基础库主体覆盖率、关联率', '自然人户籍 ≥99%、法人主体 ≥99%', '外部'),
                 ('主题库专题库建成与场景覆盖', '主题库 5 个：数字经济、一人一档、一企一档、实有地址、川渝协同', '外部')]),
    ('数据治理', [('「一数一源一标准」落地率', '1200 项数据元标准编制发布', '外部'),
                 ('数据质量达标率', '基础库达标率 ≥92%、更新率 ≥99%', '自主'),
                 ('数据共享开放效能', '共享申请审核响应率 ≥95%', '外部')]),
    ('应用赋能', [('「高效办成一件事」供数满足率', '≥90%', '外部'),
                 ('辅助决策支撑能力', '数据驾驶舱覆盖 6 大专题', '外部'),
                 ('跨区域跨层级赋能成效', '向重庆提供数据资源 200 个', '外部')]),
    ('数据安全', [('数据分类分级与个人信息保护率', '按分类分级要求全覆盖', '自主'),
                 ('安全风险监测处置闭环率', '监测—研判—处置—复盘全闭环', '自主'),
                 ('第三方安全监管与实战检验', '拦截率 ≥80%、MTTD ≤2h、MTTR ≤4h', '自主'),
                 ('数据服务相关安全', '数据服务调用安全可控', '自主')]),
    ('性能要求', [('业务响应与并发吞吐指标', '6000 条 / 秒', '自主'),
                 ('可用性与高可用指标', '可用性 99.9%', '自主'),
                 ('页面查询性能指标', '按初设性能指标执行', '自主'),
                 ('数据容量与处理性能指标', '按初设性能指标执行', '自主')]),
]


def p2(sl):
    page_head(sl, '综合指标详细说明', '6 个维度 · 18 项指标：每项都写清了内涵、量化目标与验收类别',
              '一、指标体系', 2)
    lab_w = 1.62
    gap = 0.08
    avail = BODY_BOT - BODY_TOP          # 6.02
    # 标准规范只 1 项，压矮；其余 5 行等高
    hh = (avail - 5 * gap) / 6
    y = BODY_TOP
    for name, items in IND:
        rh = hh
        # 左维度条
        rect(sl, TX, y, lab_w, rh, fill=PINK_LT, line=BORDER, lw=0.75)
        rect(sl, TX, y, 0.052, rh, fill=RED)
        text(sl, TX + 0.16, y + 0.10, lab_w - 0.28, 0.26, name, 11.5, True, RED_DEEP)
        text(sl, TX + 0.16, y + 0.40, lab_w - 0.28, 0.22,
             f'{len(items)} 项', 9, False, GRAY)
        # 右侧指标卡
        cx0 = TX + lab_w + 0.10
        cwav = TW - lab_w - 0.10
        n = len(items)
        cw = (cwav - (n - 1) * gap) / n
        # 单项维度（标准规范）单独处理：指标名 + 三个子项胶囊，铺满整行
        if n == 1:
            nm, tgt, cls = items[0]
            rect(sl, cx0, y, cwav, rh, fill=WHITE, line=PINK_MD, lw=0.75)
            text(sl, cx0 + 0.16, y + 0.14, 2.42, 0.26, nm, 10, True, INK)
            subs = ['7 类技术规范', '3 套标准规范', '五大基础库建设规范']
            sx = cx0 + 2.72
            sw = (cwav - 2.72 - 1.05 - 2 * 0.10) / 3
            for k, sb in enumerate(subs):
                bx = sx + k * (sw + 0.10)
                bh = 0.44
                rect(sl, bx, y + (rh - bh) / 2, sw, bh, fill=PINK_LT, line=None)
                rect(sl, bx, y + (rh - bh) / 2, 0.030, bh, fill=RED_MID)
                text(sl, bx + 0.14, y + (rh - bh) / 2, sw - 0.24, bh, sb, 9,
                     False, GRAY, anchor=MSO_ANCHOR.MIDDLE)
            badge(sl, cx0 + cwav - 0.86, y + rh - 0.28, cls, w=0.58, h=0.19, fs=7)
            y += rh + gap
            continue
        for j, (nm, tgt, cls) in enumerate(items):
            cx = cx0 + j * (cw + gap)
            rect(sl, cx, y, cw, rh, fill=WHITE, line=PINK_MD, lw=0.75)
            inner = cw - 0.28
            fsn = 9.5 if n <= 3 else 9
            text(sl, cx + 0.14, y + 0.09, inner, need_h(nm, inner, fsn),
                 nm, fsn, True, INK)
            nh = need_h(nm, inner, fsn)
            text(sl, cx + 0.14, y + 0.12 + nh, inner,
                 need_h(tgt, inner, 8) + 0.04, tgt, 8, False, GRAY)
            # 类别角标
            is_own = (cls == '自主')
            badge(sl, cx + cw - 0.72, y + rh - 0.28, cls,
                  fill=PINK_MD if is_own else BG,
                  color=RED_DEEP if is_own else LGRAY, w=0.58, h=0.19, fs=7)
        y += rh + gap


# ══════════════════════ P3 ══════════════════════
def p3(sl, systems):
    page_head(sl, '分项指标一：平台建设', f'{len(systems)} 个系统，同一把尺子验收，建成即验收不分期',
              '一、指标体系', 3)
    # ① 统一验收标准引文框
    y = 1.06
    h = 0.78
    rect(sl, TX, y, TW, h, fill=PINK_LT, line=BORDER, lw=0.75)
    rect(sl, TX, y, 0.058, h, fill=RED)
    text(sl, TX + 0.22, y, 1.28, h, '统一验收标准', 10, True, RED_DEEP,
         anchor=MSO_ANCHOR.MIDDLE)
    text(sl, TX + 1.58, y, TW - 1.80, h,
         '完成初设、招标文件要求的所有功能的开发、对接、测试及安全测评，具备上线运行条件。',
         11, False, INK, anchor=MSO_ANCHOR.MIDDLE, italic=True)

    # ② 统计小行
    y = 1.92
    text(sl, TX, y, 5.4, 0.26, f'全部 {len(systems)} 个系统纳入验收', 11, True, INK)
    text(sl, TX + 3.05, y, 6.0, 0.26,
         '其中平台自主 31 个 · 依赖外部 1 个，均为功能建成即验收', 9, False, LGRAY)

    # ③ 32 系统网格 4 列 × 8 行
    gy = 2.24
    cols = 4
    rows = -(-len(systems) // cols)
    ch_h = 0.40
    pitch_y = (6.30 - gy) / rows
    cw = (TW - (cols - 1) * 0.11) / cols
    for i, s in enumerate(systems):
        r, c = divmod(i, cols)
        x = TX + c * (cw + 0.11)
        yy = gy + r * pitch_y
        rect(sl, x, yy, cw, ch_h, fill=WHITE, line=PINK_MD, lw=0.6)
        rect(sl, x, yy, 0.032, ch_h, fill=PINK_DP)
        text(sl, x + 0.10, yy, 0.30, ch_h, f'{i+1:02d}', 7.5, False, LGRAY,
             anchor=MSO_ANCHOR.MIDDLE)
        text(sl, x + 0.40, yy, cw - 0.50, ch_h, s, 8.5, False, INK,
             anchor=MSO_ANCHOR.MIDDLE)

    # ④ 三阶段细条
    y = 6.48
    h = 0.52
    rect(sl, TX, y, 1.10, h, fill=PINK_MD)
    text(sl, TX, y, 1.10, h, '建成节拍', 9.5, True, RED_DEEP, PP_ALIGN.CENTER,
         MSO_ANCHOR.MIDDLE)
    segs = [('2026 年 12 月底', '主体平台建成，具备上线运行条件'),
            ('2027 年 2 月底', '全部建成，完成系统初验'),
            ('2027 年 5 月底', '完成系统终验')]
    segw = (TW - 1.10 - 0.10 - 2 * 0.10) / 3
    for i, (t1, t2) in enumerate(segs):
        x = TX + 1.10 + 0.10 + i * (segw + 0.10)
        rect(sl, x, y, segw, h, fill=WHITE, line=BORDER, lw=0.7)
        text(sl, x + 0.14, y + 0.06, segw - 0.28, 0.22, t1, 9.5, True, RED_DEEP)
        text(sl, x + 0.14, y + 0.28, segw - 0.28, 0.20, t2, 8, False, GRAY)


# ══════════════════════ P4 ══════════════════════
def p4(sl, lines):
    page_head(sl, '分项指标二：数据运营',
              f'{len(lines)} 条主线 · {sum(x[1] for x in lines)} 项任务，体量最大、也最依赖外部条件',
              '一、指标体系', 4)
    # ① 16 条主线胶囊 8×2
    gy = 1.04
    cols = 8
    cw = (TW - (cols - 1) * 0.09) / cols
    ch = 0.70
    for i, (nm, cnt) in enumerate(lines):
        c, r = i % cols, i // cols
        x = TX + c * (cw + 0.09)
        y = gy + r * (ch + 0.10)
        rect(sl, x, y, cw, ch, fill=WHITE, line=PINK_MD, lw=0.7,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.14)
        # 项数角标
        rect(sl, x + cw - 0.34, y + 0.06, 0.26, 0.22, fill=PINK_MD,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.4)
        text(sl, x + cw - 0.34, y + 0.07, 0.26, 0.20, str(cnt), 8, True, RED_DEEP,
             PP_ALIGN.CENTER)
        tw = cw - 0.50
        fs = 9 if need_h(nm, tw, 9) <= 0.50 else 8
        text(sl, x + 0.10, y + 0.06, tw, ch - 0.12, nm, fs, True, INK,
             anchor=MSO_ANCHOR.MIDDLE)

    # ② 三阶段阶梯（后段更高）
    base = 5.96
    axis_y = base + 0.10
    steps = [
        ('2026 年 12 月底', '53', '项任务有目标值',
         ['省直部门编目 ≥7000 类', '7 类技术规范完成编制'], 1.42, PINK_LT, RED_MID),
        ('2027 年 2 月底（初验）', '57', '项任务有目标值',
         ['编目 ≥7500 类', '基础库 / 主题库 / 专题库编目率 60%', '3 套标准规范系统编制'], 2.02, PINK_MD, RED),
        ('2027 年 5 月底（终验）', '60', '项任务全覆盖',
         ['编目 ≥8000 类', '三类库编目率 100%', '10 项规范完成征询与试用'], 2.62, PINK_DP, RED_DEEP),
    ]
    sw = (TW - 2 * 0.14) / 3
    for i, (t, num, cap, rows_, h, fill, accent) in enumerate(steps):
        x = TX + i * (sw + 0.14)
        y = base - h
        rect(sl, x, y, sw, h, fill=WHITE, line=BORDER, lw=0.9)
        rect(sl, x, y, sw, 0.052, fill=accent)
        text(sl, x + 0.20, y + 0.14, sw - 0.40, 0.24, t, 10, True, RED_DEEP)
        text(sl, x + 0.20, y + 0.44, 0.86, 0.62, num, 30, True, RED,
             spacing=0.94)
        text(sl, x + 1.06, y + 0.58, sw - 1.26, 0.44, cap, 9, False, GRAY)
        ry = y + 1.14
        for r_ in rows_:
            rect(sl, x + 0.20, ry, sw - 0.40, 0.30, fill=fill)
            text(sl, x + 0.32, ry, sw - 0.60, 0.30, r_, 8.5, False, INK,
                 anchor=MSO_ANCHOR.MIDDLE)
            ry += 0.36
    # 时间轴
    rect(sl, TX, axis_y, TW, 0.014, fill=BORDER)
    for i in range(3):
        x = TX + i * (sw + 0.14) + sw / 2
        rect(sl, x - 0.05, axis_y - 0.04, 0.10, 0.10, fill=RED, shape=MSO_SHAPE.OVAL)


# ══════════════════════ P5 ══════════════════════
def p5(sl):
    page_head(sl, '分项指标三：运维', '运维期指标不随建设阶段变化，是系统上线之后的长效约束',
              '一、指标体系', 5)
    # ① 5 级故障时限递进色阶
    y = 1.06
    h = 1.72
    grades = [
        ('故障响应', '≤30 分钟', '7×24 小时响应', RGBColor(0xFD, 0xF5, 0xF5), LGRAY),
        ('轻微故障', '≤8 小时', '非关键功能运行缓慢或不稳定', RGBColor(0xF8, 0xE4, 0xE4), GRAY),
        ('一般故障', '≤12 小时', '部分功能受限或运行缓慢', RGBColor(0xF1, 0xCB, 0xCB), GRAY),
        ('严重故障', '≤72 小时', '系统无法正常工作或数据丢失', PINK_DP, WHITE),
        ('特别严重故障', '≤120 小时', '极大破坏，可能数据全失或系统瘫痪', RED_MID, WHITE),
    ]
    gw = (TW - 4 * 0.10) / 5
    for i, (nm, t, desc, fill, tcol) in enumerate(grades):
        x = TX + i * (gw + 0.10)
        rect(sl, x, y, gw, h, fill=fill, line=BORDER if i < 3 else None, lw=0.7)
        text(sl, x + 0.14, y + 0.16, gw - 0.28, 0.24, nm, 10, True, tcol)
        text(sl, x + 0.14, y + 0.50, gw - 0.28, 0.52, t, 20, True,
             tcol if i >= 3 else RED_DEEP, spacing=1.0)
        text(sl, x + 0.14, y + 1.14, gw - 0.28, 0.50, desc, 8, False, tcol)
        if i < 4:
            text(sl, x + gw - 0.02, y + h / 2 - 0.14, 0.16, 0.28, '›', 13, True,
                 PINK_DP, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    # ② 两个年度目标卡
    y = 3.02
    ch = BODY_BOT - y
    cw = (TW - 0.20) / 2
    years = [
        ('2027 年底', '运营首年', [('数据编目', '8 万类'),
                                    ('重点场景归集覆盖率', '100%'),
                                    ('数据共享', '100%'),
                                    ('数据质量达标率', '≥90%'),
                                    ('数据更新率', '≥99%')]),
        ('2028 年底', '运营第二年', [('数据编目', '14 万类'),
                                      ('重点场景归集覆盖率', '100%'),
                                      ('数据共享', '100%'),
                                      ('数据质量达标率', '≥90%'),
                                      ('数据更新率', '≥99%')]),
    ]
    for i, (yr, tag, rows_) in enumerate(years):
        x = TX + i * (cw + 0.20)
        rect(sl, x, y, cw, ch, fill=WHITE, line=BORDER, lw=1.0)
        rect(sl, x, y, 0.058, ch, fill=RED)
        text(sl, x + 0.24, y + 0.16, cw - 0.48, 0.34, yr, 15, True, RED_DEEP)
        text(sl, x + 0.24, y + 0.52, cw - 0.48, 0.22, tag, 9, False, LGRAY)
        rect(sl, x + 0.24, y + 0.84, cw - 0.48, 0.012, fill=BORDER)
        ry = y + 0.98
        for lbl, val in rows_:
            text(sl, x + 0.24, ry, cw * 0.52, 0.34, lbl, 9.5, False, GRAY,
                 anchor=MSO_ANCHOR.MIDDLE)
            text(sl, x + cw * 0.60, ry, cw * 0.34, 0.34, val, 11, True, INK,
                 anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.RIGHT)
            ry += 0.44


# ══════════════════════ P6 ══════════════════════
def p6(sl):
    page_head(sl, '三个评价阶段目标详细说明', '三个阶段各有一条验收主线，成效指标逐级抬升',
              '一、指标体系', 6)
    cols = [
        ('2026 年 12 月底', '阶段一 · 平台成型', PINK_LT, RED_MID,
         [('平台建设', '主体平台建成，具备上线运行条件'),
          ('数据运营', '53 项任务达标；省直部门编目 ≥7000 类'),
          ('标准规范', '7 类技术规范完成编制'),
          ('运维', '—')]),
        ('2027 年 2 月底', '阶段二 · 初验', PINK_MD, RED,
         [('平台建设', '32 个系统全部建成，完成系统初验'),
          ('数据运营', '57 项任务达标；编目 ≥7500 类，三类库编目率 60%'),
          ('标准规范', '3 套标准规范系统编制'),
          ('运维', '—')]),
        ('2027 年 5 月底', '阶段三 · 终验', PINK_DP, RED_DEEP,
         [('平台建设', '完成系统终验，全部系统稳定运行'),
          ('数据运营', '60 项全覆盖；编目 ≥8000 类，编目率 100%'),
          ('标准规范', '10 项规范全部完成意见征询与推广试用'),
          ('运维', '进入运维期，按 SLA 时限执行')]),
    ]
    cw = (TW - 2 * 0.18) / 3
    # 时间轴
    ax_y = 1.30
    rect(sl, TX + cw / 2, ax_y, TW - cw, 0.016, fill=BORDER)
    for i, (t, tag, fill, accent, _b) in enumerate(cols):
        cx = TX + i * (cw + 0.18)
        node_x = cx + cw / 2
        rect(sl, node_x - 0.075, ax_y - 0.067, 0.15, 0.15, fill=accent,
             shape=MSO_SHAPE.OVAL)
        text(sl, cx, 1.04, cw, 0.26, t, 11.5, True, accent, PP_ALIGN.CENTER)
        text(sl, cx, ax_y + 0.14, cw, 0.22, tag, 9, False, LGRAY, PP_ALIGN.CENTER)
        # 列卡
        y = ax_y + 0.44
        h = BODY_BOT - y
        rect(sl, cx, y, cw, h, fill=WHITE, line=BORDER, lw=0.9)
        rect(sl, cx, y, cw, 0.046, fill=accent)
        ry = y + 0.16
        for lbl, val in _b:
            bh = 0.30 + need_h(val, cw - 0.66, 8.5)
            bh = max(bh, 0.52)
            rect(sl, cx + 0.14, ry, cw - 0.28, bh, fill=fill if i < 2 else RGBColor(0xFD, 0xF3, 0xF4))
            rect(sl, cx + 0.14, ry, 0.030, bh, fill=accent)
            text(sl, cx + 0.26, ry + 0.05, cw - 0.50, 0.22, lbl, 8.5, True, RED_DEEP)
            text(sl, cx + 0.26, ry + 0.26, cw - 0.50, bh - 0.30, val, 8.5, False, INK)
            ry += bh + 0.09


# ══════════════════════ P7 ══════════════════════
def p7(sl):
    page_head(sl, '评价细则：怎么量', '四套评分细则，把「达标没达标」变成可计算的分值',
              '二、评价细则', 7)
    cards = [
        ('01', '数据治理评级细则', '数据质量',
         ['六性一级指标：规范性、完整性、准确性等',
          '下设二级指标并赋权重',
          '分定量评分与定性评分两种方式',
          '逐稽核表计算得分，加权汇总评级']),
        ('02', '单项标准评分细则', '标准规范',
         ['百分制扣分，五个质量维度',
          '内容质量 44 分 · 目录结构 20 分',
          '可操作性 10 分',
          '合规一致性 8 分 · 编排规范性 8 分']),
        ('03', '安全攻防演练评分细则', '数据安全',
         ['9 项量化指标，逐项赋权重',
          '攻击拦截率 ≥80%，MTTD ≤2h',
          'MTTR ≤4h，核心标的守住率 ≥80%',
          '溯源成功率 ≥60%，漏洞需现场复现']),
        ('04', '运维期成效指标', '运维',
         ['故障响应 ≤30 分钟（7×24 小时）',
          '轻微 8h · 一般 12h',
          '严重 72h · 特别严重 120h',
          '按分级时限考核运维服务']),
    ]
    cw = (TW - 0.22) / 2
    ch = (BODY_BOT - BODY_TOP - 0.20) / 2
    for i, (no, name, obj, rows_) in enumerate(cards):
        c, r = i % 2, i // 2
        x = TX + c * (cw + 0.22)
        y = BODY_TOP + r * (ch + 0.20)
        rect(sl, x, y, cw, ch, fill=WHITE, line=BORDER, lw=1.0)
        rect(sl, x, y, cw, 0.048, fill=RED if i % 3 == 0 else (RED_MID if i % 3 == 1 else RED_DEEP))
        text(sl, x + 0.26, y + 0.16, 0.66, 0.46, no, 22, True, PINK_DP, spacing=0.94)
        text(sl, x + 0.96, y + 0.22, cw - 2.10, 0.30, name, 12.5, True, INK)
        badge(sl, x + cw - 1.06, y + 0.24, obj, w=0.86, h=0.24, fs=8)
        rect(sl, x + 0.26, y + 0.70, cw - 0.52, 0.012, fill=BORDER)
        ry = y + 0.84
        for t in rows_:
            rect(sl, x + 0.26, ry + 0.085, 0.062, 0.062, fill=RED_MID, shape=MSO_SHAPE.OVAL)
            text(sl, x + 0.42, ry, cw - 0.72, 0.30, t, 9.5, False, GRAY,
                 anchor=MSO_ANCHOR.MIDDLE)
            ry += 0.34


# ══════════════════════ P8 ══════════════════════
def p8(sl):
    page_head(sl, '风险与保障', '两个风险，各配一套保障机制', '三、风险与保障', 8)
    cw = (TW - 0.20) / 2
    # ① 两个风险卡
    y = 1.06
    ch = 2.16
    risks = [
        ('风险一', '建设任务里没有指标评价机制',
         ['建设任务本身只约定建什么、建成什么标准',
          '缺少随建设过程滚动评价的机制',
          '差距往往到验收节点才暴露'],
         '建立常态化指标评价机制',
         ['初始化指标基线：明确统计口径、取数来源、责任部门',
          '开展评价跟踪：按三阶段节点滚动评价，形成评价台账',
          '未达标即预警：及时报中心协调']),
        ('风险二', '部分指标依赖外部条件',
         ['8 项指标需外部单位供数、出台政策或协调部委',
          '平台建成不等于成效达成',
          '责任边界不清易导致验收争议'],
         '建立两类验收性质',
         ['第一类·平台自主：功能建成即验收，无外部依赖',
          '第二类·依赖外部：平台建成但成效依赖外部条件',
          '第二类未达成的，报中心裁决']),
    ]
    for i, (tag, title, causes, measure, acts) in enumerate(risks):
        x = TX + i * (cw + 0.20)
        rect(sl, x, y, cw, ch, fill=WHITE, line=BORDER, lw=1.0)
        rect(sl, x, y, 0.058, ch, fill=RED)
        badge(sl, x + 0.24, y + 0.16, tag, w=0.66, h=0.24, fs=8.5)
        text(sl, x + 1.02, y + 0.14, cw - 1.24, 0.30, title, 12.5, True, INK,
             anchor=MSO_ANCHOR.MIDDLE)
        ry = y + 0.56
        for c_ in causes:
            text(sl, x + 0.26, ry, cw - 0.52, 0.24, '· ' + c_, 9, False, GRAY)
            ry += 0.26
        ry += 0.06
        rect(sl, x + 0.24, ry, cw - 0.48, 0.56, fill=PINK_LT, line=None)
        rect(sl, x + 0.24, ry, 0.034, 0.56, fill=RED_MID)
        text(sl, x + 0.38, ry + 0.04, cw - 0.76, 0.22, '保障措施', 8, True, RED_DEEP)
        text(sl, x + 0.38, ry + 0.26, cw - 0.76, 0.26, measure, 10, True, INK)

    # ② 风险二应对：两类验收性质对照
    y = 3.42
    text(sl, TX, y, 7.6, 0.26, '↓ 风险二的应对：两类验收性质详细说明', 10.5, True, RED_DEEP)
    text(sl, TX + 7.72, y, TW - 7.72, 0.26,
         '把责任边界划清楚：能自己兑现的 10 项，需中心协调的 8 项', 9, False, LGRAY,
         PP_ALIGN.RIGHT)
    y = 3.76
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
        x = TX + i * (cw + 0.20)
        rect(sl, x, y, cw, ch, fill=WHITE, line=accent, lw=1.25)
        rect(sl, x, y, cw, 0.60, fill=fill)
        text(sl, x + 0.24, y + 0.10, cw - 1.74, 0.26, name, 11.5, True, tcol)
        text(sl, x + 0.24, y + 0.34, cw - 1.74, 0.22, tagline, 8.5, False, GRAY)
        text(sl, x + cw - 1.42, y + 0.06, 1.20, 0.44, cnt, 17, True, tcol,
             PP_ALIGN.RIGHT, MSO_ANCHOR.MIDDLE)
        pitch = (ch - 0.72 - 0.16) / 4
        ry = y + 0.76
        for k, (lbl, val) in enumerate(rows_):
            if k == 3:
                rect(sl, x + 0.18, ry - 0.04, cw - 0.36, pitch - 0.06, fill=PINK_LT,
                     line=None)
            text(sl, x + 0.24, ry, 0.96, 0.26, lbl, 8.5, True, LGRAY)
            text(sl, x + 1.24, ry, cw - 1.48, pitch - 0.10, val, 9, False, INK)
            ry += pitch


# ══════════════════════ 主流程 ══════════════════════
def build(src, out):
    systems, lines = load(src)
    prs = Presentation()
    prs.slide_width = Emu(int(PW * 914400))
    prs.slide_height = Emu(int(PH * 914400))
    blank = prs.slide_layouts[6]
    for fn in (lambda s: p1(s), lambda s: p2(s), lambda s: p3(s, systems),
               lambda s: p4(s, lines), lambda s: p5(s), lambda s: p6(s),
               lambda s: p7(s), lambda s: p8(s)):
        sl = prs.slides.add_slide(blank)
        fn(sl)
    prs.save(out)
    return len(systems), len(lines)


if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    ns, nl = build(src, out)
    print(f'  数据源：{ns} 个系统 · {nl} 条运营主线')
    print(f'  已写出 → {out}')
