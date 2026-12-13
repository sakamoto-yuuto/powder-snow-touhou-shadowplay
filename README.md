# POWDER SNOW · 黑白剪影制作工具

**1.0.0**　|　中文　|　Windows 实测　|　离线使用

[下载完整工具包](https://github.com/sakamoto-yuuto/powder-snow/releases/latest)　·　[制作提示词](PROMPT.zh-CN.txt)　·　[复现指南](docs/reproduce.md)　·　[试听 14 个拟音](kits/foley/bank/audition.wav)　·　[致谢](ACKNOWLEDGEMENTS.md)

![离线工具首页和由舞台网格生成的黑白雪晶](docs/preview.png)

从一条双语字幕、一个交接动作，或一张人台的侧脸开始。这里整理了《POWDER SNOW》黑白剪影项目里可以独立使用的六组工具，以及 643 份便于检索的制作源码。示例全部使用中性人台、原创文字、合成信号或自制几何。

**特别感谢 [YILING0013](https://github.com/YILING0013) 的 [quad-retopology](https://github.com/YILING0013/quad-retopology)。** 我们用它验证眼周循环边，也试过局部优化发束和衣料。[实测与署名](ACKNOWLEDGEMENTS.md)记录了哪些方法有效，哪些试验没有替换成品。

## 先看到一个结果

解压完整目录后双击 [index.html](index.html)，或直接打开[双语排字台](kits/titles/demo.html)。在「双语排字台」拖动时间，切换深浅背景，编辑中日文字，导出当前透明 SVG 或整份 JSON。这两个页面不需要服务器。网页托管平台一般只会显示 HTML 源码，请下载到本地打开。

下面的命令从本目录执行，前四条只用 Python 3.10+ 标准库。输出目录请选一个尚未存在的新名字。

~~~powershell
python snow.py verify --strict
python snow.py doctor
python snow.py check base
python snow.py demo ../snow-example
python snow.py find hand contact
~~~

打开 `../snow-example/example.svg` 看第 1800 毫秒的排版。旁边还有可校对的 `example.srt`、逐字位置 `layout.json`，以及两个独立替换区间的 `replace.json`。用 `find` 按文件、函数或依赖名称找源码，多个词同时生效。刚解压的发行版适合使用 `--strict`。已经增加工作文件时去掉这个参数，只核对清单列出的原文件。

## 选一个工作台

| 你想做的事 | 入口 | 包内有什么 |
| --- | --- | --- |
| 捏一个能反复量侧脸的人台 | [建模](kits/model/README.md) | 两套截面建模路径、体素、四边面、手足、布料、轮廓检查 |
| 脚落地后少滑，手臂伸出时关节自然 | [动作](kits/motion/README.md) | 20 骨架示例、重定向、两骨逆解、脚底支撑检查、36 条动作来源索引 |
| 把人物放进剧场 | [舞台](kits/stage/README.md) | 剧场与雪晶几何、30 个机位、灯光、独立绑定和 GLSL |
| 原文动起来，译文读得清 | [排字](kits/titles/README.md) | 毫秒时码、逐字动作、明暗预览、JSON、SRT、SVG 和透明字幕轨 |
| 一句改错只更新附近几秒 | [分轨](kits/tracks/README.md) | 净画、透明字幕与声音合成，局部替换、逐包比对 |
| 让翻纸或敲键准确落到画面上 | [拟音](kits/foley/README.md) | 14 个独立 WAV、合辑、合成参数、起音点和检测脚本 |

## 自己做一支

将[完整提示词](PROMPT.zh-CN.txt)交给 Codex 中的 GPT-6.3 Astra，配上自己的歌曲与人物资料。它包含分镜、表演、反色、双语动字、画音分离、分段修订和验收要求。[复现指南](docs/reproduce.md)提供一个 12 秒、6 镜头的原创练习和可核对的时间表。

有兴趣读实际制作过程，可以从[源码导览](docs/sourcebook.md)开始，再查 [643 项索引](sourcebook/catalog.json)。部分历史脚本需要当时的工程、内部数据和特定工具链，使用前先阅读输入输出。部分旧 Blender 脚本在导入时会清空当前场景，探索时请用全新的后台进程和隔离副本。建议先用 `kits/` 中有独立说明与测试的版本。

## 环境和许可

- 使用哪个模块就安装哪部分依赖。[实测环境与验证命令](docs/checks.md)区分了离线页面、标准库、科学计算、FFmpeg、Blender 和 OpenGL。
- 本项目自行编写的代码与一般文档用 [GPL-3.0-or-later](LICENSE)。主提示词及 15 个自制音频文件用 [CC BY 4.0](LICENSES/CC-BY-4.0.txt)。详见[许可范围](NOTICE.md)。
- 原作音画、录音、歌词与对白、角色预设、原始动捕、字体和生产工程未随包发布。运行示例无须下载这些文件。成片、音乐和人物形象的权利需单独确认。[外部资源](docs/third-party.md) · [投稿致谢文本](CREDITS.zh-CN.txt)
