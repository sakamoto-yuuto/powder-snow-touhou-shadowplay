# 源码导览

[离线检索](../index.html#library) · [索引 JSON](../sourcebook/catalog.json) · [验证记录](checks.md)

643 个文件，56,426 行。包含 569 份 Python、55 份着色器、16 份 C/C++ 与 3 份前端文件。这里保留不同场次的解法和迭代痕迹。受素材约束的参数已抽离，部分例子改用中性几何或合成数据。看代码时先找到数据从哪里来，再找哪一步真正改动了姿态或像素。

## 五条阅读路线

1. **人台和手。** 从 [手部构造](../sourcebook/src/hands.py) 到 [眼周验环](../sourcebook/Tests/quad/eyes.py)、[刘海局部移动](../sourcebook/Tests/quad/fringe/targeted.py)。技术记录仍会出现制作期的角色、部件与文件名。最接近可独立使用的入口是[匿名人台](../kits/model/README.md)。
2. **握笔和接物。** 看 [纸笔与笔迹几何](../sourcebook/Film/pad/stationery.py) 中的纸张正面与局部坐标，再读[动作时序](../sourcebook/Film/pad/act.py)、[抓握姿态](../sourcebook/Film/grip/pose.py)和[手指接触检查](../sourcebook/Film/medallion/audit.py)。尝试把抓握帧前后的位置都画出来，区分接近、触碰和承重。
3. **脚底和重心。** 对照[支撑求解](../sourcebook/Film/performance/support.py)、[步态曲线](../sourcebook/Film/walk/stride/motion.py)和[脚部接触计算](../sourcebook/Film/footwork/finale/contact.cpp)。[双人走位](../sourcebook/Film/Telecast/race/steps.py)演示如何把关节运动与世界空间路径分开。
4. **灯光和动作剪影。** 从[剧场结构](../sourcebook/Atelier/hall/build.py)、[灯光着色](../sourcebook/Atelier/light.frag)到[画面组合](../sourcebook/Film/look/edit.frag)。可单独验证的舞台几何、机位与着色器在[舞台工具包](../kits/stage/README.md)。
5. **字幕和分轨。** 比较[制作版动字](../sourcebook/Film/type/snowtype.py)和[早期尝试](../sourcebook/prototypes/studio/typefx.py)。[按帧合成](../sourcebook/Film/Layers/assemble.py)处理画面和字幕，[局部音频拟合](../sourcebook/Film/Dialogue/ear_audio/fit.py)研究同曲不同录音的对齐。两种表演版本的时码不能直接通用。

## 不依赖片源的小实验

在根目录执行。前两条只搜索本地文件名、分类、导入名和符号名。第三条需安装 NumPy，输出目标须不存在。它生成一支笔、一张纸和两组中性几何标记。最后一条以合成输入运行可分离的原项目测试。

~~~powershell
python snow.py find
python snow.py find shader
python sourcebook/Film/pad/stationery.py ../paper-study
python snow.py check source
~~~

## 使用边界

历史代码是供研究和移植的快照。它们可能引用未附带的场景、输入、第三方模块、私有路径别名及旧工具，有些导入时就会执行任务或写相对路径。部分旧 Blender 脚本在导入时会清空当前场景。请在全新后台进程和空的工作副本中逐一核对输入输出，避免整目录批量运行。例如旧的 [拼接实验](../sourcebook/Film/Layers/unit.py) 会在同一目录写入并清理同名的 `.ffconcat` 临时文件。常用操作优先使用 `kits/`。目录中未附已编译的二进制文件、渲染缓存或原始素材。文件内容变化后，随附的 [SHA-256 清单](../SHA256SUMS.txt)会提示差异。
