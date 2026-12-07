# 中文公文 docx 生成与回读校验

总结定稿后的渲染环节。用 `cn_docx.py`，不要用 `docx_create.py`。

## 为什么必须是 cn_docx.py

`docx_create.py` 只写 `run.font.name`（西文槽），中文会回退主题字体——spec 写仿宋、Word 里打开是宋体，静默无报错。`cn_docx.py` 对每个 run 同时写 `w:ascii` / `w:hAnsi` / `w:eastAsia` / `w:cs` 四个槽，并额外处理 Normal 样式和页码域。

路径：`skills/productivity/microsoft-office/scripts/cn_docx.py`

## spec 格式（与 docx_create.py 不通用）

块类型只有 `h1` / `h2` / `p` / `table` 四种。传 `heading`、`paragraph` 会直接抛 `unknown block type`。

```json
{
 "page": {"margins_mm": {"top": 37, "bottom": 35, "left": 28, "right": 26}},
 "title": ["第一行标题"],
 "subtitle": "（说明行，楷体灰字居中）",
 "footer_page_numbers": true,
 "normal_font": {"name": "仿宋_GB2312", "size": 16},
 "blocks": [
  {"type": "h1", "text": "一、章节"},
  {"type": "h2", "text": "（一）条目"},
  {"type": "p",  "text": "正文段落"},
  {"type": "p",  "text": "不缩进段落", "indent": false},
  {"type": "table", "header": ["列1"], "rows": [["值"]],
   "widths_mm": [60, 25], "cell_font": {"name": "仿宋_GB2312", "size": 10}}
 ]
}
```

- `p` 的可选键：`font` / `size` / `bold` / `indent` / `line` / `color`。
- `p` 的 `text` 里的换行会拆成多个独立段落。
- **`bold` 是整段生效**，没有 run 级字重 → "加粗小标题 + 正文同段"做不到，加粗小标题必须独立成 `h2`。
- 表格 `cell_font` 默认是「仿宋」而不是「仿宋_GB2312」，要和正文统一必须显式传。

## 默认字体分工

| 位置 | 字体 | 字号 |
| --- | --- | --- |
| 大标题 | 方正小标宋简体 | 22 |
| 副题/署名 | 楷体_GB2312 | 12（灰） |
| 章节 h1 | 黑体 | 16 |
| 条目 h2 | 黑体 | 15 |
| 正文 p | 仿宋_GB2312 | 16 |
| 页脚页码 | 宋体 | 13 |

## markdown → spec 转换

跑 `scripts/md_to_cn_docx_spec.py <in.md> <out.json>`，不要手抄。映射规则：

| markdown | spec |
| --- | --- |
| `# 标题` | `title` |
| 首行的 `…｜…` 署名 | `subtitle`（`｜` 换成全角空格） |
| `## 一、章节` | `h1` |
| `**（一）条目。** 正文…` | `h2`（去掉 `**` 与尾部句号）+ `p`（剩余正文） |
| 普通段落 | `p` |

转换脚本会把列表层级、缩进全部丢掉，所以**编号必须手写在正文里**（`（一）`、`1. `），不要指望脚本自动编号。

## 回读校验（必做）

跑 `scripts/verify_cn_docx.py <docx> --must <关键词清单文件> --limit <上限>`。它会查六项，任何一项不对都不要交：

1. **关键内容反查** —— 把必须保住的人名、项目名、文件名、关键数字列成清单逐条 `in text`，报"命中 n/N"。排版时静默丢字掉数字，只有这一项能拓出来。
2. **双口径字数** —— 含标点非空白字符 + Word 口径（汉字＋数字串＋英文词），两个都要在上限内。
3. **四槽字体** —— 统计 `word/document.xml` 里的 `w:eastAsia` 与 `w:ascii`，两者必须完全一致；出现宋体兜底（页脚除外）说明字重写丢了。
4. **页边距** —— `w:pgMar` 的 twips 值换算回 mm 核对（37/35/28/26 mm → top 2098 / bottom 1984 / left 1587 / right 1474），`w:pgSz` 应为 A4 11906×16838。
5. **页码域** —— `PAGE` 域在 `word/footer*.xml` 里，**不在 `document.xml`**；再去 `document.xml` 数 `footerReference` 确认页脚真被引用。只查 document.xml 会误报"没有页码"。
6. **包体健康** —— `docx_validate.py` 须返回 `{"ok": true, "issues": []}`。

## 交付

`OutPut Box/` 这类路径带空格，直接塞进 `MEDIA:` 可能发不出去。生成后复制一份到无空格目录（如 `cache/out/`），md5 核对两份一致，再发副本。
