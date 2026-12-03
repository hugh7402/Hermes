#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P4 分项指标二：数据资源（定稿版 · 方案一 16 行主线清单）

用户 2026-12-02 选定方案一：以 16 条主线为整页主体，逐条列明任务构成。
三层结构：副标题给判断 → 顶部总结段讲逻辑 → 16 行清单给证据。
行高按任务名实际长度分配，「数据质量」12 项不会被截断。
"""
import sys

sys.path.insert(0, '/opt/data/scripts')

import build_kpi_deck2 as D2
from build_p4_schemas import load_lines
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches

WHITE, RED, RED_DEEP, RED_MID = D2.WHITE, D2.RED, D2.RED_DEEP, D2.RED_MID
PINK_LT, PINK_MD = D2.PINK_LT, D2.PINK_MD
BORDER, INK, GRAY, LGRAY = D2.BORDER, D2.INK, D2.GRAY, D2.LGRAY
TX, TW = D2.TX, D2.TW


def head(sl, title, subtitle):
    for r_ in (1.45, 1.05, 0.68):
        D2.rect(sl, 12.05 - r_, 7.32 - r_, r_ * 2, r_ * 2, fill=None,
                line=D2.WATERMARK, lw=1.1, shape=MSO_SHAPE.OVAL, deco=True)
    tb = sl.shapes.add_textbox(Inches(TX), Inches(0.24), Inches(11.0), Inches(0.44))
    tf = tb.text_frame
    tf.word_wrap = False
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.LEFT
    r1 = pp.add_run(); r1.text = '成效指标体系-'
    D2.cnfont(r1, 20, True, LGRAY)
    r2 = pp.add_run(); r2.text = title
    D2.cnfont(r2, 20, True, INK)
    try:
        sl.shapes.add_picture(D2.LOGO, Inches(TX + TW - 1.30), Inches(0.26),
                              width=Inches(1.30), height=Inches(1.30 * 255 / 795))
    except Exception:
        pass
    D2.text(sl, TX + 0.02, 0.68, TW - 1.50, 0.24, subtitle, 11.5, True, RED_DEEP)
    D2.rect(sl, TX, 0.96, TW, 0.018, fill=RED)


def p4(sl, lines):
    total = sum(len(t) for _, t in lines)
    head(sl, '分项指标二：数据资源',
         f'{len(lines)} 条主线、{total} 项任务构成数据资源分项的完整任务体系，逐条可核、逐项可验')

    # 顶部总结
    sy, sh_ = 1.02, 0.60
    D2.rect(sl, TX, sy, TW, sh_, fill=PINK_LT, line=BORDER, lw=0.75)
    D2.rect(sl, TX, sy, 0.055, sh_, fill=RED)
    D2.text(sl, TX + 0.22, sy + 0.07, TW - 0.44, sh_ - 0.12,
            f'数据资源分项以 {len(lines)} 条主线、{total} 项任务组织实施，是三个分项中体量最大、'
            '协同面最广的一项。主线之间前后衔接、环环相扣：数据编目与数据归集解决数据来源，'
            '基础库、主题库、专题库沉淀数据资产，一数一源一标准与数据质量保障数据可信，'
            '数据共享、数据回流、数据开放、数据供需推动数据有序流通，'
            '公共数据、重点应用场景与高效办成一件事实现数据价值转化，'
            '安全保障与标准规范提供全过程支撑。',
            8.5, False, INK, spacing=1.28)

    # 16 行主线清单
    y = 1.70
    LAB_W, CNT_W = 1.84, 0.62
    task_x = TX + LAB_W + CNT_W + 0.10
    task_w = TX + TW - task_x - 0.10
    hs = [max(0.30, D2.need_h('　·　'.join(t), task_w, 7.8) + 0.12) for _, t in lines]
    scale = (7.10 - y) / sum(hs)
    yy = y
    for i, (nm, tasks) in enumerate(lines):
        rh = hs[i] * scale - 0.035
        D2.rect(sl, TX, yy, LAB_W, rh, fill=PINK_MD)
        D2.rect(sl, TX, yy, 0.032, rh, fill=RED)
        D2.text(sl, TX + 0.09, yy, 0.26, rh, f'{i+1:02d}', 6.5, False, LGRAY,
                anchor=MSO_ANCHOR.MIDDLE)
        D2.text(sl, TX + 0.34, yy, LAB_W - 0.44, rh, nm, 8.5, True, RED_DEEP,
                anchor=MSO_ANCHOR.MIDDLE)
        cx = TX + LAB_W + 0.06
        D2.rect(sl, cx, yy, CNT_W, rh, fill=WHITE, line=BORDER, lw=0.6)
        D2.text(sl, cx, yy, CNT_W, rh, f'{len(tasks)} 项', 8, True, RED,
                PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        D2.rect(sl, task_x, yy, TX + TW - task_x, rh, fill=WHITE, line=PINK_MD, lw=0.6)
        D2.text(sl, task_x + 0.10, yy, task_w - 0.10, rh,
                '　·　'.join(tasks), 7.8, False, INK, anchor=MSO_ANCHOR.MIDDLE)
        yy += hs[i] * scale


def build(src, out):
    lines = load_lines(src)
    prs = Presentation()
    prs.slide_width = Emu(int(D2.PW * 914400))
    prs.slide_height = Emu(int(D2.PH * 914400))
    p4(prs.slides.add_slide(prs.slide_layouts[6]), lines)
    prs.save(out)
    return len(lines), sum(len(t) for _, t in lines)


if __name__ == '__main__':
    a, b = build(sys.argv[1], sys.argv[2])
    print(f'  {a} 条主线 · {b} 项任务')
    print('  已写出 →', sys.argv[2])
