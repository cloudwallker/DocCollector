# DocCollector

### Find and collect local documents on Windows

**Search document text and filenames, preview matching passages, then review a copy or move plan before collecting selected files. Indexing and document processing stay on your computer.**

**在 Windows 本机检索文档正文和文件名，查看命中片段，再预览复制或移动计划，将选中的文件集中归档。索引与文档处理均在本机完成。**

[Install and run / 安装与启动](#安装与启动--install-and-run) · [Interface preview / 界面预览](#界面预览--interface-preview)

搜索区域具有可见标签、键盘顺序和控件名称；索引操作与归集操作分组显示，复制前仍先预览计划。界面保留本地处理方式。

The search area has visible labels, keyboard order and accessible control names. Indexing and collection actions are grouped, and copying still requires reviewing a plan first. Document processing remains local.

## 功能 / Features

- 支持 `.txt`、`.md`、`.json`、`.csv`、`.tsv`、`.jsonl`、`.pdf`、`.docx`；PDF 仅提取文字层，不提供 OCR。
  Supports TXT, Markdown, JSON, CSV, TSV, JSON Lines, text-based PDF, and DOCX. OCR is not included.
- 按字面内容搜索，支持正文、文件名或两者，并提供筛选、命中预览和结果统计。
  Literal search across content, filenames, or both, with filters, hit previews, and result statistics.
- 选中文件后预览复制或移动计划，再处理命名冲突。
  Preview a copy or move plan before collecting selected files and resolving name conflicts.
- 文档处理在本机完成；索引和操作记录默认保存在 `~/.doccollector/`。
  Document processing stays on the local machine. The index and operation log are stored under `~/.doccollector/` by default.

## 界面预览 / Interface preview

主界面展示索引结果与搜索入口。The main window shows indexed results and search controls.

![DocCollector 主界面与搜索结果 / Main window and search results](docs/screenshots/01_main_results.png)

命中预览显示匹配片段，便于确认要归集的文件。Hit previews show matching text before collecting files.

![DocCollector 命中预览 / Hit preview](docs/screenshots/03_hit_preview.png)

归集计划会在复制或移动前列出目标与命名冲突。The collection plan lists destinations and name conflicts before copying or moving.

![DocCollector 归集计划 / Collection plan](docs/screenshots/04_collection_plan.png)

更多界面截图 / More screenshots: [展开的筛选条件 / expanded filters](docs/screenshots/02_filters_expanded.png)、[紧凑窗口 / compact window](docs/screenshots/05_compact_window.png)、[紧凑窗口大字体 / compact window with larger text](docs/screenshots/06_compact_large_font.png)。

![DocCollector](docs/screenshots/cartoon-infographic.png)

## 安装与启动 / Install and run

需要 Windows 和 Python 3.10+。在项目目录运行：
Requires Windows and Python 3.10+. Run from the project directory:

```powershell
python -m pip install -r requirements.txt
python main.py
```

安装依赖后，也可以双击 `启动DocCollector.cmd`；它会优先使用项目目录下 `.venv` 中的 Python。
After installing dependencies, you can double-click `启动DocCollector.cmd`. It prefers Python from a local `.venv` when present.

首次使用时，点击“扫描目录…”添加并启用目录，点击“更新索引”，然后输入关键词搜索。搜索结果可勾选并通过“复制到…”或“移动到…”归集。
For first use, add and enable folders with “扫描目录…”, click “更新索引” to build the index, then search. Select results and use “复制到…” or “移动到…” to collect files.

## Windows 打包 / Windows packaging

在可安装依赖的 Windows 环境中运行：
On Windows with access to the required packages, run:

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build_windows.ps1
```

生成的目录为 `dist\DocCollector\`；复制整个目录并运行其中的 `DocCollector.exe`。
The output is `dist\DocCollector\`. Copy the whole directory and run `DocCollector.exe` inside it.

## 许可 / License

[MIT](LICENSE) · Copyright (c) 2026 cloudwallker

索引与行级预览支持带 BOM 的大小端 UTF-32 文本，截断文件会显示解码错误。

The local index and line previews now read UTF-32 text in either byte order. Truncated input produces a decoding error.

```sh
python main.py
```

## Search pages and previews / 搜索分页与预览

If names, sizes or timestamps tie, results use path order so copies in different folders remain easy to distinguish. The search API accepts `offset` without `limit` to fetch all remaining hits. Counts and bytes still cover every match. Pasted queries ignore surrounding whitespace in both the index and preview.

同名、同大小或同时间的结果按路径稳定排序，方便区分不同文件夹里的副本。搜索接口可单独传入 `offset` 获取其余结果，数量与字节数仍按全部匹配项统计。粘贴关键词时，索引和片段预览都会忽略首尾空白。

Text hits in the results table and preview include the line and the one-based column. Each Unicode code point counts once, including a tab. Surrounding spaces are preserved so adjacent words stay distinct. Page and paragraph labels keep their original numbering.

结果列表和预览中的文本命中会同时显示行号和从 1 开始的列号，方便区分同一行里的多次命中。列号按 Unicode 码点计数，制表符算一列。预览保留关键词两侧空格，避免相邻词连在一起，页码和段落编号保持原样。

The results table now requests only the first occurrence in each file. Select a document to navigate every indexed occurrence in the preview, even if the table is still updating. Python callers can pass `limit=1` to `SearchEngine.locate`.

结果表格只请求每份文档的第一处命中。即使表格还在更新，选中文档后仍可在预览区浏览全部命中位置。Python 调用方可向 `SearchEngine.locate` 传入 `limit=1`。

## 排除路径 / Exclude a path fragment

在筛选区的“路径包含”中填入项目名，在“路径排除”中填入“备份”，即可隐藏路径中带有“备份”的文档。两项都按字面匹配，`%` 和 `_` 也作为普通字符。排除在分页和汇总前生效，清空即可恢复。

Combine **路径包含** (include) with **路径排除** (exclude) to hide backup folders while searching a project. Both fields match literal text, including `%` and `_`. Exclusions affect all totals before pagination. Clear the field to restore the results.
