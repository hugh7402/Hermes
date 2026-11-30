#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P1 封面 / P4 五个方面 / P19 风险 / P22 结束页 —— 沿用 P3 的思路，但每页手法不同

设计语言统一（跨页不变）：
    深红 #A30000 标题 28pt 加粗 + 通栏红线 1.75pt
    正文 12pt #3A3A3A，强调 #C00000 加粗
    浅色分区块 #FDF2F3 / #FBE9EA，发丝线 #E4C2C5
    红色只做小序号块、窄条、细线、关键数字——不大面积铺红

每页手法刻意不同，避免审美疲劳：
    P3（已做） 横向行列表     —— 并列条目 + 长说明
    P1 封面    居中层级化     —— 三级字号递减
    P4 五个方面 2+3 不等宽卡片 —— 数字指标独立成条，跟上页拉开差别
    P19 风险    收敛的表格式   —— 上版加隔行色带+红标签反而更差，回归克制：
                                表头浅底+深红、行间只用发丝线、正文标签深灰加粗，红色只留风险类型一列
    P22 结束页  极简收口

用法：python3 ppt_v3_batch.py <原版.pptx> <输出.pptx>
"""
import re
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt
from pptx.oxml.ns import qn

E = 914400.0
RED = RGBColor(0xC0, 0x00, 0x00)
RED_DEEP = RGBColor(0xA3, 0x00, 0x00)
INK = RGBColor(0x3A, 0x3A, 0x3A)
GRAY = RGBColor(0x59, 0x59, 0x59)
LIGHT = RGBColor(0x8C, 0x8C, 0x8C)
BAND = RGBColor(0xFD, 0xF2, 0xF3)
BAND2 = RGBColor(0xFB, 0xE6, 0xE7)
LINE = RGBColor(0xE4, 0xC2, 0xC5)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
WARM = RGBColor(0xFF, 0xE3, 0xE4)
CN = '微软雅黑'
NUM_RE = re.compile(r'(\d[\d,.]*\s*[%％]?|\d+\s*[个类项项条大])')


def style(run, size, color, bold=False):
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.name = CN
    rPr = run._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set('typeface', CN)


def split_keywords(text):
    """按“…”切分，把带引号的提法单独拎出来加粗标红。"""
    out, buf, i, n = [], '', 0, len(text)
    while i < n:
        if text[i] == '“':
            j = text.find('”', i + 1)
            if j > i:
                if buf:
                    out.append((buf, False))
                    buf = ''
                out.append((text[i:j + 1], True))
                i = j + 1
                continue
        buf += text[i]
        i += 1
    if buf:
        out.append((buf, False))
    return out


def rich(p, text, size, color, bold=False, kw=True, num=False):
    """往段落里写富文本：引号提法标红加粗；num=True 时数字也标红加粗。"""
    segs = split_keywords(text) if kw else [(text, False)]
    for seg, hot in segs:
        if not seg:
            continue
        if num and not hot:
            pos = 0
            for m in NUM_RE.finditer(seg):
                if m.start() > pos:
                    r = p.add_run(); r.text = seg[pos:m.start()]
                    style(r, size, color, bold)
                r = p.add_run(); r.text = m.group(1)
                style(r, size, RED, True)
                pos = m.end()
            if pos < len(seg):
                r = p.add_run(); r.text = seg[pos:]
                style(r, size, color, bold)
        else:
            r = p.add_run(); r.text = seg
            style(r, size, RED if hot else color, True if (hot or bold) else False)


def tb(slide, x, y, w, h, text, size, color, bold=False, align=PP_ALIGN.LEFT,
       anchor=MSO_ANCHOR.TOP, ls=None, kw=True, num=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    if ls:
        p.line_spacing = ls
    rich(p, text, size, color, bold, kw, num)
    return box


def rect(slide, x, y, w, h, fill, line=None, lw=None):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line; sh.line.width = Pt(lw or 0.75)
    sh.text_frame.text = ''
    return sh


def hline(slide, x0, x1, y, color=LINE, w=0.75):
    ln = slide.shapes.add_connector(1, Inches(x0), Inches(y), Inches(x1), Inches(y))
    ln.line.color.rgb = color; ln.line.width = Pt(w)
    return ln


def clear(slide, keep_pn=False):
    for sh in list(slide.shapes):
        try:
            is_pn = (sh.top is not None and sh.top / E > 7.0
                     and sh.left is not None and sh.left / E > 12.0)
        except Exception:
            is_pn = False
        if keep_pn and is_pn:
            continue
        sh._element.getparent().remove(sh._element)


def header(slide, title):
    tb(slide, 0.62, 0.34, 9.0, 0.52, title, 28, RED_DEEP, True, kw=False)
    hline(slide, 0.62, 12.72, 0.96, RED, 1.75)


# ────────────────────────────────── P1 封面
def build_p1(slide):
    # 🚨 只删文字形状，保留满版红底和左侧品牌图形（原图是公司标识，不能拿几何形状顶替）
    for sh in list(slide.shapes):
        if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
            continue
        try:
            t = (sh.text or '').strip()
        except Exception:
            t = ''
        has_fill_only = not t and sh.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE
        if has_fill_only and sh.width and sh.width / E > 13.0:   # 满版底色
            continue
        sh._element.getparent().remove(sh._element)

    # 标题：三级字号递减，右对齐到同一基轴
    tb(slide, 6.05, 1.66, 6.55, 0.92, '四川省数字政府项目', 42, WHITE, True,
       PP_ALIGN.RIGHT, kw=False)
    tb(slide, 6.05, 2.68, 6.55, 0.52, '建设启动会汇报', 27, WHITE, True,
       PP_ALIGN.RIGHT, kw=False)
    hline(slide, 9.55, 12.60, 3.34, WARM, 1.0)
    tb(slide, 6.05, 3.48, 6.55, 0.38, '（四川省一体化数据资源管理系统）', 15.5, WARM, False,
       PP_ALIGN.RIGHT, kw=False)
    # 落款：两行同色同右基轴
    tb(slide, 6.05, 5.84, 6.55, 0.34, '中国联合网络通信有限公司四川省分公司', 15, WHITE, True,
       PP_ALIGN.RIGHT, kw=False)
    tb(slide, 6.05, 6.24, 6.55, 0.32, '2026年11月', 14, WARM, False, PP_ALIGN.RIGHT, kw=False)


# ────────────────────────────────── P4 五个方面
P4_LEAD = ('把分散在各部门的政务数据沉淀为全省统一权威的公共数据底座，推动数据从“汇得来”向“用得好”转变，'
           '最终落到底座、治理、服务、要素、安全五个方面。')
P4 = [
    ('筑牢底座——把分散数据变成全省权威“一本账”',
     '省市县三级汇聚通道与五大基础库、主题专题库，把人口、法人、空间地理等数据整合为权威化、全量化的数据资源底座，'
     '这是数据资源底座形成规模的首要标志，也是全省数据资源“应归尽归”的直接体现。',
     '省直部门编目≥8000类，基础库主体覆盖率≥99%，建成主题库5个、专题库2个。'),
    ('源头治理——让数据从“有”变“准”',
     '以“一数一源一标准”从源头破解多头采集、重复录入，配套覆盖全生命周期的标准规范与质量评估机制，'
     '把数据标准化治理固化为制度，让数据真正可用、可信。',
     '完成1200项数据元标准编制发布，基础库质量达标率≥92%、更新率≥99%，综合质量评级A级。'),
    ('赋能一线——把治理效能转化为群众和企业的获得感',
     '数据对“高效办成一件事”的支撑，是群众和企业获得感最直接的体现；数据驾驶舱一屏展现数据管理成效，'
     '支撑省委省政府经济治理与产业调度的穿透式分析；数据直达基层，支撑业务协作、工作联动和流程优化。',
     '一件事供数满足率≥90%，支撑7大领域用证、20类证照跨省调用，驾驶舱覆盖6大专题，市州应用场景≥50个。'),
    ('释放要素——推动数据在更大范围有序流通',
     '共享、回流、开放三路并进，数据在省直部门、市州、国家和社会层面流通配置，自助用数机制让数据从“沉在库里”'
     '转为“用起来”，要素价值随之释放。',
     '全省开放目录突破1万、覆盖部门40个以上，自助用数占比95%，向重庆提供数据资源200个。'),
    ('守住底线——在安全可控中释放价值',
     '分类分级、加密保护、全程留痕和攻防实战检验，把数据安全底线管理与个人信息权益保护落到机制上，'
     '为数据价值释放提供信任基础。',
     '平台重大安全事故“零发生”、数据“零泄漏”，分类分级率、加密保护率、处置闭环率均100%。'),
]


def p4_card(slide, x, y, w, h, idx, title, body, kpi):
    rect(slide, x, y, w, h, BAND)
    rect(slide, x, y, w, 0.055, RED)
    tb(slide, x + 0.20, y + 0.16, 0.60, 0.28, f'{idx:02d}', 14, RED, True, kw=False)
    tb(slide, x + 0.74, y + 0.12, w - 0.96, 0.56, title, 13, RED_DEEP, True)
    # 正文区：h - 标题区 0.74 - 指标条 0.66 = 1.15in，最长正文（115字/22.9字每行≈6行）需 1.08in
    tb(slide, x + 0.20, y + 0.74, w - 0.40, h - 1.40, body, 11, INK, ls=1.18)
    # 指标条：浅一档底 + 左侧窄红条，数字标红
    rect(slide, x + 0.20, y + h - 0.60, w - 0.40, 0.50, BAND2)
    rect(slide, x + 0.20, y + h - 0.60, 0.035, 0.50, RED)
    # 窄卡指标文字最多（03 有 48 字），10.5pt 撑到 3 行 0.49in 正好卡在 0.50in 上限，
    # 会把「≥50个」挤成孤行。窄卡降到 10pt，2 行 0.33in，留出余量。
    ksz = 10.5 if w > 4.5 else 10.0
    tb(slide, x + 0.34, y + h - 0.60, w - 0.56, 0.50, kpi, ksz, GRAY,
       anchor=MSO_ANCHOR.MIDDLE, ls=1.12, num=True)


def build_p4(slide):
    clear(slide, keep_pn=True)
    header(slide, '项目建设目标及价值')
    rect(slide, 0.62, 1.06, 12.10, 0.58, BAND)
    rect(slide, 0.62, 1.06, 0.045, 0.58, RED)
    tb(slide, 0.86, 1.06, 11.75, 0.58, P4_LEAD, 12, INK, anchor=MSO_ANCHOR.MIDDLE, ls=1.2)

    # 上排 2 张宽卡（01 筑牢底座 / 02 源头治理），下排 3 张窄卡（03/04/05）
    # 宽卡一行 36 字、窄卡一行 23 字；把最长的 03 放在窄卡但给足行高（1.15in ≥ 1.08in）。
    card_h = 2.55
    y_top, y_bot = 1.76, 4.41
    w_wide = 5.95
    for i in range(2):
        p4_card(slide, 0.62 + i * (w_wide + 0.20), y_top, w_wide, card_h, i + 1, *P4[i])
    w_nar = 3.90
    for i in range(3):
        p4_card(slide, 0.62 + i * (w_nar + 0.20), y_bot, w_nar, card_h, i + 3, *P4[i + 2])
    hline(slide, 0.62, 12.72, 7.08, RED, 1.25)


# ────────────────────────────────── P19 风险
P19_ROWS = [
    ('进度风险',
     '上线压力：极短时间内完成核心功能上线，工作量大、并发度高。 联调接通延期：关联业务复杂、开发任务重，涉及多方联调，接通时间易延期。',
     '采用敏捷并行开发模式；安全与测评左移，开发阶段同步代码审计与安全基线检查，提前启动第三方软测、等保、密评预评估，边开发边整改。 安排开发人员驻场对接，保障里程碑进度不延误。'),
    ('外部依赖风险',
     '基础资源：需与云网资源申请，资源交付不确定。 多系统强依赖：国垂系统对接与数据回流堵点明显，交付时间长。',
     '提前申请云网资源，对建设内容进行排序，保障高优先级平台先行使用云资源。 由省直主管部门作为责任主体，专班会同部门推动，统一向对应国家部委申请数据回流。'),
    ('协同风险',
     '部门配合效率低：供数部门内部协同效率偏低。 市州对接配合：数据编目需市州配合级联协同，数据共享系统迁移，可能会涉及到业务迁移，需市州配合调整。',
     '督促部门明确一个牵头处室，统筹本部门数据需求的受理、审核、反馈，配备专职联络员，避免业务处室分散对外，减少专班人员反复对接成本。 联合省大数据中心对接人推动，先选配合度高的市州试点打样，形成样板后再全省推广，并对接里程碑进度按周汇报。'),
    ('数据风险',
     '数据可用性：部分部门数字化转型程度低，数据时效性不足、数据范围不全，源头数据质量不高，存在重点应用场景无法完全落地风险。 数据迁移：存量数据迁移量大、迁移窗口有限，存在数据不一致风险。',
     '配合省办公厅发函、点对点约谈、专班调度等方式，推动部门数字化转型、开展部门源头治理、健全数据校核纠错长效机制。 提前制定详细的数据迁移与回滚预案，实施分批迁移，迁移后进行全量对账校验，建立并轨运行机制。'),
]


def p19_richtext(slide, x, y, w, h, text, size, color):
    """正文：句首的小标签（「上线压力：」等）用深灰加粗，不用红色，避免红色泛滥。"""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.line_spacing = 1.28
    parts = text.split(' ')
    for k, part in enumerate(parts):
        if not part:
            continue
        if k:
            r = p.add_run(); r.text = ' '; style(r, size, color)
        if '：' in part:
            head, _, rest = part.partition('：')
            if len(head) <= 14:
                r = p.add_run(); r.text = head + '：'; style(r, size, GRAY, True)
                if rest:
                    r = p.add_run(); r.text = rest; style(r, size, color)
                continue
        r = p.add_run(); r.text = part; style(r, size, color)
    return box


def build_p19(slide):
    clear(slide, keep_pn=True)
    header(slide, '项目风险及应对')

    x_type, w_type = 0.62, 2.05
    x_risk, w_risk = 2.82, 3.55
    x_act, w_act = 6.52, 6.20
    head_y, head_h = 1.20, 0.46
    # 表头：浅底 + 深红加粗（不用白块图标，不用满条红）
    rect(slide, 0.62, head_y, 12.10, head_h, BAND2)
    for x, w, label in [(x_type, w_type, '风险类型'), (x_risk, w_risk, '风险内容'),
                        (x_act, w_act, '应对措施')]:
        tb(slide, x + 0.16, head_y, w - 0.24, head_h, label, 13.5, RED_DEEP, True,
           anchor=MSO_ANCHOR.MIDDLE, kw=False)
    hline(slide, 0.62, 12.72, head_y + head_h, RED, 1.25)

    # 四行：只用发丝线分隔，不用隔行色带
    row_y, row_h = 1.70, 1.25
    for i, (rt, risk, act) in enumerate(P19_ROWS):
        y = row_y + i * row_h
        # 风险类型：左侧 3px 红条 + 红字，不用整块红
        rect(slide, x_type, y + 0.16, 0.035, row_h - 0.32, RED)
        tb(slide, x_type + 0.18, y, w_type - 0.22, row_h, rt, 14.5, RED, True,
           anchor=MSO_ANCHOR.MIDDLE, kw=False)
        p19_richtext(slide, x_risk, y + 0.05, w_risk, row_h - 0.10, risk, 11.5, INK)
        p19_richtext(slide, x_act, y + 0.05, w_act, row_h - 0.10, act, 11.5, INK)
        if i < len(P19_ROWS) - 1:
            hline(slide, 0.62, 12.72, y + row_h, LINE, 0.5)
    hline(slide, 0.62, 12.72, row_y + len(P19_ROWS) * row_h, RED, 1.25)
    # 列分隔发丝线
    for x in (x_risk - 0.10, x_act - 0.10):
        ln = slide.shapes.add_connector(1, Inches(x), Inches(head_y + head_h),
                                        Inches(x), Inches(row_y + len(P19_ROWS) * row_h))
        ln.line.color.rgb = LINE; ln.line.width = Pt(0.5)


# ────────────────────────────────── P22 结束页
def build_p22(slide):
    clear(slide)
    rect(slide, 0, 0, 13.333, 7.5, WHITE)
    rect(slide, 0, 0, 13.333, 0.10, RED)
    tb(slide, 1.2, 2.72, 10.93, 1.05, '请各位领导批评指正', 46, RED_DEEP, True,
       PP_ALIGN.CENTER, kw=False)
    hline(slide, 5.27, 8.07, 4.05, RED, 1.25)
    tb(slide, 1.2, 4.35, 10.93, 0.42,
       '四川省数字政府项目（四川省一体化数据资源管理系统）', 15, GRAY, False,
       PP_ALIGN.CENTER, kw=False)
    tb(slide, 1.2, 4.83, 10.93, 0.36, '中国联合网络通信有限公司四川省分公司', 13, LIGHT, False,
       PP_ALIGN.CENTER, kw=False)


def main():
    src, out = sys.argv[1], sys.argv[2]
    prs = Presentation(src)
    build_p1(list(prs.slides)[0]);  print('P1  封面：三级层级 + 品牌色，结形用同色系方环重建')
    build_p4(list(prs.slides)[3]);  print('P4  五个方面：2+3 不等宽卡片，指标独立成条')
    build_p19(list(prs.slides)[18]); print('P19 风险：回归克制表式，去掉隔行色带与满屏红')
    build_p22(list(prs.slides)[21]); print('P22 结束页：白底极简收口')
    prs.save(out)
    print(f'已保存 → {out}')


if __name__ == '__main__':
    main()
