#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""递归渲染单页 pptx（支持 GROUP 坐标变换 / 图片 / 圆角 / 文字），用于看清别人做的版式。"""
import re
import sys, zipfile, os, io
from lxml import etree
from PIL import Image, ImageDraw, ImageFont

NS = {'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
      'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
EMU = 914400


def q(t):
    p, l = t.split(':')
    return '{%s}%s' % (NS[p], l)


_CACHE = {}


def find_font(px):
    px = max(6, int(round(px)))
    if px in _CACHE:
        return _CACHE[px]
    import glob
    cands = (glob.glob('/usr/share/fonts/**/NotoSansSC*', recursive=True) +
             glob.glob('/usr/share/fonts/**/NotoSansCJK*', recursive=True) +
             glob.glob('/usr/share/fonts/**/*CJK*', recursive=True))
    f = None
    for p in cands:
        try:
            f = ImageFont.truetype(p, px)
            break
        except Exception:
            continue
    if f is None:
        f = ImageFont.load_default()
    _CACHE[px] = f
    return f


def _bez(p0, p1, p2, p3, n=14):
    out = []
    for i in range(1, n + 1):
        t = i / n
        mt = 1 - t
        out.append((mt**3*p0[0] + 3*mt*mt*t*p1[0] + 3*mt*t*t*p2[0] + t**3*p3[0],
                    mt**3*p0[1] + 3*mt*mt*t*p1[1] + 3*mt*t*t*p2[1] + t**3*p3[1]))
    return out


def _custgeom_paths(el, x0, y0, w, h):
    """解析 a:custGeom 的 pathLst → 若干折线（已换算到画布像素）。"""
    cg = el.find('.//' + q('a:custGeom'))
    if cg is None:
        return []
    pl = cg.find(q('a:pathLst'))
    if pl is None:
        return []
    polys = []
    for pa in pl.findall(q('a:path')):
        pw = float(pa.get('w') or 1)
        ph = float(pa.get('h') or 1)
        sx, sy = w / pw, h / ph
        cur = []
        pos = None
        for cmd in pa:
            t = etree.QName(cmd).localname
            if t == 'moveTo':
                if len(cur) > 1:
                    polys.append(cur)
                pt = cmd.find(q('a:pt'))
                pos = (x0 + float(pt.get('x')) * sx, y0 + float(pt.get('y')) * sy)
                cur = [pos]
            elif t == 'lnTo':
                pt = cmd.find(q('a:pt'))
                pos = (x0 + float(pt.get('x')) * sx, y0 + float(pt.get('y')) * sy)
                cur.append(pos)
            elif t == 'cubicBezTo':
                pts = cmd.findall(q('a:pt'))
                c = [(x0 + float(p_.get('x')) * sx, y0 + float(p_.get('y')) * sy) for p_ in pts]
                cur.extend(_bez(pos, c[0], c[1], c[2]))
                pos = c[2]
            elif t == 'close':
                if cur:
                    cur.append(cur[0])
        if len(cur) > 1:
            polys.append(cur)
    return polys


def _clean(t):
    """去掉换行/软回车等 PIL 无法测量的字符（textlength 遇换行会直接抛 ValueError）"""
    if not t:
        return t
    return re.sub(r'[\r\n\x0b\x0c]+', ' ', t).strip()


def render(pptx, out, width=2000):
    z = zipfile.ZipFile(pptx)
    slide = [n for n in z.namelist() if n.startswith('ppt/slides/slide') and n.endswith('.xml')][0]
    rels = slide.replace('slides/', 'slides/_rels/') + '.rels'
    relmap = {}
    if rels in z.namelist():
        for rel in etree.fromstring(z.read(rels)):
            relmap[rel.get('Id')] = rel.get('Target')
    root = etree.fromstring(z.read(slide))
    H = int(width * 7.5 / 13.3333)
    img = Image.new('RGB', (width, H), 'white')
    dr = ImageDraw.Draw(img)
    S = width / 13.3333

    def relmedia(rid):
        t = relmap.get(rid, '')
        if not t:
            return None
        n = 'ppt/' + t[3:] if t.startswith('../') else os.path.normpath('ppt/slides/' + t)
        return n if n in z.namelist() else None

    def draw_el(el, T):
        tx, ty, sx, sy, px, py = T
        xf = el.find('.//' + q('a:xfrm'))
        if xf is None:
            return
        o, e = xf.find(q('a:off')), xf.find(q('a:ext'))
        if o is None or e is None:
            return
        X = (int(o.get('x')) - px) * sx + tx
        Y = (int(o.get('y')) - py) * sy + ty
        W = int(e.get('cx')) * sx
        Hh = int(e.get('cy')) * sy
        X0, Y0, X1, Y1 = (X / EMU * S, Y / EMU * S, (X + W) / EMU * S, (Y + Hh) / EMU * S)
        tag = etree.QName(el).localname
        if tag == 'pic':
            blip = el.find('.//' + q('a:blip'))
            if blip is not None:
                m = relmedia(blip.get(q('r:embed')))
                if m:
                    try:
                        im2 = Image.open(io.BytesIO(z.read(m))).convert('RGBA')
                        w2, h2 = max(1, int(X1 - X0)), max(1, int(Y1 - Y0))
                        im2 = im2.resize((w2, h2), Image.LANCZOS)
                        img.paste(im2, (int(X0), int(Y0)), im2)
                    except Exception:
                        pass
            return
        sp_pr = el.find(q('p:spPr'))
        fill = ln = None
        if sp_pr is not None:
            sf = sp_pr.find(q('a:solidFill'))
            if sf is not None:
                c = sf.find(q('a:srgbClr'))
                if c is not None:
                    fill = '#' + c.get('val')
            lnel = sp_pr.find(q('a:ln'))
            if lnel is not None:
                lf = lnel.find(q('a:solidFill'))
                if lf is not None:
                    c = lf.find(q('a:srgbClr'))
                    if c is not None:
                        ln = ('#' + c.get('val'), max(1, int(int(lnel.get('w', '12700')) / 12700)))
        polys = _custgeom_paths(el, X0, Y0, X1 - X0, Y1 - Y0)
        if polys:
            bw = max(1, int(round(ln[1] * S / 72))) if ln else 1
            for poly in polys:
                if len(poly) > 1:
                    dr.line(poly, fill=(ln[0] if ln else '#000000'), width=bw, joint='curve')
            return
        if fill or ln:
            geom = el.find('.//' + q('a:prstGeom'))
            prst = geom.get('prst') if geom is not None else 'rect'
            bw = ln[1] if ln else 0
            ol = ln[0] if ln else None
            if abs(X1 - X0) > 0.5 and abs(Y1 - Y0) > 0.5:
                if prst in ('ellipse', 'oval'):
                    dr.ellipse([X0, Y0, X1, Y1], fill=fill, outline=ol, width=bw)
                elif prst == 'roundRect':
                    dr.rounded_rectangle([X0, Y0, X1, Y1],
                                         radius=min(X1 - X0, Y1 - Y0) * 0.16,
                                         fill=fill, outline=ol, width=bw)
                else:
                    dr.rectangle([X0, Y0, X1, Y1], fill=fill, outline=ol, width=bw)
        tb = el.find(q('p:txBody'))
        if tb is None:
            return
        cy = Y0 + 2
        boxw = max(10, X1 - X0)
        for p in tb.findall(q('a:p')):
            runs = p.findall(q('a:r'))
            txt = _clean(''.join((r.findtext(q('a:t')) or '') for r in runs))
            if not txt.strip():
                continue
            sz, col = 10.0, '#000000'
            for r in runs:
                rPr = r.find(q('a:rPr'))
                if rPr is not None:
                    if rPr.get('sz'):
                        sz = int(rPr.get('sz')) / 100
                    sf = rPr.find(q('a:solidFill'))
                    if sf is not None:
                        c = sf.find(q('a:srgbClr'))
                        if c is not None:
                            col = '#' + c.get('val')
            pPr = p.find(q('a:pPr'))
            center = pPr is not None and pPr.get('algn') == 'ctr'
            fnt = find_font(sz / 72 * S)
            cur, wrapped = '', []
            for ch in txt:
                if dr.textlength(cur + ch, font=fnt) > boxw and cur:
                    wrapped.append(cur); cur = ch
                else:
                    cur += ch
            wrapped.append(cur)
            for w_ in wrapped:
                if w_.strip():
                    tw = dr.textlength(w_, font=fnt)
                    dx = X0 + (boxw - tw) / 2 if center else X0
                    dr.text((dx, cy), w_, font=fnt, fill=col)
                cy += sz / 72 * S * 1.32

    tree = root.find('.//' + q('p:spTree'))

    def walk(node, T):
        tx, ty, sx, sy, px, py = T
        for el in node:
            tag = etree.QName(el).localname
            if tag == 'grpSp':
                gxf = el.find(q('p:grpSpPr') + '/' + q('a:xfrm'))
                if gxf is None:
                    gxf = el.find('.//' + q('a:xfrm'))
                n = (tx, ty, sx, sy, px, py)
                if gxf is not None:
                    o = gxf.find(q('a:off')); e = gxf.find(q('a:ext'))
                    co = gxf.find(q('a:chOff')); ce = gxf.find(q('a:chExt'))
                    if None not in (o, e, co, ce):
                        ox, oy = int(o.get('x')), int(o.get('y'))
                        gcx, gcy = int(e.get('cx')), int(e.get('cy'))
                        chx, chy = int(co.get('x')), int(co.get('y'))
                        chcx = int(ce.get('cx')) or 1
                        chcy = int(ce.get('cy')) or 1
                        n = (tx + (ox - px) * sx, ty + (oy - py) * sy,
                             sx * gcx / chcx, sy * gcy / chcy, chx, chy)
                walk(el, n)
            elif tag in ('sp', 'pic', 'cxnSp', 'graphicFrame'):
                draw_el(el, T)

    walk(tree, (0, 0, 1.0, 1.0, 0, 0))
    img.save(out)
    print('  →', out, img.size)


if __name__ == '__main__':
    render(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2000)
