# Atelier · 可独立运行的舞台与绑定工具

在空目录里建立一座阶梯式剧场，导出帷幕、灯具、观众席和六臂雪晶。用独立的摄影视图研究构图，也可以在 Blender 后台验证肘部、手指和面部形变。尺寸单位是厘米，Z 轴向上，人体局部正面朝 −Y，左右按自身视角区分。

## 在 CPU 上运行

在本目录打开终端。普通 Python 只需要 NumPy，测试环境为 Python 3.12.10、NumPy 2.5.5。已有 NumPy 可以直接执行自测。下面的命令适合使用独立虚拟环境，安装依赖后可以离线运行。

~~~powershell
python -m pip install numpy
python -B selftest.py
python -B export.py stage-export
~~~

自测只读源文件，保留 Python 默认断言。它检查以下结果。

| 检查 | 预期结果 |
| --- | --- |
| 剧场 | 173,356 个顶点、232,968 个三角面、108 个灯具记录，所有角点法线朝向与面一致 |
| 雪晶 | 1,560 个顶点、2,808 个三角面、8,424 条独立角点属性 |
| 表情 | 每组 52,463 个顶点，检查封闭边、欧拉示性数、四种嘴形和左右侧视修形 |
| 摄影与灯光 | 30 个自编机位、6,120 组矩阵和灯光参数，检查光轴、视锥和手部跟随 |
| 其余 | 手臂长度、话筒坐标系、16 组 GLSL 源码拼接 |

导出命令要求目标目录尚未存在。导入 `house.obj` 和 `crystal.obj` 时使用 Z 向上，按需要把厘米换算成米。OBJ 保存位置、法线与索引。颜色与材质参数另外保存在 NPZ 中，`house.json` 记录分件起点、灯具、边界和该次生成的数组摘要。厅堂包含台沿和阶梯，地板平面由使用方另加。原先从外部读取的钢琴已移除。

~~~python
import numpy as np
import directions
import lighting

with np.load("stage-export/house.npz", allow_pickle=False) as mesh:
    xyz = mesh["v"][:, :3]
    first_triangle = xyz[mesh["f"][0]]
    print(first_triangle)

k = directions.CUTS[5].i
cam = directions.camera_at(k, hands={"Y": np.array([20., -25., 110.])})
clip = directions.projection(cam) @ np.r_[cam["aim"], 1.]
print(cam["label"], clip[:3] / clip[3], lighting.lamps(k)["sun"])
~~~

`house.npz` 的 `v` 为 float32，每行依次存放位置、法线、sRGB 各三列，最后三列为光泽、发光强度和类别。索引 `f` 为从 0 开始的 uint32 三元组。雪晶的 `points` 和 `triangles` 记录几何，`corners` 逐三角形展开，每行是位置、面法线和着色系数。

## 在 Blender 中验证绑定

将 Blender 加入 PATH，或将下面的命令名替换为本机可执行文件。使用 Blender 自带的 Python 和 NumPy。已实测 Blender 5.2.2 LTS。

~~~powershell
blender -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 -P blender_check.py
~~~

脚本在新进程里构建静态测试部件，读取依赖图变形后的坐标和权重，退出时不保存场景，不插入关键帧，不调用渲染器。`Y` 和 `R` 是两套尺寸及左右手参数的兼容标记。各有 60 根骨骼，分别检查 105 和 129 个简单表达式驱动器。样例使用椭球跨过肘关节，可从 [blender_check.py](blender_check.py) 的 `check` 函数开始替换自己的网格。

| 源文件 | 作用 |
| --- | --- |
| [atlas.py](atlas.py)、[surface.py](surface.py)、[variation.py](variation.py) | 分段保形插值、眼眶和嘴部环线、四种基础形态与侧视修正 |
| [portrait.py](portrait.py)、[gaze](gaze/__init__.py)、[atelierkit.py](atelierkit.py) | Blender 形态键、眨眼、眼神、顶点色与材质 |
| [orchestra](orchestra/__init__.py)、[fingers](fingers/__init__.py) | 身体前向运动学、双四元数蒙皮、指节权重与弯曲补偿 |
| [kinematics.py](kinematics.py)、[solo](solo/__init__.py) | 手臂与话筒局部坐标、静态握持四元数、金属网罩建模 |
| [hall.py](hall.py)、[crystal.py](crystal.py) | 程序化几何与方向检查 |

## 摄影和着色器的适用范围

`python -B directions.py` 列出独立舞台研究的机位编号。帧号从 0 起算，每秒 60 个采样，区间为 `[0, 6120)`。传入 `heads` 或 `hands` 时用通道名映射到世界坐标三维数组。第 6、22 机位分别跟随 Y、R 的手。缺省时使用固定锚点。时间已归零，未附歌曲、原片镜头表、演出动作缓存或完整角色场景。

`python -B programs.py` 组装 [shaders](shaders) 内的 GLSL 4.30 源码。程序把 `concert.glsl` 注入 `light.frag`，为舞台描线另生成透明背景版本。运行这些着色器需要自行提供兼容的 OpenGL 上下文、缓冲区、纹理、uniform 和绘制顺序。CPU 自测只做文本检查。

### 可选的着色器编译检查

已有 ModernGL 和支持 OpenGL 4.3 的离屏环境时，执行下列命令。普通 Python 自测与静态几何导出依旧只依赖 NumPy。

~~~powershell
python -B check_glsl.py
~~~

[check_glsl.py](check_glsl.py) 为每组源码创建程序，完成编译、链接后立即释放，最后关闭离屏上下文。检查过程不发出绘制命令，也不调度计算着色器。已用 ModernGL 5.13.0 和 OpenGL 4.3 验证 14 个图形程序和 2 个计算程序全部通过。该检查不验证渲染结果。

| 退出码 | 含义 |
| --- | --- |
| 0 | 16 组程序全部编译并链接成功 |
| 1 | 组装、编译、链接或数量检查失败。编译与链接错误会标出程序名，并继续检查其余组 |
| 77 | 明确跳过。ModernGL 未就绪，或当前环境无法创建所需的离屏上下文 |

**换画幅时请检查构图。** 默认相机按 16∶9 设计。同宽高比变更分辨率时，仍需更新分辨率参数和描线采样半径。不同宽高比可先用 `projection(cam, aspect=width/height)` 保留垂直视野，再检查横向裁切。`combine.frag` 内有 16∶9 及其倒数常量，`pen.frag`、`haze.frag` 和 `snow.vert` 含屏幕像素尺度，需同步调整。跨分辨率的线宽、散景和雪点外观未经画面对比。
