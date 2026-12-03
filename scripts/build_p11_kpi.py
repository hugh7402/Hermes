#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P11 项目建设成效指标 —— 按 12月底 / 2月底（初验）/ 5月底（终验）三阶段展示

数据来源：《四川省一体化数据资源管理系统建设成效综合评价指标体系1124.xlsx》
  · sheet「综合评价指标体系」—— 6 大维度、17 项综合评价指标的核心量化目标
  · sheet「目标成效详细指标-数据运营」—— E/F/G 三列正是
      2026年底 / 2027年2月（初验）/ 2027年5月（终验）的阶段成效目标

版面：左侧维度列（浅粉底竖排强调）＋ 三个时间列，底部通栏挂「性能要求」——
性能与可用性是平台自主验收项，不随阶段变化，单独一条带而不占三列。
所有数字均照抄源表，不改口径、不四舍五入。

用法: python3 build_p11_kpi.py <输出pptx>
"""
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

PW, PH = 13.333, 7.5
TX, TW = 0.55, 12.233
TY = 1.32

RED = RGBColor(0xC0, 0x00, 0x00)
RED_DEEP = RGBColor(0xA3, 0x00, 0x00)
RED_MID = RGBColor(0xE4, 0xC2, 0xC5)
HEAD_BG = RGBColor(0xF2, 0xD0, 0xD3)
GRP_BG = RGBColor(0xFD, 0xF2, 0xF3)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK = RGBColor(0x33, 0x33, 0x33)
GRAY = RGBColor(0x59, 0x59, 0x59)
LGRAY = RGBColor(0x8C, 0x8C, 0x8C)
FRAME = RGBColor(0xD9, 0xD9, 0xD9)
FONT = '微软雅黑'

COL = [('成效维度', 1.60), ('12月底 · 年底目标', 3.543),
       ('2月底 · 初步验收', 3.545), ('5月底 · 竣工验收', 3.545)]
CW = [w for _, w in COL]
assert abs(sum(CW) - TW) < 1e-6, sum(CW)
NCOL = len(COL)

FS_HEAD = 11.5
FS_DIM = 11.5
FS_BODY = 10.0
LINE_K = 1.24
PAD_V = 0.20
HEAD_H = 0.56

# ── 内容：全部取自源表，数字原样 ──────────────────────────────────────
ROWS = [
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

PERF = ('性能要求（第一类 · 平台自主，功能建成即验收，不随阶段变化）',
        '增删改业务 P95 响应≤3 秒、P99≤5 秒　｜　前端点击/选中反馈≤1 秒　｜　活跃并发用户≥200　｜　'
        '查询类接口吞吐≥150 TPS　｜　简单查询 P95≤2 秒、复杂统计查询 P95≤8 秒　｜　'
        '系统可用性≥99.9%　｜　单库支持≥1000 万条记录、具备十亿级扩展能力　｜　'
        '全量采集效率≥6000 条/s、增量≥1200 条/s')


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
    import math
    pad = PAD_V if pad is None else pad          # 动态读，别用定义时绑定的默认值
    k = LINE_K if k is None else k
    return math.ceil(len(text) / cpl(width_in, size_pt)) * size_pt * k / 72 + pad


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


def build(out):
    prs = Presentation()
    prs.slide_width = Emu(int(PW * 914400))
    prs.slide_height = Emu(int(PH * 914400))
    sl = prs.slides.add_slide(prs.slide_layouts[6])

    # 标题
    tb = sl.shapes.add_textbox(Inches(TX), Inches(0.34), Inches(8.0), Inches(0.52))
    r = tb.text_frame.paragraphs[0].add_run(); r.text = '项目建设成效指标'
    cnfont(r, 24, True, RED_DEEP)
    # 副标题：验收节奏
    tb1 = sl.shapes.add_textbox(Inches(TX), Inches(0.86), Inches(11.0), Inches(0.30))
    rr = tb1.text_frame.paragraphs[0].add_run()
    rr.text = '按 2026 年底、2027 年 2 月（初验）、2027 年 5 月（终验）三阶段递进考核'
    cnfont(rr, 11, False, LGRAY)
    bar = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(TX), Inches(1.20),
                              Inches(TW), Inches(0.022))
    bar.fill.solid(); bar.fill.fore_color.rgb = RED
    bar.line.fill.background(); bar.shadow.inherit = False
    # 责任方
    tbo = sl.shapes.add_textbox(Inches(TX + TW - 1.2), Inches(0.40), Inches(1.2), Inches(0.28))
    tbo.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
    ro = tbo.text_frame.paragraphs[0].add_run(); ro.text = '联通'
    cnfont(ro, 10, False, LGRAY)

    nrow = len(ROWS) + 1
    heights = [HEAD_H]
    for _name, cells in ROWS:
        heights.append(max(need_h(t, CW[i + 1] - 0.28, FS_BODY) for i, t in enumerate(cells)))
    gt = sl.shapes.add_table(nrow, NCOL, Inches(TX), Inches(TY),
                             Inches(TW), Inches(sum(heights)))
    tbl = gt.table
    tblPr = tbl._tbl.find(qn('a:tblPr'))
    tblPr.set('firstRow', '0'); tblPr.set('bandRow', '0')
    for i, w in enumerate(CW):
        tbl.columns[i].width = Inches(w)
    for i, h in enumerate(heights):
        tbl.rows[i].height = Inches(h)

    # 表头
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

    # 数据行
    for i, (name, cells) in enumerate(ROWS, 1):
        cd = tbl.cell(i, 0)
        cd.fill.solid(); cd.fill.fore_color.rgb = GRP_BG
        cd.text_frame.word_wrap = True
        cd.margin_left = Inches(0.10); cd.margin_right = Inches(0.06)
        cd.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cd.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = name
        cnfont(r, FS_DIM, True, RED_DEEP)

        for j, txt in enumerate(cells, 1):
            cell = tbl.cell(i, j)
            cell.fill.solid(); cell.fill.fore_color.rgb = WHITE
            cell.text_frame.word_wrap = True
            cell.margin_left = Inches(0.14); cell.margin_right = Inches(0.14)
            cell.margin_top = Inches(0.04); cell.margin_bottom = Inches(0.04)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
            r = p.add_run(); r.text = txt
            cnfont(r, FS_BODY, False, DARK)

        for c in range(NCOL):
            cell = tbl.cell(i, c)
            cell.margin_top = Inches(0.04); cell.margin_bottom = Inches(0.04)
            set_borders(cell, edges=('B',))
        set_borders(tbl.cell(i, 0), edges=('B',), color=RED_MID)

    for c in range(NCOL):
        set_borders(tbl.cell(nrow - 1, c), edges=('B',), color=RED, width=12700)

    # 外框
    tot_h = sum(heights)
    box = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(TX), Inches(TY),
                              Inches(TW), Inches(tot_h))
    box.fill.background()
    box.line.color.rgb = FRAME; box.line.width = Pt(1.0)
    box.shadow.inherit = False

    # 底部通栏：性能要求
    y2 = TY + tot_h + 0.18
    perf_title, perf_body = PERF
    ph = need_h(perf_body, TW - 0.40, 10) + 0.52
    panel = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(TX), Inches(y2), Inches(TW), Inches(ph))
    panel.fill.solid(); panel.fill.fore_color.rgb = GRP_BG
    panel.line.color.rgb = RED_MID; panel.line.width = Pt(1.0)
    panel.shadow.inherit = False
    accent = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(TX), Inches(y2), Inches(0.055), Inches(ph))
    accent.fill.solid(); accent.fill.fore_color.rgb = RED
    accent.line.fill.background(); accent.shadow.inherit = False

    t2 = sl.shapes.add_textbox(Inches(TX + 0.16), Inches(y2 + 0.10), Inches(TW - 0.32), Inches(0.28))
    r2 = t2.text_frame.paragraphs[0].add_run(); r2.text = perf_title
    cnfont(r2, 10.5, True, RED_DEEP)

    t3 = sl.shapes.add_textbox(Inches(TX + 0.16), Inches(y2 + 0.42), Inches(TW - 0.32), Inches(ph - 0.50))
    tf3 = t3.text_frame; tf3.word_wrap = True
    p3 = tf3.paragraphs[0]
    r3 = p3.add_run(); r3.text = perf_body
    cnfont(r3, 10, False, DARK)

    prs.save(out)
    return tot_h, ph, y2


def main():
    out = sys.argv[1]
    tot_h, ph, y2 = build(out)
    print('══ P11 项目建设成效指标 ══')
    print(f'  表格高 {tot_h:.2f}in  (顶 {TY}in → 底 {TY + tot_h:.2f}in)')
    print(f'  性能通栏 {y2:.2f} → {y2 + ph:.2f}in')
    tail = y2 + ph
    print(f'  版面底部 {tail:.2f}in  {"✅ 在 7.5in 内" if tail < 7.5 else "❌ 越界"}')
    print(f'  维度 {len(ROWS)} 个 × 3 阶段 = {len(ROWS) * 3} 格')
    print(f'  已写出 → {out}')


if __name__ == '__main__':
    main()
