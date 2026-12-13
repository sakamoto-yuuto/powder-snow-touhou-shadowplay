"""Voluntary palm checks against the wearer's other, physically separate surfaces."""
from surfaces import *
from collections import defaultdict
log('CPU1 & $py -B selfhands.py > selfhands.log，双手与各自身体及附加衣帽表面，排除连成手腕的同侧臂。')
def inspect_actor(who):
    a=Actor(who)
    checks=[]
    for side in ('L','R'):
        key=who+'.hand.'+side
        own_arm=who+'.arm.'+side
        for n,b in a.parts.items():
            if n in (key,own_arm) or (side=='R' and n.endswith('hand.L')):continue
            checks.append((a.parts[key],b))
    hits=defaultdict(list)
    for j,t in enumerate(np.arange(25869,26806)/60.):
        p=a.pose(t)
        for hand,body in checks:
            row=hand.query(body,t,1.e-6)
            if row:hits[hand.key+'/'+body.key].append(row)
        if j%150==0:print(who,j,{k:len(v) for k,v in hits.items()},flush=True)
    return {'pairs':len(checks),'hits':hits}
result={key:inspect_actor(key) for key in 'BG'}
(HERE/'selfhands.json').write_text(json.dumps(result),encoding='utf8')
log('已完成自有手掌对穿插复查。'+str({k:{p:len(rows) for p,rows in v['hits'].items()} for k,v in result.items()})+'。下一步分析是否实际扶膝。')
