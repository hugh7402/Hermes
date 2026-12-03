#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""“1+3+3”成效指标体系 —— 三个版式方案对比稿（路 3）

同一份内容、同一套页头/配色/字号，只有主体区骨架不同：
  A 左锚扇出 —— 左栏一张高锚卡压住重心，右侧三块横向展开，用连接线扇出
  B 中轴纵向 —— 中间竖向时间轴，三层自上而下递进，动线是"往下走"
  C 三栏对照 —— 不等宽三列，竖排大数字，1 窄两个 3 宽，横向对照

内容一字不改；图标用 phosphor-duotone 矢量库转原生形状（PICTURE = 0）。
"""
import sys

sys.path.insert(0, '/opt/data/scripts')

import build_kpi_deck2 as D2
from build_133_icons import (BG, INK, INK2, INK3, CARD, CARD_HI, LINE, LINE2, LINE_PK,
                             LINE_ST, RED, RED_D, WHITE, card, hline, txt, shape, soft_shadow,
                             TX, TW, CHAPTER, TITLE, SUBTITLE, SUMMARY, SUMMARY_SEGS,
                             ONE_T, ONE_D, DETAIL, STAGES, BASIS_LAB, BASIS)
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches
from svgicon import add_icon

TINT = D2.RGBColor(0xFA, 0xF2, 0xF2)
R = D2.RGBColor


def slide_new(prs):
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    shape(sl, MSO_SHAPE.RECTANGLE, 0, 0, D2.PW, D2.PH, fill=BG, line=None)
    return sl


def head(sl):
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
    hline(sl, TX, 1.06, TW, LINE, 0.010)
    D2.lead(sl, TX + 0.02, 1.10, TW - 0.04, 0.54, SUMMARY_SEGS)


def icon_tile(sl, x, y, d, name, base_d=None):
    """图标 + 浅色圆角底托"""
    base_d = base_d or d + 0.12
    shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, base_d, base_d, fill=TINT, line=None, adj=0.22)
    add_icon(sl, x + (base_d - d) / 2, y + (base_d - d) / 2, d, name, RED, lib='phosphor')


def one_card(sl, x, y, w, h, fs_t=13.0, fs_d=8.8, level=0):
    """「1 个综合评价指标体系」通栏卡内容"""
    card(sl, x, y, w, h, level=level)
    icon_tile(sl, x + 0.18, y + (h - 0.44) / 2, 0.34, 'chart-donut')
    txt(sl, x + 0.76, y + 0.13, w - 0.98, 0.26, ONE_T, fs_t, True, INK)
    txt(sl, x + 0.76, y + 0.44, w - 0.98, h - 0.54, ONE_D, fs_d, False, INK2, spacing=1.22)


def fit_fs(text, w_in, sizes, tight=0.96):
    """从大往小试字号，选出单行放得下的最大字号（中文按字宽≈字号折算）"""
    for fs in sizes:
        # 中文按 1.0 字宽，数字/英文/空格按 0.55 估
        units = sum(0.55 if (c.isascii() and c not in '，。、；：“”（）') else 1.0 for c in text)
        if units * fs / 72 <= w_in * tight:
            return fs
    return sizes[-1]


def detail_cards(sl, x, y, w, h, gap=0.13, ico=True):
    """三张详细指标卡。竖向预算固定：[名称 .24][关键数 .20][细线][正文 .36][底注 .28]"""
    cw = (w - 2 * gap) / 3
    inner = cw - 0.36
    for i, (name, ic, key, body, note) in enumerate(DETAIL):
        cx = x + i * (cw + gap)
        card(sl, cx, y, cw, h, line=LINE)
        if ico:
            icon_tile(sl, cx + 0.16, y + 0.11, 0.30, ic)
            txt(sl, cx + 0.66, y + 0.16, cw - 0.80, 0.22, name, 11.2, True, INK)
        else:
            txt(sl, cx + 0.18, y + 0.14, inner, 0.22, name, 11.2, True, INK)
        kfs = fit_fs(key, inner, (8.4, 8.0, 7.6, 7.2, 6.9), tight=0.86)
        txt(sl, cx + 0.18, y + 0.42, inner, 0.20, key, kfs, True, RED)
        hline(sl, cx + 0.18, y + 0.66, inner, LINE2)
        txt(sl, cx + 0.18, y + 0.70, inner, 0.36, body, 7.2, False, INK2, spacing=1.16)
        txt(sl, cx + 0.18, y + h - 0.40, inner, 0.32, note, 6.7, False, INK3, spacing=1.12)


def stage_cards(sl, x, y, w, h, gap=0.13, show_kpi=True):
    """三张阶段卡。竖向预算：[图标+年月 .56][细线][说明 .38][指标 .20]"""
    cw = (w - 2 * gap) / 3
    inner = cw - 0.32
    for i, (yr, mo, desc, kpi) in enumerate(STAGES):
        cx = x + i * (cw + gap)
        card(sl, cx, y, cw, h, line=LINE_PK)
        icon_tile(sl, cx + 0.16, y + 0.10, 0.26, 'calendar-check')
        txt(sl, cx + 0.58, y + 0.10, cw - 0.74, 0.18, yr, 8.2, True, INK3)
        txt(sl, cx + 0.58, y + 0.26, cw - 0.74, 0.26, mo, 13.0, True, RED)
        hline(sl, cx + 0.16, y + 0.62, inner, LINE2)
        txt(sl, cx + 0.16, y + 0.67, inner, 0.28, desc, 7.8, False, INK2, spacing=1.14)
        if show_kpi:
            txt(sl, cx + 0.16, y + h - 0.24, inner, 0.20, '终验口径指标 ' + kpi, 7.4, True, RED)


def basis_bar(sl, x, y, w, h, level=1):
    card(sl, x, y, w, h, level=level)
    icon_tile(sl, x + 0.16, y + (h - 0.38) / 2, 0.28, 'seal-check')
    txt(sl, x + 0.68, y, 1.24, h, BASIS_LAB, 9.2, True, RED, anchor=MSO_ANCHOR.MIDDLE)
    txt(sl, x + 1.92, y, w - 2.14, h, BASIS, 8.4, False, INK2, anchor=MSO_ANCHOR.MIDDLE, spacing=1.24)


# ═══════════ 方案 A：左锚扇出 ═══════════
def page_A(sl):
    head(sl)
    ax, ay, aw, ah = TX, 1.70, 3.28, 4.30
    rx, rw = TX + 3.48, TW - 3.48
    b1y, b1h = 1.70, 1.04
    b2y, b2h = 2.90, 1.44
    b3y, b3h = 4.50, 1.50
    centers = [b1y + b1h / 2, b2y + b2h / 2, b3y + b3h / 2]

    card(sl, ax, ay, aw, ah, level=1)
    txt(sl, ax + 0.24, ay + 0.20, aw - 0.48, 0.58, '1+3+3', 28, True, RED)
    txt(sl, ax + 0.24, ay + 0.80, aw - 0.48, 0.22, '成效指标体系 · 三层结构', 8.6, True, INK3)
    hline(sl, ax + 0.24, ay + 1.10, aw - 0.48, LINE2)

    entries = [('01', '1 个综合评价指标体系', '六维度 18 项指标', 'chart-donut'),
               ('02', '3 项详细指标', '平台建设 · 数据资源 · 运维', 'list-checks'),
               ('03', '3 个评价阶段', '12 月底 → 次年 5 月底', 'flag-checkered')]
    ey = [c - 0.30 for c in centers]          # 每条目与右侧对应块垂直居中对齐

    # 直角连接线：锚卡边缘 → 拐一次 → 对应块左缘
    elbow_x = ax + aw + 0.09
    for (no, nm, sub, ic), y, cy in zip(entries, ey, centers):
        dy = y + 0.30
        hline(sl, ax + aw + 0.015, dy, elbow_x - ax - aw - 0.015, LINE_PK, 0.010)
        shape(sl, MSO_SHAPE.RECTANGLE, elbow_x - 0.005, min(dy, cy), 0.010, abs(cy - dy),
              fill=LINE_PK)
        hline(sl, elbow_x - 0.005, cy, rx - elbow_x + 0.005, LINE_PK, 0.010)
        shape(sl, MSO_SHAPE.OVAL, ax + aw - 0.032, dy - 0.032, 0.064, 0.064, fill=RED, line=None)

    for (no, nm, sub, ic), y in zip(entries, ey):
        txt(sl, ax + 0.24, y, 0.42, 0.20, no, 8.2, True, R(0xD9, 0x6C, 0x6C))
        txt(sl, ax + 0.68, y - 0.03, aw - 0.98, 0.24, nm, 10.2, True, INK)
        txt(sl, ax + 0.68, y + 0.23, aw - 0.98, 0.32, sub, 7.4, False, INK3, spacing=1.12)
        add_icon(sl, ax + aw - 0.50, y + 0.01, 0.24, ic, RED, lib='phosphor')

    one_card(sl, rx, b1y, rw, b1h, level=1)
    detail_cards(sl, rx, b2y, rw, b2h)
    # 阶段卡做成阶梯：底边齐平、高度递增，暗示"逐级抬升"
    cw = (rw - 2 * 0.13) / 3
    bot = b3y + b3h
    for i, (yr, mo, desc, kpi) in enumerate(STAGES):
        hh = 1.34 + i * 0.08
        cx = rx + i * (cw + 0.13)
        cw1 = cw
        card(sl, cx, bot - hh, cw1, hh, line=LINE_PK)
        icon_tile(sl, cx + 0.16, bot - hh + 0.10, 0.26, 'calendar-check')
        txt(sl, cx + 0.58, bot - hh + 0.10, cw1 - 0.74, 0.18, yr, 8.2, True, INK3)
        txt(sl, cx + 0.58, bot - hh + 0.26, cw1 - 0.74, 0.26, mo, 13.0, True, RED)
        hline(sl, cx + 0.16, bot - hh + 0.62, cw1 - 0.32, LINE2)
        txt(sl, cx + 0.16, bot - hh + 0.67, cw1 - 0.32, 0.38, desc, 7.8, False, INK2, spacing=1.16)
        txt(sl, cx + 0.16, bot - 0.30, cw1 - 0.32, 0.20, '终验口径指标 ' + kpi, 7.4, True, RED)

    basis_bar(sl, TX, 6.14, TW, 0.80)


# ═══════════ 方案 B：中轴纵向递进 ═══════════
def page_B(sl):
    head(sl)
    # 版块预算：1.78 起，basis 收在 6.94
    b1y, b1h = 1.78, 0.92
    l2y, b2y, b2h = 2.88, 3.08, 1.36
    l3y, b3y, b3h = 4.62, 4.82, 1.20
    byy, byh = 6.14, 0.80
    axis_x = TX + 0.60
    centers = [b1y + b1h / 2, b2y + b2h / 2, b3y + b3h / 2]

    shape(sl, MSO_SHAPE.RECTANGLE, axis_x - 0.005, centers[0], 0.010,
          centers[-1] - centers[0], fill=LINE)
    for cy, num in zip(centers, ('1', '3', '3')):
        shape(sl, MSO_SHAPE.OVAL, axis_x - 0.155, cy - 0.155, 0.31, 0.31, fill=RED, line=None)
        txt(sl, axis_x - 0.155, cy - 0.155, 0.31, 0.31, num, 11.5, True, WHITE,
            PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    cx, cw = TX + 1.06, TW - 1.06
    one_card(sl, cx, b1y, cw, b1h, level=1)
    txt(sl, cx, l2y, 3.0, 0.22, '3 项详细指标', 10.5, True, RED)
    hline(sl, cx + 1.52, l2y + 0.11, cw - 1.52, LINE2)
    detail_cards(sl, cx, b2y, cw, b2h)
    txt(sl, cx, l3y, 3.0, 0.22, '3 个评价阶段', 10.5, True, RED)
    hline(sl, cx + 1.52, l3y + 0.11, cw - 1.52, LINE2)
    stage_cards(sl, cx, b3y, cw, b3h)
    basis_bar(sl, cx, byy, cw, byh)


# ═══════════ 方案 C：三栏横向对照（不等宽 · 三栏容器逻辑各不相同） ═══════════
def page_C(sl):
    head(sl)
    y, h = 1.70, 4.38
    w1 = 2.86
    w2 = (TW - w1 - 2 * 0.18) / 2
    cols = [(TX, w1), (TX + w1 + 0.18, w2), (TX + w1 + 0.18 + w2 + 0.18, w2)]

    # ── 栏 1：不做卡片，改成侧栏（左侧竖红线 + 超大数字 + 竖排分布条）
    cx, cw = cols[0]
    txt(sl, cx + 0.02, y - 0.10, 1.4, 1.00, '1', 54, True, RED)
    txt(sl, cx + 1.06, y + 0.10, cw - 1.20, 0.24, '个综合评价', 10.5, True, INK)
    txt(sl, cx + 1.06, y + 0.34, cw - 1.20, 0.24, '指标体系', 10.5, True, INK)
    add_icon(sl, cx + 1.10, y + 0.68, 0.30, 'chart-donut', RED, lib='phosphor')
    txt(sl, cx + 0.02, y + 1.02, cw - 0.22, 0.22, ONE_T, 9.4, True, RED)
    txt(sl, cx + 0.02, y + 1.30, cw - 0.22, 1.10, ONE_D, 8.0, False, INK2, spacing=1.22)
    # 六维度指标分布（真实数据 1+3+3+3+4+4=18）
    txt(sl, cx + 0.02, y + 2.52, cw - 0.22, 0.20, '六维度指标分布', 8.0, True, INK3)
    dist = [('标准规范', 1), ('数据汇聚', 3), ('数据治理', 3),
            ('应用赋能', 3), ('数据安全', 4), ('性能要求', 4)]
    for j, (nm, n) in enumerate(dist):
        ry = y + 2.78 + j * 0.25
        txt(sl, cx + 0.02, ry, 1.14, 0.20, nm, 8.0, False, INK2)
        for k in range(n):
            shape(sl, MSO_SHAPE.RECTANGLE, cx + 1.20 + k * 0.15, ry + 0.05, 0.10, 0.10,
                  fill=RED if n == 1 else R(0xE0, 0xB4, 0xB4), line=None)
        txt(sl, cx + 1.88, ry, 0.42, 0.20, str(n), 7.6, True, INK3)

    # ── 栏 2：卡片 + 纵向三条列表
    cx, cw = cols[1]
    card(sl, cx, y, cw, h, level=1)
    txt(sl, cx + 0.20, y + 0.18, 0.62, 0.62, '3', 34, True, RED)
    add_icon(sl, cx + 0.82, y + 0.28, 0.30, 'list-checks', RED, lib='phosphor')
    txt(sl, cx + 0.82, y + 0.62, cw - 1.02, 0.22, '项详细指标', 10.5, True, INK)
    hline(sl, cx + 0.20, y + 0.94, cw - 0.40, LINE2)
    for j, (name, ic, key, body, note) in enumerate(DETAIL):
        ry = y + 1.06 + j * 1.08
        if j:
            hline(sl, cx + 0.20, ry - 0.12, cw - 0.40, LINE2)
        add_icon(sl, cx + 0.20, ry, 0.26, ic, RED, lib='phosphor')
        txt(sl, cx + 0.56, ry - 0.03, cw - 0.76, 0.22, name, 10.2, True, INK)
        txt(sl, cx + 0.56, ry + 0.21, cw - 0.76, 0.18, key, 8.2, True, RED)
        txt(sl, cx + 0.20, ry + 0.45, cw - 0.40, 0.42, body, 7.4, False, INK2, spacing=1.14)

    # ── 栏 3：卡片 + 三条时间轴条目
    cx, cw = cols[2]
    card(sl, cx, y, cw, h, level=1)
    txt(sl, cx + 0.20, y + 0.18, 0.62, 0.62, '3', 34, True, RED)
    add_icon(sl, cx + 0.82, y + 0.28, 0.30, 'flag-checkered', RED, lib='phosphor')
    txt(sl, cx + 0.82, y + 0.62, cw - 1.02, 0.22, '个评价阶段', 10.5, True, INK)
    hline(sl, cx + 0.20, y + 0.94, cw - 0.40, LINE2)
    for j, (yr, mo, desc, kpi) in enumerate(STAGES):
        ry = y + 1.06 + j * 1.08
        if j:
            hline(sl, cx + 0.20, ry - 0.12, cw - 0.40, LINE2)
        add_icon(sl, cx + 0.20, ry, 0.26, 'calendar-check', RED, lib='phosphor')
        txt(sl, cx + 0.56, ry - 0.04, 1.00, 0.20, yr, 8.0, True, INK3)
        txt(sl, cx + 1.48, ry - 0.10, 1.20, 0.28, mo, 12.5, True, RED)
        txt(sl, cx + 2.66, ry - 0.02, cw - 2.86, 0.20, '指标 ' + kpi, 8.0, True, RED)
        txt(sl, cx + 0.56, ry + 0.28, cw - 0.76, 0.36, desc, 7.6, False, INK2, spacing=1.14)

    basis_bar(sl, TX, 6.20, TW, 0.74)


def build(out):
    prs = Presentation()
    prs.slide_width = Emu(int(D2.PW * 914400))
    prs.slide_height = Emu(int(D2.PH * 914400))
    stats = []
    for fn, nm in ((page_A, 'A 左锚扇出'), (page_B, 'B 中轴纵向'), (page_C, 'C 三栏对照')):
        sl = slide_new(prs)
        fn(sl)
        pic = sum(1 for sh in sl.shapes if sh.shape_type == 13)
        stats.append((nm, len(sl.shapes), pic))
    prs.save(out)
    return stats


if __name__ == '__main__':
    st = build(sys.argv[1])
    print('  已写出 →', sys.argv[1])
    for nm, n, pic in st:
        print(f'    {nm}: 形状 {n}｜PICTURE {pic}（应为 0）')
