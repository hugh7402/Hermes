---
name: xlsx
description: Create, read, edit Excel .xlsx workbooks and CSVs.
version: 1.1.0
author: Nous Research
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [excel, spreadsheet, xlsx, csv, openpyxl, productivity]
    category: productivity
    related_skills: [docx, pdf, powerpoint]
---

# Xlsx Skill

Work with Excel .xlsx workbooks using Python and openpyxl: build styled
multi-sheet workbooks with formulas and charts, inspect or dump existing
files, edit cells and structure, and convert to/from CSV. All helper
scripts are argparse CLIs that print JSON and use explicit UTF-8 I/O.

## When to Use

- Creating .xlsx reports: multiple sheets, number formats, styling,
  merged cells, freeze panes, autofilter, conditional formatting,
  charts, data-validation dropdowns, native Excel tables, defined
  names, hyperlinks, cell notes, sheet protection.
- Reading a workbook: sheet inventory, dumping data as JSON or CSV,
  listing formulas vs cached values, notes, defined names, tables.
- Editing existing files: set cells, append rows, insert/delete
  rows/columns (reference-aware via `xlsx_restructure.py`),
  copy/rename sheets, tables, names, notes, protection.
- Recalculating formulas headlessly via LibreOffice
  (`xlsx_recalc.py`).
- CSV interop with type inference and non-UTF-8 encodings.
- **Merging several sheets into one master table**: when the user hands you a
  workbook with two or more similarly-shaped sheets (e.g. a build-scope table
  and an operations-scope table) and asks for "one combined table with these
  columns". The sheets usually differ in the MIDDLE of the column list, so
  matching by column letter silently scrambles every field to its right; and
  the hierarchical fill-down must reset at each level boundary or a lower
  level leaks across. Procedure, the reset-on-boundary algorithm, and the
  cell-by-cell verification: `references/sheet-merge.md`.
- **Joining a second workbook onto an existing master table by name** ("match on
  the system name and pull its supplier column in"). Never hand this straight to a
  dict lookup: the two tables almost never agree on granularity, hierarchy, or
  naming. Diagnose first — bucket every row into uniquely-matched / matched-but-
  multi-valued / unmatched, list the residue, and get the user's ruling BEFORE
  writing the output. Two hard prerequisites that fail SILENTLY: expand the
  source sheet's merged cells first (otherwise a parent-level name matches only
  its anchor row and picks that one row's value for the whole group), and do not
  assume a fixed hierarchy depth — scan every blank-headed column between the
  content column and the money column (the real leaf is often one level deeper
  than you think). **Re-derive that column mapping every time the user re-sends the
  sheet as "the latest version"** — levels get promoted (a wrapper level deleted, so
  the child becomes level one) or a new deepest level appears between sends, and a
  reused mapping silently drops or misplaces a whole level. Dump the hierarchy
  (level columns joined by "/") for all rows before writing anything, and confirm
  no unread column holds data. Algorithm, the leaf→leaf-alias→parent→parent-alias ordering,
  the full-width-suffix normalization order, why positional pairing mis-assigns,
  and the yellow-fill delivery convention. It also covers the **reverse direction**
  the same user asks for next — "base the output on the OTHER table's content list and
  hang this table's detail rows off it" — where one content row expands to many detail
  rows, and same-content/multi-candidate rows must be de-duped by full hierarchy path
  before any count is reported (`references/cross-table-name-join.md`).
- **Confidential client deliverables never land in git-tracked directories.**
  `skills/` and the template library are committed and pushed by the periodic
  auto-backup; write deliverables to the gitignored output directory (or a
  gitignored project-specs dir) and confirm with `git check-ignore -v <path>` plus
  `git ls-files <path> | wc -l` (must be 0) before telling the user it is safe.
- **Filling a phased work-plan sheet from an indicator/target sheet**:
  per-phase date windows, task granularity copied from an example
  sheet's shape, merged category column, coverage against a source
  checklist. See `references/phased-work-plan.md` — it carries the
  multi-phase offset baseline bug (silently stacks later phases onto
  the first) and the hard verification list.
- **Legacy `.xls` (BIFF) READS without LibreOffice**: `xlrd` handles
  it directly — `xlrd.open_workbook(p).sheet_by_index(0)`, cells via
  `cell_value(r, c)`. Note `xlrd` 2.x reads `.xls` only (NOT `.xlsx`).
  Use this whenever `soffice` is absent; WRITING or converting to
  `.xlsx` still needs LibreOffice
  (`soffice --headless --convert-to xlsx old.xls`).

## Prerequisites

- Python 3.10+ with `openpyxl` (`pip install openpyxl`). No other
  third-party packages are needed; everything else is stdlib.
- Optional: LibreOffice (`soffice`) for headless recalculation or
  format conversion.

## How to Run

Run the helper scripts with the `terminal` tool from this skill's
`scripts/` directory (every script supports `--help`):

```bash
python scripts/xlsx_create.py spec.json report.xlsx   # build from JSON spec
python scripts/xlsx_read.py report.xlsx --sheets      # inventory
python scripts/xlsx_read.py report.xlsx --json --sheet Data
python scripts/xlsx_read.py report.xlsx --formulas
python scripts/xlsx_edit.py report.xlsx --sheet Data --set B2=42 --recalc
python scripts/xlsx_restructure.py report.xlsx --sheet Data --insert-rows 3:2
python scripts/xlsx_recalc.py report.xlsx
python scripts/csv_to_xlsx.py data.csv out.xlsx --encoding utf-8
python scripts/xlsx_to_csv.py report.xlsx out.csv --sheet Data
```

Author the JSON spec with `write_file`, inspect script JSON output with
`read_file` or directly from stdout.

## Quick Reference

| Task | Command |
|---|---|
| Create workbook from spec | `xlsx_create.py spec.json out.xlsx` |
| Sheet names + dimensions | `xlsx_read.py f.xlsx --sheets` |
| Dump sheet as JSON | `xlsx_read.py f.xlsx --json --sheet S` |
| Dump sheet as CSV | `xlsx_read.py f.xlsx --csv --out d.csv` |
| List formulas + cached values | `xlsx_read.py f.xlsx --formulas` |
| Set a cell / formula | `xlsx_edit.py f.xlsx --set "A1==SUM(B:B)"` |
| Append a row | `xlsx_edit.py f.xlsx --append '[1,"x",true]'` |
| Insert 2 rows, refs NOT shifted | `xlsx_edit.py f.xlsx --insert-rows 3:2` |
| Insert 2 rows, refs shifted | `xlsx_restructure.py f.xlsx --insert-rows 3:2` |
| Delete a column, refs shifted | `xlsx_restructure.py f.xlsx --delete-cols B` |
| Create a native table | `xlsx_edit.py f.xlsx --add-table Sales:A1:C9` |
| Append inside a table | `--table-append 'Sales=["West",5]'` |
| List tables | `xlsx_edit.py f.xlsx --list-tables` |
| Defined names | `--define-name "Rates='Data'!$B$2:$B$9"` / `--delete-name Rates` / `xlsx_read.py f.xlsx --names` |
| Hyperlink | `--hyperlink "A1=https://example.com|Docs"` |
| Cell note | `--note "B2=Check this|Reviewer"`; read via `xlsx_read.py f.xlsx --notes` |
| Protect sheet (see Pitfalls) | `--protect your-password --unlock B2:B9` |
| Recalculate via LibreOffice | `xlsx_recalc.py f.xlsx` |
| Copy / rename sheet | `--copy-sheet Src:New --rename-sheet Old:New` |
| Force recalc on open | `xlsx_edit.py f.xlsx --recalc` |
| CSV -> styled xlsx | `csv_to_xlsx.py in.csv out.xlsx` |
| xlsx -> CSV | `xlsx_to_csv.py f.xlsx out.csv --encoding utf-8` |

## Procedure

1. **Create**: write a JSON spec (schema documented in
   `xlsx_create.py --help` and its docstring). Each sheet supports
   `rows` (scalars or styled cell objects), sparse `cells` overrides,
   `column_widths`, `row_heights`, `merges`, `freeze_panes`,
   `autofilter`, `conditional_formats` (cell_is rules and color
   scales), `charts` (bar/line/pie from cell ranges),
   `validations` (list dropdowns), `tables` (native Excel tables with
   a style name), and `protection`. Workbook-level `defined_names`
   maps names to refs. Cell objects also take `hyperlink` and `note`.
   Typed values: JSON numbers/bools
   pass through; dates use `{"value": "2026-01-31", "type": "date"}`.
   Number formats are Excel format strings: currency `"$#,##0.00"`,
   percent `"0.0%"`, date `"yyyy-mm-dd"`.
2. **Formulas**: set with `"formula": "SUM(B2:B9)"` in the spec or
   `--set "C1==SUM(A:A)"` in the editor. When writing formulas, add
   `"full_calc_on_load": true` (spec) or `--recalc` (editor); this sets
   the workbook's `fullCalcOnLoad` flag so Excel/LibreOffice recompute
   everything on open. openpyxl itself NEVER evaluates formulas.
3. **Read**: `--sheets` for inventory (names, dimensions, merged
   ranges, chart count, tables, protection, defined names),
   `--json`/`--csv` for data, `--formulas` to
   pair each formula string with its cached result, `--notes` for
   cell comments, `--names` for defined names. Cached results
   exist only if the file was last saved by a real spreadsheet app;
   files fresh from openpyxl return `null` there. To materialize
   results headlessly run `xlsx_recalc.py file.xlsx` (uses
   LibreOffice; prints `{"recalculated": false, ...}` and exits 0
   when `soffice` is absent), then reload with `--data-only`.
4. **Edit**: `xlsx_edit.py` applies renames/copies first, then
   structural row/column changes, then `--set`/`--append`. It edits in
   place unless `--out` is given — copy the file first if you need the
   original.
5. **Restructure**: for insert/delete on sheets that have formulas,
   merges, tables, or filters, use `xlsx_restructure.py` instead of
   `xlsx_edit.py`. It rewrites formula references on ALL sheets
   (absolute `$` refs, ranges, cross-sheet refs), shifts merges,
   autofilter, freeze panes, validation and conditional-format
   ranges, table refs, defined names, and row/column dimensions, then
   prints a JSON report including a `not_shifted` list. Rules and
   limits: `references/restructuring.md`.
6. **CSV interop**: `csv_to_xlsx.py` infers int/float/bool/ISO-date
   per cell and styles the header row; `xlsx_to_csv.py` writes ISO
   dates and blank strings for empty cells. Both default to UTF-8 and
   accept `--encoding` (e.g. `utf-8-sig` for Excel-friendly BOM,
   `cp1252` for legacy Windows exports).

## Converting to PDF

LibreOffice converts headlessly (also works for CSV export of a single
sheet):

```bash
soffice --headless --convert-to pdf report.xlsx --outdir out/
soffice --headless --convert-to csv report.xlsx --outdir out/  # 1st sheet only
```

Only the first sheet lands in a CSV; for other sheets use
`xlsx_to_csv.py --sheet NAME`. If `soffice` is missing, install
LibreOffice or hand the file to the user unconverted.

## Pitfalls

- **openpyxl does not calculate.** Formula results are available only
  via `load_workbook(path, data_only=True)` and only when the file was
  previously saved by Excel/LibreOffice. Otherwise you get `None`.
- **`xlsx_edit.py` insert/delete does not shift references** (raw
  openpyxl behavior). Use `xlsx_restructure.py`, which does — but even
  it cannot move chart anchors, images, or conditional-format RULE
  formulas; read its JSON report's `not_shifted` list and
  `references/restructuring.md`.
- **Sheet protection is NOT security.** `--protect` sets the standard
  xlsx sheet-protection hash: it signals "don't edit this" to
  well-behaved apps and nothing more. Anyone can strip it by editing
  the zip's XML or unchecking it in LibreOffice. Never rely on it for
  confidentiality or integrity; it does not encrypt anything.
- **`data_only=True` then save** silently discards all formulas
  (cached values replace them). Never save a workbook loaded that way
  unless that is the goal.
- **Loading strips charts/images**: openpyxl does not round-trip
  charts, so editing a charted workbook and saving drops the charts.
  Re-add charts after editing, or avoid re-saving charted files.
- **CSV locale traps**: always pass explicit encodings (the scripts
  already do) and remember European CSVs often use `;` delimiters and
  decimal commas — use `--delimiter ';'` and expect strings like
  `"12,5"` to stay strings.
- **Dates are datetimes**: Excel stores dates as serial numbers;
  openpyxl returns `datetime`/`date` objects. Dumps here emit ISO
  strings.
- **Merged cells make most of a column read as empty.** A cell inside a
  merge is a `MergedCell` on every row except the top-left anchor: its
  `.value` reads `''`/`None`, and assigning to it raises
  `AttributeError: 'MergedCell' object attribute 'value' is read-only`.
  A column like "acceptance criteria" is often one merge spanning dozens
  of rows (all security subsystems sharing one criteria cell), so a naive
  per-row scan reports dozens of "missing" rows that are in fact covered.
  Two consequences, both bite:
  - **Counting**: build an anchor map first and de-duplicate by anchor, or
    you will over-report gaps by the merge span.
  - **Writing**: never assign to a row inside a merge; write to the anchor
    instead (which means the text applies to every row it spans — mention
    that to the user, since it may be undesirable).

  ```python
  wb = load_workbook(p)                    # normal load, NOT read_only
  anchor = {}
  for m in ws.merged_cells.ranges:
      if m.min_col <= COL <= m.max_col:    # only merges covering the target column
          for r in range(m.min_row, m.max_row + 1):
              anchor[r] = m.min_row
  def eff(row):                            # effective value for any row
      return ws.cell(anchor.get(row, row), COL).value
  ```
  Check merge structure on a normal load — `read_only=True` workbooks do
  not reliably populate `ws.merged_cells`, which is exactly when you are
  most likely to be reading a big shared-cell table.
- **Reviewing the user's workbook means producing a change list, not editing
  their file.** When asked to "check whether anything is missing / inconsistent",
  the deliverable is a table of **location (cell ref + row + item name) +
  current item count + the next number + the pasted-ready sentence + why**,
  plus a separate "nothing to change here, because…" list. Write it to a new
  workbook (one sheet of items to add, one of deliberate skips, one of upstream
  gaps) and never touch the original unless the user said to modify it. Same rule
  applies to any user-supplied document you are auditing.
- **When the user sends your deliverable back with manual fixes, THEIR file becomes
  the baseline — and the upstream source table does NOT get retro-synced.** The cycle
  is: diff their copy against yours cell by cell to enumerate exactly what they changed
  (they will usually delete the helper columns and the flagged-rows sheet you added —
  that is not lost data); install theirs under the canonical filename and move YOUR
  auto-generated version into an archive subdirectory for traceability; then record a
  baseline note (hash, row×column counts, value distributions of the key columns, the
  enumerated manual edits marked "do not revert", and the residual disagreements listed
  below) in the gitignored project-specs dir so later sessions read that instead of
  re-deriving from the sources. Anywhere the baseline now disagrees with the upstream
  table is **recorded, not written back** — writing those edits into the upstream table
  silently mutates a document someone else owns; ask first. Full procedure and the
  two edge cases (hand-edited values that break a column's uniform format, and edits to
  hierarchy columns that are restructuring rather than corrections):
  `references/cross-table-name-join.md`, last section.
- **`max_row` / `max_column` can be wildly inflated.** A sheet showing
  `max_row=1044108` often holds a few hundred real rows — stray
  formatting or a cleared region keeps the recorded dimension huge, and
  `iter_rows()` will happily walk a million empty rows. Find the real
  last row before iterating (and before trusting "rows: N" in any
  report):

  ```python
  last = max((r for r in range(1, ws.max_row + 1)
              if any(ws.cell(r, c).value not in (None, '') for c in range(1, ws.max_column + 1))),
             default=1)
  ```
  Report `last` alongside `max_row` when summarising the sheet — the gap
  itself is often worth telling the user about.
- Sheet names are capped at 31 chars and reject `[ ] : * ? / \\.`

## Verification

- After creating: `xlsx_read.py out.xlsx --sheets` and confirm sheet
  names, dimensions, merged ranges, and chart counts match intent.
- Dump data with `--json` and compare against the source values.
- After edits: re-dump the touched range; if formulas were written,
  confirm `--formulas` lists them and that `--recalc` was applied.
- After `xlsx_restructure.py`: read its JSON report, then re-run
  `--formulas` and `--sheets` to confirm references and ranges landed
  where expected.
- For a full visual check, open in LibreOffice:
  `soffice --headless --convert-to pdf out.xlsx` and inspect the PDF.
