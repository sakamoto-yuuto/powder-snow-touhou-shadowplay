# 第三方素材、工具与署名

本项目的源码许可只覆盖贡献者有权授权的部分。运行示例时，请按对应模块的说明准备输入。下文也列出原制作流程中用过的工具和资料，安装单个模块无需备齐整张清单。

## 角色、影像与音乐

《WHITE ALBUM》的角色与设定见 [AQUAPLUS 作品页](https://aquaplus.jp/wa/)。[KING RECORDS 唱片目录](https://www.kingrecords.co.jp/cs/g/gKICA-2505/)列有《POWDER SNOW (Live Ver.)》。这些链接仅用于标明出处。

源码包不附原片、成片、录音、分轨、完整歌词及译文、听写谱、官方设定图、手办照片或《Bad Apple!!》参考视频。名称和演出时码用于说明制作背景。即使模型由脚本从零生成，角色外观、服装和情节仍可能涉及原作权利。复用生成器制作新作品时，建议换用自己的角色设计、镜头和音画素材。

[AQUAPLUS 的二次创作说明](https://aquaplus.jp/copyright/)对创作者、分发方式、立体物和音乐另列条件。动画、商业录音和其他权利方的作品需分别核实。这里没有确认该说明涵盖可识别角色的数字模型及其生成参数的任意再分发。公开成片或模型前，请按实际使用范围另行核实图像、词曲、编曲、表演和录音等权利。

## 动作捕捉

读取、重定向、滤波和接触求解代码可以配合自备动作使用。下表记录原制作使用的素材及改动，原始动捕和转换后的动作库均由使用者另备。采用 CC BY 素材时，须标明作者、来源、许可链接及实际改动。CMU 另有自己的使用条款，并建议在成果中注明数据库及资助来源。

| 来源与作者 | 原制作中的使用 | 条款 |
| --- | --- | --- |
| [Open Motion Project](https://accad.osu.edu/research/motion-lab/mocap-system-and-data) · ACCAD / The Ohio State University | Female 1、Male 1，截取、滤波、重定向并调整手脚落点 | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| [The 100STYLE Dataset](https://www.ianxmason.com/100style/) · [Ian Mason、Sebastian Starke、Taku Komura](https://zenodo.org/records/8127870) | HandsInPockets，截取、滤波、重定向并调整手脚落点 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [Carnegie Mellon University Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/) | 多段录制经重定时和重定向，试次 `111_33` 还调整了站姿、手势和视线 | 遵循数据库条款，禁止直接转售原始或转换后的动捕数据。致谢 NSF EIA-0196217。 |

## 外部软件与字体

| 组件 | 使用与分发边界 |
| --- | --- |
| [Blender](https://www.blender.org/about/license/) | 依照 [Blender FAQ](https://www.blender.org/support/faq/)，分发调用 Blender Python API（如 `bpy`）的脚本时须遵循 GNU GPL。生成的模型和画面另按其内容判断权利。 |
| [quad-retopology](https://github.com/YILING0013/quad-retopology) | 部分拓扑实验使用这一外部工具。复制其代码或实质部分时须保留 YILING0013 的版权与 [MIT 许可声明](https://github.com/YILING0013/quad-retopology/blob/main/LICENSE)。 |
| [Shotcut](https://github.com/mltframework/shotcut)、[MLT](https://mltframework.org/docs/copyrightpolicy/) | Shotcut 采用 GPLv3。MLT 框架、`melt` 命令和插件分别授权。涉及 Qt、avformat、SoX 等组件时，按实际安装版本核对。 |
| [FFmpeg](https://ffmpeg.org/legal.html) | 许可取决于构建选项和链接库。[imageio-ffmpeg 的 BSD 许可](https://github.com/imageio/imageio-ffmpeg/blob/main/LICENSE)只说明封装库的条件，另行核对可执行文件。 |
| [NumPy](https://github.com/numpy/numpy)、[SciPy](https://github.com/scipy/scipy)、[Skia Python](https://github.com/skia-python/skia-python/blob/main/LICENSE)、[ModernGL](https://github.com/moderngl/moderngl)、[OpenCV Python](https://github.com/opencv/opencv-python)、[Pillow](https://github.com/python-pillow/Pillow) | 按模块安装。打包运行环境时应检查各发行包和内含原生库的许可与声明。 |
| [PyTorch](https://github.com/pytorch/pytorch)、[Demucs](https://github.com/facebookresearch/demucs) | [声音分离实验](../sourcebook/Film/music/room/extract.py)要求外部运行时与对应的本地模型。发行包不分发权重，六组独立工具无需安装这些模型。 |
| [Spotify Basic Pitch](https://github.com/spotify/basic-pitch)、[SkyTNT anime-seg](https://huggingface.co/skytnt/anime-seg)、[ONNX Runtime](https://github.com/microsoft/onnxruntime) | 分别用于音高分析、轮廓分割和推理。前两项上游标注 Apache-2.0，运行时采用 MIT。模型权重未随包分发。 |
| [Windows 字体](https://learn.microsoft.com/en-us/typography/fonts/font-faq)、[Noto CJK](https://github.com/notofonts/noto-cjk) | 字体名称或文件名用于查找本机字体。随系统或办公软件安装的字体须按各自条款使用。另行分发 Noto CJK 时请核对对应版本并保留[字体许可及版权声明](https://github.com/notofonts/noto-cjk/blob/main/Sans/LICENSE)。 |
