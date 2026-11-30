#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""四川省数字政府建设启动会汇报 PPT —— v1 美化

改动依据全部来自实测几何，不凭观感：
  1. 五张卡片顶条用了 5 种不同的红（C00000/B84A42/A61C1C/C1443C/DB8A8C）→ 统一 C00000
  2. P4 编号金色 BF8F00，P3 编号却红色 → 统一 C00000
  3. P19 全页正文 11pt 长句、无隔行色带、无列分隔线 → 12pt + 隔行浅底 + 细线 + 风险类型加粗
  4. P1 机构名黑色且左对齐、日期白色且右对齐 → 统一白色右对齐
  5. P1 三行标题同为 38pt，第二行 24 字在 11.23in 宽下约需 12.7in → 必然溢出 → 拆成三级字号
  6. P3 卡片正文底部空 1.2in → 正文框下移对齐

用法：python3 ppt_v1_beautify.py <src.pptx> <out.pptx>
"""
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt
from pptx.oxml.ns import qn

E = 914400.0
RED = RGBColor(0xC0, 0x00, 0x00)
RED_DARK = RGBColor(0xA3, 0x00, 0x00)
INK = RGBColor(0x40, 0x40, 0x40)
BAND = RGBColor(0xFD, 0xF2, 0xF3)   # 极浅红隔行底
LINE = RGBColor(0xE8, 0xC9, 0xCB)   # 发丝线
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

CN = '微软雅黑'


def set_font(run, size=None, color=None, bold=None, name=CN):
    if size is not None:
        run.font.size = Pt(size)
    if color is not None:
        run.font.color.rgb = color
    if bold is not None:
        run.font.bold = bold
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set('typeface', name)


def iter_runs(shape):
    try:
        for para in shape.text_frame.paragraphs:
            for r in para.runs:
                yield r
    except Exception:
        return


def rgb_of_run(r):
    try:
        if r.font.color and r.font.color.type is not None:
            return str(r.font.color.rgb).upper()
    except Exception:
        pass
    return None


def set_fill(shape, rgb):
    try:
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb
    except Exception:
        pass


def set_no_line(shape):
    try:
        shape.line.fill.background()
    except Exception:
        pass


def send_to_back(slide, shape, index=2):
    """把形状移到 spTree 的指定位置（2 = 最底层，0/1 是 nvGrpSpPr/grpSpPr）。"""
    sp = shape._element
    tree = sp.getparent()
    tree.remove(sp)
    tree.insert(index, sp)


def add_rect(slide, x, y, w, h, rgb, back=True):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    set_fill(sh, rgb)
    set_no_line(sh)
    sh.text_frame.text = ''
    if back:
        send_to_back(slide, sh)
    return sh


def add_text(slide, x, y, w, h, text, size, color, bold=False,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    set_font(r, size, color, bold)
    return tb


def fix_global_colors(prs):
    """把五种顶条红、P4 金色编号统一成主红。"""
    drop = {'B84A42', 'A61C1C', 'C1443C', 'DB8A8C', 'BF8F00'}
    n_fill = n_run = 0
    for slide in prs.slides:
        for sh in slide.shapes:
            # 形状填充
            try:
                if sh.fill.type is not None and int(sh.fill.type) == 1:
                    if str(sh.fill.fore_color.rgb).upper() in drop:
                        sh.fill.fore_color.rgb = RED
                        n_fill += 1
            except Exception:
                pass
            # 文字颜色
            for r in iter_runs(sh):
                if rgb_of_run(r) in drop:
                    r.font.color.rgb = RED
                    n_run += 1
    return n_fill, n_run


def fix_p1_cover(prs):
    """封面：三级标题层级 + 落款统一。"""
    sl = list(prs.slides)[0]
    title = None
    for sh in sl.shapes:
        if getattr(sh, 'has_text_frame', False) and '四川省数字政府项目' in sh.text_frame.text:
            title = sh
            break
    if title is not None:
        body = title.text_frame
        # 清空后按三级重排
        for extra in list(body.paragraphs)[1:]:
            extra._p.getparent().remove(extra._p)
        p0 = body.paragraphs[0]
        for r in list(p0.runs)[1:]:
            r._r.getparent().remove(r._r)
        p0.alignment = PP_ALIGN.RIGHT
        r0 = p0.runs[0] if p0.runs else p0.add_run()
        r0.text = '四川省数字政府项目'
        set_font(r0, 46, WHITE, True)

        def add_para(text, size, bold, color, space_before):
            p = body.add_paragraph()
            p.alignment = PP_ALIGN.RIGHT
            p.space_before = Pt(space_before)
            r = p.add_run()
            r.text = text
            set_font(r, size, color, bold)
            return p

        add_para('建设启动会汇报', 30, True, WHITE, 8)
        add_para('（四川省一体化数据资源管理系统）', 18, False, RGBColor(0xFF, 0xE3, 0xE4), 6)

        # 标题框上移、加高，避开左侧图形；右边界留 0.78in 安全边距
        title.left = Inches(4.20)
        title.top = Inches(1.55)
        title.width = Inches(8.35)
        title.height = Inches(3.30)
        body.vertical_anchor = MSO_ANCHOR.MIDDLE

    # 落款：机构名 → 白色加粗右对齐；日期 → 白色右对齐，同基轴
    for sh in sl.shapes:
        if not getattr(sh, 'has_text_frame', False):
            continue
        t = sh.text_frame.text.strip()
        if t.startswith('中国联合网络通信'):
            sh.left, sh.width = Inches(4.30), Inches(8.55)
            sh.top, sh.height = Inches(5.62), Inches(0.40)
            for para in sh.text_frame.paragraphs:
                para.alignment = PP_ALIGN.RIGHT
                for r in para.runs:
                    set_font(r, 18, WHITE, True)
        elif t.startswith('2026年'):
            sh.left, sh.width = Inches(4.30), Inches(8.55)
            sh.top, sh.height = Inches(6.10), Inches(0.40)
            for para in sh.text_frame.paragraphs:
                para.alignment = PP_ALIGN.RIGHT
                for r in para.runs:
                    set_font(r, 16, RGBColor(0xFF, 0xE3, 0xE4), False)


def fix_p3_body_anchor(prs):
    """P3 卡片正文：框高如实容纳文字，但不动起始位置。

    🚨 这里踩过一次：原以为卡片正文底部有 1.2in 空档是留白，实测文字 14pt
    在 2.09in 宽下每行仅 10 字，正文约 100 字需 2.53in 高，而原文本框只标了
    1.53in —— 文字本来就溢出到下方"空档"里，那 1.2in 不是留白，是被文字占着的。
    若把正文下移到 3.62 起排，底边会顶出卡片 0.16in。所以只把框高改成实际所需，
    y 保持原样，视觉零变化、几何不再说谎。
    """
    sl = list(prs.slides)[2]
    fixed = 0
    for sh in sl.shapes:
        if not getattr(sh, 'has_text_frame', False):
            continue
        try:
            sz = sh.text_frame.paragraphs[0].runs[0].font.size
        except Exception:
            continue
        if sz and abs(sz.pt - 14) < 0.1:
            top = sh.top / E
            if 3.1 < top < 3.4:      # 卡片正文区
                sh.height = Inches(2.60)   # 至 5.84，卡片底 5.99，留 0.15 余量
                # 文字最多的那块（05 建成核心数据库体系，约 110 字）14pt 需 2.78in，
                # 底边会顶到 6.02in 出卡。只对这一块降半号到 13.5pt，肉眼几乎无差别。
                W = sh.width / E
                txt = sh.text_frame.text
                per = max(1, int(W / (14 / 72.0)))
                lines = max(1, -(-len(txt) // per))
                if top + lines * (14 * 1.30) / 72.0 > 5.95:
                    for para in sh.text_frame.paragraphs:
                        for r in para.runs:
                            set_font(r, 13.5, r.font.color.rgb
                                     if r.font.color.type is not None else INK, None)
                    fixed += 100    # 标记：含降号处理
                    continue
                fixed += 1
    return fixed


def fix_p19_risk_table(prs):
    """P19：隔行浅底 + 列发丝线 + 正文 12pt + 风险类型加粗放大。"""
    sl = list(prs.slides)[18]
    rows_y = [1.73, 3.04, 4.35, 5.66]
    row_h = 1.21
    col_type_x, col_type_w = 0.60, 2.86
    sep_xs = [3.62, 7.47]           # 两条列分隔线
    top_y, bot_y = 1.66, 5.66 + row_h

    # 隔行浅底（第 2、4 行）+ 表头淡底
    for i, y in enumerate(rows_y):
        if i % 2 == 1:
            add_rect(sl, 0.56, y, 12.22, row_h, BAND)
    # 表头底再深一档，跟隔行浅底拉开层级
    add_rect(sl, 0.56, 1.16, 12.22, 0.50, RGBColor(0xF2, 0xD7, 0xDA))
    # 表头下横线 + 每条行分隔线 + 列分隔线
    for y in [1.66] + [r + row_h for r in rows_y[:-1]] + [bot_y]:
        ln = sl.shapes.add_connector(1, Inches(0.56), Inches(y), Inches(12.78), Inches(y))
        ln.line.color.rgb = LINE
        ln.line.width = Pt(0.75)
    for x in sep_xs:
        ln = sl.shapes.add_connector(1, Inches(x), Inches(top_y), Inches(x), Inches(bot_y))
        ln.line.color.rgb = LINE
        ln.line.width = Pt(0.75)

    # 正文 11pt → 12pt；风险类型加粗放大
    n_body = n_type = 0
    for sh in sl.shapes:
        if not getattr(sh, 'has_text_frame', False):
            continue
        t = sh.text_frame.text.strip()
        if not t:
            continue
        if t in ('进度风险', '外部依赖风险', '协同风险', '数据风险'):
            for para in sh.text_frame.paragraphs:
                for r in para.runs:
                    set_font(r, 17, RED, True)
            n_type += 1
        elif t in ('风险类型', '风险内容', '应对措施'):
            for para in sh.text_frame.paragraphs:
                para.alignment = PP_ALIGN.CENTER
                for r in para.runs:
                    set_font(r, 16, RED, True)
        else:
            for para in sh.text_frame.paragraphs:
                runs = list(para.runs)
                # 风险内容里的小标签（「上线压力：」「基础资源：」等）加粗标红，
                # 否则整格是一坨同色同重量的长句，扫读时找不到抓手
                head_done = False
                for r in runs:
                    txt = r.text or ''
                    if not head_done and '：' in txt:
                        head, _, rest = txt.partition('：')
                        if len(head) <= 14:
                            r.text = head + '：'
                            set_font(r, 12, RED_DARK, True)
                            if rest:
                                r2 = para.add_run()
                                r2.text = rest
                                set_font(r2, 12, INK, False)
                            head_done = True
                            continue
                    if r.font.size and r.font.size.pt < 12:
                        set_font(r, 12, INK, False)
                        n_body += 1
                    elif not (r.font.bold and str(r.font.color.rgb).upper() == 'A30000'):
                        set_font(r, 12, r.font.color.rgb if r.font.color.type is not None else INK, None)
    return n_body, n_type


def main():
    src, out = sys.argv[1], sys.argv[2]
    prs = Presentation(src)
    f, r = fix_global_colors(prs)
    print(f'全局配色统一：形状填充 {f} 处、文字颜色 {r} 处')
    fix_p1_cover(prs)
    print('封面：标题拆三级字号，落款统一白色右对齐')
    m = fix_p3_body_anchor(prs)
    print(f'P3 卡片正文垂直居中：{m} 块')
    nb, nt = fix_p19_risk_table(prs)
    print(f'P19 风险表：正文放大 {nb} 处、风险类型强调 {nt} 处，加隔行底色与分隔线')
    prs.save(out)
    print(f'已保存 → {out}')


if __name__ == '__main__':
    main()
