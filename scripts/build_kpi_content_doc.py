#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""生成《成效指标汇报-逐页内容稿》docx —— 供用户直接在 Word 里修改、增删条目

设计要点：
  · 每页一个一级标题，带【P1】这类可定位编号（便于按页序回收修改）
  · 每页结构固定：【核心论点】→【页面内容】→【补充】（留白给用户加）
  · 表格用 Table Grid，表头浅灰底，可直接加行删行
  · 需要拍板的地方统一用 ★待定 标记，并在文末汇总
  · 文末附「空白页模板」整块，用户复制后改编号即可加页
"""
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = '微软雅黑'
RED = RGBColor(0xC0, 0x00, 0x00)
GRAY = RGBColor(0x59, 0x59, 0x59)
LTGRAY = RGBColor(0x8C, 0x8C, 0x8C)


# ────────────────────────── 基础工具 ──────────────────────────
def set_cn(run, name=FONT, size=None, bold=False, color=None, italic=False):
    run.font.name = name
    run.font.bold = bold
    run.font.italic = italic
    if size:
        run.font.size = Pt(size)
    if color is not None:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts'); rPr.insert(0, rFonts)
    for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
        rFonts.set(qn(a), name)


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    el = OxmlElement('w:shd')
    el.set(qn('w:val'), 'clear'); el.set(qn('w:color'), 'auto')
    el.set(qn('w:fill'), hexcolor)
    tcPr.append(el)


def para(doc, text='', size=10.5, bold=False, color=None, align=None,
         before=0, after=3, indent=0.0, italic=False):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(before); pf.space_after = Pt(after)
    pf.line_spacing = 1.28
    if indent:
        pf.left_indent = Cm(indent)
    if text:
        r = p.add_run(text)
        set_cn(r, size=size, bold=bold, color=color, italic=italic)
    return p


def bullet(doc, text, size=10.5, indent=0.6, marker='●'):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(0); pf.space_after = Pt(2)
    pf.line_spacing = 1.25
    pf.left_indent = Cm(indent + 0.55)
    pf.first_line_indent = Cm(-0.55)
    r = p.add_run(marker + ' ')
    set_cn(r, size=size - 1.5, color=RED)
    r2 = p.add_run(text)
    set_cn(r2, size=size)
    return p


def hrule(doc, color='C0C0C0'):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    pPr = p._p.get_or_add_pPr()
    bd = OxmlElement('w:pBdr')
    bot = OxmlElement('w:bottom')
    bot.set(qn('w:val'), 'single'); bot.set(qn('w:sz'), '8')
    bot.set(qn('w:space'), '1'); bot.set(qn('w:color'), color)
    bd.append(bot); pPr.append(bd)


def table(doc, headers, rows, widths=None, fs=9.5, head_fill='E8E8E8'):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ''
        p = hdr[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        r = p.add_run(h)
        set_cn(r, size=fs, bold=True)
        shade(hdr[i], head_fill)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ''
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.15
            r = p.add_run(str(v))
            set_cn(r, size=fs)
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Cm(w)
    para(doc, '', size=4, after=2)
    return t


def page_title(doc, code, title):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(f'【{code}】 ')
    set_cn(r, size=14, bold=True, color=RED)
    r2 = p.add_run(title)
    set_cn(r2, size=14, bold=True, color=RED)
    return p


def block(doc, label, text, size=10.5, color=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(label)
    set_cn(r, size=size, bold=True, color=RED)
    if text:
        r2 = p.add_run(text)
        set_cn(r2, size=size, color=color)
    return p


def todo(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.left_indent = Cm(0.4)
    r = p.add_run('★待定：')
    set_cn(r, size=10, bold=True, color=RGBColor(0xB8, 0x6A, 0x00))
    r2 = p.add_run(text)
    set_cn(r2, size=10, color=RGBColor(0xB8, 0x6A, 0x00))
    return p


def blank_for_user(doc, hint='（在此补充、修改本页内容）'):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.left_indent = Cm(0.4)
    r = p.add_run('补充：')
    set_cn(r, size=10.5, bold=True, color=LTGRAY)
    r2 = p.add_run(hint)
    set_cn(r2, size=10.5, color=LTGRAY, italic=True)
    return p


# ────────────────────────── 正文 ──────────────────────────
def build(out):
    doc = Document()

    # 页面设置 A4
    sec = doc.sections[0]
    sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.2); sec.bottom_margin = Cm(2.0)
    sec.left_margin = Cm(2.4); sec.right_margin = Cm(2.4)

    # 默认样式
    st = doc.styles['Normal']
    st.font.name = FONT
    st.font.size = Pt(10.5)
    st.element.rPr.rFonts.set(qn('w:eastAsia'), FONT)

    # 页脚页码
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run()
    set_cn(r, size=9, color=LTGRAY)
    for instr in ('begin', 'PAGE', 'end'):
        if instr == 'PAGE':
            fld = OxmlElement('w:instrText'); fld.set(qn('xml:space'), 'preserve')
            fld.text = ' PAGE '
            r._r.append(fld)
        else:
            fc = OxmlElement('w:fldChar'); fc.set(qn('w:fldCharType'), instr)
            r._r.append(fc)

    # ── 标题
    para(doc, '四川省一体化数据资源管理系统', size=15, bold=True,
         align=WD_ALIGN_PARAGRAPH.CENTER, before=0, after=1)
    para(doc, '建设成效综合评价指标体系汇报 · 逐页内容稿', size=15, bold=True,
         color=RED, align=WD_ALIGN_PARAGRAPH.CENTER, after=4)
    para(doc, '汇报对象：四川省大数据中心主任　｜　共 8 页内容页　｜　编制日期：2026-12-02',
         size=9.5, color=GRAY, align=WD_ALIGN_PARAGRAPH.CENTER, after=8)
    hrule(doc, 'C00000')

    # ── 使用说明
    block(doc, '怎么用这份文件', '')
    for t in [
        '每个页面一个区块，标题里的【P1】【P2】是页序编号，改内容时请保留编号，我按编号回收。',
        '每页固定三段：核心论点（这一页要说明白的一句话）、页面内容（要上版面的条目和表格）、补充（留白给你加）。',
        '表格可以直接加行、删行、改字；要在某页加内容，就在该页「补充：」后面接着写。',
        '要新增一整页，复制文末的「空白页模板」整块，改编号后插到对应位置。',
        '带 ★待定 的地方是我拿不准的，需要你拍板；这些我也汇总在文末了。',
        '定稿后发回来，我按这版直接排 PPT。',
    ]:
        bullet(doc, t, size=10.5)

    # ── 目录概览
    para(doc, '一、页面概览', size=12, bold=True, before=12, after=4)
    table(doc,
          ['页', '页面标题', '所属章节', '状态'],
          [['P1', '指标体系是什么：作用意义 + 1+3+3+2 总体描述', '一、指标体系是什么', '内容已备'],
           ['P2', '综合指标详细说明（6 维度 18 项）', '一、指标体系是什么', '内容已备'],
           ['P3', '分项指标一：平台建设（32 个系统）', '一、指标体系是什么', '有 1 处待定'],
           ['P4', '分项指标二：数据运营（16 主线 60 任务）', '一、指标体系是什么', '内容已备'],
           ['P5', '分项指标三：运维', '一、指标体系是什么', '有 1 处待定'],
           ['P6', '三个评价阶段目标详细说明', '一、指标体系是什么', '内容已备'],
           ['P7', '评价细则：怎么量（四套细则）', '二、评价细则', '内容已备'],
           ['P8', '风险与保障（两个风险 + 两类验收性质）', '三、风险与保障', '有 2 处待定']],
          widths=[1.3, 7.4, 4.6, 2.9], fs=9.5)

    # ══════════════ P1
    page_title(doc, 'P1', '指标体系是什么：作用意义 + 1+3+3+2 总体描述')
    block(doc, '核心论点：', '验收不是「建完就算」，而是按「成效效果 + 初设和投标文件要求」双重口径来验。')

    block(doc, '页面内容：', '')
    para(doc, '（一）作用和意义', size=11, bold=True, before=6, after=2)
    for t in ['验收依据 = 成效效果 + 初步设计文件 + 招标文件要求，三重对照，不只看功能建没建。',
              '同一套指标同时服务两件事：阶段性验收、年度考核评价，口径统一不打架。']:
        bullet(doc, t)

    para(doc, '（二）指标体系总体描述：1 + 3 + 3 + 2', size=11, bold=True, before=8, after=3)
    table(doc,
          ['', '是什么', '量化到多少'],
          [['1', '1 个综合评价指标体系', '6 个维度、18 项指标'],
           ['3', '3 个分项指标', '平台建设 32 个系统\n数据运营 16 条主线、60 项任务\n运维 5 项服务时限 + 2 个年度目标'],
           ['3', '3 个评价阶段', '2026 年 12 月底 / 2027 年 2 月底（初验）/ 2027 年 5 月底（终验）\n三个阶段有目标值的运营任务：53 → 57 → 60 项'],
           ['2', '2 类验收性质', '平台自主 10 项 / 依赖外部 8 项']],
          widths=[1.1, 4.2, 10.9], fs=10)
    blank_for_user(doc)

    hrule(doc)
    # ══════════════ P2
    page_title(doc, 'P2', '综合指标详细说明（6 个维度、18 项指标）')
    block(doc, '核心论点：', '18 项指标按 6 个维度归口，每一项都写清了「内涵、量化目标、验收类别」。')
    block(doc, '页面内容：', '')
    table(doc,
          ['维度', '指标', '核心量化目标', '验收类别'],
          [['标准规范\n（1 项）', '技术规范与标准规范编制', '7 类技术规范 + 3 套标准规范；五大基础库建设规范', '平台自主'],
           ['数据汇聚\n（3 项）', '数据资源归集覆盖率', '省直部门编目 ≥8000 类；省市目录 100% 级联', '依赖外部'],
           ['', '基础库主体覆盖率、关联率', '自然人户籍 ≥99%、法人主体 ≥99%', '依赖外部'],
           ['', '主题库专题库建成与场景覆盖', '主题库 5 个（数字经济、一人一档、一企一档、实有地址、川渝协同）', '依赖外部'],
           ['数据治理\n（3 项）', '「一数一源一标准」落地率', '1200 项数据元标准编制发布', '依赖外部'],
           ['', '数据质量达标率', '基础库达标率 ≥92%、更新率 ≥99%', '平台自主'],
           ['', '数据共享开放效能', '共享申请审核响应率 ≥95%', '依赖外部'],
           ['应用赋能\n（3 项）', '「高效办成一件事」供数满足率', '≥90%', '依赖外部'],
           ['', '辅助决策支撑能力', '数据驾驶舱覆盖 6 大专题', '依赖外部'],
           ['', '跨区域跨层级赋能成效', '向重庆提供数据资源 200 个', '依赖外部'],
           ['数据安全\n（4 项）', '数据分类分级与个人信息保护率', '按分类分级要求全覆盖', '平台自主'],
           ['', '安全风险监测处置闭环率', '监测—研判—处置—复盘闭环', '平台自主'],
           ['', '第三方安全监管与实战检验', '拦截率 ≥80%、MTTD ≤2h、MTTR ≤4h', '平台自主'],
           ['', '数据服务相关安全', '数据服务调用安全可控', '平台自主'],
           ['性能要求\n（4 项）', '业务响应与并发吞吐指标', '6000 条/s', '平台自主'],
           ['', '可用性与高可用指标', '可用性 99.9%', '平台自主'],
           ['', '页面查询性能指标', '按初设性能指标执行', '平台自主'],
           ['', '数据容量与处理性能指标', '按初设性能指标执行', '平台自主']],
          widths=[2.1, 4.2, 7.4, 2.5], fs=9)
    para(doc, '小注：验收类别中「平台自主」10 项、「依赖外部」8 项，共 18 项。',
         size=9, color=LTGRAY, before=2, after=3)
    blank_for_user(doc)

    hrule(doc)
    # ══════════════ P3
    page_title(doc, 'P3', '分项指标一：平台建设（32 个系统）')
    block(doc, '核心论点：', '32 个系统用同一把尺子验收，建成即验收，不分期。')
    block(doc, '页面内容：', '')

    para(doc, '（一）统一验收标准（原文照抄，不要改）', size=11, bold=True, before=6, after=2)
    p = para(doc, '完成初设、招标文件要求的所有功能的开发、对接、测试及安全测评，具备上线运行条件。',
             size=10.5, before=0, after=3, indent=0.6)
    p.runs[0].font.italic = True

    para(doc, '（二）验收类别分布', size=11, bold=True, before=6, after=2)
    for t in ['平台自主 29 个系统，全部标注「不分期」，功能建成即验收。',
              '依赖外部 1 个：国省数据登记平台协同服务。',
              '尚未标注类别 2 个：网络安全、数据安全。']:
        bullet(doc, t)
    todo(doc, '网络安全、数据安全这两个系统在原表里没写验收类别。按综合评价表推断应为「平台自主」，'
              '是否按平台自主补上？还是留空标注「待中心确认」？')

    para(doc, '（三）32 个系统按三阶段建成节拍', size=11, bold=True, before=6, after=2)
    table(doc,
          ['阶段', '平台建设进度', '验收动作'],
          [['2026 年 12 月底', '主体平台建成，具备上线运行条件', '满足年底成效指标'],
           ['2027 年 2 月底', '非主体平台补齐，32 个系统全部建成', '完成系统初验'],
           ['2027 年 5 月底', '全部系统稳定运行', '完成系统终验']],
          widths=[3.4, 7.6, 5.2], fs=10)
    blank_for_user(doc)

    hrule(doc)
    # ══════════════ P4
    page_title(doc, 'P4', '分项指标二：数据运营（16 条主线、60 项任务）')
    block(doc, '核心论点：', '数据运营是这套指标体系里体量最大、也最依赖外部条件的一块。')
    block(doc, '页面内容：', '')

    para(doc, '（一）16 条运营主线一览', size=11, bold=True, before=6, after=2)
    table(doc,
          ['序', '主线', '任务数', '序', '主线', '任务数'],
          [['1', '数据编目', '6', '9', '数据回流', '2'],
           ['2', '数据归集', '5', '10', '数据开放', '1'],
           ['3', '基础库', '6', '11', '数据供需', '1'],
           ['4', '主题库', '5', '12', '公共数据（数据要素市场化）', '3'],
           ['5', '专题库', '4', '13', '安全保障', '3'],
           ['6', '一数一源一标准', '2', '14', '重点应用场景', '6'],
           ['7', '数据质量', '12', '15', '高效办成一件事', '1'],
           ['8', '数据共享', '2', '16', '标准规范', '1']],
          widths=[1.0, 4.6, 1.6, 1.0, 5.3, 1.6], fs=9.5)
    para(doc, '小注：合计 16 条主线、60 项运营任务。', size=9, color=LTGRAY, before=0, after=4)

    para(doc, '（二）60 项任务的三阶段目标递进', size=11, bold=True, before=6, after=2)
    table(doc,
          ['阶段', '有明确目标值的任务', '代表性目标值'],
          [['2026 年 12 月底', '53 项', '省直部门编目 ≥7000 类；7 类技术规范完成编制'],
           ['2027 年 2 月底', '57 项', '编目 ≥7500 类；基础库、主题库、专题库编目率达 60%；3 套标准规范系统编制'],
           ['2027 年 5 月底', '60 项（全覆盖）', '编目 ≥8000 类；基础库、主题库、专题库编目率 100%；10 项规范完成征询与试用']],
          widths=[3.4, 3.6, 9.2], fs=10)
    blank_for_user(doc)

    hrule(doc)
    # ══════════════ P5
    page_title(doc, 'P5', '分项指标三：运维')
    block(doc, '核心论点：', '运维期指标不随建设阶段变化，是系统上线之后的长效约束。')
    block(doc, '页面内容：', '')

    para(doc, '（一）5 项服务保障时限（7×24 小时）', size=11, bold=True, before=6, after=2)
    table(doc,
          ['故障等级', '响应与解决时限', '情形描述'],
          [['故障响应', '≤30 分钟', '7×24 小时响应'],
           ['轻微故障', '≤8 小时', '非关键功能运行缓慢或不稳定'],
           ['一般故障', '≤12 小时', '部分功能受限或运行缓慢'],
           ['严重故障', '≤72 小时', '系统无法正常工作或数据丢失，需紧急处理'],
           ['特别严重故障', '≤120 小时', '造成极大破坏，可能导致数据完全丢失或系统瘫痪']],
          widths=[3.2, 3.6, 9.4], fs=10)

    para(doc, '（二）2 个年度持续成效目标', size=11, bold=True, before=6, after=2)
    table(doc,
          ['时间节点', '数据编目', '重点场景归集覆盖率', '数据共享', '数据质量达标率', '数据更新率'],
          [['2027 年底', '8 万类', '100%', '100%', '≥90%', '≥99%'],
           ['2028 年底', '14 万类', '100%', '100%', '≥90%', '≥99%']],
          widths=[2.5, 2.5, 3.5, 2.2, 3.0, 2.5], fs=9.5)
    todo(doc, '运维期写「2027 年底编目 8 万类」，而数据运营页写「2027 年 5 月底 8000 类」，差 10 倍。'
              '若两者口径不同（一个是全省、一个是省直部门），需在两页分别注明；若是笔误，请直接改数字。')
    blank_for_user(doc)

    hrule(doc)
    # ══════════════ P6
    page_title(doc, 'P6', '三个评价阶段目标详细说明')
    block(doc, '核心论点：', '三个阶段各有一条验收主线，成效指标逐级抬升。')
    block(doc, '页面内容：', '整页做成三列时间轴（12 月底 / 2 月底 / 5 月底），每列分四段。')
    table(doc,
          ['维度', '2026 年 12 月底', '2027 年 2 月底（初验）', '2027 年 5 月底（终验）'],
          [['平台建设', '主体平台建成，具备上线运行条件', '32 个系统全部建成，完成系统初验', '完成系统终验'],
           ['数据运营', '53 项任务达标\n省直部门编目 ≥7000 类', '57 项任务达标\n编目 ≥7500 类，三类库编目率 60%', '60 项全覆盖\n编目 ≥8000 类，编目率 100%'],
           ['标准规范', '7 类技术规范完成编制', '3 套标准规范系统编制', '10 项规范全部完成意见征询与推广试用'],
           ['运维', '—', '—', '进入运维期，按 SLA 时限执行']],
          widths=[2.4, 4.6, 4.8, 4.4], fs=9.5)
    blank_for_user(doc)

    hrule(doc)
    # ══════════════ P7
    page_title(doc, 'P7', '评价细则：怎么量')
    block(doc, '核心论点：', '四套评分细则，把「达标没达标」变成可计算的分值。')
    block(doc, '页面内容：', '四块并列。')
    table(doc,
          ['细则名称', '适用对象', '怎么算'],
          [['数据治理评级细则', '数据质量',
            '六性一级指标（规范性、完整性、准确性等）+ 二级指标；分定量评分与定性评分两种方式'],
           ['单项标准评分细则', '标准规范',
            '百分制扣分：内容质量 44 分、可操作性 10 分、目录结构 20 分、合规一致性 8 分、编排规范性 8 分'],
           ['安全攻防演练评分细则', '数据安全',
            '9 项量化指标带权重：攻击拦截率 ≥80%、MTTD ≤2h、MTTR ≤4h、核心标的守住率 ≥80%、溯源成功率 ≥60% 等'],
           ['运维期成效指标', '运维',
            '故障响应 ≤30 分钟；分级解决时限 8 / 12 / 72 / 120 小时']],
          widths=[4.0, 2.6, 9.6], fs=9.5)
    blank_for_user(doc)

    hrule(doc)
    # ══════════════ P8
    page_title(doc, 'P8', '风险与保障')
    block(doc, '核心论点：', '两个风险，各配一套保障机制。')
    block(doc, '页面内容：', '')

    para(doc, '风险一：建设任务里没有指标评价机制', size=11, bold=True, before=6, after=2)
    bullet(doc, '保障措施：建立常态化指标评价机制。')
    for t in ['初始化指标基线：明确每项指标的统计口径、取数来源、责任部门。',
              '开展评价跟踪：按三阶段节点滚动评价，形成评价台账。',
              '未达标即预警：及时报中心协调，避免到验收才发现差距。']:
        bullet(doc, t, indent=1.1, marker='○')

    para(doc, '风险二：部分指标依赖外部条件', size=11, bold=True, before=8, after=2)
    bullet(doc, '保障措施：建立两类验收性质，把责任边界划清楚。')

    para(doc, '（附）两类验收性质详细说明', size=11, bold=True, before=8, after=2)
    table(doc,
          ['', '第一类 · 平台自主', '第二类 · 依赖外部'],
          [['定义', '平台建成且成效达成，予以验收', '平台建成，但成效依赖外部条件'],
           ['内涵', '功能建成即验收，无外部依赖', '需外部单位供数、出台政策、协调部委'],
           ['验收方式', '一次性验收，不分期', '未达成的报中心裁决'],
           ['项数', '10 项', '8 项'],
           ['包含', '标准规范 1 项、数据质量达标率、数据安全 4 项、性能要求 4 项',
            '数据汇聚 3 项、一数一源、共享开放、应用赋能 3 项']],
          widths=[2.2, 6.5, 6.5], fs=9.5)
    todo(doc, '你原稿里「两个风险」下面列了三条，第三条「把两类验收性质详细说明」其实是论证不是风险。'
              '我已把它做成本页下半的对比表，风险仍算两个。若确实要凑三个风险，请再补一条给我。')
    todo(doc, '风险一提到「建立常态化指标评价机制」——这个机制是否已经确定由谁牵头、什么时候建？'
              '如果已经有安排，请补上，主任大概率会追问。')
    blank_for_user(doc)

    # ══════════════ 文末汇总
    hrule(doc, 'C00000')
    para(doc, '二、需要你拍板的事项汇总', size=12, bold=True, before=8, after=4)
    table(doc,
          ['序', '所在页', '事项', '我的建议'],
          [['1', 'P3', '网络安全、数据安全两个系统未标验收类别',
            '按「平台自主」补上，理由是综合评价表里数据安全 4 项全为平台自主'],
           ['2', 'P3', '国省数据登记平台协同服务是平台建设里唯一的「依赖外部」',
            '保留并单独点明它依赖国家平台，避免被问住'],
           ['3', 'P5', '运维期 2027 年底 8 万类 vs 数据运营 2027 年 5 月底 8000 类，差 10 倍',
            '先确认是否为不同口径；同口径则必须改数字'],
           ['4', '文首', '原架构只有 8 页内容，没有封面和目录',
            '建议加封面上目录，做成 10 页'],
           ['5', 'P8', '风险列了三条，其中第三条不是风险',
            '已按两个风险处理，第三点做成对比表；要三条风险请补一条'],
           ['6', 'P8', '常态化指标评价机制的牵头方与时间表',
            '补上具体安排，否则主任会追问']],
          widths=[1.0, 1.8, 7.6, 5.8], fs=9.5)

    # ══════════════ 空白页模板
    hrule(doc, 'C00000')
    para(doc, '三、空白页模板（要加页就复制下面整块，改编号）', size=12, bold=True, before=8, after=4)
    para(doc, '【P9】 页面标题写在这里', size=13, bold=True, color=RED, before=4, after=4)
    block(doc, '核心论点：', '（这一页要说明白的一句话）')
    block(doc, '页面内容：', '')
    bullet(doc, '（要点一）')
    bullet(doc, '（要点二）')
    blank_for_user(doc)
    para(doc, '（如需要表格，可在上面这里插入：列头写清楚，行数按内容定）',
         size=9.5, color=LTGRAY, before=2, after=2)

    doc.save(out)
    return out


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/成效指标汇报-逐页内容稿.docx'
    print('已写出 →', build(out))
