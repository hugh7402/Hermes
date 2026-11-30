# 原生表格与嵌入图的重做配方

适用于 beautify 路线里「原稿是表格页 / 整页矢量图页」的情形：这两类对象**不能靠重画文字框解决**，
要么原位改属性，要么整张换掉。

---

## 一、原生表格：原位重做（保留可编辑）

表格页一律**保留 `table` 对象**，不要拆成一堆文本框——用户要在 PowerPoint 里继续改。

### 1. 先关掉内置样式强调

```python
from pptx.oxml.ns import qn
tblPr = tbl._tbl.find(qn('a:tblPr'))
tblPr.set('firstRow', '0')      # 不自动强调首行
tblPr.set('bandRow', '0')       # 不自动隔行底纹
```

**不做这一步，`cell.fill` 设了也看不出效果**——内置 table style 的强调色压在你设的填充上。

### 2. 行高逐行写，不要均分

拥挤行（多阶段日期、多条工期堆叠）必须单独加高，其余行统一：

```python
COL_W = [1.92, 1.02, 1.70, 2.28, 1.18, 4.00]        # 合计＝表宽
ROW_H = [0.50, 0.42, 0.42, 0.86, 0.42, 0.42, ...]   # 0.86 是那个三行内容的行
for i, w in enumerate(COL_W):
    tbl.columns[i].width = Inches(w)
for i, h in enumerate(ROW_H):
    tbl.rows[i].height = Inches(h)
```

判据同正文容量：`行数 = ceil(字数 / int(框宽/(字号/72)))`，`需要高 = 行数 × 字号 × 1.2 / 72`。
三行 10.5pt 约需 0.55in，加到 0.86in 留出呼吸；加到 0.96in 会被评价「过高、松散」。

### 3. 边框只做横线

汇报表格不要网格。只留行间发丝线，表头下沿与末行用红线收口：

```python
def set_cell_border(cell, edges, color_hex='E4C2C5', width=6350):
    """CT_TableCellProperties 里 lnL/lnR/lnT/lnB 必须排在填充元素之前。"""
    tcPr = cell._tc.get_or_add_tcPr()
    order = ['L', 'R', 'T', 'B']
    for e in order:                                  # 先清旧边
        for old in tcPr.findall(qn(f'a:ln{e}')):
            tcPr.remove(old)
    for e in order:                                  # 按顺序插到最前
        ln = tcPr.makeelement(qn(f'a:ln{e}'),
                              {'w': str(width if e in edges else 0),
                               'cap': 'flat', 'cmpd': 'sng', 'algn': 'ctr'})
        if e in edges:
            fill = ln.makeelement(qn('a:solidFill'), {})
            fill.append(fill.makeelement(qn('a:srgbClr'), {'val': color_hex}))
            ln.append(fill)
        else:
            ln.append(ln.makeelement(qn('a:noFill'), {}))   # 不画的边也要显式 noFill
        tcPr.insert(order.index(e), ln)
```

### 4. 配色与对齐（国企/政务口径）

| 项 | 值 |
|---|---|
| 表头 | 浅粉底 `#F2D0D3` ＋ 深红字 `#A30000` 12pt 加粗居中 |
| 数据行 | 白 / `#FBE9EA` 交替（`FDF2F3` 太浅，投影看不出来） |
| 行间线 | `#E4C2C5` 0.5pt |
| 表头下沿、末行下沿 | `#C00000` 1pt |
| 首列 | 深灰 `#595959` 加粗（模块名本身就是层级） |
| 数值列、日期列 | 居中；文本列左对齐 |

行内边距 `margin_left=0.10in`、`margin_top/bottom=0.03in`，`vertical_anchor=MIDDLE`。

### 5. 验证

```python
import zipfile, re
x = zipfile.ZipFile(OUT).read('ppt/slides/slide16.xml').decode()
print(re.findall(r'<a:tr h="(\d+)"', x))          # 逐行行高（EMU）
print(re.findall(r'srgbClr val="(\w{6})"', x))     # 填充/字色是否落盘
```

再用 `scripts/pptx_preview.py` 渲一版确认表格填充与行高都画出来了。

---

## 二、整页矢量图（WMF/EMF）：先读内容，再决定去留

### 1. 认清它是什么

```python
for sh in slide.shapes:
    if sh.shape_type == 13:                 # PICTURE
        img = sh.image
        print(img.ext, len(img.blob), img.size)   # 例：wmf 831494B (3642, 1621)
        open('/tmp/pic.' + img.ext, 'wb').write(img.blob)
```

`wmf`/`emf` 是矢量格式：PIL 打不开，预览器只画灰框，**内部字体配色不可编辑**。

### 2. 不装转换器也能读出它写的是什么

矢量图把文字标签以原文存进记录流，直接扫 blob：

```python
import re
strings = set()
for m in re.finditer(rb'(?:[\xb0-\xf7][\xa1-\xfe]){2,}', blob):   # GBK
    strings.add(m.group().decode('gbk', 'ignore'))
for m in re.finditer(rb'(?:[\x00-\xff][\x4e-\x9f]){2,}', blob):   # UTF-16LE
    strings.add(m.group().decode('utf-16-le', 'ignore'))
```

同一份文字通常在两种编码里各存一份；按 `m.start()` 排序就是绘制顺序。
实测靠这一步从一张 Visio 甘特图里完整还原出 60 多个任务名（`达成初验数据汇聚成效目标` 之类），
足以判定它是「任务级大甘特」而不是「模块级小结」。

> 手写 WMF 记录解析器（`dwSize` + `rdFunction` 逐条走）对某些工具导出的流会失败——
> 扫字符串比解结构稳，先扫字符串。

### 3. 两条出路

| 情况 | 做法 |
|---|---|
| 图表数据在别的页有完整文字版（如另一页就有同维度表格） | **按那份数据重画成原生形状**，可编辑、能对齐全篇配色 |
| 原图信息比任何可得的文字源都细 | **不要重画**，先请用户把该图另存为 PNG 发回来，照着再现 |

重画成原生图形的通用套路（甘特图为例）：

- 时间轴按**真实日期比例**定位，不要按序号等距——等距会让「同月两个节点」和「跨两个月」看起来一样远。
- 条形分档配色要拉**明度差**（`#C00000` / `#E06C6C` / `#F5B8B8`），只差一点红会被判「区分不出来」；
  中红和浅红在浅粉底纹上尤其分不清，**甘特区就别上隔行底纹**，纯白＋竖网格线。
- 阶段验收点用菱形/空心标记，配图例；图注写清特殊处理。
- 轴上方只放月份刻度，**不要再叠「时间节点」这类列名**——会和第一个刻度撞在一起。

### 4. 必须交代的降级

原图 60 行 → 重画 11 行，是**信息量缩水**，不是美化。交付时明说：
丢了什么层级、为什么（矢量图内部不可编辑）、保留细节的两条路（用户另存 PNG／提供原始数据）。
把选择权交回去，不要替用户接受降级。

---

## 三、整页位图架构图（PNG/JPEG）：只重配色，层级一格不动

架构图被压成一整张位图时（`sh.image.ext` 是 `png`/`jpeg`，该页形状数只有个位数），
字体、模块、连线全都改不了。用户若说「**层级可以不变，把配色和视觉弄好看**」，
答案就是**像素级重配色，不是重画**——60+ 模块的层级关系重画一遍，出错概率远大于收益，
而且用户已经明确说了层级不用动。

### 1. 先统计色板，别猜「丑在哪」

```python
from collections import Counter
c = Counter(im.convert('RGB').getdata()); tot = w * h
for col, n in c.most_common(12):
    print('#%02X%02X%02X  %.2f%%' % (*col, n / tot * 100))
```

判据（政务/国企口径）：

- **单一高饱和色占比 > 15%** ＝ 大面积铺色。此时红色已从强调色退化成底色，必改。
- 同一色系有 4–5 档明度**挨得很近**（`D86565 / E8A9AC / F7C9CD` 这种）→ 层级本来就分不出来。
- 灰是**杂灰**（`808080` 与 `909090` 混用，还和红混搭）→ 整片发脏，统一成中性灰。
- 只剩 11 个主色说明它本身不花，问题在面积配比和明度间距，不在色相数量。

### 2. 两步变换

**第一步：距离反比加权的色板映射。** 保留相对深浅，所以层级不变，且不会像最近邻映射那样产生硬边：

```python
d = np.linalg.norm(flat[:, None, :] - OLD[None, :, :], axis=2)   # OLD/NEW 各 11 个主色
w = 1.0 / (d ** 2 + 64.0); w /= w.sum(axis=1, keepdims=True)
out = (w @ NEW).clip(0, 255)
```

**第二步：大面积深色的明度反转——真正把颜色占比降下来的那一步。**
只做第一步，深红面积仍是 22%。把「深色填充 ＋ 块内白字」整体反转成「浅色底 ＋ 深色字」：

```python
cov    = boxmean(R, 7)                    # 15×15 邻域内深色占比，积分图(cumsum)实现
inside = cov > 0.72                       # 大块内部（含块内白字）
t      = np.clip((L - 0.30) / 0.70, 0, 1)[:, :, None]
inv    = LIGHT * (1 - t) + DEEP * t       # L 低的填充→浅，L 高的白字→深色
out    = np.where(inside[:, :, None], inv, out)
```

四个必须知道的行为：

- **方向别搞反**：是 `LIGHT*(1-t) + DEEP*t`。写成 `DEEP*(1-t)+LIGHT*t` 会把深色填充映射成深色，等于什么都没改（踩过一次）。
- **块边缘自动留深色描边**：边界处的窗口含块外浅色，`cov` 掉到阈值以下不被反转，轮廓天然保留。不要额外加描边，加了会变噪。
- **细线不会被吃掉**：3px 的线 `cov ≈ 3/15`，远低于阈值，保持深色。这个机制同时保住了分隔线和边框。
- 实测深红占比 `22.1% → 8.7%`，视觉重量回到强调色。

### 3. 🚨 反转后必须验「有没有看不见的字」

反转最大的风险：某块填充翻成浅色、但块内白字没翻 → 白字压浅底，全看不见。
**这个必须量，不能看图**：

```python
bad = white & (boxmean(pink_mask, 4) > 0.55)   # 被浅色包围的白像素
print(bad.sum())                               # 必须是 0
```

vision 一定会说「部分小字仍是白芯描边」「建议改成实心深色字」——
那是缩略图上小字的抗锯齿观感。像素统计为 0 就是没问题，**不要为它去改**。

### 4. 同页的大色块文本框

这类总览页常配一块「建设原则」说明，原稿往往是脏色填充（土橘/肉粉之类）＋大字号。
改法：浅粉面板 `#FDF3F4` ＋ 左侧 3.5px 红窄条 ＋ 正文 **18pt**（投影下限，16pt 后排吃力）＋ 行距 1.45。

**面板高度按内容收，不要拉齐图片高度**：126 字 18pt 只占约 4.13in，面板拉到 5.58in 时
底部实测空 18%（约 1in），会被判「左轻右重、下半截空着」。收到约 4.95in 并在图片高度内垂直居中后，
上下留白 0.38in / 0.44in，文字占面板 83%。

---

## 四、位图架构图 → 原生可编辑形状（用户升级要求时）

**重配色只是止血。** 第三节能把脏色板变干净，却永远改不了字。用户看完重配色版很可能接着说
「架构图是张图片，你要转化成可编辑的PPT」——交付门槛一旦提到「可编辑」就必须整页重建。
**在交重配色版时就说明「这是过渡，转原生是另一档工作量」**，别等他再提一轮。

### 1. 先解决宽度冲突，再动形状

这类总览页通常是「左边一块说明文字 ＋ 右边一张图」。留给图的 8.7in 塞 70+ 元素必然挤成一团。
**把说明文字从左侧竖栏提到顶部通栏导语带**（文字一字不动），图就能拿到 12.2in 全宽，
六个数据仓才排得开。改完主动交代「说明文字换了位置、一字未改」，
并给出坚持保留左窄栏的代价（图内字号压到 6pt，投影看不清），让用户自己选。

### 2. 数据驱动建模，不要一个 shape 一个 shape 手写

写成「层带 + 模块」两级数据后遍历生成，才改得动也数得清：

```python
def band(slide, y, h, label):            # 一层：左侧层标签 + 右侧层容器
    shape(slide, X_LB, y, W_LB, h, RED)
    tb(slide, X_LB, y, W_LB, h, label, vert=True)
    shape(slide, CX0, y, CX1 - CX0, h, BAND)

def module(slide, x, y, w, h, text):     # 功能模块小框
    shape(slide, x, y, w, h, LIGHT_RED, RED, 0.5, MSO_SHAPE.ROUNDED_RECTANGLE, 0.14)
    tb(slide, x, y, w, h, text)
```

### 3. 🚨 辅助函数的 kind 是 int 枚举，位置参数一漏就炸

`shape(slide, x, y, w, h, fill, line, lw, kind, radius)` 这种长签名，调用时漏掉 `lw`
会让 `MSO_SHAPE.ROUNDED_RECTANGLE` 落到 `lw`、圆角 `0.12` 落到 `kind`，报
`KeyError: no autoshape type with id '0.12'`。

想加「漏传 lw 就自动顺移」的兜底，**必须用 `enum.Enum` 判，不能用 `isinstance(x, (int, float))`**——
`MSO_SHAPE` 是 int 枚举，`isinstance` 判定为真，兜底静默失效，照炸不误：

```python
if isinstance(lw, enum.Enum):              # ✅ 不是 (int, float)
    radius = kind if isinstance(kind, (int, float)) else radius
    kind, lw = lw, 0.75
```

更稳的做法：这类多默认值签名**一律用关键字实参**传 `kind=`/`radius=`，不靠位置。

### 4. 竖排标签一律 eaVert，并按数量断言

层标签、左右总括条、竖排小条（如「电子证照」）都用 `vert="eaVert"`。
重建完数一遍：`x.count('vert="eaVert"')` 必须等于竖排标签的实际个数
（本例 13 ＝ 左侧总括 2 ＋ 层带 7 ＋ 右侧体系 3 ＋ 竖排模块 1）。
数字对上才能证明没有哪个标签漏了竖排、靠窄框折行冒充。

### 5. 内容完整性：把原图每个标签列成 must 清单

位图没有文字层，grep 无从下手，重建后极易静默漏项。先把原图切块放大读出全部标签，
写成 `must` 列表再断言，这是唯一能证明「一个元素都没丢」的手段：

```python
txt = ' '.join(sh.text_frame.text for sh in slide.shapes if sh.has_text_frame)
miss = [m for m in must if m not in txt]
assert not miss, miss                      # 实测 88 项，缺失 0
```

同页那段说明文字另外单独断言首尾两句仍在。

### 6. 交付指标与必须交代的限制

`PICTURE` 数为 0、越界 0、`vert` 计数对、must 清单 0 缺失——四条全过才能说「已转为可编辑」。
预览器画不出竖排、也画不出 `GEAR_6`/`CLOUD`，交付说明里要点明
「请到 PowerPoint 里确认竖排方向与图标形状」，不要让用户在截图里找图标。
原图里字形相近、拿不准的提法（如「部门1空间」与「部门J空间」）照原样抄并单列出来请用户确认。
