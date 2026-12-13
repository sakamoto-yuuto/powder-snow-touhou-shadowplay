# 双语字幕与动字排版

给出一组毫秒时间码，导出可开关的双语 SRT，或查看指定时刻每个字词的位置、角度、字号与透明度。静态 SVG 保留可编辑文字和透明底。基础命令行只用 Python 3.10+ 标准库，无需 GPU、视频、字体文件或网络。可选的 [MOV 导出器](render_mov.py) 另需 Skia、NumPy、FFmpeg 和本机字体。

## 离线排字台

双击 [demo.html](demo.html)，请把同目录的 [demo.js](demo.js) 和 [demo.css](demo.css) 一起保留。浏览器直接打开本地文件，无需安装 Python。建议使用支持 `Intl.Segmenter` 的现代浏览器。

1. 默认显示 1800 ms，日中两句在上下两个位置同时出现。点编号或时间轨里的句段，编辑日文和中文。将滑块拖到 1250 ms，可以看到上方第二句刚开始入场。
2. 调整主行字距、弧高、入场方式和逐字间隔。编辑后的主行按字素拆分，空格会并入相邻字，原重音按位置保留。点「还原本句」只重置选中项。
3. 点「黑」「白」检查反色，或拖动亮度滑块。导出的 SVG 只有选定时刻的文字，透明底上不会保存预览纸色。没有可见文字时会停用 SVG 导出。
4. 点「导出 JSON」保存三句。将 `titles.json` 放在本目录后可运行 `python -B titlekit.py titles.json --at 1250 --srt edited.srt`。亮度是预览选项，命令行另用 `--luma` 指定。

排字台固定使用三句的原始时码，刷新页面会清空未导出的改动。更多句段和时间码请在 JSON 里编辑后交给命令行。页面内嵌与 `example.json` 相同的初始数据，测试会比对两份内容。浏览器使用常见中日文宽度范围，Python 查询 Unicode 宽度属性，罕见字符、符号和表情的宽度估算可能不同。

## 命令行试用

在本目录执行以下命令。Windows 也可以把 `python` 换成 `py -3`。

```sh
python -B titlekit.py example.json --at 1250 --srt demo.srt --svg demo.svg
python -B -m unittest discover -v
```

第一条命令在标准输出打印 UTF-8 JSON。示例的第二句从 1200 ms 开始，1250 ms 时第一个词正在进入，第二个词尚未出现。JSON 和 SVG 都保留该时刻有效的两句，共 8 个文字对象，其中包含透明度为零的对象。SRT 把三句切为四段，重叠的区间 1200–2600 ms 合在同一条事件里。输出路径须为新文件，重复运行请更换文件名。省略两个输出选项可以只检查数值。

```sh
python -B titlekit.py example.json --at 2600
python -B titlekit.py example.json --at 4500 --luma 0.2 --svg light-ink.svg
```

后一个示例使用暗背景估计，字会变亮。SVG 没有铺底，在白色查看器里可能看不清。把它放在深色背景上检查。

## 写自己的时间表

复制 [example.json](example.json)。每个对象对应一句，两种语言都可以自由选。输入是 UTF-8 JSON 数组，允许 BOM。

| 字段 | 取值和用途 |
| --- | --- |
| `start_ms`、`end_ms` | 必填，绝对整数毫秒，含起点、排除终点，最大 99:59:59,999。 |
| `units` | 必填，控制独立排版的字或词。SRT 原样拼接，英文词间空格写在词内，例如 `["Route", " 07"]`。组合字符放在同一个词内。 |
| `translation` | 必填，单行译文。整行一起出现，延迟取 220 ms 与句长五分之一的较小值。 |
| `step_ms` | 相邻单元入场间隔，默认 65 ms，设 0 可同步出现。末单元必须在结束前入场。 |
| `hits_ms` | 每个单元对应一个相对句首的整数毫秒或 `null`。重音比该单元入场晚超过 200 ms 才触发轻微上移与放大。省略表示全句无重音。 |
| `motion` | 默认 `glide` 平移，另有 `rise` 斜升、`script` 倾写、`pulse` 缩放。 |
| `track` | 主行单元之间的间距，0–100 逻辑像素，默认 8。 |
| `arc` | 主行中点抬升量，−80 至 80 逻辑像素，默认 0。正值向上拱。 |

输入会按开始时间稳定排序。最多同时两句。先占用下半幅的 0 号位，重叠句进入上半幅的 1 号位。每句直到结束都保持原位。SRT 只保留整句和毫秒起止点，按 0、1 的顺序输出原文和译文，使用 UTF-8 BOM 和 CRLF。文字中的标签可能被播放器解释为样式，建议使用纯文本。

## 布局与合成接口

- [titlekit.py](titlekit.py) 中的 `prepare(data)` 校验时间表并分配位置，`snapshot(rows, at)` 返回指定时刻的布局。坐标基于 1920 × 1080，原点在左上，x、y 为单元中心，angle 按顺时针度数计，alpha 为 0–1。短于 2800 ms 的句子采用 290 ms 入场与 147 ms 淡出，其余采用 570 ms 与 345 ms。两端用三次平滑插值。
- 宽度采用东亚宽字符 1 em、窄字符 0.6 em、普通空格 0.51 em 的估算。SVG 用 `textLength` 约束行宽，随本机字体回退。程序按旋转后的估算矩形限制位置，过长的行会报错。它不测量真实字形轮廓，也不保证复杂文字塑形、相邻字避让或不同查看器像素一致。
- [ink_math.py](ink_math.py) 中的 `straight_rgba(data)` 接受紧密排列的预乘 RGBA8 字节，返回直通 RGBA8，采用整数四舍五入。已经直通的数据请直接使用。全透明像素要求 RGB 为零。低透明度下无法恢复预乘量化前丢失的色阶。
- `compose(text, samples, lower=..., coast=..., shade=..., dark=...)` 是单像素参考公式。输入和输出均为 0–1 直通 RGBA。五个亮度值依次为中心原背景和四个对角邻点，邻点应已包含各自的下层文字。中心权重 0.32，各邻点 0.17。有限范围的 8 位 Y 用 `video_luma(y)` 先归一化。自动模式在 0.40–0.51 之间平滑调色。手动设 `dark=1` 提亮字色，设 0 保留原色。可传入下层文字 `lower`、笔画衬底覆盖度 `coast` 与压暗量 `shade`。背景亮度仅参与调色，输出不包含底片。CLI 的 `--luma` 使用统一亮度，默认 1。

```python
from ink_math import compose, straight_rgba

assert straight_rgba(bytes([64, 0, 128, 128])) == bytes([128, 0, 255, 128])
assert compose((0, 0, 0, 1), [0] * 5) == (1, 1, 1, 1)
```

## 可选导出无声透明 MOV

[render_mov.py](render_mov.py) 把自己的 JSON 放到 60 fps 时间线上，导出 [分轨工具](../tracks/README.md) 可直接接收的 QuickTime Animation 字幕层。只生成透明文字，画面和声音另行提供。此步骤需要本机字体、NumPy、skia-python，以及 PATH 中的 `ffmpeg` 和 `ffprobe`。请确认 FFmpeg 构建包含 qtrle 编码器。已实测 Python 3.12.10、NumPy 2.5.5、skia-python 144.1、FFmpeg 9.0.2。基础命令行和浏览器示例无需安装这些可选依赖。

在本目录执行。示例中的 `local-font.ttf` 代表你自己有权使用、且覆盖全部原文和译文的字体路径。使用字体集合时可以加 `--font-index 0` 指定从零开始的字面编号。以下用 600 帧的时间线演示整轨和补片。

```sh
python -m pip install numpy==2.5.5 skia-python==144.1
python -B render_mov.py titles.json layer.mov --font local-font.ttf --size 1920x1080 --frames 600
python -B render_mov.py revised.json patch.mov --font local-font.ttf --start-frame 120 --frames 60
python -B ../tracks/tracks.py splice layer.mov revised.mov --replace 120 180 patch.mov
```

- `--size` 默认 1920x1080。可选其他整数 16:9 尺寸，最大 7680x4320。合成时须与净画尺寸和帧数一致。新文件名不得已存在。
- `--start-frame` 指定在完整 JSON 时间轴上开始采样的帧号，第一帧是 0。第 n 帧按 `n * 1000 // 60` 毫秒采样，导出片段的时间戳仍从 0 开始。补片要采用整轨相同的字体、尺寸和亮度。单独替换透明层时按 30 帧边界对齐，允许终点为整轨末尾。如果之后要直接修订带声音的成片，请按分轨工具的 120 帧边界规划。
- `--frames` 是输出帧数，允许尾部留白。省略时按最后一句结束毫秒数向上取整至帧边界，再减去起始帧。仅 MOV 导出支持空数组 `[]` 配合显式帧数生成空轨。
- `--luma` 默认 1，适合在亮底上使用深字。暗底可设为 0 得到白字。Skia 绘制覆盖率蒙版，查表生成直通 ARGB，淡入不会重复乘以透明度。单独导出的字层不采样底片。导入剪辑软件时选 Straight 或 Unmatted。
- 使用单一字体，先检查所有码点，缺字报告对应的 Unicode 编号。使用简单字形映射，无复杂连写、自动替代字体或彩色表情支持。文字外形取决于所选字体，与浏览器回退字体可能不同。导出器逐帧传输原始像素给 FFmpeg，大尺寸会增加内存与编码开销。
- 输出前会核对 qtrle / ARGB、60 fps、1/60000 时基、逐帧时间戳、总帧数和每 30 帧的随机访问点。用 [check_mov.py](check_mov.py) 做可选集成测试时，请保留相邻的 `tracks` 目录，并传入含大写 A 的字体。

```sh
python -B check_mov.py --font local-font.ttf
```

测试只用单字 A 和空轨，在临时目录生成 320×180 夹具。检查半透明边缘与空白像素、非整帧时长、拒绝覆盖和缺字，最后让分轨工具替换第 30 至 59 帧，逐像素核对补片与整轨。临时目录随测试退出而清理。

## 技术来源和边界

提炼自原工程 `type/snowtype.py` 的字词入场、重音和旋转范围，`music/extended/captions.py` 的重叠切分，`Dialogue/alpha_test/straight.py` 的预乘转换，以及 `Layers/ink.py`、`Layers/emulsion.frag` 和 `look/print.frag` 的分层合成与亮度调节。便携版新增通用槽位、抛物线排版和静态 SVG，使用整数转换代替图形库查表。基础工具输出文本、数值或单时刻文档。可选导出器沿用 Skia 字形栅格化方法，独立生成透明字层。工具不含自动听录、字体、字形贴图或原工程内容数据。
