#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P4 分项指标二：数据资源（单页重做版）

改动要点（按用户 2026-12-02 意见）：
  · 三阶段内容后面 P6 专门讲，本页不再重复阶梯，聚焦「数据资源」本身
  · 主体改为数据资源价值链五段：编目归集 → 建库成资产 → 治理提质 → 供给流通 → 赋能保障
  · 底部补「核心资产」：基础库 5 个 / 主题库 5 个 / 专题库 4 项 的具体名称
  · 全文「数据运营」统一改为「数据资源」

单独输出一页 pptx + 一张 png，不回传整份。
"""
import sys

sys.path.insert(0, '/opt/data/scripts')

import build_kpi_deck2 as D2
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

WHITE, RED, RED_DEEP, RED_MID = D2.WHITE, D2.RED, D2.RED_DEEP, D2.RED_MID
PINK_LT, PINK_MD, PINK_DP = D2.PINK_LT, D2.PINK_MD, D2.PINK_DP
BORDER, INK, GRAY, LGRAY = D2.BORDER, D2.INK, D2.GRAY, D2.LGRAY
TX, TW, LEAD_Y = D2.TX, D2.TW, D2.LEAD_Y

# 16 条主线按价值链归为五段（任务数合计 60）
STAGES = [
    ('01', '编目归集', '数据进得来', RED_MID,
     [('数据编目', 6), ('数据归集', 5)]),
    ('02', '建库成资产', '数据成资产', RED,
     [('基础库（含协同）', 6), ('主题库', 5), ('专题库', 4)]),
    ('03', '治理提质', '数据可信任', RED,
     [('一数一源一标准', 2), ('数据质量', 12)]),
    ('04', '供给流通', '数据流得动', RED_DEEP,
     [('数据共享', 2), ('数据回流', 2), ('数据开放', 1), ('数据供需', 1), ('公共数据', 3)]),
    ('05', '赋能保障', '数据用起来', RED_DEEP,
     [('重点应用场景', 6), ('高效办成一件事', 1), ('安全保障', 3), ('标准规范', 1)]),
]

ASSETS = [
    ('基础库', 5, '自然人 · 法人 · 空间地理 · 信用 · 电子证照', '另有基础库协同指标 1 项'),
    ('主题库', 5, '数字经济 · 一人一档 · 一企一档 · 实有地址 · 川渝协同', None),
    ('专题库', 4, '天府报表通 · 天府交易\n产业优势企业评估模型 · 园区建圈强链监测模型', None),
]


def page_head_p4(sl, title, subtitle):
    """标题 + 副标题 + 通栏红线（红线降到 0.96，为副标题腾出位置）"""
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
    # 副标题
    D2.text(sl, TX + 0.02, 0.68, TW - 1.50, 0.24, subtitle, 11.5, True, RED_DEEP)
    D2.rect(sl, TX, 0.96, TW, 0.018, fill=RED)


def p4(sl):
    total = sum(c for _, _, _, _, items in STAGES for _, c in items)
    n_main = sum(len(items) for _, _, _, _, items in STAGES)
    page_head_p4(sl, '分项指标二：数据资源',
                 '数据资源建设的核心要义，是推动部门业务数据向可治理、可供给、可赋能的数据资产转化')
    # 高层总结：通栏浅粉底 + 左侧红条，放在最上层
    sy, sh_ = 1.02, 0.54
    D2.rect(sl, TX, sy, TW, sh_, fill=PINK_LT, line=BORDER, lw=0.75)
    D2.rect(sl, TX, sy, 0.055, sh_, fill=RED)
    D2.text(sl, TX + 0.22, sy + 0.07, TW - 0.44, sh_ - 0.12,
            f'数据资源是本项目建设成效的核心载体，也是指标体系中权重最高的分项。'
            f'以 {n_main} 条主线、{total} 项任务为总体框架，将分散于各部门、各层级的数据资源，'
            '沿编目归集、建库成资产、治理提质、供给流通、赋能保障五个环节系统推进，'
            '最终形成由五大基础库、五大主题库与专题库构成的数据资产体系，'
            '推动数据资源由汇聚向赋能跃升，为全省数字政府场景应用与决策支撑提供统一源头供给。',
            9, False, INK, spacing=1.30)

    # ── 五段价值链
    gap = 0.12
    cw = (TW - 4 * gap) / 5
    y, h = 1.66, 3.30
    for i, (no, name, tagline, accent, items) in enumerate(STAGES):
        x = TX + i * (cw + gap)
        subtotal = sum(c for _, c in items)
        D2.rect(sl, x, y, cw, h, fill=WHITE, line=BORDER, lw=0.9)
        # 卡头
        D2.rect(sl, x, y, cw, 0.46, fill=accent)
        D2.text(sl, x + 0.14, y, 0.40, 0.46, no, 13, True,
                RGBColor(0xF3, 0xD6, 0xD8), anchor=MSO_ANCHOR.MIDDLE)
        D2.text(sl, x + 0.56, y, cw - 0.70, 0.46, name, 11.5, True, WHITE,
                anchor=MSO_ANCHOR.MIDDLE)
        # 定位语
        D2.text(sl, x + 0.14, y + 0.54, cw - 0.28, 0.22, tagline, 8, False, LGRAY)
        # 小计
        D2.text(sl, x + 0.14, y + 0.80, 0.80, 0.50, str(subtotal), 26, True, RED,
                spacing=0.94)
        D2.text(sl, x + 0.92, y + 0.94, cw - 1.06, 0.36, '项任务', 8.5, False, GRAY)
        D2.rect(sl, x + 0.14, y + 1.38, cw - 0.28, 0.010, fill=BORDER)
        # 主线清单
        ry = y + 1.50
        for mname, mc in items:
            D2.text(sl, x + 0.14, ry, cw - 0.62, 0.26, mname, 8.5, False, INK,
                    anchor=MSO_ANCHOR.MIDDLE)
            D2.rect(sl, x + cw - 0.46, ry + 0.045, 0.32, 0.17, fill=PINK_MD,
                    shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.4)
            D2.text(sl, x + cw - 0.46, ry + 0.050, 0.32, 0.16, str(mc), 7, True,
                    RED_DEEP, PP_ALIGN.CENTER)
            ry += 0.30
        # 段间箭头
        if i < 4:
            ax = x + cw + gap / 2
            D2.rect(sl, ax - 0.065, y + h / 2 - 0.065, 0.13, 0.13, fill=PINK_DP,
                    shape=MSO_SHAPE.ISOSCELES_TRIANGLE).rotation = 90

    # ── 核心资产
    ay = 5.14
    ah = D2.BODY_BOT - ay
    D2.rect(sl, TX, ay, 1.02, ah, fill=PINK_MD)
    D2.text(sl, TX, ay, 1.02, ah, '核心\n资产', 10.5, True, RED_DEEP, PP_ALIGN.CENTER,
            MSO_ANCHOR.MIDDLE, spacing=1.30)
    agap = 0.12
    acw = (TW - 1.02 - 0.10 - 2 * agap) / 3
    for i, (name, cnt, detail, note) in enumerate(ASSETS):
        x = TX + 1.12 + i * (acw + agap)
        D2.rect(sl, x, ay, acw, ah, fill=WHITE, line=BORDER, lw=0.9)
        D2.rect(sl, x, ay, 0.045, ah, fill=RED)
        D2.text(sl, x + 0.16, ay + 0.10, 1.40, 0.26, name, 10.5, True, RED_DEEP)
        D2.text(sl, x + 1.30, ay + 0.08, acw - 1.46, 0.28, f'{cnt} 个', 12, True, RED,
                PP_ALIGN.RIGHT)
        D2.text(sl, x + 0.16, ay + 0.42, acw - 0.32, 0.62, detail, 8.5, False, INK,
                spacing=1.24)
        if note:
            D2.text(sl, x + 0.16, ay + ah - 0.30, acw - 0.32, 0.22, note, 7.5, False, LGRAY)


def build(out):
    prs = Presentation()
    prs.slide_width = Emu(int(D2.PW * 914400))
    prs.slide_height = Emu(int(D2.PH * 914400))
    p4(prs.slides.add_slide(prs.slide_layouts[6]))
    prs.save(out)


if __name__ == '__main__':
    build(sys.argv[1])
    print('  已写出 →', sys.argv[1])
