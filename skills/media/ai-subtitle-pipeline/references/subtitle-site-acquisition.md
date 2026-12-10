# 现成中文字幕获取：站点结构与可直接执行的抓法

先看 SKILL.md 的「第零步」：**有人工作品就不要自己造**。这里只讲怎么把文件拿到手。

---

## 1. assrt.net（射手网·伪）—— 首选

### 搜索

```bash
Q=$(python3 -c "import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1]))" '怪奇物语 第一季')
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
curl -sL -m 25 -A "$UA" --noproxy '*' "https://assrt.net/sub/?searchword=$Q" -o /tmp/assrt.html
```

直连可用，无需代理。结果条目里的链接形如 `/xml/sub/734/734076.xml`——
**这个名字骗人**：它返回的是 HTML 详情页（`content-type: text/html`），不是 XML，直接按 HTML 解析。

### 从详情页取下载地址

详情页里真正可用的链接只有**整包**这一种：

```
/download/<sub_id>/<urlencode(文件名)>
```

形如 `/download/734076/%E6%80%AA…%20Stranger%20Things%20(2016).zip`。
带 `-e <详情页URL>` 与 UA 请求，返回 302 跳到 `file0.assrt.net`，跟 `-L` 即可落地，
响应头有 `content-disposition: subtitle; filename="…"`。

**包名后缀不等于真实容器。** 文件名写 `.zip` 但头 4 字节可能是 `Rar!`。落地后先判：
`b[:2] == b'PK'` → zip，`b[:4] == b'Rar!'` → RAR。按后缀选解压器会直接 `BadZipFile`。

### 单文件下载被反爬拦着

详情页每条文件是 JS 触发：`function onthefly(a,b,c){location.href="/download/"+[a,'-',b,c].join("/")}`，
即 `/download/<sub_id>/-/<序号>/<文件名>`。**注意 `-` 前有独立一段斜杠**。
直接 curl 这个 URL 会拿到 **HTTP 493 + 831 字节的 `/errpage/40x`** 错误页——不是 404、不是文件名错，
是反爬。别在这上面反复试单个文件，**走整包**。

### 解 RAR（没有 unrar/7z 也能解）

本机没装 `unrar`/`7z`/`bsdtar` 时，用系统已存在的 `libarchive.so` + 纯 Python 封装：

```bash
/opt/data/.venv/bin/python3 -m pip install libarchive-c
```

> 必须用 **venv 的 python 显式调 pip**。裸 `pip` 会落到 py3.14 的 user site
> （`Defaulting to user installation … python3.14/site-packages`），venv 的 py3.13 里 `import libarchive` 仍失败。

```python
import pathlib, libarchive
out = pathlib.Path('extracted'); out.mkdir(exist_ok=True)
with libarchive.file_reader('pack.zip') as a:      # 名字叫 zip，内容是 RAR 也行
    for e in a:
        if e.isdir:
            continue
        name = pathlib.PurePosixPath(str(e.pathname)).name
        (out / name).write_bytes(b''.join(e.get_blocks()))
```

---

## 2. subhd.tv —— 资源最全但有微信墙

搜索：`https://subhd.tv/search/<urlencode(片名)>`，直连 200。

### 两种页面别搞混

| 路径 | 含义 |
|---|---|
| `/d/<纯数字>` | 剧集/影片**总页**，按集列出各家字幕 |
| `/a/<短ID>` | **单条字幕**页（真正能下载的粒度） |

总页里每集下面挂着多个字幕组条目，双语/简体/繁体/英语、SRT/ASS、下载次数都在行内文本里，
可以按「双语 + 下载次数」挑。

**解析坑**：右侧栏「IMDb 热门电影」也全是 `/d/` 链接，先按 `col-lg-3`/侧栏类名 `decompose()` 掉，
否则会把侧栏当搜索结果。bs4 用 `html.parser`，**不要传 `lxml`**（venv 里可能没有该 tree builder，
会抛 `FeatureNotFound`）。

### 下载：被微信验证墙挡着

`/down/<短ID>` 是真实下载端点，但**直接请求返回 403**。用浏览器打开该页会看到原文：

> 下载前请先在微信公众号验证 … 在微信里搜索公众号「火星研究社」，点关注。
> 在公众号里发送数字 `912826`。发送后本页会自动解锁下载，30 天内这个浏览器不用再验证。

**这属于必须用户本人操作的验证**，不要替他点、不要猜。正确动作：
① 告诉用户需要哪一步（关注哪个号、发什么）；② 或者**换 assrt / subtitlecat 拿同一个字幕组的作品**，
往往根本不用过墙。

发现下载端点的办法：浏览器里挂 `XMLHttpRequest`/`fetch` 钩子后点「下载字幕文件」，
新标签的 URL 就是端点（`Target.getTargets` 能看到）。

---

## 3. subtitlecat.com

直连可用，抓取细节（模糊搜索过滤、语言后缀锚定、000 重试、三判据）见 `jav-auto-download` 的
「字幕补抓」章节与 `scripts/subcat_zh_scan.py`。美剧同样适用，按 `剧名 + S01E01` 搜。

---

## 交付前必须做的三项核验

拿到文件不等于交对。最少跑这三条：

1. **逐集字数**：`len(re.findall(r'[\u4e00-\u9fff]', t))`，0 或个位数就是拿错语种了。
2. **时间轴是否串集**：把 `Dialogue:` 的时间排序，出现「比上一行还早 60 秒以上」就是多集拼在一个文件里，
   或整包其实只有一集（实测某「整季」包只有 697 行 / 45 分钟 = 单集）。
3. **双语是不是真的双语**：分别数汉字与 `[A-Za-z]`，两者都上万才是中英对照；
   只有一边说明是单语版。

用户反馈「只有英文」时，先按上面第 3 条自查文件内容，再怀疑播放器。**不要一上来就重做字幕。**

### 证明「真的能显示」再交付

```bash
ffmpeg -y -v error -f lavfi -i "color=c=black:s=1280x720:r=2:d=210" \
  -vf "subtitles=/tmp/test.srt:force_style='FontSize=22'" -ss 195 -frames:v 1 /tmp/render.png
```

再让视觉模型读这张图，能读出中文就说明字形/编码没问题（本机中文字体 `NotoSansCJKsc-Regular.otf`）。
比只报数字有说服力。
