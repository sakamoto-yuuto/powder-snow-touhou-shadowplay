# 桌面拟音

花絮里按键、翻纸、放映机切换等 14 个声音，由振荡器、包络、延迟和带通噪声合成。没有采样原歌、对白或操作系统提示音。可以直接听 [13.8 秒合辑](bank/audition.wav)，也可逐个取用 [音效库](bank/)。

安装 NumPy 和 SciPy 后，在仓库根目录运行以下命令。输出目录要用新名字。

~~~sh
python kits/foley/studio.py my-foley
python kits/foley/verify.py my-foley
python kits/foley/verify.py my-foley --compare
~~~

输出是 48 kHz 双声道、16 位 PCM。第二步首次测量，保存 checks.json。第三步只读检查磁盘上的声音与测量记录是否一致。不同库版本和硬件可能引入浮点舍入差异。[参数表](bank/cues.json) 与 [测量结果](bank/checks.json) 随包提供。

## 对齐动作

将时间线动作时刻减去 transient 字段即为 WAV 的起点，单位是秒。例如纸页在 3.000 秒落下，翻页声应从 2.383 秒开始。峰值 peak_at 与动作点不总是同一时刻。

| 声音 | 动作点 | 时间 |
|---|---|---:|
| [按键 1](bank/key1.wav) · [2](bank/key2.wav) · [3](bank/key3.wav) · [4](bank/key4.wav) · [5](bank/key5.wav) | 键帽触底 | 0.018–0.023 s |
| [回车](bank/enter.wav) | 提交 | 0.025 s |
| [鼠标](bank/mouse.wav) | 点击 | 0.015 s |
| [通知](bank/message.wav) | 对话出现 | 0.012 s |
| [铅笔](bank/pencil.wav) | 第一笔 | 0.038 s |
| [翻页](bank/page.wav) | 纸面落下 | 0.617 s |
| [继电器](bank/relay.wav) | 通电 | 0.035 s |
| [放映机](bank/projector.wav) | 机械锁止 | 0.331 s |
| [气流](bank/inhale.wav) | 收束 | 0.698 s |
| [铃音](bank/chime.wav) | 触点 | 0.015 s |

每项声音的随机种子固定为 941331 加上顺序号乘以 101。想调音可从 studio.py 中的 SPECS、各部件的频率和衰减时间开始。验证器会检查起止值、直流、真峰值近似、折叠为单声道的损失及文件摘要。仅用命令行参数选择输出路径。
