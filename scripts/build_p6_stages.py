#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P11 项目建设成效指标 —— 建设节点 + 成效指标 双线，按 12月底 / 2月底 / 5月底 展示

用户给定的逻辑（2026-12-01 原话）：
  12月：①完成主体平台建设（满足初设、招标文件要求的所有功能的开发、对接、测试及安全测评，
        具备上线运行条件）②满足 12 月成效指标
  2月 ：①完成所有平台建设（主体＋非主体）②完成初验 ③满足 2 月成效指标
  5月 ：①完成所有平台终验 ②满足 5 月成效指标

数据来源：
  · 平台建设口径与验收措辞 ——《建设内容-20261201-1556.xlsx》sheet「10.8」F 列分类 +
    《成效综合评价指标体系1124.xlsx》sheet「目标成效详细指标-平台建设」评价与验收标准原文
      主体平台建设 20 项 / 非主体平台建设 29 项 / 数据资源建设 34 项
      验收措辞原文：「完成初设、招标文件要求的所有功能的开发、对接、测试及安全测评，具备上线运行条件」
  · 三阶段成效目标 ——《成效综合评价指标体系1124.xlsx》sheet「目标成效详细指标-数据运营」E/F/G 三列

用法: python3 build_p11_kpi2.py <输出pptx>
"""
import math
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

PW, PH = 13.333, 7.5
TX, TW = 0.62, 12.09
TY = 1.80

RED = RGBColor(0xC0, 0x00, 0x00)
RED_DEEP = RGBColor(0xA3, 0x00, 0x00)
RED_MID = RGBColor(0xE4, 0xC2, 0xC5)
HEAD_BG = RGBColor(0xF2, 0xD0, 0xD3)
GRP_BG = RGBColor(0xFD, 0xF2, 0xF3)
BUILD_BG = RGBColor(0xFB, 0xE9, 0xEA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK = RGBColor(0x33, 0x33, 0x33)
GRAY = RGBColor(0x59, 0x59, 0x59)
LGRAY = RGBColor(0x8C, 0x8C, 0x8C)
FRAME = RGBColor(0xD9, 0xD9, 0xD9)
FONT = '微软雅黑'

COL = [('建设节点 / 成效维度', 1.60), ('12月底 · 年底目标', (12.09-1.60)/3),
       ('2月底 · 初步验收', (12.09-1.60)/3), ('5月底 · 竣工验收', (12.09-1.60)/3)]
CW = [w for _, w in COL]
assert abs(sum(CW) - TW) < 1e-6, sum(CW)
NCOL = len(COL)

FS_HEAD = 10.5
FS_DIM = 10.5
FS_BODY = 8.4
FS_LABEL = 8.4
LINE_K = 1.22
PAD_V = 0.15
HEAD_H = 0.48

# ── 行定义：(维度名, [三列内容])  内容为 str 或 [(标签, 文本), ...] ──────────
ROWS = [
    ('平台建设与验收', [
        [('建设', '主体平台建设 20 项全部完成，满足初设、招标文件要求的所有功能的开发、对接、测试及安全测评，具备上线运行条件'),
         ('成效', '达成 12 月底成效指标，见下方各维度')],
        [('建设', '非主体平台建设 29 项全部完成，平台建设合计 49 项全部建成，具备上线运行条件'),
         ('验收', '完成初步验收')],
        [('建设', '全部平台稳定运行'),
         ('验收', '完成竣工验收（终验）')],
    ]),
    ('标准规范', [
        '完成数据编目、归集、治理、共享、开放、授权运营、安全管理等全生命周期 7 类技术规范',
        '编制政务数据目录指南、数据质量提升指南、一数一源工作指引 3 套标准规范',
        '7 类技术规范、3 套标准规范完成初步意见征询、推广试用',
    ]),
    ('数据汇聚', [
        '省直部门编目≥7000 类、目录质检达成率≥60%；市州目录 100% 级联；'
        '国家及外省市数据 100% 归集；29 个“高效办成一件事”归集覆盖率 100%',
        '编目≥7500 类、质检达成率≥70%；基础库、主题库、专题库编目率 60%；'
        '国家回流满足率 40%、市州回流满足率 80%',
        '编目≥8000 类、质检达成率≥80%；三类库编目率 100%；回流满足率 60%、90%；'
        '开放目录突破 8000、覆盖部门 40 个以上',
    ]),
    ('数据治理', [
        '完成 500 项“一数一源”数据元标准编制发布；基础库质量达标率 80%、更新率 90%、综合评级≥B 级',
        '累计完成 800 项数据元标准；归集数据质量规则覆盖率 100%；达标率 85%、更新率 95%、≥B 级',
        '累计完成 1200 项数据元标准；达标率 92%、更新率 99%、综合质量评级达到 A 级',
    ]),
    ('应用赋能', [
        '支撑 29 个“高效办成一件事”，资源供给满足率≥80%、数据质量合格率≥85%；'
        '数据驾驶舱覆盖 3 个专题、3 条产业链；可向重庆提供数据资源 150 个',
        '供给满足率≥85%、质量合格率≥90%；驾驶舱覆盖 6 个专题、5 条产业链；'
        '可向重庆提供 180 个；支撑市州应用场景不少于 30 个',
        '供给满足率≥90%、质量合格率≥98%；驾驶舱 6 个专题、7 条产业链；'
        '可向重庆提供 200 个；支撑市州场景 50 个；平均减环节≥62%、减材料≥55%',
    ]),
    ('数据安全', [
        '输出监督检查实施方案，制定《数据安全事件应急支撑预案》，按 7×24 小时开展安全监测；'
        '网络和数据安全考核评价指标报中心审定',
        '已编目数据分类分级率 100%；个人及敏感信息字段加密保护率 100%；'
        '安全监测软硬件资产覆盖率 100%；中高危风险一周内加固率 100%；事件处置闭环率 100%',
        '上述指标保持 100%；对外服务接口调用审计覆盖率 100%；'
        '完成红蓝对抗攻防演练，覆盖管理和技术两个层面；通过商用密码应用安全性评估（密评）',
    ]),
]

PERF_TITLE = '性能要求（第一类 · 平台自主，平台建成即验收，各阶段均须达标）'
PERF_BODY = ('增删改业务 P95≤3 秒、P99≤5 秒　｜　前端点击/选中反馈≤1 秒　｜　活跃并发用户≥200　｜　'
             '查询类接口吞吐≥150 TPS　｜　简单查询 P95≤2 秒、复杂统计查询 P95≤8 秒　｜　'
             '系统可用性≥99.9%　｜　单库支持≥1000 万条记录、具备十亿级扩展能力　｜　'
             '全量采集效率≥6000 条/s、增量≥1200 条/s')
NOTE = ('平台建设口径：主体平台建设 20 项、非主体平台建设 29 项、数据资源建设 34 项，'
        '明细见《建设内容及分工》。成效指标取自《建设成效综合评价指标体系》三阶段目标值。')


def cnfont(run, size, bold=False, color=DARK, name=FONT):
    run.font.size = Pt(size); run.font.bold = bold
    run.font.color.rgb = color; run.font.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {}); rPr.append(el)
        el.set('typeface', name)


def cpl(width_in, size_pt):
    return max(1, int(width_in / (size_pt / 72.0)))


def need_h(text, width_in, size_pt, pad=None, k=None):
    pad = PAD_V if pad is None else pad
    k = LINE_K if k is None else k
    return math.ceil(len(text) / cpl(width_in, size_pt)) * size_pt * k / 72 + pad


def cell_h(val, width_in):
    """单格所需高度：支持 str 或 [(标签, 文本), ...]"""
    if isinstance(val, str):
        return need_h(val, width_in, FS_BODY)
    h = PAD_V * 0.6
    for _lab, txt in val:
        h += math.ceil(len(txt) / cpl(width_in - 0.34, FS_BODY)) * FS_BODY * LINE_K / 72 + 0.06
    return h


def set_borders(cell, edges, color=RED_MID, width=6350):
    tcPr = cell._tc.get_or_add_tcPr()
    for e in ['L', 'R', 'T', 'B']:
        for old in tcPr.findall(qn(f'a:ln{e}')):
            tcPr.remove(old)
    for i, e in enumerate(['L', 'R', 'T', 'B']):
        ln = tcPr.makeelement(qn(f'a:ln{e}'),
                              {'w': str(width if e in edges else 0),
                               'cap': 'flat', 'cmnd': 'sng', 'algn': 'ctr'})
        if e in edges:
            f = ln.makeelement(qn('a:solidFill'), {})
            f.append(ln.makeelement(qn('a:srgbClr'), {'val': f'{color}'}))
            ln.append(f)
        else:
            ln.append(ln.makeelement(qn('a:noFill'), {}))
        tcPr.insert(i, ln)


def write_cell(cell, val, width_in):
    cell.text_frame.word_wrap = True
    if isinstance(val, str):
        p = cell.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
        r = p.add_run(); r.text = val
        cnfont(r, FS_BODY, False, DARK)
        return
    first = True
    for lab, txt in val:
        p = cell.text_frame.paragraphs[0] if first else cell.text_frame.add_paragraph()
        first = False
        p.alignment = PP_ALIGN.LEFT
        if not isinstance(val, str) and len(val) > 1:
            p.space_after = Pt(3)
        r1 = p.add_run(); r1.text = lab + '　'
        cnfont(r1, FS_LABEL, True, RED_DEEP)
        r2 = p.add_run(); r2.text = txt
        cnfont(r2, FS_BODY, False, DARK)


def p6(sl):
    """供母版调用：往给定 slide 上画这一页"""
    _draw(sl)


def build(out):
    prs = Presentation()
    prs.slide_width = Emu(int(PW * 914400))
    prs.slide_height = Emu(int(PH * 914400))
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    _draw(sl)
    prs.save(out)
    return 0, 0, 0, []


def _draw(sl):
    # 右下同心圆弧水印
    for r_ in (1.45, 1.05, 0.68):
        arc = sl.shapes.add_shape(MSO_SHAPE.OVAL, Inches(12.05 - r_), Inches(7.32 - r_),
                                  Inches(r_ * 2), Inches(r_ * 2))
        arc.fill.background()
        arc.line.color.rgb = RGBColor(0xF4, 0xF4, 0xF4); arc.line.width = Pt(1.1)
        arc.shadow.inherit = False

    tb = sl.shapes.add_textbox(Inches(TX), Inches(0.24), Inches(10.4), Inches(0.44))
    tbf = tb.text_frame; tbf.word_wrap = False
    tbf.margin_left = 0; tbf.margin_right = 0
    tbf.margin_top = 0; tbf.margin_bottom = 0
    tbf.vertical_anchor = MSO_ANCHOR.MIDDLE
    pp = tbf.paragraphs[0]; pp.alignment = PP_ALIGN.LEFT
    r1 = pp.add_run(); r1.text = '成效指标体系-'
    cnfont(r1, 20, True, LGRAY)
    r2 = pp.add_run(); r2.text = '三个评价阶段成效目标'
    cnfont(r2, 20, True, RGBColor(0x1A, 0x1A, 0x1A))

    sb = sl.shapes.add_textbox(Inches(TX + 0.02), Inches(0.68), Inches(TW - 1.50), Inches(0.24))
    sr = sb.text_frame.paragraphs[0].add_run()
    sr.text = '三阶段以时间为轴、成效为尺，每一阶段都有可核验的量化目标，逐级抬升、环环相扣'
    cnfont(sr, 11.5, True, RED_DEEP)

    bar = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(TX), Inches(0.96),
                              Inches(TW), Inches(0.018))
    bar.fill.solid(); bar.fill.fore_color.rgb = RED
    bar.line.fill.background(); bar.shadow.inherit = False

    try:
        sl.shapes.add_picture('/opt/data/.tmp_ppt/unicom_logo_big.png',
                              Inches(TX + TW - 1.30), Inches(0.26),
                              width=Inches(1.30), height=Inches(1.30 * 255 / 795))
    except Exception:
        pass

    # 顶部总结段
    sy, shh = 1.02, 0.68
    band = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(TX), Inches(sy),
                               Inches(TW), Inches(shh))
    band.fill.solid(); band.fill.fore_color.rgb = GRP_BG
    band.line.color.rgb = RED_MID; band.line.width = Pt(0.75)
    band.shadow.inherit = False
    acc = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(TX), Inches(sy),
                              Inches(0.055), Inches(shh))
    acc.fill.solid(); acc.fill.fore_color.rgb = RED
    acc.line.fill.background(); acc.shadow.inherit = False
    stb = sl.shapes.add_textbox(Inches(TX + 0.22), Inches(sy + 0.07),
                                Inches(TW - 0.44), Inches(shh - 0.09))
    stf = stb.text_frame; stf.word_wrap = True
    stf.margin_left = 0; stf.margin_right = 0
    stf.margin_top = 0; stf.margin_bottom = 0
    stp = stf.paragraphs[0]; stp.line_spacing = 1.28
    sr2 = stp.add_run()
    sr2.text = ('三个评价阶段共同构成项目建设的时间坐标，也构成成效的递进标尺。2026 年 12 月底以主体平台'
                '建成并达成年底成效为标志，2027 年 2 月底以全部平台建成、完成初步验收为标志，2027 年 5 月底'
                '以完成竣工验收为标志，每一个节点既是建设的里程碑，也是成效的检查点。六个维度的量化目标'
                '随之逐级抬升：省直部门数据编目由 ≥7000 类提升至 ≥8000 类，一数一源数据元标准由 500 项'
                '累计至 1200 项，基础库数据质量达标率由 80% 提升至 92%、综合质量评级由 B 级提升至 A 级，'
                '三类库编目率最终达到 100%。性能要求贯穿三个阶段始终达标，是平台建成即验收、'
                '也是成效能否真正兑现的硬约束。')
    cnfont(sr2, 8.5, False, RGBColor(0x1A, 0x1A, 0x1A))

    nrow = len(ROWS) + 1
    heights = [HEAD_H]
    for _name, cells in ROWS:
        heights.append(max(cell_h(t, CW[i + 1] - 0.30) for i, t in enumerate(cells)))

    gt = sl.shapes.add_table(nrow, NCOL, Inches(TX), Inches(TY),
                             Inches(TW), Inches(sum(heights)))
    tbl = gt.table
    tblPr = tbl._tbl.find(qn('a:tblPr'))
    tblPr.set('firstRow', '0'); tblPr.set('bandRow', '0')
    for i, w in enumerate(CW):
        tbl.columns[i].width = Inches(w)
    for i, h in enumerate(heights):
        tbl.rows[i].height = Inches(h)

    for c, (name, _) in enumerate(COL):
        cell = tbl.cell(0, c)
        cell.fill.solid(); cell.fill.fore_color.rgb = HEAD_BG
        cell.margin_left = Inches(0.12); cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.03); cell.margin_bottom = Inches(0.03)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.text_frame.word_wrap = True
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER if c else PP_ALIGN.LEFT
        r = p.add_run(); r.text = name
        cnfont(r, FS_HEAD, True, RED_DEEP)
        set_borders(cell, edges=('B',), color=RED, width=15875)

    for i, (name, cells) in enumerate(ROWS, 1):
        is_build = (i == 1)
        cd = tbl.cell(i, 0)
        cd.fill.solid(); cd.fill.fore_color.rgb = RED_DEEP if is_build else GRP_BG
        cd.text_frame.word_wrap = True
        cd.margin_left = Inches(0.08); cd.margin_right = Inches(0.06)
        cd.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cd.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = name
        cnfont(r, FS_DIM, True, WHITE if is_build else RED_DEEP)

        for j, val in enumerate(cells, 1):
            cell = tbl.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = BUILD_BG if is_build else WHITE
            cell.margin_left = Inches(0.14); cell.margin_right = Inches(0.14)
            cell.margin_top = Inches(0.05); cell.margin_bottom = Inches(0.05)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            write_cell(cell, val, CW[j] - 0.30)

        for c in range(NCOL):
            set_borders(tbl.cell(i, c), edges=('B',))

    for c in range(NCOL):
        set_borders(tbl.cell(nrow - 1, c), edges=('B',), color=RED, width=12700)

    tot_h = sum(heights)
    box = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(TX), Inches(TY),
                              Inches(TW), Inches(tot_h))
    box.fill.background()
    box.line.color.rgb = FRAME; box.line.width = Pt(1.0)
    box.shadow.inherit = False

    # 底部：性能通栏（小注并入同一面板，避免三段贴在一起）
    y2 = TY + tot_h + 0.22
    perf_h = need_h(PERF_BODY, TW - 0.50, 9.0)
    note_h = need_h(NOTE, TW - 0.50, 8.5)
    ph = perf_h + note_h + 0.36
    panel = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(TX), Inches(y2), Inches(TW), Inches(ph))
    panel.fill.solid(); panel.fill.fore_color.rgb = GRP_BG
    panel.line.color.rgb = RED_MID; panel.line.width = Pt(1.0)
    panel.shadow.inherit = False
    accent = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(TX), Inches(y2), Inches(0.055), Inches(ph))
    accent.fill.solid(); accent.fill.fore_color.rgb = RED
    accent.line.fill.background(); accent.shadow.inherit = False

    t2 = sl.shapes.add_textbox(Inches(TX + 0.16), Inches(y2 + 0.06), Inches(TW - 0.32), Inches(0.24))
    r2 = t2.text_frame.paragraphs[0].add_run(); r2.text = PERF_TITLE
    cnfont(r2, 9, True, RED_DEEP)

    t3 = sl.shapes.add_textbox(Inches(TX + 0.16), Inches(y2 + 0.29), Inches(TW - 0.32), Inches(perf_h))
    tf3 = t3.text_frame; tf3.word_wrap = True
    r3 = tf3.paragraphs[0].add_run(); r3.text = PERF_BODY
    cnfont(r3, 9, False, DARK)

    t4 = sl.shapes.add_textbox(Inches(TX + 0.16), Inches(y2 + 0.29 + perf_h + 0.02),
                               Inches(TW - 0.32), Inches(note_h))
    tf4 = t4.text_frame; tf4.word_wrap = True
    r4 = tf4.paragraphs[0].add_run(); r4.text = NOTE
    cnfont(r4, 8.5, False, LGRAY)

    return tot_h, ph, y2, heights


def main():
    out = sys.argv[1]
    tot_h, ph, y2, heights = build(out)
    print('══ P6 三个评价阶段成效目标 ══')
    print(f'  行高: {[round(h, 2) for h in heights]}')
    print(f'  表格 {TY} → {TY + tot_h:.2f}in   性能通栏 {y2:.2f} → {y2 + ph:.2f}in')
    tail = y2 + ph + 0.30
    print(f'  面板底 {y2 + ph:.2f}in  页底留白 {7.5 - (y2 + ph):.2f}in')
    print(f'  已写出 → {out}')


if __name__ == '__main__':
    main()
