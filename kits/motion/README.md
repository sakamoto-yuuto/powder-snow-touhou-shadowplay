# 动捕重定向与鞋底接触

[powder_motion.py](powder_motion.py) 把项目的三条处理路径整理成一个离线模块。只测鞋底或骨架时，直接传 NumPy 数组。读取选过的试次时，自备原始文件与目标骨架。[出处索引](sources.csv) 列出 36 个候选片段的试次、文件名和选段秒数。部分片段来自同一试次，候选不一定都进了成片。

## 先跑纯数字测试

在本目录用 Python 3.12 和独立虚拟环境运行。已有 NumPy、SciPy 时可跳过安装。以下为实测版本。

```sh
python -m pip install numpy==2.5.5 scipy==1.18.0
python -B -m unittest -v test_motion
```

[test_motion.py](test_motion.py) 检查四元数往返、接触与腾空、支点切换、双骨逆解、异常层级、索引和 20 骨静态求解。静态测试在读取器出口注入合成数据，未测试外部文件的实际解码。测试不生成图像、动作文件或网络请求。

```python
import numpy as np
import powder_motion as pm

sole = np.array([[-1, 0, -2], [1, 0, -2]], float)
rotation = np.tile(np.eye(3), (9, 1, 1))
ankle = np.column_stack([np.arange(9)*0.1, np.zeros(9), np.full(9, 2)])
fixed = pm.lock_sole(sole, rotation, ankle)
for track in (ankle, fixed):
    print(pm.audit(sole, rotation, track))
```

这个样例有 8 对接触采样，水平速度的第 95 百分位从 6 降到约 0.00454 厘米每秒。输入为相对踝点的 K×3 鞋底点、N×3×3 世界旋转和 N×3 世界踝点。`lock_sole` 假定 60 Hz，只改水平位置。`audit` 取相邻时刻最低点在鞋底局部坐标的中点，比较同一个材料点的位移，避免把脚跟换到前掌当成滑步。默认两端最低点都低于 0.25 厘米才计入，空集返回 `None`。另看 `z_min_cm` 排查穿地。

## 自备动作

在仓库外建立素材目录，只准备需要的试次。根据来源页当前条款确认用途，记录作者、作品、链接、访问日期、许可和改动。代码不下载素材，本目录不含动捕原件、转档帧、人物模型、鞋底扫描或参考视频。

| 来源与说明 | 目录中需要的文件 | 使用位置 |
| --- | --- | --- |
| [ACCAD / The Ohio State University · Open Motion Project](https://accad.osu.edu/research/motion-lab/mocap-system-and-data)，[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) | Female 1 和 Male 1 的 BVH 包，保留为 `Female1_bvh.zip`、`Male1_bvh.zip`。Male 1 还用包内 A1 校正朝向。 | `arrive` 选 B02 的 T2。台步用 B03，收步与转身还用 B02、B15。男步态 `intro`、`snow` 对应 B2、B3。 |
| [Ian Mason、Sebastian Starke、Taku Komura · 100STYLE](https://www.ianxmason.com/100style/)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 原版 60 Hz `HandsInPockets_FW.bvh`、`HandsInPockets_ID.bvh` | FW 用于 `lane` 和 `shadowt` 的身体，ID 用于 `idle`。`lane` 左臂另参考 ACCAD Male 1 B2。 |
| [Carnegie Mellon University Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/) | 按索引配对同一受试者的 ASF 和 AMC，例如 `05.asf` 与 `05_11.amc`。保留编号前导零。 | 舞蹈、双人、伸手等。两段 `medal` 和 `throw` 取自 111_33，`shadowt` 右臂还用 23_04。 |

发布使用 ACCAD 或 100STYLE 的作品时，注明作者、作品、来源和许可链接，说明裁剪、滤波、重定时或重定向等实际改动。CMU 在主页要求不要爬取数据库，并限制直接转售原始或转档动捕数据。使用其数据发表成果时，按主页说明致谢 CMU Graphics Lab 和 NSF EIA-0196217。各来源条款独立于代码许可。

## 接入自有骨架

使用右手系，厘米为单位，+X 朝人体左侧，−Y 朝前，+Z 朝上，地面 Z 为零。`rig` 的名称和父索引按父在子前排列，根骨在原点、父索引 −1。`heads` 和 `tails` 为静止姿势的世界头尾点，形状 B×3。`bases` 为静止世界朝向，形状 B×3×3。左右鞋底点集用 `.L` 与 `.R` 作键，各提供相同数量的点，坐标相对静止踝点、沿世界轴表达。

完整求解用 20 骨。中轴为 `root → pelvis → spine → chest → neck → head`。两侧各有 `chest → clav → upper_arm → forearm → hand` 和 `pelvis → thigh → shin → foot`，从锁骨和大腿起加侧别后缀。大腿尾点接膝，小腿尾点接踝。骨长、朝向及鞋底点应由自己的模型测得。最小数据构造见测试中的 `test_static_pipeline`。

```python
import powder_motion as pm

def fit(folder, names, parents, heads, tails, bases, soles):
    capture = pm.normalize("walk", folder)
    rig = pm.rig(names, parents, heads, tails, bases, soles)
    world, root = pm.solve(rig, capture)
    local = pm.bindbasis(rig, world)
    joints, rotations = pm.decode(rig, local, root)
    slip = pm.audit(soles[".L"], rotations["foot.L"], joints["foot.L"])
    return local, root, slip
```

`normalize` 只适配索引中的格式和命名。`bindbasis` 输出 N×B×4 局部旋转，分量为 wxyz，根旋转为单位阵，朝向由骨盆承载。根位移 N×3 单独保留。`fk`、`bindbasis`、`decode` 可以单独处理其他骨数。

## 代码来历与范围

- `performance/capture_src.py`、`transfer.py`、`build.py` 提供 BVH 与 ASF/AMC 读取、分关节平滑、60 Hz 重采样、朝向统一、摆动与扭转分解、局部基变换及反解。
- `performance/support.py` 与 `walk/refine.py` 提供接触区权重、双骨逆解和稀疏最小二乘滑移修正。修正同时约束位移、二阶差分和负重期间的水平速度。
- `footwork/audit.py` 提供鞋底支点与接触速度检查。这里用调用方的鞋点代替角色网格，移除了演出起始时刻的筛选。

本模块保留基础求解。特写手势、拾取时的指尖修正、镜头专用重定时、双人接触和服装碰撞未移植。索引里的秒数是原始窗口，混合后的剪辑时间需另行安排。
