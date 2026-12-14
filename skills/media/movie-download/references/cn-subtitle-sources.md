# 中文字幕获取（美剧/影视）· 实测路径

目标：给影视/剧集找中文字幕，优选**中英对照**。优先拿整包（一季一个包），再按集拆分校验。

## 🚨 先探一次再照表做（字幕站状态漂移得比影视站快）

下面的可用性是快照，**同一个月内就会变**：assrt 上午搜索页 200 可下，下午就回 402；
subhd 主域 000 而 `subhd.me` 根页 200 但搜索路径依旧超时。所以**永远先跑一条探测，再决定走哪条路**：

```bash
for u in https://assrt.net https://subhd.me https://www.subhd.tv \
         https://www.zimuku.org https://www.subdl.com https://www.opensubtitles.org; do
  printf '%-32s ' "$u"
  curl -s -o /dev/null -m 8 -L -A 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)' -w '%{http_code}\n' "$u"
done
```

**根页 200 不等于能用**：还要拿真实搜索路径再探一次（`/sub/?searchword=` / `/search/`），
很多站是“门开着、里面挂了验证或计费”。**两次都通才开工**，否则直接转”先查片源自带轨“那条路。

**不要为了拿一个字幕包去注册账号、过微信验证墙或绕付费**——成本远高于收益，直接告诉用户
“你的字幕站账号/网盘字幕包发我路径最快”，拿到后你负责改名配对、校时、转格式、验同步。

## 用户点名某个字幕组时：答「署名分布」，别重复「找不到」

用户问「某某字幕组没做过这片吗」时，他要的是**那个组到底覆盖到哪一季**，不是再听一次「没搜到」。做法：

```bash
# 剧名 + 组名一起搜，命中条目会把组名写在标题里（如「…倾情奉献」「YYeTs」「风软」）
"https://assrt.net/sub/?searchword=<urlencode 剧名 + 组名>"   # 必须带 Referer
```

回答三件事：① 该组有署名的**季/集范围**（比如集中在 S05–S08，逐条列几个代表条目）；② 目标季**有无独立字幕条目**；
③ 没有的话**给机制解释**（早期很多组是 RMVB 内嵌中字整集分发，字幕从不单独放出；官方站已关站 → 现无文件可下）。
只有这样「没有」才是有信息的结论。**也不要凭印象断言某组做过或没做过**——署名分布必须来自检索结果。

## 站点优先级（实测快照，用前重探）

| 站点 | 状态 | 结论 |
|---|---|---|
| **assrt.net（射手网伪）** | 加 Referer 后**稳定 200**（见下「402 的真相」） | ✅ 首选 |
| subhd.tv / subhd.me | 主域 000；`subhd.me` 根页 200 但 **搜索路径超时**；subhd.tv 另有**微信验证墙** | 备选；要关注公众号「火星研究社」发页面给的数字，30 天/浏览器 |
| subtitlecat.com | 200 | 单片可用；美剧资源少、中文条目稀 |
| opensubtitles.org | 401（要 登录/API key）；`.com` 403 | 别浪费时间；要它就必须有 key |
| zimuku.org | 301 跳转自身形成环，根页 404 | 少用 |
| subdl.com | 403（Cloudflare） | 别碰 |
| subtitlecat.com | 200，搜索返回 200 | 单片可用；美剧资源少、中文条目稀；`index.php?search=` 是唯一可用搜索路径 |

## subhd.tv 结构（备用）

- `/d/<数字id>` = 剧集总页（按集列出各家字幕）；`/a/<短ID>` = 真正的单条字幕详情页
- 下载端点 `/down/<短ID>`，**但需先过微信验证墙**
- 裸 curl `/down/` 返回 403；点按钮后是新开标签到 `/down/<短ID>`
- 结论：能用 assrt 就别碰 subhd

## assrt.net 下载（已验证）

### 🚨 402 的真相：不是站点抽风，是缺 Referer

搜索页要 **UA + `Referer: https://assrt.net/`** 两个头一起给。只给 UA 时返回 **402**（812 字节），
看起来像“站点时好时坏”，实际是反爬在判来源页：**加上 Referer 后同一时刻稳定 200**。
别据此得出“assrt 今天不可用”的结论去换站。

```bash
curl -sL -m 25 -A 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15' \
  -H 'Referer: https://assrt.net/' \
  "https://assrt.net/sub/?searchword=<urlencode 关键词>" -o /tmp/assrt.html
```

详情页与 `/download/` 同样带上 `-H 'Referer: https://assrt.net/xml/sub/<a>/<b>.xml'`。

```
搜索   https://assrt.net/sub/?searchword=<关键词>
详情   https://assrt.net/xml/sub/<前三/后>/<id>.xml   # 返回 HTML 详情页，不是 XML
```

详情页里每个文件是 JS 调用：

```js
function onthefly(a,b,c){location.href="/download/"+[a,'-',b,c].join("/");}
// a=字幕id, b=文件序号, c=文件名(含全角字符, 需 URL 编码)
```

- **整包下载可通**：`/download/<id>/<urlencode(包名)>.zip` → 302 到 `file0.assrt.net`，带 `content-disposition`
- **单文件下载被反爬**：`/download/<id>/-/<idx>/<文件名>` 返回 **HTTP 493** + 错误 XML 页，不要在这上面反复试
- 所以：**下整包，然后本地解压**

### 🚨 一季往往有多条条目，选包看「发行源是否与片源同版」，不看体积

同一部剧会搜出好几条整包（`...S01.WEB-DL...`、`...S01.DVDRip...`、`...S01 REPACK 720p WEB-DL...`、
各季合集、单集字幕）。**字幕时间轴跟的是发行源，不是剧名**：

- 片源是 `1080p.WEB`/`WEB-DL` → 选标 `WEB-DL` 的包（720p WEB-DL 的字幕与 1080p WEB-DL 同版时间轴，可直接用）
- 片源是蓝光原盘 → 选 `BluRay`/`REMUX` 包
- **`DVDRip` 包不要配 WEB 片源**，剪辑与片头差异会让全季整体偏移
- 拿不准时**两三个包都下**（每个才几百 KB），解出来比末条时间码，选与片长吻合的那套

### 包内常见三套变体：优先 `_Chs`

美剧整包常同目录给三份：`X.srt`（原版，可能是双语）、`X_Chs.srt`（纯简体）、`X_English.srt`（纯英）。

- **优先 `_Chs`**：多为 UTF-8、干净、纯简
- **原版双语常见两个毛病**：编码是 **GBK**（播放器按 UTF-8 读会乱码）、开头被塞**广告行**
  （形如「冷门资源&字幕定制（订阅号：XXX）」）。交付前扫一遍：
  ```bash
  grep -l -iE '订阅号|公众号|资源定制|www\.|https?://' *_Chs.srt
  ```
  命中就换文件或单独说明，别直接把带广告的版本交上去
- 文件名带 `.gb.srt` 后缀 = 简体（gb 是简体标记，不是国标编码承诺，仍要验实际编码）

## 包可能是 RAR 挂着 .zip 后缀

**解不开就先换包，别在解压器上死磕。** 实测同一个站里：一份 RAR5 用 7zip 免费版解会逐条报
`Unsupported Method`（压缩方法不受支持，不是文件损坏），换同剧另一条**真 ZIP** 整包就一次解开。
判据：`b[:2]==b'PK'` 是 zip、`b[:4]==b'Rar!'` 是 RAR；**能选真 ZIP 就别拿 RAR**。

同一条剧的搜索页里通常并存好几种包（`...720p.WEB-DL...zip`、`...DVDRip...zip`、iTunes/DisneyPlus 版），
**换包的成本只有几秒钟，而折腾解压器可能要十分钟**——先按「发行源是否与片源同版」挑一条真 ZIP，再谈解压。

### 需要一个解压器时：无 root 从 Debian 源直接取二进制

本机可能没有 unrar / 7z / bsdtar；**不要 `apt-get install`**（uid 非 root，`apt-get download` 也会因缺包索引报
`Unable to locate package`）。可行路径是直接从 pool 取 `.deb` 再就地展开：

```bash
# 1) 列出 pool 里现成的版本（不要猜文件名）
curl -sL -m 25 'http://deb.debian.org/debian/pool/main/7/7zip/' | grep -oE '7zip_[^"]*_amd64\.deb' | sort -V | tail -3
# 2) 下 .deb → 就地展开到自己的目录（不需要 root）
curl -sL -m 90 -o /tmp/7zip.deb 'http://deb.debian.org/debian/pool/main/7/7zip/<版本>_amd64.deb'
mkdir -p /opt/data/tools && dpkg-deb -x /tmp/7zip.deb /opt/data/tools/7zip
```

🚨 **`/usr/bin/7z` 是个包装脚本**，里面写死了绝对路径 `/usr/lib/7zip/7z`，展开到别处后直接调它会报
`exec: /usr/lib/7zip/7z: not found`。要调真正的二进制并指定库路径：

```bash
export LD_LIBRARY_PATH=/opt/data/tools/7zip/usr/lib/x86_64-linux-gnu
/opt/data/tools/7zip/usr/lib/7zip/7z x -y -o/tmp/out /tmp/pkg.zip
```

另一条路是用系统已有的 `libarchive.so.13` + Python 绑定（`libarchive-c`，**必须装进 `/opt/data/.venv`**，
直接 `pip install` 会落到 `/opt/data/home/.local/lib/python3.14`，venv(3.13) 里 import 不到）：

```python
import libarchive, pathlib
with libarchive.file_reader(src) as a:
    for e in a:
        if e.isdir: continue
        (out / pathlib.PurePosixPath(str(e.pathname)).name).write_bytes(b''.join(e.get_blocks()))
```

## 拿到包后必做的校验

### ① 与片源的时间轴是否同版（最硬的一条：逐集比时长）

字幕条数对、汉字够，**仍可能整体偏移**——只有和视频对一遍才算验过：

```python
# 视频 ffprobe format=duration  vs  字幕最后一条时间码
# 余量（视频时长 − 末条时间码）= 片尾字幕段，美剧通常 45–120 秒
```

**全季余量都落在同一个小窗口里 → 同一版时间轴，可用。**
若个别集余量跳到分钟级或为负 → 那几集不是同版（长短版、带/不带 recap），单独换包。

跑法：`ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 <mp4>` 逐集取时长，
与 `.srt` 里最后一个 `-->` 时间码相减，一次打印 22 行就能看出有没有离群。

### ② 下载没完就能先判：`.partial` 也能 ffprobe

mkv 的头段就带流信息，所以**边下边探**完全可行：

```bash
ffprobe -v error -show_entries stream=index,codec_type,codec_name:stream_tags=language,title \
  -of csv=p=0 "X.mkv.<hash>.partial"
# → 2,subrip,subtitle,eng,English / 3,subrip,subtitle,eng,English (SDH)
```

有内封英轨就抽出来当底稿；同时 `format=duration` 也能读（约等于已下部分，够做量级判断）。

### ③ 内容级校验

逐集算：`Dialogue:` 行数、汉字数、英文字母数、时间轴最大端点、**时间轴回退次数**。

- 回退次数必须为 0 —— 有回退说明多集被串成一个文件
- 汉字 >800 且英文字母 >1500 才算中英双语
- 时长要和单集时长（美剧 40–55 分钟）对得上；**全季不该只有 697 行对白**（那是一集的量）

伪代码判据：`lines>150 and 汉字>800 and 英文>1500 and 回退==0`

## ASS → SRT（兼容性兜底）

```bash
ffmpeg -y -v error -i X.ass X.srt
```

ffmpeg 会把 ASS 的内联样式带进 SRT，必须再清：

```python
re.sub(r'\{[^}]*\}', '', t)        # {\an5} {\pos(..)}
re.sub(r'</?[a-zA-Z][^>]*>', '', t)  # <font> <b>
```

## 里番 / 成人 OVA 的中文字幕（assrt 是唯一有戏的地方）

成人动画的中字**只在 assrt** 出现，两种载体：

1. **按作品命名的条目**：如「最终痴汉电车Rail.1-3」= 3 个简体 `.srt`（400/402/352 条）。
   标题是「中文片名 + 日文篇章名（Rail / Track / Molester）」，用**中文片名**搜命中率最高。
2. **字幕组年度合集条目**：如「2012年裹番作品大合集」= 94 个魔穗（`[Maho.sub]`）`.ass`，一次覆盖当年全部作品。
   搜 `魔穗 <日文名>` 或 `合集` 能找到；命中的是整个年度包，**要按包内文件名挑出目标那一两条**。

检索词三路都试：**中文片名 / 日文原名 / 字幕组名**；sukebei 也搜一遍 `魔穗 <日文名>`——
有的作品直接有组压好的中文整集版（`[魔穗字幕组][ピンクパイナップル]…（Chinese）`）。
2000 年代的老作品大概率从没被汉化：**assrt + sukebei 都没有就如实报「没有中字」**，不拿机翻补位。

### 🚨 合集包的两个编码坑（都会让你误判「文件是空的」）

**① zip 里的日文文件名是 cp932（老包也常是 GBK）**，`ZipFile.namelist()` 直接给乱码（`╫ε╜K│╒¥hδè▄ç`），
看着像坏包，其实是老 zip 的编码约定。**两个都试，别只试一个**：一批同源包里 cp932 能用、GBK 那个 cp932 全失败而 gbk 全成功，
只写 cp932 会把整包判成无法识别：

```python
for info in z.infolist():
    raw = info.filename.encode('cp437')
    for enc in ('cp932', 'gbk'):
        try:
            name = raw.decode(enc); break
        except UnicodeDecodeError:
            continue
    # → 最終痴漢電車NEXT Molester.1「…」.ass / 感染 淫欲の連鎖 #1～山岸優編～.ass
```

注：同一个系列的不同卷在不同条目里可能一个叫「姦染」、一个叫「感染」（日文原题就是《感染 淫欲の連鎖》），
**按文件名 grep 作品时两个写法都要带上**。

**② 魔穗的 `.ass` 是 UTF-16LE 带 BOM（头两字节 `ff fe`）**：`grep 'Dialogue'` 一条都搜不到、
逐行迭代也是空 → 极易误判成空壳文件。必须显式解码：

```python
txt  = open(f, 'rb').read().decode('utf-16')          # 有 BOM，用它自动判
rows = [l for l in txt.splitlines() if l.startswith('Dialogue:')]
times = [l.split(',', 2)[1] for l in rows]             # H:MM:SS.cc
```

### 🚨 assrt 搜索：一次只放一个词，组合查询会直接空

实测「魔穗字幕组 2015年7月」「<片名> <组名>」这类多词组合**往往直接返无结果**，不是真没有；
拆成**单个短词**（片名 / 日文名 / 组名 / 年月）分别搜，再在结果里按文件名过一遍。
用月度合集找无独立条目的作品时的实际做法：先搜「合集」拿一批月合集条目（如 `魔穗字幕组 2018年8月`、`部分里番字幕合集`
——后者实测一个包 220 个 `.ass`，多部成片都在里面），下载后 `7z l` 列清单，再按作品关键词 grep 挑。

### 安装与交付

- 命名与视频同名（`.srt`）或 `<视频名>.zh.ass`（mkv 已有英字轨时），播放器才自动加载
- **原样交付、不转编码**（用户铁律）。但完成消息里要主动说「原件是 UTF-16，若播放器乱码跟我说我转 UTF-8」——
  **先问再改**，别自作主张转格式
- 对轴校验用**末条时间码 vs 视频时长**：这类 25–30 分钟的 OVA 余量通常 0.1–2 分钟（片尾）；
  余量到 5 分钟以上就是配错了作品或版本
- 有两条作品命中、两条全网没有是常态，**逐部报清楚谁有谁没有**，不要用一句「大部分找到了」含糊过去

## 坑

- **bash 会吞 `python3 -c "..."` 里的反斜杠**：`\\[` 进到 Python 变成 `\[`，正则静默失效。带反斜杠的逻辑一律写成 `.py` 文件再跑。
- 别用 `grep -c '中文'` 判断页面内容，多字节匹配不可靠，用 bs4 + Python 统计。
- bs4 在本机**没有 lxml 后端**，`BeautifulSoup(h,'lxml')` 会 FeatureNotFound，用 `'html.parser'`。
- 搜索引擎式的宽泛匹配会把侧栏「热门推荐」当成结果；subhd 页面里 `/d/` 链接大半来自侧栏，解析前先 `decompose()` 掉 sidebar 容器。
