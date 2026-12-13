"""Validate the final exported arrays and write the selection guide without changing the clips."""
from pathlib import Path
import json,hashlib
from PIL import Image
from build import P,rig,decode,proxy,log,np
CUES={
    'medal_memory':(0,1.05,'背面少年，右脚退开，前足承重，1.033 秒右手挥出。额外 23 帧为动作尾部。'),
    'medal_throw':(0,167/60,'成年空掷，1.267 秒掌心掠镜，1.567 至 1.933 秒后臂短停。'),
    'walk':(0,7.3,'女，连续直行，完整的重心交替。'),
    'arrive':(1.7,4.85,'女，由行走到并足，3.9 秒后进入静止。'),
    'about':(1.9,4.55,'女，先转头再折返，接近 3 秒时换支撑足。'),
    'stride':(0,5.8,'男，常速走，腕部摆动较小，路程约 6.43 米。'),
    'settle':(1.9,5.4,'男，减速停步，约 4.2 秒并足。'),
    'glance':(0,2.45,'男，低头后回望，1.38 秒头部朝 +96°，随后回正。'),
    'turnback':(2.1,5.4,'男，2.33 秒低头，约 4 秒转身折返。'),
    'pockets':(0,3.4,'双手插兜，垂首 16° 至 21°。前行约 2.28 米，末段减速。'),
    'pocket_idle':(0,5.9,'双手移向兜口，缓慢转换重心，后半段微俯首。'),
    'slowstop':(0,2.35,'缓行收步，两次摆臂后驻足。'),
    'jog':(0,1.5,'轻跑，原速约 2.4 米每秒，步幅接近 0.96 米。'),
    'jogstop':(0,2.85,'轻跑，约 1.55 秒起减速，2.6 秒后趋稳。'),
    'touch':(0,1.18,'右臂向前，0.85 秒右腕相对骨盆最远，后续原动捕为安抚肩膀。'),
    'reach':(.25,2.65,'踮脚抬手，1.5 秒左右双腕到达高位，随后收回。'),
    'pickup':(1.2,5.55,'俯身拾物，2.92 秒右手中指静态末端约离地 2 厘米，5.15 秒捧至胸前。'),
    'kneel':(.18,5.32,'右膝下落，1.8 至 3.58 秒右膝心约离地 4.25 厘米，后脚尖已补偿。'),
    'pirouette':(.78,4.23,'侧踏、连续双转，3.35 秒右手抵达斜上方。'),
    'arabesque':(1.57,5.37,'单腿后展、倾斜旋转并落地，约 3.52 秒斜线最强。'),
    'unfurl':(.36,5.48,'换手划弧，转身后展臂，4.65 秒左右轮廓可读。'),
    'fold':(.45,3.47,'高位收回双臂，视线转向地面，最后停在躬身。'),
    'balance':(.32,4.25,'缓缓展开双臂，右膝内收抬起，保持平衡。'),
    'pocket_turn':(.02,4.9,'双手插兜低头走弧线，方向随曲率变化。'),
    'downcast':(.1,7.7,'垂首、落肩、慢步转向。手在体侧，未插兜。'),
    'look':(.3,5.92,'女性先望上方，再低头，4.22 秒最低，之后转头。'),
    'retreat':(.45,6.73,'先后退，在 3.8 秒左右停顿，转为前进。'),
    'pursue':(.02,4.5,'站立起步，约 2.85 秒由走转跑。'),
    'halt':(.03,2.8,'较快地跑近，重心向后，抬臂后恢复平衡。'),
    'tears':(.38,5.95,'垂首并抬手至面部附近，手指、面部接触需要另配。'),
    'leap':(.4,1.92,'助跑接单足轻跃，1.45 秒左右达到高点。'),
    'jete':(2.32,5.27,'绕转跃起，3.27 秒左右腾空。原始股骨扭转有反向跳变，已校正，仍建议复核快转段。'),
    'orbit_a':(.24,5.05,'同拍环舞 A，独立归零。'),
    'orbit_b':(.24,5.05,'同拍环舞 B，独立归零。'),
    'pivot_a':(.31,2.8,'牵引旋转 A，后段约 3 秒内收步过快，建议取前段。'),
    'pivot_b':(.31,2.8,'牵引旋转 B，手势与 A 同拍。')
}
def verify():
    src=json.loads((P/'sources.json').read_text(encoding='utf8'))
    paths={d['name']:d['source'] for d in src}
    for d in src:
        f=P/'raw'/d['name']
        assert hashlib.sha256(f.read_bytes()).hexdigest()==d['sha256'],f
    docs={d['id']:d for d in json.loads((P/'clips.json').read_text(encoding='utf8'))}
    assert set(docs)==set(CUES)==set(p.stem for p in (P/'clips').glob('*.npz'))
    vals={k:[] for k in 'YR'};entries=[];n=0
    for slug,(start,end,note) in CUES.items():
        d=docs[slug];file=P/'clips'/(slug+'.npz')
        assert 0<=start<end<=d['seconds'],slug
        with np.load(file) as a:
            for tag in 'YR':
                q=a[tag];l=a[tag+'_loc'];g=rig(tag)
                assert np.array_equal(a['bone_names'],g.names)
                assert int(a['fps'])==60 and np.isfinite(q).all() and np.isfinite(l).all()
                assert q.shape==(d[tag]['frames'],58,4) and l.shape==(len(q),3)
                assert np.min(np.sum(q[1:]*q[:-1],axis=2))>0
                assert np.max(np.abs(np.linalg.norm(q,axis=-1)-1))<1e-6
                assert (q[:,20:,0]==1).all() and (q[:,20:,1:]==0).all()
                assert all(x==0 for x in l[0,:2])
                f=a[tag+'_sole_cm'];v=a[tag+'_slip_cm_s']
                assert f.min()>-.001
                valid=(f[1:]<.25)&(f[:-1]<.25)
                vals[tag].extend(v[valid].tolist())
            n+=len(q)
        for part in ('proof','proof/frames'):
            with Image.open(P/part/(slug+'.png')) as im:im.verify()
        code=d['source']
        if '_' in code:leaf=code+'.amc'
        elif code.startswith('M'):leaf='Male1_bvh.zip'
        elif code.startswith('P'):leaf='HandsInPockets_'+code[1:]+'.bvh'
        else:leaf='Female1_bvh.zip'
        entries.append(dict(id=slug,range_s=[start,end],notes=note,source_key=code,source_link=paths[leaf],
            duration_s=d['seconds'],frames=len(q),sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
            slip_p95_cm_s={t:d[t]['ground_slip_cm_s'][1] for t in 'YR'}))
    summary={t:dict(loaded_intervals=len(vals[t]),speed_cm_s=np.percentile(vals[t],[50,95,100]).round(5).tolist()) for t in 'YR'}
    print(len(src),'SHA-256 sources;',len(entries),'files;',n,'samples per rig',summary)
    (P/'selection.json').write_text(json.dumps(dict(contacts=summary,entries=entries),ensure_ascii=False,indent=2),encoding='utf8')
    rows=[]
    for i,e in enumerate(entries):
        if i in [0,23]:
            rows.extend(['','## 优先候选' if i==0 else '## 补充候选','','|片段与预览|建议截取秒数|支撑滑动 p95，Y / R|动作相位|','|---|---:|---:|---|'])
        s=e['id'];a,b=e['range_s'];u=e['slip_p95_cm_s']
        rows.append(f"|[{s}](clips/{s}.npz) · [预览](proof/{s}.png) · [逐帧](proof/frames/{s}.png)|{a:.2f}–{b:.2f}|{u['Y']:.2f} / {u['R']:.2f}|{e['notes']}|")
    contents='''# 独立动捕片段

{count} 段，共 {duration:.2f} 秒。每个骨架 {n:,} 帧。未绑定真实网格，未写场景、动作或成片时间线。每个 NPZ 同时包含 Y 和 R。男性原始步态仅作为两套标准骨架的姿态候选，仍需依据男装和身高调整袋口、掌心、袖口及脚底。

[挥臂特写与镜位](MEDAL.md) · [来源及署名](CREDITS.md) · [候选窗口与成品哈希](selection.json) · [落脚时段和检查指标](clips.json) · [原始文件和哈希](sources.json)

速览见 [舞姿](proof/index_0.png)、[伸手与跪姿](proof/index_1.png)、[女步态](proof/index_2.png)、[男步态与回首](proof/index_3.png) 和 [插兜、慢行与小跑](proof/index_4.png)。每段预览有 Y 和 R 的正侧两种角度，红色代表角色右侧，青色代表角色左侧。逐帧页按行从左向右，每行 15 帧，采用 Y 的关节数据，编号从 0 开始。行走距离和朝向请查看根位移，预览在水平方向跟随骨盆。

表内时间为裁切后片段秒数，从 0 起。接触滑动单位为厘米每秒。数值按每对连续帧中，同一鞋底的实测轮廓近似压力点离地均小于 0.25 厘米时的水平速度计算。起跳、腾空和未接触的摆动腿不计入。没有执行成衣碰撞、指节接触或双人牵手锁定。

## 读取与验证

- fps 为 60，bone_names 是 58 骨名称。Y 和 R 是 N × 58 × 4 的本地 basis，分量顺序 wxyz。每骨先用父骨逆矩阵求得静态局部变换，再右乘本地 basis。第 20 号骨起为单位四元数，手指和衣饰可另做。
- Y_loc 和 R_loc 为 N × 3 根骨位置，单位厘米，首帧水平归零，垂直补偿需保留。世界 +X 朝角色左，正面朝 −Y，Z 朝上。可按片段额外做统一平面朝向变换，根位移也要同时旋转。
- 双人环舞和牵引旋转同一编号的 A/B 使用相同原始时窗，各自重置朝向和水平位置。source_angle_deg 为转正前的平面朝向，source_hip_cm 为原始首帧髋心。恢复整体朝向后，再依据最终模型的实际肩宽和臂长对齐接触点。
- 近似步态循环可选 walk 第 99 至 174 帧、stride 第 69 至 135 帧、pockets 第 32 至 116 帧，以及 jog 第 19 至 66 帧。接缝需要短暂混合，并按首尾根位移之差累计位置。
- 双骨架鞋底接触区间合计 {contactn:,} 个，Y 和 R 汇总 p95 各约 {y95:.2f} 与 {r95:.2f} 厘米每秒。静态鞋底用本角色鞋尖、前掌和鞋跟的多点几何近似。指标适用于骨架，不代表完成穿模检查。
- [Blender 空骨架测试](blender_probe.log) 用 5.2.2 验证两套骨架，{count} 段各取 7 帧共 {nsamp:,} 个关节位置，最大误差 0.000144 厘米。没有保存测试场景。
- 已下载原始数据位于 raw。重建顺序为 build.py、frame_proof.py、release_camera.py、guide.py。运行环境为本机 PowderStudio 虚拟环境。blender_probe.py 仅供 Blender 后台空场景运行。
'''
    count=len(entries)
    contents=contents.format(count=count,duration=(n-count)/60,n=n,contactn=sum(map(len,vals.values())),y95=summary['Y']['speed_cm_s'][1],r95=summary['R']['speed_cm_s'][1],nsamp=count*7*2*58)
    (P/'NOTES.md').write_text(contents+'\n'.join(rows)+'\n',encoding='utf8')
    log(f'guide.py 完成 {len(src)} 项原始哈希，{len(entries)} 个文件、每角色 {n} 帧、{len(entries)*2} 张预览与全部数组验证，NOTES.md 与 selection.json 已写入。')
if __name__=='__main__':verify()
