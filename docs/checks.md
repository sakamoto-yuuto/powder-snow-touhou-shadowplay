# 本地验证手册

[回首页](../index.html) · [使用说明](../README.md) · [安装最少的工作流](reproduce.md)

## 只试排字和检索

完整解压，直接打开 [index.html](../index.html)。浏览器不需要联网。复制受限时会弹出可全选文本。命令行在 `powder-snow` 仓库根目录运行，不要用 `python -O` 关闭断言。

~~~powershell
python snow.py verify --strict
python snow.py doctor
python snow.py check base
python snow.py find hand contact
python snow.py demo ../snow-example
~~~

前述命令只需要 Python 3.10+，没有自动下载或安装。首次解压时可用 `verify --strict` 排查多余文件。若用 Git 克隆，目录里另有 `.git`，请直接用 `python snow.py verify`。SHA-256 清单能检出文件差异，发布来源另看仓库及 Release。自行保存的示例目录不要放在待严格校验的目录内。

## 按需要装依赖

| 命令组 | 需要 | 此次测试 |
| --- | --- | --- |
| `base` | Python 标准库 | Python 3.12.10 |
| `motion`、`foley` | NumPy、SciPy | 2.5.5、1.18.0 |
| `stage` | NumPy | 2.5.5 |
| `tracks` | 系统 ffmpeg 与 ffprobe | FFmpeg 9.0.2，libx264、qtrle、AAC |
| `alpha` | NumPy、skia-python、FFmpeg、含大写 A 的本机字体 | skia-python 144.1 |
| `source` | NumPy、SciPy，OpenCV 可选 | opencv-python-headless 5.0.0.93 |
| `glsl` | NumPy、ModernGL、能创建 OpenGL 4.3 离屏上下文的驱动 | ModernGL 5.13.0 |
| `blender` | 独立 Blender 程序及自带的 Python 环境 | Blender 5.2.2 LTS |

在 Windows 可用单独虚拟环境。下面示范一次准备完整测试所需的 Python 依赖。仅用部分模块时按上表取舍。FFmpeg 和 Blender 另外安装。已有图形版 OpenCV 时不要再装 headless 包。

~~~powershell
python -m venv ../snow-env
$py = '../snow-env/Scripts/python.exe'
& $py -m pip install -r requirements.txt
& $py -m pip install skia-python moderngl opencv-python-headless
& $py snow.py check motion stage foley tracks source glsl
& $py snow.py check alpha --font "$env:WINDIR/Fonts/arial.ttf"
& $py snow.py check blender --blender blender
& $py snow.py check all --exact-audio --blender blender --font "$env:WINDIR/Fonts/arial.ttf"
& $py tools/index_data.py --check
~~~

Blender 未在 PATH 时，将 `--blender` 后的 `blender` 换成可执行文件的完整路径。字体示例只用于大写 A 测试，输出自己的中日文字幕时换成覆盖所用字形的本机字体。`check all` 在未提供 `--font` 时明确跳过可选的透明 MOV 测试。没有 OpenGL 环境时单独点名可运行的组。`--exact-audio` 对重合成的字节完全一致有要求，不同版本的数学库可能产生微小舍入差异。

## 1.0.1 实测范围

- 基础排版 12 项、动作 7 项、分轨 2 项、可单独复现的研究算法 29 项，共 50 项单元与流程测试。后者使用合成数据，已排除另 2 个依赖原生产模型和姿态的用例。无 OpenCV 时该组只执行 26 项。
- 透明标题字幕导出试验解码 61 帧。用 30 帧补片替换中间区间，逐像素与整条导出结果核对。另验空轨、缺字报错、半透明直通色和已有文件保护。字形排版按单一字体计算，复杂文字塑形、全片自动亮度反转与不同字体的视觉一致性需另做处理。
- 15 份拟音文件在本机重新合成后与发行版逐字节相同。声音全部由程序合成。
- Blender 生成 A、B 两个人台共 214 个几何对象，另一个 C 人台有 39,016 顶点、38,866 个四边面。两套独立骨架各 60 根骨，分别检查 105、129 个驱动器。没有对所有动作和局部自交做保证。
- 剧场 173,356 顶点、232,968 个三角面。30 个机位共 6,120 组变换与灯光参数。16 组 OpenGL 程序完成编译和链接。此项没有渲染最终画面。
- 离线页面在 Edge 环境关闭网络后测试，宽度覆盖 320 至 1440 像素。验证了两份提示词的切换、下载与预览、两版影绘切点 CSV 下载、提示词与署名的复制内容、手动复制回退、音频解码、三维雪晶、镜头切换、索引检索和排字台 JSON 导出。复制测试使用独立的模拟剪贴板。

如修改了其中一份提示词、署名、镜头表、两版影绘切点或舞台雪晶几何，执行 `python tools/index_data.py` 重新生成 `portal/data.js`。它会先核对研究源码与索引哈希。编辑后原发行版校验清单会出现差异，这是预期行为。

历史脚本可能在导入时写文件或初始化场景。任何探索都应从隔离副本与新进程开始，不要在打开未保存作品的 Blender 里直接运行历史脚本。
