#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P4 数据资源 —— 三个以「16 条主线」为主体的版式示例（供用户挑选）

用户 2026-12-02 意见：主体必须是 16 条主线本身，不按阶段讲；内容多可拆多页。

方案一：16 行主线清单（1 页）——每条主线一行，任务数 + 任务名全列，信息最全
方案二：4×4 主线卡片矩阵（1 页）——每条主线一张卡，任务名在卡内换行，视觉最整齐
方案三：拆三页（3 页）——建数据 5 条 / 治与供 6 条 / 用与保 5 条，每页有空间写明细
共 5 页，页头、导语、配色完全一致，只比较主体版式。
"""
import sys

sys.path.insert(0, '/opt/data/scripts')

import build_kpi_deck2 as D2
from openpyxl import load_workbook
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

WHITE, RED, RED_DEEP, RED_MID = D2.WHITE, D2.RED, D2.RED_DEEP, D2.RED_MID
PINK_LT, PINK_MD, PINK_DP = D2.PINK_LT, D2.PINK_MD, D2.PINK_DP
BORDER, INK, GRAY, LGRAY = D2.BORDER, D2.INK, D2.GRAY, D2.LGRAY
TX, TW = D2.TX, D2.TW

SHORT = {'公共数据（数据要素市场化）': '公共数据（要素市场化）'}


def load_lines(path):
    """按源表顺序取 主线 → 任务名列表"""
    wb = load_workbook(path, data_only=True)
    wo = wb['目标成效详细指标-数据运营']
    out, cur = [], None
    for r in range(4, wo.max_row + 1):
        a = wo.cell(r, 2).value
        t = wo.cell(r, 3).value
        if a and str(a).strip():
            nm = SHORT.get(str(a).replace('\n', '').strip(), str(a).replace('\n', '').strip())
            if all(x[0] != nm for x in out):
                out.append((nm, []))
        if t and str(t).strip() and out:
            task = str(t).replace('\n', '').strip()
            if task not in out[-1][1]:
                out[-1][1].append(task)
    return out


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


def lead(sl, text, h=0.50):
    D2.rect(sl, TX, 1.02, TW, h, fill=PINK_LT, line=BORDER, lw=0.75)
    D2.rect(sl, TX, 1.02, 0.055, h, fill=RED)
    D2.text(sl, TX + 0.22, 1.02 + 0.07, TW - 0.44, h - 0.12, text, 8.5, False, INK,
            spacing=1.28)


LEAD_TXT = ('数据资源分项以 16 条主线、60 项任务组织实施，覆盖数据编目、数据归集、基础库、'
            '主题库、专题库、一数一源一标准、数据质量、数据共享、数据回流、数据开放、数据供需、'
            '公共数据、安全保障、重点应用场景、高效办成一件事、标准规范全链条，'
            '是五个分项中体量最大、协同面最广的一项。')


# ══════════ 方案一：16 行主线清单 ══════════
def s1(sl, lines):
    head(sl, '分项指标二：数据资源（方案一 · 16 行主线清单）',
         '16 条主线逐条列明任务构成，60 项任务一项不漏')
    lead(sl, LEAD_TXT, 0.46)
    y = 1.60
    LAB_W, CNT_W = 1.84, 0.62
    task_x = TX + LAB_W + CNT_W + 0.10
    task_w = TX + TW - task_x - 0.10
    # 行高按任务名实际长度分配，长行给高一些，避免挤在与别人等高的行里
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


# ══════════ 方案二：4×4 主线卡片矩阵 ══════════
def s2(sl, lines):
    head(sl, '分项指标二：数据资源（方案二 · 4×4 主线矩阵）',
         '16 条主线等权并列，任务构成在卡内展开')
    lead(sl, LEAD_TXT, 0.46)
    gy = 1.60
    cols, gap = 4, 0.12
    cw = (TW - (cols - 1) * gap) / cols
    chh = (7.10 - gy - 3 * 0.10) / 4
    for i, (nm, tasks) in enumerate(lines):
        c, r = i % cols, i // cols
        x = TX + c * (cw + gap)
        y = gy + r * (chh + 0.10)
        D2.rect(sl, x, y, cw, chh, fill=WHITE, line=BORDER, lw=0.9)
        D2.rect(sl, x, y, cw, 0.34, fill=RED if r % 2 == 0 else RED_DEEP)
        D2.text(sl, x + 0.12, y, 0.30, 0.34, f'{i+1:02d}', 8, True,
                RGBColor(0xF3, 0xD6, 0xD8), anchor=MSO_ANCHOR.MIDDLE)
        D2.text(sl, x + 0.44, y, cw - 1.06, 0.34, nm, 9.5, True, WHITE,
                anchor=MSO_ANCHOR.MIDDLE)
        D2.text(sl, x + cw - 0.58, y, 0.46, 0.34, f'{len(tasks)}', 12, True, WHITE,
                PP_ALIGN.RIGHT, MSO_ANCHOR.MIDDLE)
        D2.text(sl, x + 0.12, y + 0.40, cw - 0.24, chh - 0.48,
                '　·　'.join(tasks), 7.5, False, GRAY, spacing=1.26)


# ══════════ 方案三：拆三页 ══════════
GROUPS3 = [
    ('建数据：编目归集建库', '把分散数据汇进来、建成库',
     ['数据编目', '数据归集', '基础库', '主题库', '专题库']),
    ('治与供：治理提质、供给流通', '让数据可信、可用、可流动',
     ['一数一源一标准', '数据质量', '数据共享', '数据回流', '数据开放', '数据供需']),
    ('用与保：赋能保障', '让数据用起来、管得住',
     ['公共数据（要素市场化）', '重点应用场景', '高效办成一件事', '安全保障', '标准规范']),
]


def s3(sl, lines, gi):
    gname, gsub, members = GROUPS3[gi]
    total = sum(len(dict(lines)[m]) for m in members)
    head(sl, f'分项指标二：数据资源（方案三 · 第 {gi+1}/3 页：{gname}）',
         f'{gname} —— {gsub}，共 {len(members)} 条主线、{total} 项任务')
    lead(sl, f'16 条主线按数据价值链条分为三组呈现，本页为「{gname}」组，'
              f'包含 {len(members)} 条主线、{total} 项任务，'
              f'其余两组见后续页面。', 0.42)
    n = len(members)
    cols = 3 if n > 4 else 2
    rows = -(-n // cols)
    gap = 0.13
    cw = (TW - (cols - 1) * gap) / cols
    chh = (7.10 - 1.56 - (rows - 1) * gap) / rows
    for i, m in enumerate(members):
        nm = m
        tasks = dict(lines)[m]
        c, r = i % cols, i // cols
        x = TX + c * (cw + gap)
        y = 1.56 + r * (chh + gap)
        D2.rect(sl, x, y, cw, chh, fill=WHITE, line=BORDER, lw=0.9)
        D2.rect(sl, x, y, cw, 0.44, fill=RED if r % 2 == 0 else RED_DEEP)
        D2.text(sl, x + 0.14, y + 0.06, cw - 1.10, 0.32, nm, 10.5, True, WHITE,
                anchor=MSO_ANCHOR.MIDDLE)
        D2.text(sl, x + cw - 0.92, y + 0.06, 0.78, 0.32, f'{len(tasks)} 项', 10, True,
                RGBColor(0xF3, 0xD6, 0xD8), PP_ALIGN.RIGHT, MSO_ANCHOR.MIDDLE)
        # 任务名做胶囊
        ty = y + 0.54
        per = max(1, int((cw - 0.28) / (8 / 72 * 2.0)))
        buf = ''
        row_items = []
        for t in tasks:
            cand = (buf + '　·　' + t) if buf else t
            if len(cand) > per and buf:
                row_items.append(buf); buf = t
            else:
                buf = cand
        if buf:
            row_items.append(buf)
        for tline in row_items:
            hh = max(0.24, D2.need_h(tline, cw - 0.34, 8.2))
            D2.rect(sl, x + 0.14, ty, cw - 0.28, hh + 0.06, fill=PINK_LT)
            D2.text(sl, x + 0.22, ty + 0.03, cw - 0.44, hh, tline, 8.2, False, INK,
                    spacing=1.16)
            ty += hh + 0.10


def build(src, out):
    lines = load_lines(src)
    prs = Presentation()
    prs.slide_width = Emu(int(D2.PW * 914400))
    prs.slide_height = Emu(int(D2.PH * 914400))
    blank = prs.slide_layouts[6]
    s1(prs.slides.add_slide(blank), lines)
    s2(prs.slides.add_slide(blank), lines)
    for gi in range(3):
        s3(prs.slides.add_slide(blank), lines, gi)
    prs.save(out)
    return lines


if __name__ == '__main__':
    ls = build(sys.argv[1], sys.argv[2])
    print(f'  主线 {len(ls)} 条 · 任务 {sum(len(t) for _, t in ls)} 项')
    for nm, ts in ls:
        print(f'    {nm}: {len(ts)} 项')
    print('  已写出 →', sys.argv[2])
