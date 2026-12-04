# 图标：矢量库 → 原生形状

> 🚨 先选路线，别默认一条道走到黑：
>
> | 场景 | 用哪种 | 理由 |
> |---|---|---|
> | 汇报页 / 指标页 / 领导看的页 | **custGeom 原生形状** | 可编辑、可改色、可改线宽、放大不糊 |
> | 架构图 / 工作台页 / 系统示意页 | **PNG 也可以** | 花卷就是这么做的：每页 49–80 张透明小图标 |
>
> **花卷实测**（2026-12-03，两页架构图样本）：原生形状只剩 `rect` + `roundRect`，
> 视觉丰富度全在 PNG——3D 圆柱、`>>` 双箭头、20–32 个红色线描图标、背景、导航条
> 都是位图，`prstGeom` 里没有任何复杂图元。80/81 张 PNG 带 alpha，130–230px，
> 显示尺寸 0.12–0.51in，一张一个不复用。
>
> 所以「PICTURE 必须为 0」**只适用于汇报页**。架构图页用 PNG 不是缺陷。
>
> 🚨 无论哪条路，**不要手拼几何形状**（0.3in 尺度下拼不出可辨识图标）。

## 十四、🚨 图标：不要手拼，用矢量图标库转原生形状

**这是「一眼看着像 AI 生成」的头号原因：整页只有文字块和色块，没有任何图标。**
用户对比过外部产品（花卷AI）后明确指出「太AI味」「偏模板化」——差别不在配色，在**一个图标都没有**。

### 本地已有的图标库（不用联网、不用装）

| 库 | 路径 | 数量 | 形态 | 用途 |
|---|---|---|---|---|
| lucide | `/opt/data/cache/icons/lucide/icons` | 1544 | 线描 24×24 stroke 2 | 最通用，风格最干净。⚠️ 在 `cache/` 下，**可能被清理**；没了就用 tabler-outline 顶，或 `curl -sSL https://registry.npmjs.org/lucide-static/-/lucide-static-0.469.0.tgz \| tar xz` 重下 |
| tabler-outline | `ppt-master/templates/icons/tabler-outline` | 5039 | 线描 | 想找的冷门概念多半在这 |
| tabler-filled | 同上 `/tabler-filled` | 1053 | 实心 | 小尺寸醒目 |
| **phosphor-duotone** | 同上 `/phosphor-duotone` | 1248 | **双色调（浅底+深主体）** | **设计感最强，优先用这个** |
| chunk-filled | 同上 `/chunk-filled` | 640 | 几何实心 | 科技感 |
| simple-icons | 同上 `/simple-icons` | 3651 | 品牌 logo | 客户/竞品 logo |

`ppt-master/templates/icons` 是相对 `/opt/data/ppt-master-repo/v6.10.1/skills/ppt-master/` 的路径（v6 图标库五个子目录同名，已核）。

### 用 `scripts/svgicon.py`：一个图标 = 一个可编辑形状

**不要光栅化成 PNG**（放大糊、PPT 里改不了颜色），也**不要手拼几何形状**（0.3in 尺度下拼不出可辨识的图标，
实测拼出来的「数据库」是三个圆柱糊成一坨）。正确做法是把 SVG 的描边路径解析成 `<a:custGeom>` + `<a:ln>`：

```python
import sys; sys.path.insert(0, '/opt/data/scripts')
from svgicon import add_icon

add_icon(sl, x, y, size=0.40, name='database', color=RED, lib='phosphor')
# 参数：size/height 英寸；width_pt=None 时按 SVG stroke-width 等比换算（fixed_stroke=True 会收细，小图标更好看）
# tint=None 时双色调底层用主色 + alpha 20%；也可显式给浅色
```

支持 M/L/H/V/C/S/Q/T/A/Z 全部 SVG 路径命令、circle/ellipse/rect/line/polyline、
**stroke / fill / duotone 三种模式自动判定**（`fill="currentColor"` 的库会被识别为填充型，
`opacity="0.2"` 的底层识别为双色调底）。PICTURE 计数保持 0，双击即可改颜色线宽。

### 图标用法四条

- 🚨 **一定要给图标加浅色底托**。裸图标 0.34in 会被读成「小角标」而不是视觉锚点。
  做法：`ROUNDED_RECTANGLE` 0.52×0.52、`adj=0.22`、fill 用主色降到很浅（如 `#FAF2F2`），图标 0.40in 居中压在上面。
- **同一页只用一个库**，不要 lucide 混 phosphor。线描就全线描，双色调就全双色调。
- **图标要能对应内容语义**，塞盾牌当装饰比不放更糟（「图标装饰性偏强、与内容语义关联不深」是被点名的批评）。
- 小尺寸（<0.30in）只用实心或双色调；纯线描在投影上会糊成灰点。

### 验证：必须用 `pptx_render_group.py`

`pptx_preview.py` **不认 `custGeom`**（会画成矩形）也不递归 GROUP，用它验证图标等于没验证。
`pptx_render_group.py` 会把 bezier 采样成折线画出来，能真实看出图标对不对：

```bash
/opt/data/.venv/bin/python3 /opt/data/scripts/pptx_render_group.py in.pptx out.png 2200
```

---

### 图标：用原生形状拼，不贴图，也不伪造品牌标识

- **图标一律用 auto shape 组合**，保持整页可编辑（`PICTURE` 数为 0 是可交付指标）：
  人形 = `OVAL`（头）+ `ROUND_2_SAME_RECTANGLE`（肩，宽度收到约 0.72 倍才像人，铺满整宽会变成「卡片加圆点」）；
  剪贴板 = `ROUNDED_RECTANGLE`（板）+ 顶部小块（夹扣）；齿轮 = `GEAR_6`；云 = `CLOUD`。
- 红底标签里的图标用**白色线描**：`fill.background()` ＋ `line.color.rgb = WHITE`、约 1pt。
- 组名前的小徽标用「极浅红圆底 ＋ 红色图形」，直径约 0.26in（≈ 参考图 40px/2048 宽）。
  **0.26in 里塞多个人形是数不出人数的**——三个头加三个肩必然糊成一片。靠中间人略大略低、两侧略小略高
  表达「一群人」即可；要数得出人数得放大到 0.35in 以上，那时会压住组名。不要为了让 vision 认可反复调它。
- 品牌 logo 不能拿几何形状伪造（见九.16），从参考图**按像素边界抠**：先按 y 上限切掉贯穿整页的装饰横线，
  再逐列统计非白像素密度，**两端密度归零处即边界**；抠出的 PNG 直接 `add_picture` 放右上角。
- 一处三层级的图标体系（层级标签白线描／组名红徽标／标签文字）比堆装饰更能立住专业感，
  但风格要统一：线描就全线描，实心就全实心，不要一半一半。
- 🚨 **参考稿用矢量图标库时，原生形状追不平，要主动交底并给三个选项，不要自己挑。** 0.30in 尺度下
  原生形状只能表达「这里有个东西」——红圆底里塞数据库/柱状图/时钟，靠几条白线示意即可，别指望精细。
  ① **原生形状**：可编辑、`PICTURE`=0，图标糙；② **内嵌 SVG 矢量图标**：PowerPoint 2016+ 可改色，
  最接近参考稿；③ **直接贴 PNG 图标**：最好看但不可编辑。交付时把三条路的代价写清楚让他定。
