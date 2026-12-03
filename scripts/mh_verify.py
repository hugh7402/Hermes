#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""心灵猎人 S02 本地校验：ffprobe 规格 + 抽帧确认中文硬字幕

用法: python3 mh_verify.py            # 只校验
      python3 mh_verify.py --frames   # 另外抽取每个文件的 3 帧到 /tmp/mh_frames

判定口径（来自 movie-download skill）：
  - 时长必须接近正片（Mindhunter S2 每集约 42–73 分钟），过短 = 假种子
  - ffprobe 无字幕流 ≠ 没中字：.chs.eng.mp4 是烧录硬字幕，须抽帧看画面
  - 必须抽 >=3 个时间点，无对白空镜不能作为「无字幕」的证据
  - HDR 片源抽帧前必须 tonemap，否则发灰识别不到
"""
import json
import os
import subprocess
import sys

SRC = '/tmp/mh_dl'
FRAMES = '/tmp/mh_frames'
EXPECT = {
    'S02E01': 0.87, 'S02E02': 0.85, 'S02E03': 1.11, 'S02E04': 0.93,
    'S02E05': 1.31, 'S02E06': 1.07, 'S02E07': 1.06, 'S02E08': 0.96,
    'S02E09': 1.32,
}


def probe(path):
    out = subprocess.run(
        ['ffprobe', '-v', 'error', '-print_format', 'json',
         '-show_format', '-show_streams', path],
        capture_output=True, text=True, timeout=120)
    d = json.loads(out.stdout or '{}')
    v = next((s for s in d.get('streams', []) if s.get('codec_type') == 'video'), {})
    a = next((s for s in d.get('streams', []) if s.get('codec_type') == 'audio'), {})
    subs = [s for s in d.get('streams', []) if s.get('codec_type') == 'subtitle']
    return {
        'dur': float(d.get('format', {}).get('duration') or 0),
        'mbps': float(d.get('format', {}).get('bit_rate') or 0) / 1e6,
        'w': v.get('width'), 'h': v.get('height'),
        'vcodec': v.get('codec_name'),
        'transfer': (v.get('color_transfer') or 'unknown'),
        'acodec': a.get('codec_name'),
        'alang': (a.get('tags') or {}).get('language', '?'),
        'nsub': len(subs),
        'subs': [(s.get('tags') or {}).get('language', '?') for s in subs],
    }


def frames(path, dur):
    os.makedirs(FRAMES, exist_ok=True)
    p = probe(path)
    hdr = p['transfer'] in ('smpte2084', 'arib-std-b67')
    base = os.path.basename(path).split('.mp4')[0][:40]
    out = []
    for i, frac in enumerate((0.25, 0.5, 0.75)):
        ts = max(60, dur * frac)
        dst = f'{FRAMES}/{base}_{i}_{int(ts)}s.jpg'
        if hdr:
            vf = ('zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,'
                  'tonemap=tonemap=hable:desat=0,zscale=p=bt709:m=bt709:r=tv,'
                  'format=yuv420p,scale=1280:-1')
        else:
            vf = 'scale=1280:-1'
        r = subprocess.run(
            ['ffmpeg', '-ss', str(ts), '-i', path, '-frames:v', '1',
             '-vf', vf, '-y', dst],
            capture_output=True, text=True, timeout=180)
        if os.path.exists(dst) and os.path.getsize(dst) > 10000:
            out.append(dst)
        else:
            print(f'    ⚠️ 抽帧失败 @{int(ts)}s: {r.stderr[-160:]}')
    return out, hdr


def main():
    files = sorted(f for f in os.listdir(SRC) if f.lower().endswith('.mp4'))
    print(f'══ 共 {len(files)} 个文件 ══\n')
    ok = True
    for f in files:
        ep = next((k for k in EXPECT if k in f), '?')
        path = os.path.join(SRC, f)
        gb = os.path.getsize(path) / 1024 ** 3
        p = probe(path)
        mins = p['dur'] / 60
        size_ok = abs(gb - EXPECT.get(ep, 0)) / max(EXPECT.get(ep, 1), 0.01) < 0.05
        dur_ok = 38 <= mins <= 80
        flag = '✅' if (size_ok and dur_ok) else '❌'
        ok = ok and size_ok and dur_ok
        print(f'{flag} {ep}  {gb:5.2f}GB (预期{EXPECT.get(ep,0):.2f})  '
              f'{mins:5.1f}分钟  {p["w"]}x{p["h"]} {p["vcodec"]}  '
              f'{p["mbps"]:.2f}Mbps  {p["acodec"]}/{p["alang"]}  '
              f'字幕流 {p["nsub"]} {p["subs"]}  color={p["transfer"]}')
    print(f'\n══ 规格总判定: {"全部合格" if ok else "有异常，见上"} ══')

    if '--frames' in sys.argv:
        print('\n══ 抽帧（每文件 3 个时间点）══')
        allf = []
        for f in files:
            ep = next((k for k in EXPECT if k in f), '?')
            path = os.path.join(SRC, f)
            p = probe(path)
            fs, hdr = frames(path, p['dur'])
            print(f'  {ep}  {"HDR→已tonemap" if hdr else "SDR直抽"}  {len(fs)} 帧')
            allf += fs
        print('\n  帧清单:')
        for x in allf:
            print('   ', x)


if __name__ == '__main__':
    main()
