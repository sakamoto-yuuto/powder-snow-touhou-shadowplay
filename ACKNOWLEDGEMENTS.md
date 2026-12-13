# 致谢与使用记录

## YILING0013 · 四边面重拓扑与布线技能

感谢 [YILING0013](https://github.com/YILING0013) 开源 [quad-retopology](https://github.com/YILING0013/quad-retopology)。项目使用的[版本](https://github.com/YILING0013/quad-retopology/tree/6a7879a50fd4dc2db596f2fd77a06c402ceba71f)按 [MIT](https://github.com/YILING0013/quad-retopology/blob/6a7879a50fd4dc2db596f2fd77a06c402ceba71f/LICENSE) 授权。它让我们在清楚角色轮廓之后，还能回答一个只看黑白成片很难判断的问题。眼睑上标出来的一圈点，换一个起点，真的能沿着同一圈边选回来吗？

- 第 16 版两张完整头模共检查 12 条眼周环，每条 252 边。连同原始和重排的局部试片，总计 24 条环，各从 4 个方向选一次。Blender 原生选中的边与预期集合 96 次一致。
- 我们还对刘海做了局部网格试验。重排试片的接口边数和部分折角不满足直接替换条件，保留了手工调整的眼形和发束。
- 男性角色的两侧衣袖与裤腿也用到了局部优化。限制可移动范围，保持接缝固定，比较优化前后的偏移。形体和拓扑通过了当时的检查，仍有三项边流指标未过。

作者提供的是针对已有模型的布线工具和方法。角色造型、绑定、表演和镜头由本项目另行制作。这里未捆绑上游 Skill，运行本包的人台示例也不需要安装它。

## 作品与演出

《WHITE ALBUM》和《POWDER SNOW (Live Ver.)》是制作背景。黑白剪影的演出研究参考了《Bad Apple!!》影绘及特效字幕演示。作品、角色、录音及参考视频的权利归各自权利人。感谢 Blender、FFmpeg 和科学计算开源社区。制作过程中使用了 Codex 辅助编程与修改。

## 动作数据

Motion adapted from [Open Motion Project](https://accad.osu.edu/research/motion-lab/mocap-system-and-data) by ACCAD / The Ohio State University, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The Female 1 and Male 1 recordings were trimmed, filtered and retargeted, with adjusted hand and foot placement.

Motion adapted from [The 100STYLE Dataset](https://www.ianxmason.com/100style/) – Ian Mason, Sebastian Starke and Taku Komura, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The HandsInPockets recordings were trimmed, filtered and retargeted, with adjusted hand and foot placement.

Carnegie Mellon University Graphics Lab Motion Capture Database. The data used in this project was obtained from [mocap.cs.cmu.edu](https://mocap.cs.cmu.edu/). The database was created with funding from NSF EIA-0196217.

保留上面与你实际使用的素材对应的署名与许可，另注明你实际做的改动。原始与转换后的动作数据均未附在下载包中。参看[候选片段索引](kits/motion/sources.csv)和[外部资源清单](docs/third-party.md)。另有[纯文本署名](CREDITS.zh-CN.txt)供原项目的投稿简介使用。
