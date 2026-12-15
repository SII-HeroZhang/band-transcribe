# 本地工具

以下命令在任务工作目录执行。`SKILL` 指向包含本技能 `SKILL.md` 的绝对目录。按需使用，先检查本机已有依赖。将依赖装在任务目录或独立环境内。

## 定位录音

使用 Python 3、NumPy 和 ffmpeg。先读全曲，再缩小到可疑的几秒。

```sh
python3 "$SKILL/scripts/probe.py" input.mp3 > timing.json
python3 "$SKILL/scripts/probe.py" input.mp3 --start 12 --duration 3 > detail.json
```

`duration_s` 是解码时长。`onset_candidates_s` 最多列出 128 个强瞬态的绝对时间，不能直接当成拍点。片段模式还列中置与侧声道频率峰值。先检验基频和泛音关系，再对照邻近音和重复段落。

## 导出及回读 Guitar Pro

在工作目录安装或复用 Node.js 与 `@coderline/alphatab@1.9.0`。已有 GP 时先回读。新听写可由事件表生成 MusicXML 或 GP5，再转换到新文件。

```sh
node "$SKILL/scripts/gp.cjs" source.gp > before.json
node "$SKILL/scripts/gp.cjs" draft.musicxml --export band.gp > after.json
```

两行是独立用法。转换时返回的是导出后重新解析的内容。输出 JSON 按书写顺序排列，不展开反复。

- `bars` 记录拍号、弱起、段落、速度和时长。小节从 1 开始，`tick` 从全曲起始算，`offset` 从小节起始算。按 `ticksPerQuarter` 换算。
- `tracks` 包含静音状态、调弦、变调夹、音符、歌词及和弦。延音合并到第一次起音。TAB 的 1 弦为最高弦，0 品相对变调夹。用实音复算弦品，避免八度或变调夹重复移调。
- 检查每个声部的事件顺序与每小节总时值。转换可能丢失指法、奏法或歌词，差异要回到源谱修正。回读成功只证明文件可以被解析。

## 合订与打包

使用 Python 3 与 PyMuPDF。按打印顺序明确列出分谱，文件名会出现在目录。指定一个尚不存在的输出目录。

```sh
python3 "$SKILL/scripts/pack.py" --title "乐队排练谱" --out delivery \
  "01 主唱速查.pdf" "02 木吉他.pdf" "03 贝斯.pdf"
```

`book.pdf` 含可点击目录和各分谱书签，`parts.zip` 只含列出的 PDF。工具检查跳转页码、ZIP 完整性和页面渲染。交付前仍要看谱面，并对照声部清单查漏。
