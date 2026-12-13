# 静态人台与截面建模

用 Blender 5.2.2 LTS 从空场景创建人台。只用 Blender 自带的 Python、NumPy、bpy、bmesh 和 mathutils。单位为厘米，Z 轴向上，正面朝 −Y。运行时无需联网、外部贴图、字体或原工程。

## 在 PowerShell 中运行

在本目录执行。将 Blender 加入 PATH，或把第一行的 `blender` 换成本机可执行文件路径。每次使用独立后台进程，不带输入工程。下面两条检查只在内存里建模，成功时打印 `PASS`，脚本异常时返回 1。

```powershell
$blender = 'blender'
$run = @('--background', '--factory-startup', '--disable-autoexec', '-t', '2', '--python-exit-code', '1', '--python', './build.py', '--')
& $blender @run --study v18
& $blender @run --study quad
```

要在本地检查可编辑网格，可在上述变量有效时选用下面的命令。输出文件名须未被占用，父目录须已存在。脚本会禁用自动脚本执行，重新打开刚保存的工程并复核几何。工具不会渲染或创建动画。

```powershell
& $blender @run --study v18 --save ./study-ab.blend --report ./before.json
& $blender @run --study quad --save ./study-c.blend --report ./quad.json
```

修改 [v18/styles.py](v18/styles.py) 中 A 的 `half_width` 后，在相同坐标下复测。

```powershell
& $blender @run --study v18 --baseline ./before.json --report ./after.json
```

`profiles_cm` 的每行依次保存局部高度、正面半宽、最靠前的 Y 坐标。脚本在 139.5 至 148 cm 取 17 个水平面，与面部网格边求交，排除头发、衣服、耳廓和根对象缩放。`comparison_cm` 给出两列的平均绝对偏差。它只描述下颌和鼻部附近的几何变化，不能代替可见轮廓或图像相似度。

## 代码与验证范围

- **V18 双人台**沿用制作版 `src` 的体态拟合、眼窝拓扑、连续肩颈、手部体素重构、鞋楦、发束扫掠与衣料厚度算法。新示例用短发、单层褶裙及独立的脸型和配色参数。[hair.py](v18/hair.py) 的 `lock` 接收中心点、半宽、半厚和可选转角。[fit.py](v18/fit.py) 将网格和曲线放入同一姿态。检查覆盖六个部件集合、求值网格、曲线、材质、足底、双人位置及手与衣料的 BVH 相交。
- **C 四边形人台**提取自 `Film/male` 的静态控制网流程。[proportions.py](quad/proportions.py) 每行给出高度、横向中心、半宽、前缘与后缘。[volume.py](quad/volume.py) 在内存重建 4 mm 体素，[flow.py](quad/flow.py) 构造连续截面、扫掠管和四边形端盖。编辑模式可用 `LOOP_*`、`ARC_*` 和 `LOCK` 组检查布线。检查包含四边面、边流形与方向、欧拉示性数。各封闭部件独立，允许内层搭接。
- [audit.py](audit.py) 还检查外部图片、链接库和动画动作。默认样例在 Blender 5.2.2 上得到 A、B 共 214 个几何对象，其中曲线 40 条。C 共 75 个部件、39,016 个顶点、38,866 个四边面。未覆盖所有局部自交、穿插或材质外观。

如需成片角色的可编辑网格与绑定，请另行下载[人物模型包](../../models/README.md)。

本目录的公开示例提供通用造型算法和匿名参数。原作、角色形象及名称的权利归各自权利方，代码许可不授予相关形象使用权。本目录不附角色预设、原画、制作版工程、体素缓存、骨架绑定、成片或审片数据。
