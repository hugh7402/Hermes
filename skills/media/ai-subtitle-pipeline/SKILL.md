---
name: ai-subtitle-pipeline
description: Use when 找中文字幕或做字幕：先找现成人工，再ASR+翻译+内嵌。
tags: [字幕, 找字幕, 中文字幕, 中英双语, 美剧字幕, assrt, subhd, 无字幕, srt, asr, whisper, 语音转写, 翻译字幕, b站下载, bilibili, yt-dlp, 内嵌字幕]
trigger: 用户要影视剧的中文字幕/中英对照字幕、问某片有没有字幕、片子全网没有中文字幕需生成、B站视频下载、yt-dlp、外挂/内嵌字幕、srt 制作
requires-skills: [movie-download]
---

# AI 字幕管线（无字幕视频 → 内嵌中文）

## 何时用
- 下载的片子**全网无中文字幕**（小众纪录片、DAZN/流媒体独家、无发行片）
- B站/YouTube 视频下载（含字幕核查）
- 需要把字幕**内嵌**进 mp4

## 第零步：先找现成人工中文字幕，找不到才自己造

**AI 生成是最后手段，不是默认路径。** 用户对字幕的期待是字幕组的成品：YYeTs（人人影视）、
FIX/F.I.X、SSK、擦枪这些组的人工翻译在时间轴准确性、语气、专有名词上都远好过 ASR+机翻，
机翻还会带重复语句和满屏语气词。用户会直接问「这是你自己翻的还是现成下载的」——
**只要该片有任何人工作品在流传，就不许走 ASR 管线。**

查找顺序（能用第一个就别往下试）：

1. **assrt.net（射手网·伪）** —— 美剧/英剧覆盖最好，YYeTs 整季包常在这里，搜到条目后下载整包即得全季 .ass
   - 🚨 **搜索必须带 `-H 'Referer: https://assrt.net/'`，只给 UA 会稳定返 402**（不是站点抽风，是缺来源页头）
   - 一季常常好几条包：**字幕要跟发行源选**（WEB 片源配 WEB-DL 包，别配 DVDRip 包）；包内多有
     `_Chs`/`_English`/原版三套变体，**优先 `_Chs`**（纯简、UTF-8、无广告行），原版常是 GBK 且夹订阅号广告
   - 盘包常是 RAR5：本机 7zip 免费版对这类包报 `Unsupported Method` 并**留下 0 字节文件**
     （`7z l` 能列目录 ≠ 能解压，别把它当「包是空的」）。不要去换包，装 unrar-nonfree 直接解（无 root）：
     `curl -o /tmp/unrar.deb http://deb.debian.org/debian/pool/non-free/u/unrar-nonfree/unrar_7.1.8-1_amd64.deb && dpkg-deb -x /tmp/unrar.deb /opt/data/tools/unrar`
     → 二进制 `/opt/data/tools/unrar/usr/bin/unrar-nonfree`，用法 `x -o+ <包> <目标目录>/`
   - 包内文件名常是乱码（显示成 `(18╜√ÑóÑ╦Ñß)`）：`name.encode('cp437').decode('gbk')` 修中文包、
     `.decode('cp932')` 修日文包。**解出 0 字节文件先怀疑解压器/编码，不要当成空字幕丢掉**
   - **按片名搜不到就改搜字幕组合集**：`[魔穗字幕组]YYYY年M月合集`、`[脸肿字幕组]…`、`部分里番字幕合集`
     这类条目里是逐集成品 .ass，覆盖 2009 年之后绝大多数里番；魔穗的 ASS 多为 **UTF-16LE+BOM**，
     要 `encoding='utf-16'` 才读得到 `Dialogue:`（原样交付给播放器没问题，别手贱转码）
2. **subhd.tv** —— 资源最全，但**下载被微信验证墙拦着**（要在指定公众号发一串数字解锁，30 天免验），
   不替用户过这一步就拿不到文件；`/d/<数字>` 是剧集页、`/a/<短ID>` 才是单条字幕页
3. **subtitlecat.com** —— 番号类与小众片主力，可直连（抓取细节见 `jav-auto-download` / `movie-download`）
   ⚠️ **美剧在这里基本没中文**：实测热门美剧的每条字幕只有 en/bg/da/id/my/pt-BR/es 等译本，没有 zh，
   且它对中文请求返回 404。美剧**不要在 subtitlecat 上耗时间**，直接走 assrt。
4. **opensubtitles 等** —— 多数要登录或 API key，放最后

站点真实结构、下载 URL 构造、RAR 包解包、微信墙原文都写在
`references/subtitle-site-acquisition.md`，动手前先读那一份。

### 交付铁律：原样给，别加工

**用户原话：「你把从 YYeTs 下载的字幕直接给我，不要做任何多余的动作。」**
拿到人工作品后：

- **不要**转格式——ASS 不必转 SRT，播放器都认
- **不要**为了「更干净」拆双语、删英文行、清样式标签
- **不要**重命名成自己的命名规范；解包后原始文件名是什么就交什么，整包发给用户

自动加工会制造新问题：双语 ASS 通常「中文一行、`\N` 后英文一行」，而有些播放器**只渲染每条的最后一行**，
用户于是看到「全是英文」并合理怀疑你交错东西——这个误会完全是多余加工挣来的。
需要 SRT、单语版或改名时，**先问一句**，别默认他会要。

加工过的版本可以和原件并存，但**原件的文件名与打包结构必须保持下载时的样子**，
并在交付说明里一句话说清哪个是原版、哪些是派生版。

### 选包：发行源对齐到哪一级

- **必须同源类型**：WEB 片源配 WEB-DL 包，别配 DVDRip/HDTV 包（帧率与片头尾都不一样）。
- **分辨率不同没关系**：720p WEB-DL 的整季包配 1080p WEB 片源照样对轴——同属一个 WEB master，
  时间码一致。实测《犯罪心理》S01 22 集全过。别因为自己片源是 1080p 就放着现成的 720p 包不用。
- 同一季有多条包时按「集数齐不齐 → 变体齐不齐（`_Chs`/`_English`/双语）→ 上传年份新」挑，
  不要按文件大小挑。

### 落位：外挂字幕怎么放

- 命名一律 `<视频基名>.zh.srt`（如 `X.S01E01.1080p.WEB.H264-GRP.zh.srt`），与 mkv 同目录或放
  `中文字幕/` 子目录都行，主流播放器会自动挂载。
- **不动视频文件、不塞 mkv 根目录、不按自己的规范给字幕改名**（原始文件名在整包和交付说明里保留即可）。
- 纯简 `_Chs` 版做默认挂载件；双语版另存并说明，别合并成一个文件。

### 怎么证明字幕和这个片源真对得上（别靠肉眼）

**判据：字幕末条时间码 vs `ffprobe` 实际时长，逐集算余量。**

- 余量落在 **40–180 秒**（片尾字幕/黑场区间）且**同季各集都落在同一量级** → 对齐。
- 余量为负（字幕比片子还长）或各集余量忽大忽小（几十秒到几分钟乱跳）→ 不是同一版，换包或有偏移。
- 一集看不出问题，**必须整季逐集过一遍**：串集的包往往只坏一两集。

```bash
python3 /opt/data/skills/media/ai-subtitle-pipeline/scripts/check_subtitle_sync.py \
  "/opt/data/Movie/剧名(年份)" "zh"      # 第二参数可省，默认资源目录下的 中文字幕/
```

**下载没完也能提前探**：rclone/aria2 在途的 `*.mkv.<hash>.partial` 头部仍是完整 mkv header，
`ffprobe -show_streams` 能列出全部流，`ffmpeg -map 0:s:0` 能抽出已下载部分的字幕（末段会缺）。
用它在**片子下完之前**就确认「内封有没有中文字幕轨、要不要外挂」，别等下完 80GB 才发现没字幕。

## 现成英文字幕 → 中文 ASS（人工中字确实没有、且用户点头后才走）

老片、里番、冷门 OVA 常带英文字幕却没有中文。用户同意机翻后，**不要重做时间轴**——
在现成英文字幕上就地替换文本，时间码/样式/位置全部沿用，天然对齐：

- 只改 ASS `Dialogue:` 的第 10 段：`f = line.split(',', 9)`，前 9 段（layer/start/end/style/name/margin/effect）
  原样写回；译前剥掉 `{\...}` 覆盖标签、把 `\N` 换空格，译文输出单行中文。
- 输出 `<视频基名>.zh.ass` 与视频同目录（mkv 自带英字轨时用这个名），**原英文字幕一个字节都不动**。
- **先去重再翻**：同一句台词在一集里反复出现十几次，按唯一串送模型能省一半以上 token。
- 35 条/批 + `编号. 译文` 格式 + **逐批校验条号齐全**；三次失败的那批保留英文，结束时报「未译 N 条」，
  不要静默丢行或截断。
- 成人向内容：`deepseek-chat` 只要 system prompt 明写「保持原文露骨程度、不要净化、不要拒绝、不要解释」
  就照译（实测整集显式台词逐条译出、未触发拒答）；漏了这句会被改写或拒答。
- 跑法：`scripts/ass_mt_translate.py <英文.ass> <输出.zh.ass> ...`，成对传参，一次可传多集。

交付时把定位说清：**时间轴准、术语一致，但语气和梗会失真，这是机翻不是字幕组的活**；
能在别处找到人工作品时仍按第零步优先。

## 实测基线（2026-09-16 AC米兰《我们在一起很好》）
输入：B站 1080p AV1 二手片源（93.5 分钟意大利语），全网无字幕（BT无源、YouTube只有片段、B站CC字幕列表空）。
结果：全自动生成 1319 条中文字幕并内嵌，端到端约 15 分钟。

---

## 第一步：先确认"真的没字幕"（别信标题）

> **yt-dlp 已就位**：`/opt/data/bin/yt-dlp` 是个包装器，指向 `/opt/data/.venv` 里的
> yt-dlp（**2026.11.23**，1752 个提取器，随 `uv pip install -U yt-dlp` 升级）。
> 包装器唯一作用是 `unset PYTHONPATH`——本机环境常带着浏览器 harness 的
> python3.14 site-packages，会把 venv 的 pycryptodome 顶掉，导致
> `from Crypto.Cipher import AES` 报 ImportError。**别把这个包装器换成软链**。
> yt-dlp 站点适配变化很快，抓取失败先 `yt-dlp --version` 再 `uv pip install -U yt-dlp`。

⚠️ **B站标题写"机翻中文字幕"可能是假的**——必须三查：

```bash
# 1) yt-dlp 看字幕轨（未登录也能看 danmaku 之外的）
yt-dlp --list-subs "https://www.bilibili.com/video/BVxxxx"
# 2) B站 API 查 CC 字幕（aid/cid 从 yt-dlp 输出里捞）
curl -s -A "Mozilla/5.0" -H "Referer: https://www.bilibili.com/" \
  "https://api.bilibili.com/x/player/v2?aid=<aid>&cid=<cid>" | python3 -c "import sys,json;print(json.load(sys.stdin)['data']['subtitle'])"
# subtitle.subtitles == [] → 无任何 CC 字幕
# 3) 抽帧 OCR 查硬字幕（多抽几个点，覆盖全片）
for t in 300 600 1200 1800 2400 3000 3600 4200 4800 5400; do
  ffmpeg -ss $t -i "$VIDEO" -frames:v 1 -q:v 3 -y /tmp/frames/f_$t.jpg 2>/dev/null
done
# OCR（本地 rapidocr_onnxruntime，注意包名不是 rapidocr）
/opt/data/ocr_venv/bin/python3 -c "
from rapidocr_onnxruntime import RapidOCR
import glob
engine = RapidOCR()
for p in sorted(glob.glob('/tmp/frames/*.jpg')):
    res, _ = engine(p)
    print(p, [r[1] for r in r[0]] if r[0] else '(无文字)')
"
```
只出现球衣名/台标/水印 → 确认无字幕，进入管线。

---

## 第二步：ASR 转写（SiliconFlow）

❗ **SiliconFlow 上只有 `Qwen/Qwen3-ASR-1.7B` 支持意大利语**（实测）：
| 模型 | 意大利语表现 |
|---|---|
| `Qwen/Qwen3-ASR-1.7B` | ✅ 准确 |
| `XingChenAGI/XingChenASR-V3.2` | ❌ 输出中英混杂乱码 |
| `FunAudioLLM/SenseVoiceSmall` | ❌ 不支持（zh/en/ja/ko/yue） |

**API 不支持时间戳**（`response_format=verbose_json` 返回空）→ 用**固定窗口 + 按字符比例分配时间轴**。

关键参数（实测最优）：
- 音频：`ffmpeg -vn -ac 1 -ar 16000 -c:a libmp3lame -b:a 48k`
- **窗口 20 秒**（281 段 / 93.5 分钟）→ 段内再按句切分，误差 1-3 秒，访谈类足够
- **并发 6 路**：281 段 **40 秒**跑完
- 必须**断点续传**（每 20 段落盘 JSON），失败段重试 3 次
- 不要用 `silencedetect` 切分（纪录片背景音不断，93 分钟只找到 47 处静音，切不开）

---

## 第三步：翻译 + SRT（DeepSeek）

- 模型 `deepseek-chat`（`deepseek-v4-flash`/`deepseek-flash` 这个名字调 API 返回**空**）
- 批量：**20 段/批**，并发 4 路，278 段 **28 秒**
- prompt 用 `response_format: {"type":"json_object"}`，输入输出都是 `{"<段号>": "文本"}`
- **人名要在 system prompt 里给对照表**（Maldini=马尔蒂尼、Inzaghi=因扎吉、Pirlo=皮尔洛、Nesta=内斯塔、Gattuso=加图索、Ancelotti=安切洛蒂、Shevchenko=舍甫琴科、Kaká=卡卡），否则译名混乱
- 提示词里补一句"原文识别有误就按上下文推测"（ASR 对多人抢话/背景音乐段会出错）

### SRT 生成的两个必须处理的坑

1. **时间戳溢出**：`f'{x%60:06.3f}'.replace('.',',')` 会产生 `00:31:60,000`（非法）。必须用毫秒整数进位：
```python
def ts(x):
    ms = int(round(x * 1000))
    return f'{ms//3600000:02d}:{ms%3600000//60000:02d}:{ms%60000//1000:02d},{ms%1000:03d}'
```
2. **单条过长**：>34 字的句子再按逗号/顿号切分（每片 ≤30 字），否则一屏堆满

---

## 第四步：内嵌（软字幕，秒级）

```bash
ffmpeg -i "$SRC.mp4" -i zh.srt \
  -map 0 -map 1 -c:v copy -c:a copy -c:s mov_text \
  -metadata:s:s:0 language=chi -metadata:s:s:0 title="简体中文" \
  -disposition:s:0 default -y out.mp4
```
93.5 分钟 1080p **2.6 秒**完成（视频流 copy）。验证：
```bash
ffprobe -v error -show_entries stream=index,codec_type,codec_name -of csv=p=0 out.mp4
# 期望看到 2,mov_text,subtitle
```

**兼容性权衡**（交付时要跟用户说清）：
- 软字幕（mov_text）+ AV1：电脑 VLC/PotPlayer/Chrome ✅、新手机 ✅、**老电视/部分播放器 ❌**
- 需要电视能看 → 只能**烧录硬字幕 + 转 H.264**（93 分钟 1080p 重编码，本机约 30-60 分钟，会吃满 CPU）
- 交付时同时给一份独立 srt 备份（放 `/opt/data/subtitles_backup/`，**不要**丢进 `Movie/` 污染目录）

---

## B站视频下载（yt-dlp）

环境里**默认没装** yt-dlp，先装：
```bash
uv pip install --python /opt/data/.venv/bin/python yt-dlp
```
```bash
yt-dlp -f "bv*[height<=1080]+ba/b[height<=1080]/b" \
  --merge-output-format mp4 --write-subs --sub-langs "all" --embed-subs \
  -o "输出路径/%(title)s.%(ext)s" "https://www.bilibili.com/video/BVxxxx"
```
- `--embed-subs` 报 `Invalid data found` + 目录里没有 srt → 说明**该视频本来就没字幕文件**，不是命令写错
- B站默认给 AV1（av01）——兼容性最差，想要 H.264 就指定 `-f "30080+ba"`（1080p avc1）或 `hev1`
- 弹幕会一起下（`.danmaku.xml`），不需要就删

---

## 完整脚本模板

两个脚本（都支持断点续传，可安全重跑）：
- ASR：抽音频 → 20s 切分 → 并发 6 路转写 → `asr.json`
- 翻译：读 `asr.json` → 20 段/批并发 4 路翻译 → `zh.json` → SRT

参考实现：`/opt/data/.tmp_tests/milan_asr.py`、`/opt/data/.tmp_tests/milan_translate.py`

**成本参考**：93.5 分钟音频，ASR 约 280 次调用 + 翻译 14 次调用，SiliconFlow/DeepSeek 合计**几毛到几块钱**。

### ⚠️ ASR 计费纠正（2026-09-21 DSOD-037 实测）

**SiliconFlow 的 Qwen3-ASR 按 `usage.type=duration` 计费（返回 `{"usage":{"type":"duration","seconds":5}}`），NOT 按 token**。且当前是**免费档**——DSOD-037 370 段转写费用 $0。

**翻译才是花钱的地方**：DeepSeek `deepseek-flash` 按 token 计（prompt_tokens 输入 / completion_tokens 输出），从 API `usage` 字段读 token 数，按价目表算（空闲 in 0.02 元/M、out 1-4 元/M）。DSOD-037 实测记录见各次运行日志尾部「成本计量」。

**multipart 字段名是 `file` 不是 `input`**（AC Milan 脚本验证 / DSOD-037 复测）——用 `input` 会 400。

**翻译模型用 `deepseek-flash`**（当前 DeepSeek API 列出的模型），`deepseek-chat` 是旧别名可能空路由；`-- 实测 models 列表只有 `deepseek-flash` 和 `deepseek-v4-pro`。`
