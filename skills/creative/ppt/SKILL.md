---
name: ppt
description: Use when 做/改中文PPT：选模板→路由场景→出原生可编辑 .pptx。
version: 2.0.0
author: Emma
created_by: agent
license: MIT
tags: [PPT, 幻灯片, 演示文稿, pptx, 美化, 重绘, 排版, 模板]
trigger: 当用户说“做PPT”“改PPT”“美化PPT”“重新排版”“用这个模板生成PPT”“单页设计”“出几页PPT”“把文档做成PPT”“做个演示文稿”时加载
metadata:
  hermes:
    tags: [PPT, 幻灯片, 演示文稿, pptx, 美化, 重绘, 排版, 模板]
    category: creative
---

# PPT（唯一入口）

做、改、美化中文 PPT 全部走本 skill。引擎是 **ppt-master**，仓库在
`/opt/data/ppt-master-repo/v6.10.1/`（v6.10.1）。

> 🚨 **迭代纪律**：SVG 是单项最大开销。先出文字版式稿让用户点头再写 SVG；换设计方向前先确认。
> 预览图渲 1280–1400px；**不要每版都跑 vision**，小改动先用几何断言自验（越界/字宽/色板），
> 只在交付前看一次图。改坐标、字号、颜色一律**字符串替换**，不整份重写。
>
> 🚨 **用户点名改某一页时，只交那一页**（单页 pptx ＋ 同名 PNG），不要回传整份。
> 母版照旧同步更新，但**不主动发**——整份等他全部页确认后再合。
>
> 🚨 **改完一页就发一页**，文件名用页名，不带 v1/v2/最终版。

---

## When to Use

- 「做PPT／出几页PPT／把这份文档做成PPT」——从材料生成（管线 A）
- 发来 `.pptx` 模板 ＋ 材料，说「用这个模板生成／填回去」——套模板（管线 B）
- 发来 `.pptx` 说「美化／重新排版／内容不动／不够好看」——beautify（管线 C）
- 成品要加备注、配音、自动播放、切换——并入 Edit Native（管线 D）
- 只有主题没材料——先 topic-research
- 发来自己或别人的成品，说「做得不错／这个是我想要的／学习一下」——**拆参考稿，不产出新 PPT**；
  先做有效性判定再量参数 → `references/design-language-extraction.md`

不适用：纯网页/HTML 的「幻灯片风格」页面（走 `baoyu-design` / `ui-prototype`）。

---

## 〇、🚨 三条全局铁律（先看这个）

### 1. 总起点睛句：14pt 全段加粗 + 关键词深红 + **纯白底**

**每一页必须有这么一段**，放在副标题下、主体上方。用户的原话：
「每个 PPT 都要有的总起点睛的语句，这部分我一般都不加色块，用加粗字体＋不同颜色来表现。」

实测用户定稿文件的逐 run 属性（这是他自己的稿子，照抄）：

| 项 | 值 |
|---|---|
| 字号 | **14.0pt**（不是 9pt） |
| 字重 | **整段全部 Bold**（不是只加粗关键词） |
| 正文色 | `#262628`（P1 用主题色、P2/P3 用 `#000000`，都行） |
| 关键词色 | **`#C00000`**，一段 2–5 处 |
| 底色 | **无**。不得有浅粉带、色块、边框、左侧竖条、上下双发丝线围框 |
| 字体 | **微软雅黑** |
| 长度 | 控制在 **2 行内（约 105–115 汉字）**；超了先删铺陈不删事实 |

用 `build_kpi_deck2.lead()`，不要自己拼 run：

```python
import build_kpi_deck2 as D2
D2.lead(sl, TX + 0.02, y, TW - 0.04, 0.50, [
    ('数据资源建设以 ', False), ('16 条主线、60 项任务', True), ('组织实施：', False),
    ('编目与归集', True), ('解决来源，', False), ...
])
# segs 元素可为 (文本, 是否深红) 或纯字符串；返回总字符数
```

版式预算：点睛段占 `y≈1.00–1.50`，主体从 **1.56** 起（比没有点睛段时下移 0.08–0.12）。

🚨 **这些数值不是猜的，是逐 run dump 用户定稿件得出的——以后遇到任何「照这个样式做」，先 dump 再动手。**
拿不准排版规格时，把参考文件的 `slideN.xml` 按 run 拆开，读 `sz`（字号）`b`（加粗）
`a:solidFill/a:srgbClr`（字色）`a:ea typeface`（中文字体），就能得到精确规格；
走 python-pptx 就遍历 `paragraph.runs` 取 `font.size/bold/color.rgb` 加 `rPr.find(qn('a:ea'))`。
**别用「看着差不多大」估字号**——把 9pt 当成 14pt 就是这一步没做。

### 2. 全篇字体：微软雅黑

用户原话：「我一般 PPT 的字体都用微软雅黑」。
`build_kpi_deck2.cnfont()` 默认就是微软雅黑；**自写 run 时必须走 `cnfont()`**，
它会把 `latin/ea/cs` 三个 typeface 都写上，否则中文在 PowerPoint 里静默回退宋体。
交付前验：`grep -o 'typeface="[^"]*"' 扫 slide XML`，应**只有微软雅黑**（图标 custGeom 无文字不参与）。

---
### 3. 禁用色条，层级靠图形承载

**任何宽或高 < 0.07in 的强调色实心矩形都算色条，一律禁止**：卡片顶部横条、左侧竖条、
段落左侧 accent bar、标题下彩色短下划线。

放行项：① 通栏规则线（w≥11in 且 h≤0.025）；② 发丝线；③ 箭头/旗形/燕尾等方向性图元；
④ **承载文字的色块**（块内有字、高 ≥0.4in，如深红标题底板——用户主力页用它，占页 7–9% 属正常）。

判据一句话：**"细长且下面没有字"才是色条；"成块且有字"是标题底板。**

替代手段按优先级：**图形本身承载**（标题底板／徽章越界 0.11in／分组括号）
**→ 字号半磅级微差**（花卷实测 35–37 档，如 8.1/8.2/8.3/8.7）
**→ 边宽**（花卷签名手法是**几乎只用 0.5pt 一种**：63/64 与 54/71 的描边都是 0.5pt）。

🚨 **花卷实测：0 阴影、0 渐变、0 透明度、0 连接线、0 箭头形状**（两页架构图样本）。
所以 `soft_shadow()`、直角连接线+实心箭头都**不是必选项**，别当加分项硬加——
层级优先靠描边、字号和图形本身。

🚨 **颜色必须编码语义**。`[RED, RED_MID, RED_DEEP][i % 3]` 这种按序号轮换是假装饰，必改；
同一含义只能一个色值。

📖 判据、实测对比、七种替代手法的完整参数 → `references/ai-smell.md`

**门禁只有 3 条硬判定**（21 页优质样本回测过）：① 细长色条 = 0；② 强调色填充 ≤15%；
③ 同一语义的强调色近似取值 ≤2 种。字号档位/边宽档位**只描述不判定**——
花卷自己就用 3 档字号、0–3 档边宽，拿来当门禁会误杀好页。

**参考语料**（`/opt/data/.ppt-specs/ref-corpus/`，涉密·gitignored）：
花卷 AI 成品 = **设计参考基准**；用户手写件 = **素材**（人工件多变，不作硬规则来源）。
详见 `references/design-baseline.md`。

🚨 **拆完必归档，否则下次还得重拆。** 用户发来他认可的成品（「做得不错」「这个也做参考」）时，
拆完立刻归档并生成逐页量化：

```bash
/opt/data/.venv/bin/python3 /opt/data/scripts/build_ref_corpus.py \
    add <源文件> <短名> human\|ai "一句话说明"     # 归档＋量化
/opt/data/.venv/bin/python3 /opt/data/scripts/build_ref_corpus.py reindex  # 重建 INDEX.md
```

短名带来源前缀（`hj-` = 花卷等 AI 工具，`human-` = 用户手写）。**先 `git ls-files .ppt-specs`
确认 = 0 再往里放**——这类文件几乎全是涉密项目材料。

---

## 一、选模板与场景路由

### 先选模板（不要默认用某个）

**先读模板库清单：`/opt/data/ppt-templates/` 目录下的 `REGISTRY.md`，把可选模板列给用户挑。**

- **自有模板**：`数智公司`（联通红＋微软雅黑，公司汇报默认候选）——规范见 `数智公司/TEMPLATE.md`
- **ppt-master 自带布局**：`government_blue`／`government_red`（政务）、`ai_ops`、`academic_defense`、`medical_university`、`psychology_attachment`、`pixel_retro`

> 🚨 **引擎已切到 v6.10.1**（`/opt/data/ppt-master-repo/v6.10.1/`）。上游把旧的七个布局全删了，
> 已迁进新版 **`templates/local/layouts/`** 本地库（git-ignored，36 页全部通过
> `svg_quality_checker.py`），**布局名照旧用这七个，不用改口**。
> v6 另自带九个按用途分的布局（`presentation_core`、`presentation_core_43`、`report_core`、
> `story_vertical`、`editorial_bleed`、`moments_square`、`xiaohongshu_post`…）在 `templates/layouts/`，
> 需要时可补充选用。
> 旧版 v2.11.0 原封留在 `ppt-master-repo/ppt-master-main/`，备份包与回退步骤见
> `references/engine-version-sync.md`。引擎在 `skills/` 之外，**不随 skill 备份**，换机器会整体缺失。
- **品牌预设**：`中国电建`、`中汽研`、`anthropic`、`google`
- 用户没指定且是内部汇报 → 推荐 `数智公司`，但要问一句确认

新增自有模板：.pptx 放进 `/opt/data/ppt-templates/<ID>/` → 跑 `pptx_intake.py` → 写 `TEMPLATE.md` → REGISTRY 加一行。

---

### 按场景路由（确定性规则，不要问用户选哪个）

| 用户给了什么 | 管线 | 契约 |
|---|---|---|
| 源材料（PDF/DOCX/MD/URL）＋ 要 pptx | **A 主流程** | 逐页手写 SVG → 导出原生 DrawingML |
| raw `.pptx` 模板 ＋ 新材料 | **B 套模板 → 走 Edit Native** | v6 起没有独立的「套模板」管线了：`pptx_to_svg --roundtrip` 导入 → 换字换内容 → `svg_to_pptx --roundtrip` 导出；**未改的页 `rebuilt=0` 原样回写**，品牌母版不动 |
| 已有 `.pptx` ＋「美化／重排／内容别动」 | **C beautify** | 严格 1:1：页数、页序、**逐字冻结**，只重做版式 |
| 成品加备注/配音/自动播放/切换 | **D → 并入 Edit Native** | 同一个工作区里放 `notes/`、`audio/`、`-t` 切换；**可见页零改动（`rebuilt=0`）** |
| 只有主题无材料 | `topic-research` → 再进 A | |
| 要改页数/合并/拆分/换故事线 | **A 主流程** | 动了页数就绝不是 beautify |

**唯一该反问的情形**：用户只说「把这份 PPT 做得专业点」。问一句：「保留原页数页序和每页文字，还是当素材重新组织成新故事？」保留→C，重构→A。

---

**管线细节**（A 主流程全步骤、B 模板槽位、C 样张纪律与实现方式选型、单页脚本拆分、
参考图重做、先看到成品再交付、矢量图页抢救）→ `references/pipeline-details.md`

---

## 二、每页规范（用户硬要求，每次适用）

### 页头三层：标题 → 副标题 → 细线 → **总起点睛段**

- **标题一行**：`章节名-页标题`，前段灰 `#8C8C8C`、后段近黑 `#1A1A1A`，**同字号 19–20pt**，
  下接通栏细线（0.010in `#D1D1D1`）。
- **副标题是观点，不是目录**：写判断句，**一行 20 字上下（不超 25 字）**。
- **点睛段**：见「〇、1」——14pt 全加粗 + 关键词 `#C00000` + 纯白底。

> 🚨 **旧写法已废弃**：浅粉通栏总结段、总结段左侧红竖条、上下双发丝线围引言块、
> 非 P1 页的 ■ 双条导语，这些都不要再用。

### 内容密度与文字量

用户口径是「所有 PPT 都要有主标题和副标题」「都要有一段文字描述」「尽量内容详实，
主体部分要多文字」。密度参考：一页 8 块内容时正文 **700–800 汉字**，不是 200–300。

卡片内自带描述，形态固定：`大号红字 20–24pt ＋ 名称 12–13.5pt ＋ 灰色副题 8.5–9pt
＋ 描述段 8–8.5pt ＋ 红点要点`。只写「数字＋名词」会被判内容不实。

### 各类页型的写法

表格页形态、N 页 N 种版式、单主线下钻配对成行、平铺清单归组、4×N 卡片矩阵、2–3 个
版式方案让用户挑、补副标题与点睛段、成效指标页「建设与验收两条线」、密度到顶交选择题、
领导汇报语言提级 → **`references/page-patterns.md`**

---

## 三、交付前自检（每次必做）

> 🚨 **写新工具之前先 `ls scripts/`**。本目录已有视觉门禁、设计语言测量、内容审阅、递归预览四个脚本，
> 同功能再写一份的结果不是白写一个文件，是两份从此各自漂移、口径互相拆台。

```bash
S=/opt/data/skills/creative/ppt/scripts
# 1) 视觉门禁：色条须 0、强调色填充 ≤15%、强调色近似取值 ≤2 种（字号/边宽只描述不判定）
/opt/data/.venv/bin/python3 $S/pptx_style_audit.py <file.pptx> [--page N] [--strict]
# 2) 递归预览（pptx_preview.py 不递归 GROUP、不认 custGeom、不画阴影，看到的是假的）
/opt/data/.venv/bin/python3 $S/pptx_render_group.py <in.pptx> <out.png> 2000
# 3) 审阅探针（用户发成品问「有什么问题」时）
/opt/data/.venv/bin/python3 $S/pptx_audit.py <file.pptx>
```

无渲染器时的几何断言：① 越界；② 文字容量（中文按字宽≈字号，容差 **0.02in**，
不要给 0.05 以上，会漏掉「末行只剩一两个字」的超框）；③ 可编辑时 `PICTURE` 数应为 0；
④ 色板正则扫 `srgbClr val=`。

⚠️ 自制预览器**不画阴影、不渲染垂直居中、不递归 GROUP、不认 custGeom**——
「看不到」不等于「没加上」，要确认就解压 `slideN.xml` 核 `a:effectLst` / `a:bodyPr` / `a:grpSp`。

🚨 **视觉定量结论自己量像素，不要问 vision**。它给 1–10 打分且会来回跳（同一页四轮
6.5→6.5→5.5→8.5→8，掉到 5.5 那版恰恰是按它上轮建议改的）。定性判断（拥挤、主次、刺眼）可信，
定量判断不可信。

🚨 **新定或改动的门禁阈值，必须拿用户认可过的成品回测**。误判率超过 20% 就是**阈值错**，
不是样本错——先改阈值，不许反过来指责用户的稿子不达标。**单页样本不许定阈值**，样本少于 5 页
只许记成观察值，不许写成判据。历史教训：从一页推出「红填充 <3%、字号 ≥12 档、边宽 ≤2 档」，
结果把用户亲手挑的 8 页精品 **8/8 全判返工**。阈值来源与实测分布见 `references/design-baseline.md`。

---

## 四、中文硬规范

**中文字体必须写 eastAsia**，`run.font.name` 只写 latin，中文在 PowerPoint 里静默回退宋体：

```python
from pptx.oxml.ns import qn
def cnfont(run, name='微软雅黑'):
    run.font.name = name                 # a:latin
    rPr = run._r.get_or_add_rPr()         # ⚠️ 是 ._r，不是 ._element
    for tag in ('a:ea', 'a:cs'):          # 顺序 latin → ea → cs
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {}); rPr.append(el)
        el.set('typeface', name)
```
验：`len(re.findall(r'<a:r>', x)) == len(re.findall(r'<a:ea typeface=', x))`。
SVG 里用 `font-family="微软雅黑"`，导出后 PowerPoint 正确显示。

**无渲染器时的几何断言**（python-pptx 路线用）：
1. 越界：所有形状在画幅内
2. 文字容量：中文按「字宽 ≈ 字号」，`每行字数 = 框宽/(字号/72)`，行高 `字号×1.30`，累计高 ≤ 框高。
   🚨 **容差不要给到 0.05in 以上**：「折行后末行只剩一两个字」的超框量往往只有 0.03–0.05in，
   容差 0.05 会全部漏过、断言全绿而投影上是孤字。用 **0.02in**；超了就缩短文案或加宽框，不要靠容差蒙过去。
3. 图片形状数：要可编辑时断言 `PICTURE` 数为 0，并查 `slide1.xml.rels` 无图片引用
4. 颜色断言：正则扫 `srgbClr val=` 比对允许色板

---

## 五、陷阱 Top 12

完整 45 条 → `references/pitfalls.md`。最常撞的十二条：

1. **`sl.shapes.title` 可能返回 `None`**（占位符是 BODY 不是 TITLE，标题会静默丢且不报错）。
   要 `list(sl.placeholders)` 迭代取，`sl.placeholders[0]` 会 KeyError。
2. **删模板原有页要连 rel 一起删**：`prs.part.drop_rel(sid.rId)` 再 `lst.remove(sid)`；
   删 `PICTURE` 时还要 `drop_rel` 它的 `a:blip` 关系，否则图片仍被打包（实测 6.51MB→2.43MB）。
3. **`cp`/`open` 到 `/opt/data/OutPut Box` 必须加引号**（目录名带空格），报错点在 `cp` 不在后面。
4. **`write_file` 会拒绝覆盖「本任务没读过全文」的已存在文件**（`stale_write_blocked`）。
   迭代改脚本：`cp x.py x_v1.py` 存档，新逻辑写新文件名；原地改走 `patch` 做定长替换。
5. **文本框标称高度 ≠ 文字实际占位**，溢出文字下方的空间不是留白。先算
   `行数 = ceil(字数 / int(框宽/(字号/72)))`、`需要高 = 行数 × 字号 × 1.30 / 72`。
6. **多行标题同字号必溢出**。拆层级前先算宽度，字号按阅读顺序单调递减。
7. **零宽/零高细线在自制预览器里画不出来**。分隔线用薄矩形
   `add_shape(RECTANGLE, x, y, w, 0.008)`，不用 `add_connector`。
8. **原生表格的显式填充会被内置 table style 覆盖**：先 `tblPr.set('firstRow','0')`、
   `set('bandRow','0')`；单元格边框写进 `a:tcPr` 的 `a:lnL/lnR/lnT/lnB`，**顺序在填充元素之前**。
9. **一批字符串替换后立刻 `py_compile.compile(path, doraise=True)`**。整段 `replace()` 容易
   括号不闭合，也容易把后面还依赖的模块级常量一起删掉。
10. **估算函数的默认参数不要绑模块常量**（`pad=PAD_V` 在定义时就绑死，之后调参完全不生效）。
11. **`vertical_anchor=MIDDLE` 别当居中的唯一手段**（预览器不读）。把框收到刚好一行高，
    或直接算偏移 `top = ry + (rh − need_h(...)) / 2`。
12. **报位置时不要用 GROUP 子元素的坐标**（那是组内子坐标系，大量 `y0.00 x0.00`，
    据此写「在左上角」是错的）。组内元素只报「第几页＋原文」。

---

## 六、命令速查

```bash
S=/opt/data/ppt-master-repo/v6.10.1/skills/ppt-master/scripts
SKILL_DIR=/opt/data/ppt-master-repo/v6.10.1/skills/ppt-master

python3 $S/pptx_intake.py <tpl.pptx> -o <proj>/analysis
python3 $S/beautify_identity.py <src.pptx>
python3 $S/beautify_inventory.py <lib.json> --images <manifest.json> -o <out.json>
python3 $S/project_manager.py init <name> --format ppt169
python3 $S/project_manager.py import-sources <proj> <files> --move
python3 $S/svg_quality_checker.py <proj>
python3 $S/total_md_split.py <proj>
python3 $S/finalize_svg.py <proj>
python3 $S/svg_to_pptx.py <proj>
python3 $S/image_gen.py --manifest <proj>
python3 $S/image_search.py <query>

# ── 管线 B / D：改原生 pptx（Edit Native，带回写校验）──────────────
# 1) 导入：源 pptx → 可编辑 SVG 工作区（母版/布局/继承全部回读）
python3 $S/pptx_to_svg.py "<src.pptx>" -o "projects/<slug>_<YYYYMMDD>" \
    --inheritance-mode both --roundtrip
# 2) 改内容：workdir/authoring-svg-flat/*.svg，或只写 notes/<stem>.md
# 3) 质检（roundtrip 模式，不是普通模式）
python3 $S/svg_quality_checker.py "<proj>" --roundtrip --json
# 4) 导出：receipt 里 rebuilt 必须对得上你改了几页
python3 $S/svg_to_pptx.py "<proj>" --roundtrip
#    └ 切换：+ -t fade [--transition-duration 1.5]
#    └ 配音：+ --recorded-narration audio --use-narration-timings
#    └ 原生图表/表格改过数据：+ --native-charts-and-tables
#    └ 只交付不换内容：rebuilt 必须是 0
# 5) 交付校验
python3 $S/pptx_delivery_check.py "<导出的.pptx>"
python3 $S/source_to_md/ppt_to_md.py "<导出的.pptx>" -o "<proj>/validation/readback.md"

# 配音（先写完 notes/<stem>.md，**每页都要有**，缺页直接报错）
python3 $S/notes_to_audio.py "<proj>" --provider edge --voice zh-CN-XiaoxiaoNeural
#    └ edge 免费无需 key；另有 qwen(百炼)、minimax、elevenlabs、cosyvoice、openai

# 已有 pptx 的预览（beautify / 审阅，不依赖 soffice）
/opt/data/.venv/bin/python3 /opt/data/skills/creative/ppt/scripts/pptx_preview.py \
    in.pptx outdir --width 1500 [--slides 1,3,19]

# 导出后处理 + 校验（统一字体/补logo/递归校验，A7 必做）
python3 /opt/data/skills/creative/ppt/scripts/pptx_postfix.py <out.pptx> \
    --font "Microsoft YaHei" --logo <logo.png> --palette <色值...>
```

---

## 七、依赖自检

```bash
/opt/data/.venv/bin/python3 -c "import pptx,PIL,fitz,lxml;print('ok')"
/opt/data/.venv/bin/python3 -c "import cairosvg;print('cairosvg',cairosvg.__version__)"
/opt/data/.venv/bin/python3 -c "import sys;sys.path.insert(0,'$SKILL_DIR/scripts');from svg_to_pptx.pptx_package import media;print(media.PNG_RENDERER)"   # 须输出 cairosvg
fc-list :lang=zh family | head    # 应有 Noto Sans SC
```

### 🚨 核到「参数」这一层，不能只核「装没装」

本 skill 的命令横跨**三套独立版本**（ppt-master 引擎 / humanize-ppt / 本 skill 自建 scripts）。
任何一套的参数变了，文档里的命令就**静默失效**——“装没装”全部通过，命令照样报错。

| 核什么 | 怎么核 |
|---|---|
| ppt-master 版本与布局 | `cd /opt/data/ppt-master-repo/v6.10.1 && git describe --tags`；`ls skills/ppt-master/templates/local/layouts/` |
| humanize-ppt 版本 | `git -C /opt/data/humanize-ppt describe --tags`，**须 ≥ v1.1.2**，否则没有 `--renderer ppt-master`（细节见 `references/pipeline-details.md` A2）|
| 命令行参数还在不在 | `python3 <脚本> --help`，盯 `choices` 和位置参数——**不要照抄上游 README** |
| 输出格式是不是真如文档所说 | 拿小样本真跑一次；`--json` 未必真是 JSON，`-o` 未必存在 |

**写进本 skill 的每一条外部命令，都必须在当前装的版本上真跑过一次再落笔。**
已经撞过四次：`--lang zh`（humanize-ppt 无此参数）、`--renderer ppt-master`（旧版无此取值）、
`pptx_preview.py -o`（实际吃位置参数 `in.pptx outdir`）、`svg_quality_checker --json`（输出是人读格式）。
四条都是“照着习惯写、没人跑过”。

📖 用户问「其他 skill 是不是也有同样问题」「都检查一遍」时，走 `skill-dependency-audit`；
它管的是克隆仓库 / 二进制 / PyPI 包三类依赖的漂移审计与升级纪律，本节只管本 skill 自己的命令能不能跑。

---

## 八、改完回写

发现 ppt-master 工作流/命令与实际不符，patch 本 skill。新建了模板就往 REGISTRY.md 里加。学到新规矩**回写到对应 reference**，不要堆在正文——正文每次加载都占上下文，超过 ~300 行就该往外搬。

---

## 九、其他路径（评估过，按需用）

- **HTML deck → 可编辑 pptx**：`baoyu-design` 有完整链路（`built-in-skills/export-as-pptx-editable.md`，
  附 `agents/gen-pptx/vendor/pptxgenjs`）。适合「先做视觉再转 pptx」，但内容不是从源表驱动，
  涉密汇报类的数字核对会退化成人工比对，**只有当用户明确要 HTML 风格时再用**。
- **`huashu-design` 的「三方向初稿」硬门**：任何新设计先出 3 个方向让用户选，选定再执行。
  本机 `scripts/` 未安装，导出能力不可用，但**方法论和反 AI 味清单可读**。
- **`impeccable`**：前端 UI 评审向，讲视觉层级/留白/字体搭配，PPT 版式参考价值有限。
- 本机**没有** soffice / libreoffice / pandoc，**没有** weasyprint；有 playwright、fitz、cairosvg。
  所以「pptx → PDF/图片」这条路走不通，预览只能用 `pptx_render_group.py`。

---

## 附：支持文件

| 文件 | 用途 |
|---|---|
| `scripts/pptx_style_audit.py` | **交付前视觉门禁**：色条（须 0）、边宽档位、圆角档位、字号档位数、强调色填充面积、箭头/连接线数、同色系近似值告警 |
| `scripts/pptx_render_group.py` | **递归预览器**：支持 GROUP 坐标变换 / custGeom 路径 / 图片 / 圆角。不画阴影 |
| `scripts/pptx_preview.py` | 旧预览器：不递归 GROUP、不认 custGeom、不画阴影 |
| `scripts/pptx_audit.py` | **成品审阅探针**：递归 dump 每页文字＋坐标、跨页找重复整段（复制粘贴事故）、扫占位符/重复标点/半角/新旧术语、列各页「N 项」汇总供加总核对 |
| `scripts/pptx_measure_design.py` | **设计语言测量器**：色值频次、字体字号分布、逐元素真实坐标（含 GROUP 变换）、PICTURE 数、实心填充面积占比 |
| `scripts/svgicon.py` | **矢量图标 → 原生形状**：`add_icon(sl, x, y, size, name, color, lib='phosphor')` |
| `scripts/annotate_bounds.py` | **布局迁移工具**：给旧版布局 SVG 补 v6 要求的 `data-pptx-bounds`（根级 g 子画布声明）。只在换引擎/迁布局时用，步骤见 `references/engine-version-sync.md` §5 |
| `scripts/pptx_postfix.py` | 导出后处理：统一 latin/ea/cs 字体、补品牌 logo、递归校验组内文本/越界/色板 |
| `references/design-baseline.md` | **语料定位（花卷=参考/人工=素材）+ 21 页实测表 + 门禁 3 条硬判定及其依据 + 阈值定错的教训 + 5 个脚本 bug + P2 构造拆解 + 配色体系** |
| `/opt/data/scripts/build_ref_corpus.py` | 参考素材库建档：`add <文件> <短名> human\|ai "说明"` → 归档到 `.ppt-specs/ref-corpus/` 并生成逐页量化 INDEX |
| `references/ai-smell.md` | 太 AI 味的成因、判据、**七种替代手法完整参数**、与优秀样本的实测对比 |
| `references/page-patterns.md` | 页型规范库：表格页／下钻／平铺清单／4×N 矩阵／版式方案对比／成效指标页／密度到顶／语言提级 |
| `references/icons.md` | 图标库清单与用法、四条规矩 |
| `references/pipeline-details.md` | 四条管线完整步骤、单页脚本拆分、参考图重做、先看成品、矢量图页抢救 |
| `references/recon-before-edit.md` | 动手前勘察、审阅只报不修、用户基线比对、数字对不上怎么报 |
| `references/pitfalls.md` | 45 条陷阱全表（含“写新工具前先 ls scripts/”、“渲染器渲不出中文时改走 XML”、“textlength 遇换行直接抛错”） |
| `references/project-material-hygiene.md` | 涉密材料只能存 gitignored 目录、`cache/` 不是归档 |
| `references/cn-slide-layouts.md` | 单页版式库：栅格、各版式实测坐标、容量上限、三套去模板化骨架 |
| `references/design-language-extraction.md` | **参考稿有效性判定（区分��品 vs 素材拼稿）+ 从参考成品测出设计语言：测量手法、四栏同口径对比、三层结构、功能性图元判据** |
| `references/pptx-tables-and-images.md` | 原生表格原位重做、合并单元格、长表跨页、WMF/EMF 抢救、位图架构图重建 |
| `references/reference-image-redraw.md` | 按参考图重做一页：只取样式不取文字、双向核对、靠线 vs 靠块承重 |
| `references/engine-version-sync.md` | **引擎版本核查与迁移**：怎么查上游更新（别下 ZIP）、已知的七布局删除与三脚本删除、双版本并存迁移步骤 |
