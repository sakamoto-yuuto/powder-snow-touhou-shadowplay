# POWDER SNOW · 人物模型 1.0.0

《WHITE ALBUM》非官方同人作品。森川由绮、绪方理奈与藤井冬弥的可编辑模型，来自 [Powder Snow · Touhou Shadowplay](https://github.com/sakamoto-yuuto/powder-snow-touhou-shadowplay)。Blender 5.2.2 LTS 实测。模型包与工具包独立下载。

**[下载 Blender 源文件](https://github.com/sakamoto-yuuto/powder-snow-touhou-shadowplay/releases/download/models-v1.0.0/powder-snow-models-1.0.0.zip)**　·　[可选 NumPy 数据](https://github.com/sakamoto-yuuto/powder-snow-touhou-shadowplay/releases/download/models-v1.0.0/powder-snow-models-npz-1.0.0.zip)　·　[发行页与校验值](https://github.com/sakamoto-yuuto/powder-snow-touhou-shadowplay/releases/tag/models-v1.0.0)

## 先打开哪一个

想直接摆姿，先看 **01、02、03**。想改发束、五官或裙摆曲线，先看 **08**。想试眨眼和口型，先看 **09、10**。双击解压后的 `.blend` 即可打开。查看和摆姿无需安装插件、开启脚本自动运行或下载另一个包。

| Blender 文件 | 角色与用途 | 保留的结构 |
| --- | --- | --- |
| `01-Yuki-Stage.blend` | 森川由绮 · 舞台 | `Y.Rig`，174 个网格，长发和裙摆可摆动 |
| `02-Rina-Stage.blend` | 绪方理奈 · 舞台 | `R.Rig`，148 个网格，马尾和耳坠可单独调整 |
| `03-Toya.blend` | 藤井冬弥 · 成年 | `T.Rig`，单个合并网格，保留顶点组 |
| `04-Yuki-Piano.blend` | 由绮 · 钢琴坐姿 | `S.Rig`，下半身预先摆好，7 个衣裙部件带 `Piano • Seat` 形态键 |
| `05-Rina-Hospital.blend` | 理奈 · 病室 | `W.Rig`，仅上半身，保留完整骨架。原镜头的床遮住了下身 |
| `06-Yuki-Child.blend` | 由绮 · 童年 | `G.Rig`，短发和连衣裙，148 个网格 |
| `07-Toya-Child.blend` | 冬弥 · 童年 | `B.Rig`，149 个网格 |
| `08-Yuki-Rina-V18.blend` | 由绮与理奈 · 第 18 版静态造型 | 255 个网格、67 条曲线、修改器、棚灯和相机。不带骨架 |
| `09-Yuki-Encore.blend` | 由绮 · 彩色返场 | 身体骨架、双手骨架、眼神和口型控制，`Y.Legato` 控制发梢 |
| `10-Rina-Encore.blend` | 理奈 · 彩色返场 | 身体骨架、双手骨架、眼神和口型控制，`R.Coda` 控制马尾 |

## 在 Blender 里试一次

**影绘版 01–07**。打开时是正面正交视图。打开右上角「显示叠加层」，在大纲里选中对应的 `.Rig`，按 `Ctrl + Tab` 进入姿态模式。选 `head` 或 `hand.L`，按 `R` 试转，右键取消。选 `index.01.L` 可以单独弯曲左手食指。七套骨架各 58 根骨骼，采用正向运动学。模型正面朝 −Y，+Z 向上，每个 Blender 单位代表 1 厘米，`.L` 表示人物自己的左侧。

钢琴坐姿包含骨骼姿态和衣裙变形。若要改站姿，直接使用 01 更方便。病室版只用于半身构图。01–07 仅保留角色，需自行添加摄影机和布景。影绘成片的反色、遮罩和转场在后续渲染与合成阶段完成。

**彩色返场 09、10**。在时间轴跳到第 1、61、121、181、241 帧，按小键盘 `0` 进入相机视图，可分别看肖像、正面、侧面、背面、眼部。笔记本可用「视图 → 摄像机 → 活动摄像机」。选中下列对象，在「对象属性 → 自定义属性」调整。由绮使用 `Y.` 前缀，理奈使用 `R.` 前缀。

| 对象 | 试一试 |
| --- | --- |
| `Gaze` | 把 `Blink` 从 0 调到 1 观察眼睑闭合。`AimX`、`AimZ` 改变视线 |
| `Voice` | 调整 `Open`、`Round`、`Smile`，观察嘴角和唇形 |
| `Legato` 或 `Coda` | `side` 取 −1 到 1，`back` 取 0 到 1 |
| `Orchestra`、`Fingers.L`、`Fingers.R` | 身体和左右手各有一套 20 骨的骨架 |

彩色返场使用独立造型和控制器。它与影绘版的骨架结构不同。修改前建议另存副本。所有文件均已去掉演出关键帧、歌曲和外部依赖，保留的是模型本身与查看模型所需的设置。

## 可选的 NumPy 包

和 01–07 同名的七份 `.npz` 保存了原影绘渲染器使用的角色数据。无需 Blender。解压后在该目录用安装了 NumPy 的 Python 运行以下代码。

~~~python
import numpy as np

with np.load("01-Yuki-Stage.npz", allow_pickle=False) as model:
    print(model["verts"].shape, model["tris"].shape)  # (704803, 3) (1405736, 3)
    print(model["bone_names"][:6])
    assert np.allclose(model["weights"].sum(axis=1), 1.0)
~~~

- `verts` 是角色空间顶点，单位厘米。`tris` 是从零开始的顶点索引。`mesh_names`、`mesh_parts`、`vert_offsets` 和 `tri_offsets` 记录分件名、组号、顶点和三角面区间。区间含起点、不含终点。成年冬弥在 Blender 中是一个对象，数组里保留了 195 个分区。
- `bone_names`、`parents`、`rest`、`tails` 为骨名、父级索引、静姿绝对矩阵和骨尾。父骨在前，根的父级为 −1。`ids` 和 `weights` 给出每点至多四个骨骼索引和线性蒙皮权重，忽略零权重槽位。
- 04 的 `verts` 已包含坐姿衣裙的形变，**不要再加一次** `seat_delta`。`seat_meshes` 记录七个部件。`seat_basis` 为局部姿态增量矩阵，`seat_quat_wxyz` 和 `seat_root` 给出对应旋转与根位移。数组包不含材质、演出时间线和相机。

## 完整性与复检

发行页提供两个 ZIP 的 SHA-256。压缩包内的 `SHA256SUMS.txt` 可逐文件检查。下载请选带版本号的 ZIP，GitHub 自动生成的 Source code 只含代码和说明。

使用仓库的 [verify.py](https://github.com/sakamoto-yuuto/powder-snow-touhou-shadowplay/blob/models-v1.0.0/models/verify.py) 可以在独立后台进程中复查十个工程。以下命令从仓库根目录运行，最后一个参数换成解压后的模型目录。

~~~powershell
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python ./models/verify.py -- ./powder-snow-models-1.0.0
~~~

检查覆盖网格计数、外部依赖、头和手腕变形与复位、坐姿形态键、五个机位、简单驱动表达式、眼睑和口型响应。只在内存中试摆，不回写文件。检查不评价特定姿势下的穿插或镜头效果。

## 署名与使用范围

《WHITE ALBUM》© AQUAPLUS。[原作](https://aquaplus.jp/wa/) · [二次创作说明](https://aquaplus.jp/copyright/)。这是个人同人项目，未获官方背书。没有随包分发官方模型、原画、动画片段、歌曲或第三方动作数据。

© 2026 Powder Snow contributors。仅对发布者有权许可的自制网格、曲线、材质、骨架、权重、形态键、模型数据及本页说明采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。下载包附许可全文。分享这些贡献时，请注明作者、来源、许可和改动。原作角色、造型设计、名称及第三方权利仍归各自权利人。此许可不授予相关权利。涉及原作元素的再分发、商业使用或实体制作，请另行确认授权范围。

署名示例（按实际情况注明改动）

> 人物建模与绑定来自 [Powder Snow contributors · Models 1.0.0](https://github.com/sakamoto-yuuto/powder-snow-touhou-shadowplay/releases/tag/models-v1.0.0)，自制建模贡献使用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。本次调整了服装和姿势。原作《WHITE ALBUM》© AQUAPLUS。

感谢 [YILING0013 的 quad-retopology](https://github.com/YILING0013/quad-retopology) 为眼周布线验证与服装局部优化提供工具。[制作记录与致谢](https://github.com/sakamoto-yuuto/powder-snow-touhou-shadowplay/blob/models-v1.0.0/ACKNOWLEDGEMENTS.md) 说明了具体使用范围。
