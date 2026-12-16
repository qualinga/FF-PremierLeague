import csv,gzip,json,collections
P=json.load(open('/tmp/nfl/players.json'))
ids={}
for r in csv.DictReader(open('/tmp/nfl/ff.csv')):
    if r['gsis_id'] not in('','NA') and r['sleeper_id'] not in('','NA'): ids[r['gsis_id']]=r['sleeper_id']
own={}
for w in range(1,15):
    for m in json.load(open(f'/tmp/nfl/m{w}.json')):
        for p in m['starters']: own[(w,p)]=m['roster_id']-1
C=collections.defaultdict(lambda:[0]*10);stop=collections.defaultdict(lambda:[0]*10)
def num(x):
    try:return float(x)
    except:return None
for r in csv.DictReader(gzip.open('/tmp/nfl/pbp.csv.gz','rt')):
    w=int(r['week'])
    if w>14 or r['two_point_attempt']=='1' or r['play_type'] not in('run','pass','qb_kneel'):continue
    y=num(r['yardline_100'])
    if y is None:continue
    for kind,col in (('rush','rusher_player_id'),('rec','receiver_player_id')):
        sl=ids.get(r[col]);t=own.get((w,sl))
        if t is None:continue
        if kind=='rush' and (r['rush_attempt']!='1' or r['qb_kneel']=='1'):continue
        if kind=='rec' and (r['pass_attempt']!='1' or r['sack']=='1'):continue
        pos=P.get(sl,{}).get('position');td=r['touchdown']=='1';catch=r['complete_pass']=='1'
        if y<=20 and (kind=='rush' or catch):
            C['rz'][t]+=1;C['rz_'+str(pos)][t]+=1;C['rztd'][t]+=td
        if kind=='rec':
            C['tgt_'+str(pos)][t]+=1;C['rec_'+str(pos)][t]+=catch
            a=num(r['air_yards'])
            if a is not None and a>=y:
                C['ez'][t]+=1;C['ez_'+str(pos)][t]+=1;C['eztd'][t]+=td;C['eztd_'+str(pos)][t]+=td
        g=num(r.get('yards_gained'))
        if g is None or td or (kind=='rec' and not catch):continue
        end=y-g
        if end<5:
            C['st'][t]+=1;C[f'st_{kind}_{pos}'][t]+=1;C['st1'][t]+=end<=1
json.dump(C,open('pbpstats.json','w'))
for k,v in sorted(C.items()):print(k,v)
