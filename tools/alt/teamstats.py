import csv,gzip,json,collections
exec(open('pbp.py').read().split("C=collections")[0])
S=json.load(open('stats.json'));C=json.load(open('pbpstats.json'))
T=collections.defaultdict(lambda:[0]*10)
for w in range(1,15):
    for m in json.load(open(f'/tmp/nfl/m{w}.json')):
        t=m['roster_id']-1
        for p in m['starters']:
            s=S[str(w)].get(p,{});pos=P.get(p,{}).get('position');g=lambda k:s.get(k,0)
            if pos=='DEF':
                T['dint'][t]+=g('int');T['sack'][t]+=g('sack');T['deftd'][t]+=g('def_td');continue
            T['td'][t]+=g('rush_td')+g('rec_td')+g('pass_td');T['rushtd'][t]+=g('rush_td')
            T['fum'][t]+=g('fum');T['fuml'][t]+=g('fum_lost')
            if pos=='QB':T['att'][t]+=g('pass_att');T['cmp'][t]+=g('pass_cmp');T['int'][t]+=g('pass_int')
            if pos=='RB':T['rbyd'][t]+=g('rush_yd')
            if pos=='WR':T['wryd'][t]+=g('rec_yd')
            if pos=='K':T['fgm'][t]+=g('fgm');T['fga'][t]+=g('fga');T['fg50'][t]+=g('fgm_50p')
for r in csv.DictReader(gzip.open('/tmp/nfl/pbp.csv.gz','rt')):
    if int(r['week'])>14 or r.get('field_goal_result')!='made':continue
    t=own.get((int(r['week']),ids.get(r.get('kicker_player_id'))))
    if t is not None and float(r['kick_distance'])>=55:T['fg55'][t]+=1
out={k:[int(round(x)) for x in v] for k,v in T.items()}
for k,v in C.items():out[k]=v
out['drops']=[15,22,17,15,15,19,12,23,16,24]   # Pro Football Reference, as printed in the recap
for k in ('td','rushtd','rbyd','wryd','fum','fuml','int','fgm','fga','fg50','fg55','dint','sack','deftd','cmp'):print(k,out[k])
json.dump(out,open('teamstats.json','w'))
