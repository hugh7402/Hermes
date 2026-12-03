#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P3 分项指标一：平台建设（单页重做版）

按用户 2026-12-02 意见：
  · 顶部加副标题 + 高度总结段（与 P4 同一套三层结构：副标题给判断 → 总结段讲逻辑 → 主体给证据）
  · 采纳用户在 P3 上的四处修改：
      1) 引文框加第二行「同时满足平台对应的数据资源建设成效指标达成」，其中「同时」红色
      2) 验收类别图例移到右下角
      3) 底部「建成节拍」改称「计划」
      4) 第 41 项由「定开」改为「网络和数据安全中心定开」
  · 56 项仍按验收类别标记：第一类·平台自主 55 项、第二类·依赖外部 1 项
"""
import sys

sys.path.insert(0, '/opt/data/scripts')

import build_kpi_deck2 as D2
from openpyxl import load_workbook
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches

WHITE, RED, RED_DEEP, RED_MID = D2.WHITE, D2.RED, D2.RED_DEEP, D2.RED_MID
PINK_LT, PINK_MD, PINK_DP = D2.PINK_LT, D2.PINK_MD, D2.PINK_DP
BORDER, INK, GRAY, LGRAY = D2.BORDER, D2.INK, D2.GRAY, D2.LGRAY
TX, TW = D2.TX, D2.TW
BODY_BOT = D2.BODY_BOT

RENAME = {'定开': '网络和数据安全中心定开'}   # 用户在 P3 上的改名


def load_pairs(path):
    wb = load_workbook(path, data_only=True)
    wp = wb['目标成效详细指标-平台建设']
    pairs, seen = [], set()
    cur_sys, cur_cls = None, None
    for r in range(3, wp.max_row + 1):
        a = wp.cell(r, 2).value
        b = wp.cell(r, 3).value
        f = wp.cell(r, 6).value
        a = str(a).replace('\n', '').strip() if a else ''
        b = str(b).replace('\n', '').strip() if b else ''
        fs = str(f) if f else ''
        if '第一类' in fs:
            cur_cls = '一类'
        elif '第二类' in fs:
            cur_cls = '二类'
        if a:
            cur_sys = a
            if cur_cls is None:
                cur_cls = '一类'
        if a or b:
            disp = b if (b and b not in ('/', cur_sys)) else cur_sys
            if disp and disp not in seen:
                seen.add(disp)
                pairs.append((RENAME.get(disp, disp), cur_cls or '一类'))
    return pairs


def head(sl, title, subtitle):
    """标题 + 副标题 + 通栏红线（红线降到 0.96 给副标题腾位）"""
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


def p3(sl, pairs):
    n1 = sum(1 for _, c in pairs if c == '一类')
    n2 = sum(1 for _, c in pairs if c == '二类')
    head(sl, '分项指标一：平台建设',
         '平台建设是项目全局成效的实体支撑，其建成程度直接决定数据资源与场景应用成效的实现边界')

    # ① 高层总结（最上层）
    sy, sh_ = 1.02, 0.58
    D2.rect(sl, TX, sy, TW, sh_, fill=PINK_LT, line=BORDER, lw=0.75)
    D2.rect(sl, TX, sy, 0.055, sh_, fill=RED)
    D2.text(sl, TX + 0.22, sy + 0.06, TW - 0.44, sh_ - 0.10,
            f'平台建设是四川省一体化数据资源管理系统全局成效的实体支撑，也是数据资源管理与场景'
            f'赋能的先决条件。{len(pairs)} 项系统建设指标统一遵循"完成初设及招标文件要求的全部'
            '功能开发、对接、测试与安全测评，具备上线运行条件"的验收基准：'
            f'{n1} 项列为第一类·平台自主，功能建成即予验收、不作分期安排；'
            f'仅国省数据登记平台协同服务 {n2} 项因依托国家平台，列为第二类·依赖外部。'
            '验收坚持功能实现与成效达成双向校验，同步核验平台对应的数据资源建设成效指标，'
            '从制度上防止重建设、轻应用。',
            8.5, False, INK, spacing=1.28)

    # ② 统一验收标准引文框（两行，采纳用户改法）
    y, h = 1.66, 0.52
    D2.rect(sl, TX, y, TW, h, fill=WHITE, line=BORDER, lw=0.9)
    D2.rect(sl, TX, y, 0.055, h, fill=RED)
    D2.text(sl, TX + 0.20, y, 1.16, h, '统一验收标准', 9.5, True, RED_DEEP,
            anchor=MSO_ANCHOR.MIDDLE)
    D2.text(sl, TX + 1.44, y + 0.06, TW - 1.64, 0.22,
            '完成初设、招标文件要求的所有功能的开发、对接、测试及安全测评，具备上线运行条件。',
            10, False, INK)
    tb = sl.shapes.add_textbox(Inches(TX + 1.44), Inches(y + 0.28),
                               Inches(TW - 1.64), Inches(0.22))
    tf = tb.text_frame
    tf.word_wrap = False
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = 0; tf.margin_bottom = 0
    pp = tf.paragraphs[0]
    r1 = pp.add_run(); r1.text = '同时'
    D2.cnfont(r1, 10, True, RED)
    r2 = pp.add_run(); r2.text = '满足平台对应的数据资源建设成效指标达成'
    D2.cnfont(r2, 10, False, INK)

    # ③ 56 项网格 7×8
    gy = 2.28
    cols = 7
    rows = -(-len(pairs) // cols)
    pitch = (6.22 - gy) / rows
    chh = min(0.32, pitch - 0.09)
    cw = (TW - (cols - 1) * 0.05) / cols
    for i, (s, cls) in enumerate(pairs):
        c, r = i % cols, i // cols
        x = TX + c * (cw + 0.05)
        yy = gy + r * pitch
        two = (cls == '二类')
        D2.rect(sl, x, yy, cw, chh, fill=PINK_MD if two else WHITE,
                line=RED if two else PINK_MD, lw=1.0 if two else 0.6)
        D2.rect(sl, x, yy, 0.028, chh, fill=RED if two else PINK_DP)
        D2.text(sl, x + 0.07, yy, 0.22, chh, f'{i+1:02d}', 6, False,
                RED_DEEP if two else LGRAY, anchor=MSO_ANCHOR.MIDDLE)
        tw_ = cw - 0.30
        fsc = 6.4
        for cand in (7.5, 7.2, 7.0, 6.8, 6.6, 6.4):
            if len(s) * cand / 72 <= tw_:
                fsc = cand
                break
        D2.text(sl, x + 0.28, yy, tw_, chh, s, fsc, two,
                RED_DEEP if two else INK, anchor=MSO_ANCHOR.MIDDLE)

    # ④ 底部：计划（左）+ 验收类别图例（右）
    y, h = 6.34, 0.62
    D2.rect(sl, TX, y, 0.74, h, fill=PINK_MD)
    D2.text(sl, TX, y, 0.74, h, '计划', 9.5, True, RED_DEEP, PP_ALIGN.CENTER,
            MSO_ANCHOR.MIDDLE)
    segs = [('2026 年 12 月底', '主体平台建成，具备上线运行条件'),
            ('2027 年 2 月底', '全部建成，完成系统初验'),
            ('2027 年 5 月底', '完成系统终验')]
    legend_w = 3.34
    avail = TW - 0.74 - 2 * 0.07 - legend_w - 0.10
    sw = avail / 3
    for i, (t1, t2) in enumerate(segs):
        x = TX + 0.74 + 0.07 + i * (sw + 0.07)
        D2.rect(sl, x, y, sw, h, fill=WHITE, line=BORDER, lw=0.7)
        D2.text(sl, x + 0.12, y + 0.09, sw - 0.24, 0.22, t1, 9, True, RED_DEEP)
        D2.text(sl, x + 0.12, y + 0.32, sw - 0.24, 0.20, t2, 7.8, False, GRAY)
    lx = TX + TW - legend_w
    D2.rect(sl, lx, y, legend_w, h, fill=WHITE, line=BORDER, lw=0.8)
    D2.rect(sl, lx + 0.12, y + 0.11, 0.016, 0.40, fill=PINK_DP)
    D2.text(sl, lx + 0.22, y + 0.06, legend_w - 0.32, 0.22,
            f'第一类·平台自主 {n1} 项', 8, True, RED_DEEP)
    D2.rect(sl, lx + 0.12, y + 0.33, 0.10, 0.16, fill=PINK_MD, line=RED, lw=0.8)
    D2.text(sl, lx + 0.26, y + 0.31, legend_w - 0.36, 0.24,
            f'第二类·依赖外部 {n2} 项（国省数据登记平台协同服务，依赖国家平台）', 7.2,
            True, RED, spacing=1.10)


def build(src, out):
    pairs = load_pairs(src)
    prs = Presentation()
    prs.slide_width = Emu(int(D2.PW * 914400))
    prs.slide_height = Emu(int(D2.PH * 914400))
    p3(prs.slides.add_slide(prs.slide_layouts[6]), pairs)
    prs.save(out)
    return sum(1 for _, c in pairs if c == '一类'), sum(1 for _, c in pairs if c == '二类')


if __name__ == '__main__':
    a, b = build(sys.argv[1], sys.argv[2])
    print(f'  第一类 {a} 项 · 第二类 {b} 项')
    print('  已写出 →', sys.argv[2])
