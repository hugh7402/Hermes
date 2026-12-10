# 中文字幕获取（美剧/影视）· 实测路径

目标：给影视/剧集找中文字幕，优选**中英对照**。优先拿整包（一季一个包），再按集拆分校验。

## 站点优先级（2026-12-08 实测）

| 站点 | 状态 | 结论 |
|---|---|---|
| **assrt.net（射手网伪）** | 搜索页 200，整包可下 | ✅ **首选**，人多用 YYeTs 人人影视源 |
| subhd.tv | 200，但**微信验证墙** | 备选；要关注公众号「火星研究社」发页面给的数字，30 天/浏览器 |
| subtitlecat.com | 200 | 单片可用；美剧资源少、中文条目稀 |
| opensubtitles.org | 401 | 需要 API key，别浪费时间 |
| zimuku.org | 301 跳转异常 | 少用 |

## subhd.tv 结构（备用）

- `/d/<数字id>` = 剧集总页（按集列出各家字幕）；`/a/<短ID>` = 真正的单条字幕详情页
- 下载端点 `/down/<短ID>`，**但需先过微信验证墙**
- 裸 curl `/down/` 返回 403；点按钮后是新开标签到 `/down/<短ID>`
- 结论：能用 assrt 就别碰 subhd

## assrt.net 下载（已验证）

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

## 包可能是 RAR 挂着 .zip 后缀

下载下来的 193KB「.zip」文件头是 `Rar!`。本机**没有** unrar / 7z / bsdtar / unar。

解法：用系统已有的 `libarchive.so.13` + Python 绑定：

```bash
/opt/data/.venv/bin/python3 -m pip install libarchive-c   # 必须用 venv 的 pip
# 直接 pip install 会装进 /opt/data/home/.local/lib/python3.14，venv(3.13) 里 import 不到
```

```python
import libarchive, pathlib
with libarchive.file_reader(src) as a:
    for e in a:
        if e.isdir: continue
        name = pathlib.PurePosixPath(str(e.pathname)).name
        (out / name).write_bytes(b''.join(e.get_blocks()))
```

## 拿到包后必做的校验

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

## 坑

- **bash 会吞 `python3 -c "..."` 里的反斜杠**：`\\[` 进到 Python 变成 `\[`，正则静默失效。带反斜杠的逻辑一律写成 `.py` 文件再跑。
- 别用 `grep -c '中文'` 判断页面内容，多字节匹配不可靠，用 bs4 + Python 统计。
- bs4 在本机**没有 lxml 后端**，`BeautifulSoup(h,'lxml')` 会 FeatureNotFound，用 `'html.parser'`。
- 搜索引擎式的宽泛匹配会把侧栏「热门推荐」当成结果；subhd 页面里 `/d/` 链接大半来自侧栏，解析前先 `decompose()` 掉 sidebar 容器。
