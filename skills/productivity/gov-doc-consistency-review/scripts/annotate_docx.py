# -*- coding: utf-8 -*-
"""把评审意见作为**Word 真批注**注入 docx，正文一个字都不改。

为什么用批注而不是在正文里插红字段：用户拿去报审/内部评审时，批注可以被人逐条
显示、回复、接受或删除，不动原文；插红字段落会变成“改稿”，违反只报不改的要求。

用法：
    python3 annotate_docx.py --src 原稿.docx --out 评审标注版.docx \
        --comments /tmp/cm.json --author 内部评审

comments.json（按 anchor 定位，不用记段落号最稳）：
    [
      {"anchor": "为发挥我省政务数据资源效能", "text": "【依据】…"},
      {"para": 13, "span": "一数一源数据元作为政务数据元的一种特殊类型", "text": "【概念】…"},
      {"para": 73, "text": "【漏写】此处是空的二级标题…"}
    ]
- 有 anchor：在全文里找第一个含该串的段落（唯一性自己保证，脚本会校验唯一）
- 有 span：只把批注锚在这一小段文字上；省略 span = 整段
- 段落无文字（空标题/空段）：直接锚在该段落位置，无需 span

退出码：0 成功；2 有锚点没找到（会列出全部失败项，一个都不写）。
"""
import argparse
import copy
import json
import os
import sys
import zipfile

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from lxml import etree

COMMENTS_CT = ('application/vnd.openxmlformats-officedocument'
               '.wordprocessingml.comments+xml')


def make_comment_el(cid, text, author, initials, date='2026-01-01T00:00:00Z'):
    c = OxmlElement('w:comment')
    c.set(qn('w:id'), str(cid))
    c.set(qn('w:author'), author)
    c.set(qn('w:date'), date)
    c.set(qn('w:initials'), initials)
    p = OxmlElement('w:p')
    pPr = OxmlElement('w:pPr')
    st = OxmlElement('w:pStyle')
    st.set(qn('w:val'), 'CommentText')
    pPr.append(st)
    p.append(pPr)
    r = OxmlElement('w:r')
    rPr = OxmlElement('w:rPr')
    rs = OxmlElement('w:rStyle')
    rs.set(qn('w:val'), 'CommentReference')
    rPr.append(rs)
    r.append(rPr)
    t = OxmlElement('w:t')
    t.text = text
    t.set(qn('xml:space'), 'preserve')
    r.append(t)
    p.append(r)
    c.append(p)
    return c


def split_run_at(run, k):
    """把 run 在第 k 个字符处切开，返回右半段的新 run。"""
    r = run._r
    ts = r.findall(qn('w:t'))
    if not ts:
        return None
    total = ''.join(t.text or '' for t in ts)
    if k <= 0 or k >= len(total):
        return None
    left, right = total[:k], total[k:]
    ts[0].text = left
    ts[0].set(qn('xml:space'), 'preserve')
    for t in ts[1:]:
        r.remove(t)
    new_r = copy.deepcopy(r)
    for t in new_r.findall(qn('w:t')):
        new_r.remove(t)
    t = OxmlElement('w:t')
    t.text = right
    t.set(qn('xml:space'), 'preserve')
    new_r.append(t)
    r.addnext(new_r)
    return new_r


def bounds(para):
    pos, out = 0, []
    for r in para.runs:
        out.append((pos, pos + len(r.text), r))
        pos += len(r.text)
    return out


def _ref_run(cid):
    ref = OxmlElement('w:r')
    rPr = OxmlElement('w:rPr')
    rs = OxmlElement('w:rStyle')
    rs.set(qn('w:val'), 'CommentReference')
    rPr.append(rs)
    ref.append(rPr)
    cref = OxmlElement('w:commentReference')
    cref.set(qn('w:id'), str(cid))
    ref.append(cref)
    return ref


def anchor(para, span, cid):
    full = ''.join(r.text for r in para.runs)
    if span:
        i = full.find(span)
        if i < 0:
            raise ValueError('span 未找到: ' + span[:30])
        start, end = i, i + len(span)
    else:
        start, end = 0, len(full)

    cs = OxmlElement('w:commentRangeStart')
    cs.set(qn('w:id'), str(cid))
    ce = OxmlElement('w:commentRangeEnd')
    ce.set(qn('w:id'), str(cid))
    ref = _ref_run(cid)

    if not para.runs:                      # 空段落：直接锚在段落位置
        para._p.append(cs)
        para._p.append(ce)
        para._p.append(ref)
        return

    for s, e, r in bounds(para):           # 先切尾再切头，避免位置偏移
        if s < end < e:
            split_run_at(r, end - s)
            break
    for s, e, r in bounds(para):
        if s < start < e:
            split_run_at(r, start - s)
            break

    bs = bounds(para)
    sr = next((r for (s, e, r) in bs if s == start), bs[0][2])
    er = next((r for (s, e, r) in bs if e == end), bs[-1][2])
    sr._r.addprevious(cs)
    er._r.addnext(ce)
    ce.addnext(ref)


def resolve(doc, item):
    """返回 (段落对象, span)。anchor 优先，其次 para 序号。"""
    if 'anchor' in item:
        hits = [p for p in doc.paragraphs if item['anchor'] in p.text]
        if not hits:
            raise ValueError('anchor 未命中: ' + item['anchor'][:30])
        if len(hits) > 1:
            raise ValueError('anchor 命中 %d 段，请改用 para+span: %s'
                             % (len(hits), item['anchor'][:30]))
        return hits[0], item.get('span')
    idx = item['para']
    if idx >= len(doc.paragraphs):
        raise ValueError('para %d 越界（共 %d 段）' % (idx, len(doc.paragraphs)))
    return doc.paragraphs[idx], item.get('span')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--comments', required=True)
    ap.add_argument('--author', default='内部评审')
    ap.add_argument('--initials', default='PS')
    a = ap.parse_args()

    items = json.load(open(a.comments, encoding='utf-8'))
    doc = Document(a.src)

    # 先全部解析，任何一条失败就整体不写（避免半成品文件）
    plan, problems = [], []
    for n, it in enumerate(items, 1):
        try:
            plan.append((n, resolve(doc, it)[0], resolve(doc, it)[1], it['text']))
        except Exception as e:
            problems.append('#%d %s' % (n, e))
    if problems:
        print('❌ 以下批注定位失败，未写出文件：')
        for p in problems:
            print('   ' + p)
        return 2

    root = OxmlElement('w:comments')
    for cid, _, _, text in plan:
        root.append(make_comment_el(cid, text, a.author, a.initials))
    blob = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
    part = Part(PackURI('/word/comments.xml'), COMMENTS_CT, blob, doc.part.package)
    doc.part.relate_to(part, RT.COMMENTS)   # 关系 + ContentType 由 python-docx 自动登记

    for cid, para, span, _ in plan:
        anchor(para, span, cid)

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    doc.save(a.out)

    # —— 交付前自检：正文零改动 + 批注数与起止标记数一致 ——
    before = [p.text for p in Document(a.src).paragraphs]
    after = [p.text for p in Document(a.out).paragraphs]
    diff = sum(1 for x, y in zip(before, after) if x != y)
    z = zipfile.ZipFile(a.out)
    xml = etree.fromstring(z.read('word/document.xml'))
    W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    n_start = len(xml.findall('.//' + W + 'commentRangeStart'))
    n_end = len(xml.findall('.//' + W + 'commentRangeEnd'))
    n_ref = len(xml.findall('.//' + W + 'commentReference'))
    n_com = len(etree.fromstring(z.read('word/comments.xml')).findall(W + 'comment'))
    print('批注 %d 条 | rangeStart %d / rangeEnd %d / ref %d | 正文差异 %d 段'
          % (n_com, n_start, n_end, n_ref, diff))
    ok = (n_com == n_start == n_end == n_ref == len(plan)) and diff == 0
    print(('✅ ' if ok else '❌ ') + a.out)
    if not ok:
        print('   批注数与锚点数不齐，或正文被改动——不要交付，回头查 anchor()。')
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(main())
