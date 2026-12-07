#!/usr/bin/env python3
"""把工作总结 markdown 转成 cn_docx.py 的 spec JSON。

用法：python3 md_to_cn_docx_spec.py <in.md> <out.json>

约定（不满足就手改 spec，不要让脚本猜）：
  # 标题                  → title
  首行含 ｜ 的署名行        → subtitle（｜换全角空格）
  ## 一、章节             → h1
  **（一）条目。** 正文…   → h2（去 ** 和尾句号）+ p（剩余正文）
  普通段落                → p

注意：编号必须已经写在 markdown 里，本脚本不做自动编号。
"""
import json
import re
import sys

A4_MARGINS = {'top': 37, 'bottom': 35, 'left': 28, 'right': 26}


def convert(src: str, dst: str) -> dict:
    lines = open(src, encoding='utf-8').read().splitlines()
    title, subtitle, blocks = [], None, []

    for raw in lines:
        s = raw.strip()
        if not s:
            continue

        if s.startswith('## '):
            blocks.append({'type': 'h1', 'text': s[3:].strip()})
            continue

        if s.startswith('# '):
            title.append(s[2:].strip())
            continue

        m = re.match(r'^\*\*(.+?)\*\*\s*(.*)$', s)
        if m:
            head = m.group(1).strip().rstrip('。')
            rest = m.group(2).strip()
            blocks.append({'type': 'h2', 'text': head})
            if rest:
                blocks.append({'type': 'p', 'text': rest})
            continue

        if subtitle is None and not blocks and '｜' in s:
            subtitle = s.replace('｜', '　')
            continue

        blocks.append({'type': 'p', 'text': s.replace('**', '')})

    spec = {
        'page': {'margins_mm': dict(A4_MARGINS)},
        'title': title,
        'footer_page_numbers': True,
        'normal_font': {'name': '仿宋_GB2312', 'size': 16},
        'blocks': blocks,
    }
    if subtitle:
        spec['subtitle'] = subtitle

    json.dump(spec, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return spec


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    spec = convert(sys.argv[1], sys.argv[2])
    n = lambda t: sum(1 for b in spec['blocks'] if b['type'] == t)
    print(f"title={spec.get('title')} blocks={len(spec['blocks'])} "
          f"(h1={n('h1')} h2={n('h2')} p={n('p')}) → {sys.argv[2]}")
