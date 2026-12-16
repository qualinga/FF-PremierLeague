import json,collections
exec(open('/tmp/nflcode/sim.py').read().split("# Liga-Quote")[0])
P=json.load(open('/tmp/nfl/players.json'))
import csv
ids={r['gsis_id']:r['sleeper_id'] for r in csv.DictReader(open('/tmp/nfl/ff.csv')) if r['gsis_id'] not in('','NA')}
C=collections.defaultdict(lambda:collections.Counter())
for r in plays:
    i=info(r)
    if not i: continue
    pid,kind=i; t=start[int(r['week'])].get(pid)
    if not t or td(r) or not(kind=='run' or f(r['complete_pass'])) or f(r['fumble_lost']): continue
    end=f(r['yardline_100'])-f(r['yards_gained'])
    if not 0<end<=5: continue
    pos=P.get(ids.get(pid),{}).get('position','?')
    C[t]['all']+=1; C[t][kind+'_'+pos]+=1; C[t]['one']+=end<=1
for t in sorted(C): print(t,names[t],dict(C[t]))

pc=collections.Counter();one=collections.Counter()
for r in plays:
    i=info(r)
    if not i: continue
    pid,kind=i; t=start[int(r['week'])].get(pid)
    if not t or td(r) or not(kind=='run' or f(r['complete_pass'])) or f(r['fumble_lost']): continue
    end=f(r['yardline_100'])-f(r['yards_gained'])
    if 0<end<=5: pc[(r['rusher_player_name'] or r['receiver_player_name'],t)]+=1; one[(r['rusher_player_name'] or r['receiver_player_name'],t)]+=end<=1
print(pc.most_common(4),[one[k] for k,_ in pc.most_common(4)])
json.dump({k:[C[t][k] for t in range(1,11)] for k in ['all','one','run_RB','run_QB','run_WR','pass_RB','pass_WR','pass_TE','pass_QB']},open('/home/claude/app/stops.json','w'))
