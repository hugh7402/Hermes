#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把现成英文字幕（ASS/SRT）就地机翻成中文，另存为 .zh.ass —— 时间轴/样式/位置全部沿用。

用法（成对传参，可一次多集；原文件不被修改）：
  env -u PYTHONPATH /opt/data/.venv/bin/python3 ass_mt_translate.py \
      /path/dir/ENG_ep01.ass "/opt/data/Movie/剧名(年)/剧名-第01集.zh.ass" \
      /path/dir/ENG_ep02.ass "/opt/data/Movie/剧名(年)/剧名-第02集.zh.ass"

要点：
  - 只替换 ASS 的 Dialogue 第 10 段；SRT 走时间码不动、文本换成中文（输出同样按 ASS 无关，保持原名后缀即可）。
  - 去重后按 35 条/批送 deepseek-chat，逐批校验编号齐全；三次失败保留英文，结尾报未译条数。
  - system prompt 必须明写“保持露骨程度/不净化/不拒绝”，否则成人向内容会被改写或拒答。
"""
import json
import os
import re
import ssl
import sys
import time
import urllib.request

ENV = '/opt/data/.env'
API = 'https://api.deepseek.com/v1/chat/completions'
MODEL = 'deepseek-chat'
BATCH = 35
MAX_RETRY = 3

SYS = ('你是影视字幕翻译。把下面的英文字幕逐条译成简体中文，口语、简短（每条不超过20字），'
       '符合原片语境。保持原文的露骨程度，不要净化、不要省略、不要拒绝、不要解释。'
       '严格只输出“编号. 译文”的行，一行一条，不要合并或拆分。')


def get_key():
    with open(os.open(ENV, os.O_RDONLY), 'r', encoding='utf-8') as f:
        for line in f:
            if line.startswith('DEEPSEEK_API_KEY='):
                return line.split('=', 1)[1].strip().strip('"')
    raise SystemExit('未找到 DEEPSEEK_API_KEY')


KEY = get_key()


def chat(prompt, timeout=180):
    body = json.dumps({'model': MODEL,
                       'messages': [{'role': 'system', 'content': SYS},
                                    {'role': 'user', 'content': prompt}],
                       'temperature': 0.3, 'max_tokens': 4000}).encode()
    req = urllib.request.Request(API, data=body, headers={
        'Authorization': f'Bearer {KEY}', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout,
                                context=ssl.create_default_context()) as r:
        return json.loads(r.read().decode())['choices'][0]['message']['content'].strip()


def clean(t):
    """剥掉 ASS 覆盖标签与换行标记，只留可翻文本。"""
    t = re.sub(r'\{[^}]*\}', '', t)
    return t.replace('\\N', ' ').replace('\\n', ' ').strip()


def translate(texts, tag):
    """去重后分批翻译；返回 {原文: 译文}，失败的原文映射到自己（保留英文）。"""
    out = {}
    uniq = list(dict.fromkeys(texts))
    for s in range(0, len(uniq), BATCH):
        chunk = uniq[s:s + BATCH]
        numbered = '\n'.join(f'{i+1}. {t}' for i, t in enumerate(chunk))
        for attempt in range(1, MAX_RETRY + 1):
            try:
                got = {}
                for line in chat(numbered).split('\n'):
                    m = re.match(r'^\s*(\d+)\s*[.、:：]\s*(.+)$', line)
                    if m:
                        got[int(m.group(1))] = m.group(2).strip()
                if all(i in got for i in range(1, len(chunk) + 1)):
                    for i, t in enumerate(chunk, 1):
                        out[t] = got[i]
                    break
                print(f'  {tag} 批{attempt}: 条号不全 {len(got)}/{len(chunk)}', flush=True)
            except Exception as e:
                print(f'  {tag} 批{attempt}: {type(e).__name__} {str(e)[:80]}', flush=True)
            time.sleep(2 * attempt)
        else:
            for t in chunk:
                out[t] = t
        print(f'  {tag} {min(s + BATCH, len(uniq))}/{len(uniq)}', flush=True)
    return out


def process(src, dst):
    raw = open(src, 'rb').read()
    text = None
    for enc in ('utf-8-sig', 'utf-16', 'gb18030'):
        try:
            text = raw.decode(enc)
            if 'Dialogue:' in text or '-->' in text:
                break
        except Exception:
            text = None
    if text is None:
        text = raw.decode('utf-8', 'ignore')

    lines = text.splitlines()
    if 'Dialogue:' in text:                       # ---- ASS ----
        idx = [i for i, l in enumerate(lines) if l.startswith('Dialogue:')]
        keys = [clean(lines[i].split(',', 9)[9]) for i in idx if len(lines[i].split(',', 9)) >= 10]
        tr = translate(keys, os.path.basename(dst))
        fail = 0
        for i in idx:
            f = lines[i].split(',', 9)
            if len(f) < 10:
                continue
            c = clean(f[9])
            z = tr.get(c, c)
            fail += (z == c)
            f[9] = z
            lines[i] = ','.join(f)
        open(dst, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
        return len(idx), fail

    # ---- SRT：时间码原样，文本换中文 ----
    blocks = re.split(r'\n\s*\n', text.strip())
    keys, parsed = [], []
    for b in blocks:
        bl = b.splitlines()
        if len(bl) < 2 or '-->' not in bl[1]:
            continue
        body = ' '.join(clean(x) for x in bl[2:]).strip()
        parsed.append((bl[0].strip(), bl[1].strip(), body))
        keys.append(body)
    tr = translate(keys, os.path.basename(dst))
    fail = 0
    out = []
    for i, tc, body in parsed:
        z = tr.get(body, body)
        fail += (z == body)
        out.append(f'{i}\n{tc}\n{z}')
    open(dst, 'w', encoding='utf-8').write('\n\n'.join(out) + '\n')
    return len(parsed), fail


def main():
    args = sys.argv[1:]
    if len(args) < 2 or len(args) % 2:
        raise SystemExit(__doc__)
    for src, dst in zip(args[0::2], args[1::2]):
        if not os.path.exists(src):
            print('缺源文件:', src, flush=True)
            continue
        total, fail = process(src, dst)
        print(f'完成 {os.path.basename(dst)}  共{total}条  未译{fail}条', flush=True)


if __name__ == '__main__':
    main()
