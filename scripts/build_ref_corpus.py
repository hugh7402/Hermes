#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""PPT 参考素材库建档：归档样本 + 逐页量化 + 生成 INDEX。

存放位置必须在 gitignored 目录（涉密件）：
    /opt/data/.ppt-specs/ref-corpus/
用法:
    python3 build_ref_corpus.py add <源文件> <短名> <made_by:human|ai> "<说明>"
    python3 build_ref_corpus.py reindex
"""
import json
import os
import re
import shutil
import sys
import zipfile
from collections import Counter

ROOT = '/opt/data/.ppt-specs/ref-corpus'
IDX = os.path.join(ROOT, 'INDEX.json')
PY_EXE = '/opt/data/.venv/bin/python3'
SKILL_SCRIPTS = '/opt/data/skills/creative/ppt/scripts'

EXTRA = {'C00000', 'CC0000', 'B70206', 'B70205', 'B60205', 'B60206', 'BC4242', 'BF4646',
         'E60012', '8F0000', 'FE2B10', 'FE2308', '7030A0', '0070C0', '0070FF', '00B0F0',
         '00A0FF', '0066FF', '008DF8', '0089FB', '2E88C8', '4472C4', 'E84C22'}


def count_shapes(shs):
    c = 0
    for sh in shs:
        c += 1
        if sh.shape_type == 6:
            c += count_shapes(sh.shapes)
    return c


def measure(path):
    """单文件逐页量化。返回 dict。"""
    from pptx import Presentation
    prs = Presentation(path)
    z = zipfile.ZipFile(path)
    pages = []
    allc = Counter()
    allf = Counter()
    for i, sl in enumerate(prs.slides, 1):
        nm = f'ppt/slides/slide{i}.xml'
        if nm not in z.namelist():
            continue
        x = z.read(nm).decode('utf-8', 'ignore')
        c = Counter(re.findall(r'srgbClr val="([0-9A-Fa-f]{6})"', x))
        ft = Counter(re.findall(r'typeface="([^"+][^"]*)"', x))
        nallc = count_shapes(sl.shapes)
        n = tot = 0
        # 与 pptx_style_audit 同口径的粗测（不引外部依赖，只取可判定的几项）
        npic = sum(1 for s in sl.shapes if s.shape_type == 13)
        ngrp = sum(1 for s in sl.shapes if s.shape_type == 6)
        fs = sorted({round(float(v) / 100, 1)
                     for v in re.findall(r'sz="(\d+)"', x)})
        lw = Counter(round(int(v) / 12700, 2) for v in re.findall(r'<a:ln w="(\d+)"', x))
        accent = {k.upper(): v for k, v in c.items() if k.upper() in EXTRA}
        allc.update(c)
        allf.update(ft)
        pages.append({
            'page': i,
            'shapes': nallc,
            'groups': ngrp,
            'pictures': npic,
            'hanzi': len(re.findall(r'[\u4e00-\u9fff]', x)),
            'font_sizes': fs,
            'n_font_sizes': len(fs),
            'border_widths': dict(lw),
            'n_border_widths': len(lw),
            'palette_top': [[k.upper(), v] for k, v in c.most_common(5)],
            'accent_used': accent,
            'is_fullpage_image': (npic >= 1 and nallc <= 6),
        })
    return {
        'pages': len(pages),
        'slide_w_in': round(prs.slide_width / 914400, 2),
        'slide_h_in': round(prs.slide_height / 914400, 2),
        'bytes': os.path.getsize(path),
        'font_global': dict(allf.most_common(6)),
        'palette_global': [[k.upper(), v] for k, v in allc.most_common(12)],
        'per_page': pages,
    }


def reindex():
    os.makedirs(ROOT, exist_ok=True)
    idx = json.load(open(IDX, encoding='utf-8')) if os.path.exists(IDX) else {}
    md = ['# PPT 参考素材库',
          '',
          '> 🚨 本目录含**涉密项目材料**（四川省数字政府项目）。已在 gitignore 内，',
          '> `git ls-files .ppt-specs` = 0。**不得复制到 skills/ 或 ppt-templates/**。',
          '',
          '| 短名 | 来源 | 制作者 | 页数 | 画幅 | 性质 | 说明 |',
          '|---|---|---|---|---|---|---|']
    for k in sorted(idx):
        v = idx[k]
        ai = '花卷AI' if v['made_by'] == 'ai' else '人工'
        fp = sum(1 for p in v['metrics']['per_page'] if p['is_fullpage_image'])
        md.append(f"| `{k}` | `{v['orig_name']}` | {ai} | {v['metrics']['pages']} | "
                  f"{v['metrics']['slide_w_in']}×{v['metrics']['slide_h_in']} | "
                  f"{'含整页截图 %d 页' % fp if fp else '全原生形状'} | {v['note']} |")
    md += ['', '## 各文件逐页量化', '']
    for k in sorted(idx):
        v = idx[k]
        md += [f'### `{k}` — {v["note"]}', '',
               f'- 制作者：{"花卷AI" if v["made_by"]=="ai" else "人工"}｜页数 {v["metrics"]["pages"]}',
               f'- 全局字体：{v["metrics"]["font_global"]}',
               f'- 全局色板：{v["metrics"]["palette_global"][:8]}', '',
               '| 页 | 形状 | 组 | 图 | 汉字 | 字号档 | 边宽档 | 主色 | 整页图 |',
               '|---|---|---|---|---|---|---|---|---|']
        for p in v['metrics']['per_page']:
            md.append(f"| {p['page']} | {p['shapes']} | {p['groups']} | {p['pictures']} | "
                      f"{p['hanzi']} | {p['n_font_sizes']} | {p['n_border_widths']} | "
                      f"{','.join(c for c,_ in p['palette_top'][:3])} | "
                      f"{'✓' if p['is_fullpage_image'] else ''} |")
        md.append('')
    open(os.path.join(ROOT, 'INDEX.md'), 'w', encoding='utf-8').write('\n'.join(md))
    json.dump(idx, open(IDX, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'  INDEX.md 已生成｜{len(idx)} 个样本')


def add(src, short, made_by, note):
    os.makedirs(ROOT, exist_ok=True)
    idx = json.load(open(IDX, encoding='utf-8')) if os.path.exists(IDX) else {}
    dst = os.path.join(ROOT, short + '.pptx')
    shutil.copy2(src, dst)
    m = measure(dst)
    idx[short] = {'file': dst, 'orig_name': os.path.basename(src),
                  'made_by': made_by, 'note': note, 'metrics': m}
    json.dump(idx, open(IDX, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    fp = sum(1 for p in m['per_page'] if p['is_fullpage_image'])
    print(f"  + {short:22s} {m['pages']:2d}页 {'花卷' if made_by=='ai' else '人工'}"
          f"  整页图{fp:2d}页  {m['bytes']/1048576:.2f}MB")
    reindex()


if __name__ == '__main__':
    if sys.argv[1] == 'reindex':
        reindex()
    elif sys.argv[1] == 'add':
        add(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
