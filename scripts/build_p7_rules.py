#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P7 评价细则：怎么量（三套评分细则 · 加厚版）

按用户 2026-12-02 意见：
  · 保持三大块形式；
  · 内容过少，按原表「数据治理评级细则 / 标准评分细则 / 安全攻防演练评分细则」三个 sheet 的
    真实结构加厚——六性权重、百分制分值构成、攻防五维度权重与关键阈值；
  · 补副标题与顶部总结，但字数压缩到最短。

数据出处：《成效综合评价指标体系1124》三个细则 sheet（经由知识库全文笔记核对）
  数据治理：六性一级指标权重 15/20/20/15/15/15，二级指标 17 项，A–E 五级
  标准规范：百分制 5 维度 10 评分项，内容质量 44 / 目录结构 20 / 编排规范性 18 / 可操作性 10 / 合规一致性 8
  安全攻防：5 维度 17 项指标权重合计 100，加权 ≥80 分为通过
"""
import sys

sys.path.insert(0, '/opt/data/scripts')

import build_kpi_deck2 as D2
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches

WHITE, RED, RED_DEEP, RED_MID = D2.WHITE, D2.RED, D2.RED_DEEP, D2.RED_MID
PINK_LT, PINK_MD, PINK_DP = D2.PINK_LT, D2.PINK_MD, D2.PINK_DP
BORDER, INK, GRAY, LGRAY = D2.BORDER, D2.INK, D2.GRAY, D2.LGRAY
TX, TW = D2.TX, D2.TW

CARDS = [
    dict(no='01', name='数据治理评级细则', target='对应：数据治理',
         desc='按六性一级指标下设 17 项二级指标逐级加权，定量与定性评分结合，最终形成 A–E 五级数据质量评级。',
         sec1=('六性一级指标权重（合计 100%）',
               [('数据规范性', '15%'), ('数据完整性', '20%'), ('数据准确性', '20%'),
                ('数据一致性', '15%'), ('数据及时性', '15%'), ('数据可用性', '15%')]),
         sec2=('评分方式',
               ['定量：X=（1−B/A）×100，B 为不符合条数、A 为总条数',
                '定性：结果正确记 100 分，结果错误记 0 分',
                '一级得分 = Σ（二级得分 × 二级权重）']),
         concl='S＞85 为A｜80＜S≤85 为B｜75＜S≤80 为C｜60＜S≤75 为D｜S≤60 为E'),
    dict(no='02', name='标准评分细则', target='对应：标准规范',
         desc='百分制逐项扣分，五个质量维度共 10 个评分项，各项扣分以扣完该项分值为止、不倒扣。',
         sec1=('五维度分值构成（满分 100）',
               [('内容质量', '44 分'), ('目录结构', '20 分'), ('编排规范性', '18 分'),
                ('可操作性', '10 分'), ('合规一致性', '8 分')]),
         sec2=('评分项构成（10 项）',
               ['内容质量：要素完整性 12、结构合理性 12',
                '内容质量：业务逻辑准确性 10、技术路线 10',
                '目录结构：一级完整性 12、二级细化程度 8',
                '编排规范性：文本格式 8、术语与附录 10',
                '可操作性 10 分、合规一致性 8 分']),
         concl='≥90 通过｜80–89 修改后通过｜70–79 重点修改后复审｜＜70 退回重编'),
    dict(no='03', name='安全攻防演练评分细则', target='对应：数据安全',
         desc='五个维度、17 项量化指标带权重，以实战攻防演练结果检验安全能力，不看方案看实效。',
         sec1=('五维度权重（合计 100%）',
               [('防守检验成效', '32%'), ('整改闭环成效', '24%'), ('攻击发现度', '23%'),
                ('能力沉淀成效', '14%'), ('流程覆盖率', '7%')]),
         sec2=('关键量化阈值',
               ['攻击拦截率 ≥80%，MTTD ≤2h，MTTR ≤4h',
                '核心标的守住率 ≥80%，溯源成功率 ≥60%',
                '高危漏洞整改率 100%（演练结束 30 日内）',
                '漏洞现场复现成功率 100%，杜绝纸面漏洞']),
         concl='加权合计 ≥80 分视为攻防演练通过'),
]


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
    r1 = pp.add_run(); r1.text = '评价细则-'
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


def p7(sl):
    head(sl, '怎么量：三套评分细则',
         '三套细则覆盖三类指标，评分留痕、结论可复核')

    # 顶部文字总结：一段话（用户 2026-12-02 要求成段，不用项目符号）
    sy, sh_ = 1.02, 0.58
    D2.rect(sl, TX, sy, TW, sh_, fill=PINK_LT, line=BORDER, lw=0.75)
    D2.rect(sl, TX, sy, 0.055, sh_, fill=RED)
    D2.text(sl, TX + 0.22, sy + 0.07, TW - 0.44, sh_ - 0.13,
            '三套评分细则分别对应数据治理、标准规范、数据安全三类指标，共同作用是把“达标与否”'
            '从定性判断转化为可计算的分值，评价过程留痕、结果可追溯，避免验收靠印象、凭感觉。'
            '其中数据治理按六性加权评定五级、标准规范按百分制扣分、安全攻防演练按维度加权计分，'
            '各自的评分构成、评分方式与结论判定一并明确，做到量什么、怎么算、多少分算过一目了然。'
            '运维期成效指标已并入运维分项考核，不再单设细则。',
            8.5, False, INK, anchor=MSO_ANCHOR.MIDDLE, spacing=1.26)

    cw = (TW - 2 * 0.14) / 3
    y = 1.72
    ch = 7.10 - y
    for i, c in enumerate(CARDS):
        x = TX + i * (cw + 0.14)
        D2.rect(sl, x, y, cw, ch, fill=WHITE, line=BORDER, lw=1.0)
        D2.rect(sl, x, y, cw, 0.048, fill=[RED, RED_MID, RED_DEEP][i])
        # 卡头
        D2.text(sl, x + 0.20, y + 0.13, 0.58, 0.40, c['no'], 19, True, PINK_DP, spacing=0.94)
        D2.text(sl, x + 0.80, y + 0.14, cw - 1.00, 0.26, c['name'], 11.5, True, INK)
        D2.text(sl, x + 0.80, y + 0.42, cw - 1.00, 0.20, c['target'], 8, False, LGRAY)
        D2.rect(sl, x + 0.20, y + 0.68, cw - 0.40, 0.010, fill=BORDER)
        # 定位语
        dh = D2.need_h(c['desc'], cw - 0.40, 8.2)
        D2.text(sl, x + 0.20, y + 0.76, cw - 0.40, dh + 0.04, c['desc'], 8.2, False, GRAY,
                spacing=1.22)
        cy = y + 0.76 + dh + 0.12
        # 第一段：评分构成
        for si, key in enumerate(('sec1', 'sec2')):
            title, rows = c[key]
            D2.text(sl, x + 0.20, cy, cw - 0.40, 0.20, title, 8, True, RED_DEEP)
            cy += 0.24
            for row in rows:
                lbl, val = (row if isinstance(row, tuple) else (row, ''))
                D2.rect(sl, x + 0.20, cy + 0.055, 0.045, 0.045, fill=RED_MID,
                        shape=MSO_SHAPE.OVAL)
                if val:
                    D2.text(sl, x + 0.32, cy, cw - 1.24, 0.24, lbl, 8.2, False, INK,
                            anchor=MSO_ANCHOR.MIDDLE)
                    D2.text(sl, x + cw - 0.92, cy, 0.72, 0.24, val, 9.5, True, RED,
                            PP_ALIGN.RIGHT, MSO_ANCHOR.MIDDLE)
                    cy += 0.26
                else:
                    hh = max(0.24, D2.need_h(lbl, cw - 0.64, 8.2))
                    D2.text(sl, x + 0.32, cy, cw - 0.52, hh, lbl, 8.2, False, INK,
                            spacing=1.18)
                    cy += hh + 0.08
            cy += 0.06
        # 结论线
        chh = max(0.24, D2.need_h(c['concl'], cw - 0.40, 8.2))
        cy_c = y + ch - 0.12 - chh
        D2.text(sl, x + 0.20, cy_c - 0.21, cw - 0.40, 0.20, '结论判定', 8, True, RED_DEEP)
        D2.rect(sl, x + 0.20, cy_c - 0.27, cw - 0.40, 0.010, fill=BORDER)
        D2.text(sl, x + 0.20, cy_c, cw - 0.40, chh, c['concl'], 8.2, True, GRAY, spacing=1.18)


def build(out):
    prs = Presentation()
    prs.slide_width = Emu(int(D2.PW * 914400))
    prs.slide_height = Emu(int(D2.PH * 914400))
    p7(prs.slides.add_slide(prs.slide_layouts[6]))
    prs.save(out)


if __name__ == '__main__':
    build(sys.argv[1])
    print('  已写出 →', sys.argv[1])
