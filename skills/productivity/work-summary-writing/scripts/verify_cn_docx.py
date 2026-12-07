#!/usr/bin/env python3
"""交付前回读校验：不信生成代码，直接读 docx 验六项。

用法：
  python3 verify_cn_docx.py <docx> [--must terms.txt] [--limit 1700]

  --must   每行一个必保留的词/数字（人名、项目名、文件名、关键数字）。
           不传就跳过第一项。
  --limit  字数上限（按最严口径：含标点非空白字符）。不传只看不判。

退出码：0 全过；1 有项不过。
"""
import argparse
import collections
import re
import subprocess
import sys
import zipfile
from pathlib import Path

CJK = r'[\u4e00-\u9fff]'


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('docx')
    ap.add_argument('--must')
    ap.add_argument('--limit', type=int)
    args = ap.parse_args()

    path = args.docx
    fails = []

    from docx import Document
    doc = Document(path)
    paras = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    full = '\n'.join(paras)

    print(f'══ 段落：{len(paras)} 个非空 ══')
    for i, p in enumerate(paras):
        print(f'  [{i:>2}] {p[:56]}')

    # 1) 关键内容反查
    if args.must:
        terms = [t.strip() for t in Path(args.must).read_text(encoding='utf-8').splitlines() if t.strip()]
        missing = [t for t in terms if t not in full]
        print(f'\n══ 关键内容反查：{len(terms)-len(missing)}/{len(terms)} ══')
        if missing:
            print('  缺失:', missing)
            fails.append('关键内容缺失')
        else:
            print('  无缺失 ✅')

    # 2) 双口径字数
    nows = re.sub(r'\s', '', full)
    han = len(re.findall(CJK, full))
    digits = len(re.findall(r'[0-9]+(?:[.,][0-9]+)*', full))
    latin = len(re.findall(r'[A-Za-z]+', full))
    wc = han + digits + latin
    print(f'\n══ 字数：含标点 {len(nows)} ／ Word 口径 {wc} ══')
    if args.limit:
        bad = [n for n, v in (('含标点', len(nows)), ('Word', wc)) if v > args.limit]
        if bad:
            print(f'  ❌ 超上限 {args.limit}: {", ".join(bad)}')
            fails.append('字数超限')
        else:
            print(f'  ✅ 两口径均在 {args.limit} 内')

    z = zipfile.ZipFile(path)
    xml = z.read('word/document.xml').decode('utf-8')

    # 3) 四槽字体一致
    ea = collections.Counter(re.findall(r'w:eastAsia="([^"]*)"', xml))
    asc = collections.Counter(re.findall(r'w:ascii="([^"]*)"', xml))
    print('\n══ 字体四槽 ══')
    for k, v in ea.items():
        ok = v == asc.get(k, 0)
        print(f'  {"✅" if ok else "⚠️"} {k}: eastAsia {v} / ascii {asc.get(k,0)}')
        if not ok:
            fails.append(f'字体槽不一致: {k}')
    if ea.get('宋体'):
        print(f'  ⚠️ 宋体兜底 {ea["宋体"]} 次（页脚允许，正文不允许）')

    # 4) 页边距与纸张
    print('\n══ 页面 ══')
    m = re.search(r'<w:pgMar[^/]*/>', xml)
    if m:
        tw = {k: int(v) for k, v in re.findall(r'w:(top|bottom|left|right)="(\d+)"', m.group(0))}
        mm = {k: round(v / 56.7) for k, v in tw.items()}
        print(f'  页边距 mm: {mm}（公文默认 top37 bottom35 left28 right26）')
    else:
        print('  ⚠️ 未找到 pgMar')
    m2 = re.search(r'<w:pgSz[^/]*w:w="(\d+)"[^/]*w:h="(\d+)"', xml)
    if m2:
        w, h = int(m2.group(1)), int(m2.group(2))
        print(f'  纸张: {w}×{h} twips {"（A4 ✅）" if (w, h) == (11906, 16838) else "（非 A4 ⚠️）"}')

    # 5) 页码域 —— 在 footer 里，不在 document.xml
    print('\n══ 页码 ══')
    footers = [n for n in z.namelist() if re.match(r'word/footer.*\.xml$', n)]
    has_page = any('PAGE' in z.read(n).decode('utf-8') for n in footers)
    refs = xml.count('footerReference')
    print(f'  页脚部件: {footers}')
    print(f'  PAGE 域: {"✅ 有" if has_page else "❌ 无"} ／ document.xml 引用页脚 {refs} 处')
    if not has_page or refs == 0:
        fails.append('页码缺失')

    # 6) 包体健康
    print('\n══ 包体 ══')
    val = Path(__file__).resolve().parents[2] / 'productivity/microsoft-office/scripts/docx_validate.py'
    if val.exists():
        r = subprocess.run([sys.executable, str(val), path], capture_output=True, text=True)
        out = (r.stdout or r.stderr).strip().splitlines()[-1] if (r.stdout or r.stderr) else ''
        print(f'  docx_validate: {out}')
        if r.returncode != 0:
            fails.append('包体校验失败')
    else:
        print(f'  （未找到 {val}，跳过）')

    print('\n══ 结论 ══')
    if fails:
        print('  ❌ ' + '；'.join(fails))
        return 1
    print('  ✅ 全过')
    return 0


if __name__ == '__main__':
    sys.exit(main())
