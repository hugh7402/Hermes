#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""pptx → PNG 近似预览器（不需要 soffice / libreoffice）

用途：拿到一份已有 .pptx（beautify、套模板、审阅客户文件）时，先把它渲染成图看清楚，
避免盲改。按形状几何用 PIL 直接画，不追求像素级还原，够判断：文字墙有多密、有无重叠、
字号是否偏小、配色是否统一、留白够不够、有没有越界。

用法：
    python3 pptx_preview.py <in.pptx> <outdir> [--width 1500] [--slides 1,3,19]

刻意不做的事（判断版式前必须知道，否则会把渲染器缺陷当成设计缺陷）：
  - 不处理 vertical_anchor：文字一律从框顶往下画，居中/底对齐的框看起来都像顶对齐
  - 宽或高为 0 的连接线/发丝线不画
  - 不处理阴影、渐变、自动缩放（normAutofit）、艺术字
  - 粗体需要系统里有 Bold 字重文件，否则回退到 Regular，看起来「没加粗」是假象
"""
import argparse
import io
import pathlib

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN

# ⚠️ 这些路径必须包含带 CJK 字形的字体，否则中文会渲成一排方块（tofu）。
#    找字体用 fc-match -f '%{file}\n' "Noto Sans SC"，别靠猜 /usr/share/fonts 下的路径。
FONT_CANDIDATES = [
    '/opt/data/home/.fonts/NotoSansCJKsc-Regular.otf',
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/opentype/noto/NotoSansSC-Regular.otf',
    '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
]
BOLD_CANDIDATES = [
    '/opt/data/home/.fonts/NotoSansCJKsc-Bold.otf',
    '/opt/data/home/.fonts/NotoSansCJKsc-Regular.otf',
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',
    '/usr/share/fonts/opentype/noto/NotoSansSC-Bold.otf',
]

_font_cache = {}


def find_font(bold=False):
    for p in (BOLD_CANDIDATES if bold else FONT_CANDIDATES):
        if pathlib.Path(p).exists():
            return p
    for p in FONT_CANDIDATES:
        if pathlib.Path(p).exists():
            return p
    return None


def get_font(size_px, bold=False):
    key = (int(size_px), bold)
    if key in _font_cache:
        return _font_cache[key]
    path = find_font(bold)
    try:
        f = ImageFont.truetype(path, max(6, int(size_px))) if path else ImageFont.load_default()
    except Exception:
        f = ImageFont.load_default()
    _font_cache[key] = f
    return f


def rgb_of(color_obj, default=None):
    try:
        if color_obj is None or color_obj.type is None:
            return default
        v = color_obj.rgb
        return (v[0], v[1], v[2])
    except Exception:
        return default


def text_width(s, font):
    try:
        return font.getlength(s)
    except Exception:
        return len(s) * font.size * 0.6


def wrap_cn(text, font, max_w):
    """按像素宽度折行；中文按字断，够用且不会丢字。"""
    if not text:
        return ['']
    lines, cur = [], ''
    for ch in text:
        trial = cur + ch
        if text_width(trial, font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def draw_text_frame(d, tf, box, scale):
    left, top, w, h = box
    if w <= 1:
        return
    items = []
    for para in tf.paragraphs:
        runs = [r for r in para.runs if (r.text or '').strip()] or list(para.runs)
        if not runs:
            items.append(None)
            continue
        size_pt, color, bold = None, (0, 0, 0), False
        for r in runs:
            if r.font.size and size_pt is None:
                size_pt = r.font.size.pt
            c = rgb_of(r.font.color, None)
            if c and color == (0, 0, 0):
                color = c
        bold = any(bool(r.font.bold) for r in runs)
        text = ''.join((r.text or '') for r in runs)
        items.append((text, size_pt or 12, color, para.alignment, bold))

    base = (items[0][1] if items and items[0] else 12) * scale * 12700
    y = top
    for it in items:
        if it is None:
            y += base * 0.8
            continue
        text, size_pt, color, align, bold = it
        size_px = max(6, int(size_pt * 12700 * scale))
        font = get_font(size_px, bold)
        lh = int(size_px * 1.32)
        for ln in wrap_cn(text, font, w - 4):
            tw = text_width(ln, font)
            if align == PP_ALIGN.CENTER:
                x = left + (w - tw) / 2
            elif align == PP_ALIGN.RIGHT:
                x = left + w - tw
            else:
                x = left + 2
            try:
                d.text((x, y), ln, font=font, fill=color)
            except Exception:
                pass
            y += lh


def draw_shape(d, sh, scale, imgdir):
    try:
        left = int(sh.left * scale) if sh.left is not None else 0
        top = int(sh.top * scale) if sh.top is not None else 0
        w = int(sh.width * scale) if sh.width is not None else 0
        h = int(sh.height * scale) if sh.height is not None else 0
    except Exception:
        return
    box = (left, top, w, h)
    st = sh.shape_type

    if st == MSO_SHAPE_TYPE.GROUP:
        for sub in sh.shapes:
            draw_shape(d, sub, scale, imgdir)
        return

    if st == MSO_SHAPE_TYPE.PICTURE:
        try:
            im = Image.open(io.BytesIO(sh.image.blob)).convert('RGBA')
            im = im.resize((max(1, w), max(1, h)))
            d._image.paste(im, (left, top), im)
        except Exception:
            d.rectangle([left, top, left + w, top + h], outline=(180, 180, 180))
        return

    if getattr(sh, 'has_table', False):
        # 🚨 表格必须按 tbl.rows[i].height / tbl.columns[j].width 的真实比例切分，
        #    并读出单元格填充/边框/字号。曾用 h/rows、w/cols 均分且只画文字，
        #    结果：逐行设的行高（如把拥挤行加到 0.86in）看起来和别的行一样高、
        #    表头浅底和隔行底纹完全看不见 —— 据此判「表头没层级、行还是挤」，
        #    其实全是渲染器缺陷，会白改一轮。
        try:
            from pptx.oxml.ns import qn as _qn
            tbl = sh.table
            rows, cols = len(tbl.rows), len(tbl.columns)
            tot_h = sum((r.height or 0) for r in tbl.rows) or 1
            tot_w = sum((c.width or 0) for c in tbl.columns) or 1
            ys = [top]
            for r in tbl.rows:
                ys.append(ys[-1] + (r.height or 0) / tot_h * h)
            xs = [left]
            for c in tbl.columns:
                xs.append(xs[-1] + (c.width or 0) / tot_w * w)

            def _edge(tcPr, tag):
                if tcPr is None:
                    return None, 0
                ln = tcPr.find(_qn(tag))
                if ln is None:
                    return None, 0
                wd = int(ln.get('w') or 0)
                sf = ln.find(_qn('a:solidFill'))
                if wd <= 0 or sf is None:
                    return None, 0
                s = sf.find(_qn('a:srgbClr'))
                if s is None:
                    return None, 0
                # 🚨 PIL 的 line(fill=) 不认不带 '#' 的十六进制串（'C00000' 会被当颜色名报错），
                #    必须转成 (r,g,b)。原先直接返回字符串，异常被外层 except 吞掉，
                #    表现为「只画出第一个单元格」—— 看到这种症状先怀疑循环内有异常被吞。
                hx = s.get('val')
                return tuple(int(hx[k:k + 2], 16) for k in (0, 2, 4)), wd

            for i in range(rows):
                for j in range(cols):
                    x0, x1, y0, y1 = xs[j], xs[j + 1], ys[i], ys[i + 1]
                    try:
                        cell = tbl.cell(i, j)
                    except Exception:
                        continue
                    cfill = None
                    try:
                        if cell.fill.type is not None and int(cell.fill.type) == 1:
                            cfill = rgb_of(cell.fill.fore_color, None)
                    except Exception:
                        cfill = None
                    d.rectangle([x0, y0, x1, y1], fill=cfill)
                    tcPr = cell._tc.find(_qn('a:tcPr'))
                    for tag, seg in (('a:lnT', (x0, y0, x1, y0)),
                                     ('a:lnB', (x0, y1, x1, y1)),
                                     ('a:lnL', (x0, y0, x0, y1)),
                                     ('a:lnR', (x1, y0, x1, y1))):
                        col, wd = _edge(tcPr, tag)
                        if col:
                            d.line(seg, fill=col, width=max(1, int(wd / 6350)))
                    try:
                        if cell.text_frame.text.strip():
                            draw_text_frame(d, cell.text_frame,
                                            (x0, y0, x1 - x0, y1 - y0), scale)
                    except Exception:
                        pass
        except Exception:
            pass
        return

    # 🚨 .fore_color 在 _NoFill/_NoneFill 上会直接抛 TypeError，必须在取值处兜住。
    #    写成 rgb_of(getattr(sh,'fill',None).fore_color, ...) 会在实参求值阶段就炸，
    #    rgb_of 根本没机会兜住 —— 结果整页文字全被吞掉，渲染出来几乎空白。
    fill = None
    try:
        if sh.fill.type is not None and int(sh.fill.type) == 1:   # MSO_FILL.SOLID
            fill = rgb_of(sh.fill.fore_color, None)
    except Exception:
        fill = None
    line_col = None
    try:
        if sh.line.fill.type is not None and int(sh.line.fill.type) == 1:
            line_col = rgb_of(sh.line.color, None)
    except Exception:
        line_col = None

    if w > 0 and h > 0 and (fill or line_col):
        d.rectangle([left, top, left + w, top + h], fill=fill, outline=line_col)
    if getattr(sh, 'has_text_frame', False):
        try:
            txt = sh.text_frame.text
        except Exception:
            txt = ''
        if txt.strip():
            draw_text_frame(d, sh.text_frame, box, scale)


def render(pptx_path, outdir, width=1500, only=None):
    pathlib.Path(outdir).mkdir(parents=True, exist_ok=True)
    prs = Presentation(pptx_path)
    scale = width / prs.slide_width
    height = int(prs.slide_height * scale)
    outs = []
    for i, slide in enumerate(prs.slides, 1):
        if only and i not in only:
            continue
        img = Image.new('RGB', (width, height), (255, 255, 255))
        d = ImageDraw.Draw(img)
        # ImageDraw.Draw 已经把 PIL image 存在 d._image 上，图片粘贴直接用它
        try:
            c = rgb_of(slide.background.fill.fore_color, (255, 255, 255))
            if c:
                d.rectangle([0, 0, width, height], fill=c)
        except Exception:
            pass
        for sh in slide.shapes:
            try:
                draw_shape(d, sh, scale, outdir)
            except Exception:
                continue
        out = pathlib.Path(outdir) / f'slide_{i:02d}.png'
        img.save(out)
        outs.append(str(out))
    return outs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pptx')
    ap.add_argument('outdir')
    ap.add_argument('--width', type=int, default=1500)
    ap.add_argument('--slides', default='')
    a = ap.parse_args()
    only = {int(x) for x in a.slides.split(',') if x.strip()} if a.slides else None
    outs = render(a.pptx, a.outdir, a.width, only)
    print(f'渲染 {len(outs)} 页 → {a.outdir}')
    for o in outs:
        print(' ', o)


if __name__ == '__main__':
    main()
