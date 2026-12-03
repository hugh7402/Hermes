#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""“1+3+3”成效指标体系 —— 设计语言版 ＋ 真实矢量图标（phosphor-duotone 双色调）

设计语言（实测取自花卷AI 产物的 slide1.xml）：
  底色 #FBFBFC 暖白；强调色 #BC4242 砖红，只用于图标/箭头/徽标，不做大面积色块；
  卡片 = 近白底 + 0.5pt 极淡边 + 小圆角（radius ≈ 0.075 × min(w,h)）；
  分块全靠留白与发丝线，全页零填充色块；
  字号对比拉开：标题 13–14pt / 正文 8.6–9.2pt / 底注 7.6pt；
  装饰 = 红底反白圆形徽标 + 六边形数字 + 细箭头，全部用原生形状拼（PICTURE 数保持 0）。

内容与原文一字不差；补入数字均来自源表（119/144/173 条、53/57/60 项、5 档时限、8 万/14 万类）。
"""
import sys

sys.path.insert(0, '/opt/data/scripts')

import build_kpi_deck2 as D2
from svgicon import add_icon
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches
from lxml import etree

RGB = D2.RGBColor
WHITE = RGB(0xFF, 0xFF, 0xFF)
BG = RGB(0xFB, 0xFB, 0xFC)        # 暖白底
INK = RGB(0x46, 0x46, 0x48)      # 主文字
INK2 = RGB(0x6E, 0x6E, 0x71)     # 次文字
INK3 = RGB(0x9A, 0x9A, 0x9E)     # 弱文字
CARD = RGB(0xFD, 0xFD, 0xFE)     # 卡片近白
LINE = RGB(0xDC, 0xDC, 0xDE)     # 灰发丝线
LINE2 = RGB(0xE8, 0xE8, 0xEA)
LINE_PK = RGB(0xDA, 0xC0, 0xBF)  # 阶段卡淡粉边（花卷原值）
LINE_ST = RGB(0xB6, 0xB6, 0xBB)  # 主卡边（比次卡深两档，用边宽+阴影代替色条）
CARD_HI = RGB(0xFC, 0xFB, 0xFB)  # 主卡底（极淡暖调）
RED = RGB(0xBC, 0x42, 0x42)      # 砖红强调
RED_D = RGB(0xA3, 0x38, 0x38)

TX, TW = D2.TX, D2.TW
GAP = 0.14
CW3 = (TW - 2 * GAP) / 3

CHAPTER = '成效指标体系'
TITLE = '“1+3+3”总体框架'
SUBTITLE = '以成效指标为总标尺，验收与考核同用一套口径'
SUMMARY_SEGS = [
    ('三层结构逐级收敛：', False), ('1 个综合评价体系', True), ('管总，', False),
    ('六维度 18 项指标', True), ('定标准；', False), ('3 项详细指标', True),
    ('管细，平台 56 个系统、数据资源 60 项任务、运维 5 项时限；', False),
    ('3 个评价阶段', True), ('管节奏，从 12 月底到 5 月底层层递进，', False),
    ('共用一套口径', True), ('。', False),
]
SUMMARY = ''.join(t for t, _ in SUMMARY_SEGS)

ONE_T = '1 个综合评价指标体系'
ONE_D = ('覆盖标准规范、数据汇聚、数据治理、应用赋能、数据安全、性能要求六个维度共 18 项指标，'
         '逐项明确指标内涵、核心量化目标与阶段性验收标准，是项目综合验收与考核标准。')

DETAIL = [
    ('平台建设', 'buildings', '56 个系统建设指标',
     '按“完成初设、招标文件要求的所有功能的开发、对接、测试及安全测评，具备上线运行条件”验收，'
     '同时满足平台对应的数据资源建设成效指标达成',
     '56 项对应三阶段：2026 年底主体建成、2027 年 2 月底初验、2027 年 5 月底终验'),
    ('数据资源', 'database', '16 条主线 · 60 项任务',
     '设定三阶段成效目标值，任务目标值覆盖由 53 项扩至 57 项，最终 60 项全覆盖；'
     '终验阶段每条主线均设可核算的量化目标',
     '终验阶段成效目标共 173 条，三阶段由 119 条递进至 144 条、173 条'),
    ('运维', 'clock', '5 项服务保障时限 · 2 个年度目标',
     '故障响应不超过 30 分钟，轻微、一般、严重、特别严重故障解决时限分别不超过 8、12、72、120 小时',
     '2027 年底数据编目量 8 万类、2028 年底 14 万类，其余指标保持同等水平'),
]

STAGES = [
    ('2026 年', '12 月底', '主体平台建成，53 项数据资源建设任务达到目标值', '119 条'),
    ('2027 年', '2 月底', '全部平台建成，完成系统初验，57 项任务达标', '144 条'),
    ('2027 年', '5 月底', '完成系统终验，60 项任务全覆盖', '173 条'),
]

BASIS_LAB = '验收基准'
BASIS = ('以“成效指标+初步设计文件+招标文件要求”三重对照为验收基准，对所有建设内容进行评价和验收，'
         '一套指标体系贯通验收与考核两端，做到统一标准、统一口径。')


# ─────────── 基础绘制 ───────────
def shape(sl, kind, x, y, w, h, fill=None, line=None, lw=0.5, adj=None, rot=0):
    s = sl.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid(); s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line; s.line.width = D2.Pt(lw)
    s.shadow.inherit = False
    if adj is not None:
        try: s.adjustments[0] = adj
        except Exception: pass
    if rot:
        s.rotation = rot
    if s.has_text_frame:
        s.text_frame.word_wrap = False
    return s


def soft_shadow(shp, blur=13.0, dist=2.4, alpha=0.11, direction=5400000):
    """极轻的外阴影。用在主卡上制造层级，替代「卡片顶部配色条」这种偷懒做法。"""
    A_NS = 'http://schemas.openxmlformats.org/drawingml/2006/main'
    spPr = shp._element.spPr
    old = spPr.find(qn('a:effectLst'))
    if old is not None:
        spPr.remove(old)
    xml = (f'<a:effectLst xmlns:a="{A_NS}">'
           f'<a:outerShdw blurRad="{int(blur * 12700)}" dist="{int(dist * 12700)}" '
           f'dir="{direction}" rotWithShape="0">'
           f'<a:srgbClr val="1A1A1A"><a:alpha val="{int(alpha * 100000)}"/></a:srgbClr>'
           f'</a:outerShdw></a:effectLst>')
    spPr.append(etree.fromstring(xml))


def card(sl, x, y, w, h, line=None, fill=None, level=0):
    """卡片：近白底 + 极淡边 + 小圆角。**不加任何顶部色条。**

    level=0 次卡：0.5pt 淡边、无阴影
    level=1 主卡：0.9pt 稍深边 + 极轻外阴影 + 略暖底  ← 层级靠这三样，不靠色条
    """
    if level >= 1:
        line = line or LINE_ST
        fill = fill or CARD_HI
        lw = 1.25
    else:
        line = line or LINE
        fill = fill or CARD
        lw = 0.5
    shp = shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h,
                fill=fill, line=line, lw=lw, adj=0.075)
    if level >= 1:
        soft_shadow(shp)
    return shp


def hline(sl, x, y, w, color=LINE2, h=0.007):
    shape(sl, MSO_SHAPE.RECTANGLE, x, y, w, h, fill=color)


def txt(sl, x, y, w, h, s, fs, bold=False, color=INK, align=PP_ALIGN.LEFT,
        anchor=MSO_ANCHOR.TOP, spacing=1.20):
    return D2.text(sl, x, y, w, h, s, fs, bold, color, align, anchor, spacing=spacing)


def badge_hex(sl, x, y, d, label, fs=20):
    """红色六边形数字徽标"""
    shape(sl, MSO_SHAPE.HEXAGON, x, y, d, d * 0.92, fill=RED, line=None)
    txt(sl, x, y + d * 0.46 - 0.15, d, 0.30, label, fs, True, WHITE,
        PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)


def badge_circle(sl, x, y, d, glyph):
    """红底反白圆形图标徽标"""
    cx, cy = x + d / 2, y + d / 2
    shape(sl, MSO_SHAPE.OVAL, x, y, d, d, fill=RED, line=None)
    if glyph == 'db':                       # 数据库：圆柱 + 两道白线
        shape(sl, MSO_SHAPE.CAN, x + d * 0.28, y + d * 0.24, d * 0.44, d * 0.52,
              fill=None, line=WHITE, lw=0.9)
        hline(sl, x + d * 0.28, y + d * 0.42, d * 0.44, WHITE, 0.008)
    elif glyph == 'chart':                  # 柱状图：三根白柱
        for i, hh in enumerate((0.20, 0.34, 0.46)):
            shape(sl, MSO_SHAPE.RECTANGLE, x + d * (0.28 + i * 0.16), y + d * (0.74 - hh),
                  d * 0.11, d * hh, fill=WHITE, line=None)
    elif glyph == 'clock':                  # 时钟：白圈 + 指针
        shape(sl, MSO_SHAPE.OVAL, x + d * 0.26, y + d * 0.26, d * 0.48, d * 0.48,
              fill=None, line=WHITE, lw=0.9)
        hline(sl, cx - 0.02, cy - d * 0.15, 0.012, WHITE, d * 0.15)
        hline(sl, cx - 0.02, cy - 0.015, d * 0.16, WHITE, 0.012)
    elif glyph == 'clip':                   # 清单：三行白条
        for i in range(3):
            hline(sl, x + d * 0.26, y + d * (0.32 + i * 0.17), d * 0.48, WHITE, 0.026)
    elif glyph == 'shield':                 # 盾牌：五边形
        shape(sl, MSO_SHAPE.PENTAGON, x + d * 0.28, y + d * 0.26, d * 0.44, d * 0.48,
              fill=None, line=WHITE, lw=0.9)


def cal_icon(sl, x, y, d, color=RED):
    """日历线描图标（阶段卡用）"""
    shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, x, y + d * 0.16, d, d * 0.80,
          fill=None, line=color, lw=0.9, adj=0.14)
    hline(sl, x, y + d * 0.40, d, color, 0.012)
    for dx in (0.26, 0.62):
        shape(sl, MSO_SHAPE.RECTANGLE, x + d * dx, y + d * 0.06, d * 0.10, d * 0.16,
              fill=color, line=None)


def head(sl):
    # 全页暖白底
    shape(sl, MSO_SHAPE.RECTANGLE, 0, 0, D2.PW, D2.PH, fill=BG, line=None)
    # 标题：灰色章节名 + 深灰主标题
    tb = sl.shapes.add_textbox(Inches(TX), Inches(0.30), Inches(11.4), Inches(0.42))
    tf = tb.text_frame
    tf.word_wrap = False
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
    r1 = p.add_run(); r1.text = CHAPTER + '-'
    D2.cnfont(r1, 19, True, INK3)
    r2 = p.add_run(); r2.text = TITLE
    D2.cnfont(r2, 19, True, INK)
    txt(sl, TX + 0.02, 0.76, TW - 1.60, 0.24, SUBTITLE, 10.5, True, RED)
    # 极淡分隔线（不用正红粗线）
    hline(sl, TX, 1.06, TW, LINE, 0.010)


def section_label(sl, y, label, line_from=1.90, icon=None):
    if icon:
        add_icon(sl, TX, y + 0.01, 0.22, icon, RED, lib='phosphor')
    else:
        shape(sl, MSO_SHAPE.RECTANGLE, TX, y + 0.055, 0.075, 0.075, fill=RED)
    txt(sl, TX + 0.28, y, 2.6, 0.22, label, 10.5, True, RED, spacing=1.0)
    hline(sl, TX + line_from, y + 0.11, TW - line_from, LINE2, 0.007)


def build(out):
    prs = Presentation()
    prs.slide_width = Emu(int(D2.PW * 914400))
    prs.slide_height = Emu(int(D2.PH * 914400))
    sl = prs.slides.add_slide(prs.slide_layouts[6])

    head(sl)

    # ── 顶部总结段：无底色，仅左侧红竖条
    sy, sh_ = 1.10, 0.54
    D2.lead(sl, TX + 0.02, sy, TW - 0.04, sh_, SUMMARY_SEGS)

    # ── ① 1 个综合评价指标体系
    y1, h1 = 1.64, 0.94
    card(sl, TX, y1, TW, h1, level=1)
    badge_hex(sl, TX + 0.26, y1 + 0.16, 0.62, '1', 19)
    shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, TX + 0.96, y1 + 0.20, 0.56, 0.56,
          fill=D2.RGBColor(0xFA, 0xF2, 0xF2), line=None, adj=0.22)
    add_icon(sl, TX + 1.03, y1 + 0.27, 0.42, 'chart-donut', RED, lib='phosphor')
    txt(sl, TX + 1.66, y1 + 0.15, TW - 1.86, 0.28, ONE_T, 13.5, True, INK)
    txt(sl, TX + 1.66, y1 + 0.48, TW - 1.86, 0.40, ONE_D, 9.0, False, INK2, spacing=1.24)

    # ── ② 3 项详细指标
    section_label(sl, 2.70, '3 项详细指标', icon='list-checks')
    y2, h2 = 2.98, 1.50
    for i, (name, ico, key, body, note) in enumerate(DETAIL):
        x = TX + i * (CW3 + GAP)
        card(sl, x, y2, CW3, h2, line=LINE)
        shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.18, y2 + 0.14, 0.52, 0.52,
              fill=D2.RGBColor(0xFA, 0xF2, 0xF2), line=None, adj=0.22)
        add_icon(sl, x + 0.24, y2 + 0.20, 0.40, ico, RED, lib='phosphor')
        txt(sl, x + 0.80, y2 + 0.22, CW3 - 1.00, 0.26, name, 12.5, True, INK)
        txt(sl, x + 0.20, y2 + 0.52, CW3 - 0.40, 0.20, key, 9.0, True, RED)
        hline(sl, x + 0.20, y2 + 0.75, CW3 - 0.40, LINE2)
        txt(sl, x + 0.20, y2 + 0.78, CW3 - 0.40, 0.46, body, 8.4, False, INK2, spacing=1.20)
        txt(sl, x + 0.20, y2 + 1.24, CW3 - 0.40, 0.24, note, 7.3, False, INK3, spacing=1.16)

    # ── ③ 3 个评价阶段
    section_label(sl, 4.62, '3 个评价阶段', line_from=1.90, icon='flag-checkered')
    y3, h3 = 4.90, 1.34
    cx_l = TX + CW3 / 2
    cx_r = TX + 2 * (CW3 + GAP) + CW3 / 2
    hline(sl, cx_l, 4.735, cx_r - cx_l, LINE, 0.010)
    for i, (yr, mo, desc, kpi) in enumerate(STAGES):
        x = TX + i * (CW3 + GAP)
        card(sl, x, y3, CW3, h3, line=LINE_PK)
        shape(sl, MSO_SHAPE.OVAL, x + CW3 / 2 - 0.055, 4.73, 0.11, 0.11, fill=RED, line=None)
        shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.18, y3 + 0.13, 0.46, 0.46,
              fill=D2.RGBColor(0xFA, 0xF2, 0xF2), line=None, adj=0.22)
        add_icon(sl, x + 0.235, y3 + 0.185, 0.36, 'calendar-check', RED, lib='phosphor')
        txt(sl, x + 0.74, y3 + 0.14, CW3 - 0.94, 0.20, yr, 8.8, True, INK3)
        txt(sl, x + 0.74, y3 + 0.32, CW3 - 0.94, 0.28, mo, 14.5, True, RED)
        hline(sl, x + 0.20, y3 + 0.70, CW3 - 0.40, LINE2)
        txt(sl, x + 0.20, y3 + 0.76, CW3 - 0.40, 0.36, desc, 8.6, False, INK2, spacing=1.20)
        txt(sl, x + 0.20, y3 + 1.08, CW3 - 0.40, 0.18, '终验口径指标 ' + kpi, 7.8, True, RED)

    # ── ④ 验收基准
    by, bh = 6.32, 0.62
    card(sl, TX, by, TW, bh, line=LINE)
    shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, TX + 0.18, by + 0.11, 0.40, 0.40,
          fill=D2.RGBColor(0xFA, 0xF2, 0xF2), line=None, adj=0.22)
    add_icon(sl, TX + 0.225, by + 0.155, 0.31, 'seal-check', RED, lib='phosphor')
    txt(sl, TX + 0.64, by, 1.30, bh, BASIS_LAB, 9.5, True, RED, anchor=MSO_ANCHOR.MIDDLE)
    txt(sl, TX + 1.90, by, TW - 2.12, bh, BASIS, 8.8, False, INK2,
        anchor=MSO_ANCHOR.MIDDLE, spacing=1.26)

    prs.save(out)
    pic = sum(1 for sh in sl.shapes if sh.shape_type == 13)
    return len(SUMMARY), pic


if __name__ == '__main__':
    n, pic = build(sys.argv[1])
    print('  已写出 →', sys.argv[1], f'｜总结段 {n} 字符｜PICTURE {pic}（应为 0）')
