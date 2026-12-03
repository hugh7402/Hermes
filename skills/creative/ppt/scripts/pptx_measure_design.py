#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""设计语言测量器 —— 把一份参考 pptx 拆成数值表。

用于「照别人这个风格来」「你做的太 AI 味」这类任务：先量出真值，再复刻。
输出：底色 / 色板频次 / 字体与字号分布 / PICTURE 数 / 实心填充面积占比 /
      逐元素真实坐标（已做 GROUP 变换）。

用法:
    python3 pptx_measure_design.py <file.pptx> [--slide 1] [--geo] [--max 120]

要点（踩过的坑）:
  * GROUP 内元素的 off/ext 是「子坐标系」，必须用 grpSpPr/a:xfrm 的
    off+ext 与 chOff+chExt 逐层变换，否则递归出来全是 0。
  * 配色必须实测。肉眼看是「正红」的强调色，实测常常是砖红；底色也很少是纯白。
  * 文件大不代表内容多：几 MB 常是 ppt/fonts/*.fntdata 嵌入字体。
"""
import sys
import zipfile
from collections import Counter
from lxml import etree

NS_A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
NS_P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
NS_R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
EMU = 914400
PW, PH = 13.3333, 7.5


def q(t):
    p, l = t.split(':')
    return '{%s}%s' % ({'a': NS_A, 'p': NS_P, 'r': NS_R}[p], l)


def solid_color(el, path):
    f = el.find(path)
    if f is None:
        return None
    c = f.find(q('a:srgbClr'))
    return '#' + c.get('val').upper() if c is not None else None


def measure(path, slide_no=1, want_geo=False, max_geo=120):
    z = zipfile.ZipFile(path)
    slides = sorted(n for n in z.namelist()
                    if n.startswith('ppt/slides/slide') and n.endswith('.xml'))
    target = 'ppt/slides/slide%d.xml' % slide_no
    if target not in z.namelist():
        print('  没找到 %s，可选：%s' % (target, ', '.join(slides)))
        return

    # 部件体积：区分真内容与嵌入字体
    items = [(n, z.getinfo(n).file_size) for n in z.namelist() if not n.endswith('/')]
    items.sort(key=lambda x: -x[1])
    print('══ 部件体积 top5 ══')
    for n, s in items[:5]:
        print('  %8.2f MB  %s' % (s / 1048576, n))
    fonts = sum(s for n, s in items if n.startswith('ppt/fonts/'))
    media = [(n, s) for n, s in items if n.startswith('ppt/media/')]
    if fonts:
        print('  ⚠ 嵌入字体共 %.2f MB —— 文件大不代表内容多' % (fonts / 1048576))
    print('  media %d 个，合计 %.0f KB' % (len(media), sum(s for _, s in media) / 1024))

    xml = z.read(target).decode('utf-8', 'ignore')
    print('\n══ 色板频次（前 20）══')
    cnt = Counter(x.upper() for x in __import__('re').findall(
        r'srgbClr val="([0-9A-Fa-f]{6})"', xml))
    for c, n in cnt.most_common(20):
        print('  #%s  %d 次' % (c, n))

    print('\n══ 字体 ══')
    for f, n in Counter(__import__('re').findall(r'typeface="([^"]+)"', xml)).most_common(8):
        print('  %-28s %d 次' % (f, n))
    print('\n══ 字号档 ══')
    for s, n in Counter(int(x) / 100 for x in __import__('re').findall(r'sz="(\d+)"', xml)).most_common(14):
        print('  %5.2f pt  %d 次' % (s, n))

    root = etree.fromstring(z.read(target))
    stats = {'shape': 0, 'pic': 0, 'fill': 0, 'fill_area': 0.0, 'grp': 0}
    rows = []

    def walk(node, tx, ty, sx, sy, px, py, depth=0):
        for el in node:
            tag = etree.QName(el).localname
            if tag == 'grpSp':
                stats['grp'] += 1
                gxf = el.find(q('p:grpSpPr') + '/' + q('a:xfrm'))
                n = (tx, ty, sx, sy, px, py)
                if gxf is not None:
                    o, e = gxf.find(q('a:off')), gxf.find(q('a:ext'))
                    co, ce = gxf.find(q('a:chOff')), gxf.find(q('a:chExt'))
                    if None not in (o, e, co, ce):
                        ox, oy = int(o.get('x')), int(o.get('y'))
                        gcx, gcy = int(e.get('cx')), int(e.get('cy'))
                        chx, chy = int(co.get('x')), int(co.get('y'))
                        chcx = int(ce.get('cx')) or 1
                        chcy = int(ce.get('cy')) or 1
                        n = (tx + (ox - px) * sx, ty + (oy - py) * sy,
                             sx * gcx / chcx, sy * gcy / chcy, chx, chy)
                walk(el, *n, depth=depth + 1)
                continue
            if tag not in ('sp', 'pic', 'cxnSp'):
                continue
            xf = el.find('.//' + q('a:xfrm'))
            if xf is None:
                continue
            o, e = xf.find(q('a:off')), xf.find(q('a:ext'))
            if o is None or e is None:
                continue
            X = (int(o.get('x')) - px) * sx + tx
            Y = (int(o.get('y')) - py) * sy + ty
            W = int(e.get('cx')) * sx
            H = int(e.get('cy')) * sy
            x0, y0, w, h = X / EMU, Y / EMU, W / EMU, H / EMU
            stats['shape'] += 1
            if tag == 'pic':
                stats['pic'] += 1
            spr = el.find(q('p:spPr'))
            fill = solid_color(spr, q('a:solidFill')) if spr is not None else None
            line = lw = None
            if spr is not None:
                ln = spr.find(q('a:ln'))
                if ln is not None:
                    line = solid_color(ln, q('a:solidFill'))
                    if ln.get('w'):
                        lw = int(ln.get('w')) / 12700
            if fill:
                stats['fill'] += 1
                stats['fill_area'] += w * h
            geom = el.find('.//' + q('a:prstGeom'))
            prst = geom.get('prst') if geom is not None else ('pic' if tag == 'pic' else '?')
            txt = ''
            szs = set()
            tb = el.find(q('p:txBody'))
            if tb is not None:
                parts = []
                for p in tb.findall(q('a:p')):
                    s = ''.join((r.findtext(q('a:t')) or '') for r in p.findall(q('a:r')))
                    if s.strip():
                        parts.append(s)
                txt = ' / '.join(parts)
                for r in tb.findall('.//' + q('a:r')):
                    rPr = r.find(q('a:rPr'))
                    if rPr is not None and rPr.get('sz'):
                        szs.add(int(rPr.get('sz')) / 100)
            rows.append((y0, x0, '  ' * depth + '%s/%s x%6.2f y%6.2f w%6.2f h%6.2f '
                         'fill=%s ln=%s lw=%s sz=%s  %s' % (
                             tag, prst, x0, y0, w, h, fill or '-', line or '-',
                             ('%.1f' % lw) if lw else '-',
                             ','.join('%g' % s for s in sorted(szs)) or '-', txt[:90])))

    walk(root.find('.//' + q('p:spTree')), 0, 0, 1.0, 1.0, 0, 0)

    print('\n══ 结构统计 ══')
    print('  形状 %d ｜ GROUP %d ｜ PICTURE %d ｜ 实心填充元素 %d'
          % (stats['shape'], stats['grp'], stats['pic'], stats['fill']))
    print('  实心填充面积占画幅 %.1f%%' % (stats['fill_area'] / (PW * PH) * 100))
    if stats['pic'] > 10:
        print('  ⚠ PICTURE 数 %d —— 参考稿的设计感主要靠图标图片，原生形状追不平，'%stats['pic'])
        print('     交付时要主动给用户「原生形状 / 内嵌SVG / 贴PNG」三条选项。')
    if stats['fill_area'] / (PW * PH) > 0.25:
        print('  ⚠ 填充面积占比偏高，参考稿靠的是留白与发丝线，不是你现在的填色手法。')

    if want_geo:
        print('\n══ 逐元素几何（按 y 排，前 %d 条）══' % max_geo)
        rows.sort()
        for _, _, s in rows[:max_geo]:
            print('  ' + s)
    else:
        print('\n  （加 --geo 看逐元素真实坐标）')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    args = sys.argv[2:]
    sn = int(args[args.index('--slide') + 1]) if '--slide' in args else 1
    mg = int(args[args.index('--max') + 1]) if '--max' in args else 120
    measure(sys.argv[1], sn, '--geo' in args, mg)
