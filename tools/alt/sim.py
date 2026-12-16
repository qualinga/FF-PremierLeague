import json,csv,gzip,collections
D='/tmp/nfl/'
P=json.load(open(D+'players.json'))
import re
norm=lambda n:re.sub(r'[^a-z]','',re.sub(r' (jr|sr|ii|iii|iv|v)\.?$','',n.lower()))
ids=list(csv.DictReader(open(D+'ids.csv')))
gs={r['espn_id']:r['gsis_id'] for r in ids if r['espn_id']}
ff={r['sleeper_id']:r['gsis_id'] for r in csv.DictReader(open(D+'ff.csv')) if r['gsis_id'] not in('','NA')}
byname=collections.defaultdict(list)
for r in ids:
    if r['last_season']=='2026' and r['position'] in('QB','RB','WR','TE','FB','K'): byname[norm(r['display_name']),r['position']].append(r['gsis_id'])
def gsis(p):
    x=P.get(p,{})
    g=(x.get('gsis_id') or '').strip() or ff.get(p) or gs.get(str(x.get('espn_id') or ''))
    if not g:
        c=byname.get((norm(x.get('full_name') or ''),x.get('position')),[])
        g=c[0] if len(c)==1 else None
    return g
names={1:'Wild Hogs',2:'Greece Saints',3:'Garlocs',4:'Jeanty',5:'Raccoons',6:'Falcons',7:'Chaos',8:'Canaries',9:'Knights',10:'Manatees'}
M={w:{r['roster_id']:r for r in json.load(open(D+f'm{w}.json'))} for w in range(1,15)}
start={w:{gsis(p):t for t,r in M[w].items() for p in r['starters'] if gsis(p)} for w in M}
plays=[r for r in csv.DictReader(gzip.open(D+'pbp.csv.gz','rt')) if r['season_type']=='REG' and int(r['week'])<=14]
f=lambda x:float(x or 0)
def info(r):
    if f(r['two_point_attempt']) or r['play_type'] not in('run','pass') or f(r.get('qb_kneel')) or f(r.get('qb_spike')): return None
    if f(r['rush_attempt']) and r['rusher_player_id']: return r['rusher_player_id'],'run'
    if f(r['pass_attempt']) and not f(r['sack']) and r['receiver_player_id']: return r['receiver_player_id'],'pass'
def td(r): return f(r['rush_touchdown'])+f(r['pass_touchdown'])>0
# Liga-Quote je Yard-Linie (ganze NFL, W1-14)
att=collections.Counter(); sc=collections.Counter()
for r in plays:
    i=info(r)
    if i and f(r['yardline_100'])<=5: k=(i[1],int(f(r['yardline_100']))); att[k]+=1; sc[k]+=td(r)
rate={k:sc[k]/att[k] for k in att}
drives=collections.defaultdict(list)
for r in plays: drives[(r['game_id'],r['fixed_drive'])].append(r)
maxadd=collections.defaultdict(float); xadd=collections.defaultdict(float)
chk=collections.defaultdict(lambda:collections.Counter())
opp=collections.defaultdict(lambda:[0,0,0.0])  # Versuche, TD, xTD
for key,d in drives.items():
    w=int(d[0]['week']); S=start[w]
    scorer=next((r for r in d if td(r) and info(r)),None)
    done=set()
    for r in d:
        i=info(r)
        if not i: continue
        pid,kind=i; t=S.get(pid)
        if not t: continue
        yl=int(f(r['yardline_100']))
        if yl<=5:
            x=rate[(kind,yl)]; o=opp[t]; o[0]+=1;o[1]+=td(r);o[2]+=x
            pts=6
            xadd[(w,t)]+=6*(x-td(r))
            q=S.get(r['passer_player_id']) if kind=='pass' else None
            if q: xadd[(w,q)]+=4*(x-td(r))
        complete = kind=='run' or f(r['complete_pass'])
        end=yl-f(r['yards_gained'])
        if complete and not td(r) and 0<end<=5 and not f(r['fumble_lost']):
            chk[t]['stops']+=1
            chk[t]['dr',key]=1
            if t in done: continue
            done.add(t)
            later=info(scorer) if scorer else None
            if later and later[0]==pid: chk[t]['same']+=1; continue
            if not scorer: chk[t]['notd']+=1
            yds=0.1*end
            maxadd[(w,t)]+=6+yds
            q=S.get(r['passer_player_id']) if kind=='pass' else None
            if q: maxadd[(w,q)]+=4+0.04*end
            if later:  # der spaetere TD faellt weg
                s=S.get(later[0])
                if s: maxadd[(w,s)]-=6
                if later[1]=='pass':
                    q2=S.get(scorer['passer_player_id'])
                    if q2: maxadd[(w,q2)]-=4
for t in (4,10):
    c=chk[t]; print(names[t],'stops',c['stops'],'drives',sum(1 for k in c if k[0]=='dr'),'same',c['same'],'notd',c['notd'],'opp att/td/xtd',opp[t][0],opp[t][1],round(opp[t][2],1))
def games(t,add,both=False):
    W=L=W2=0; out=[]
    for w in M:
        me=M[w][t]; o=next(r for k,r in M[w].items() if r['matchup_id']==me['matchup_id'] and k!=t)
        a,b=me['points'],o['points']
        # nur das eigene Team aendert sich (Gegner nur, falls dessen TD dadurch wegfaellt)
        a2=a+add.get((w,t),0); b2=b+min(0,add.get((w,o['roster_id']),0)) if both else b
        W+=a>b; W2+=a2>b2
        if (a>b)!=(a2>b2): out.append((w,names[o['roster_id']],round(a,2),round(b,2),round(a2,2),round(b2,2)))
    return W,W2,out,round(sum(add.get((w,t),0) for w in M),1)
for t in (4,10):
    own={k:v for k,v in maxadd.items()}
    print(names[t],'MAX',games(t,maxadd)); print(' MAX mit Gegnerabzug',games(t,maxadd,True)[1:3])
    print(names[t],'QUOTE',games(t,xadd))
    for w in M: 
        me=M[w][t]; o=next(r for k,r in M[w].items() if r['matchup_id']==me['matchup_id'] and k!=t)
        print('  W',w,round(me['points']-o['points'],2),'max',round(maxadd.get((w,t),0),1),'quote',round(xadd.get((w,t),0),1))
miss={P[p].get('full_name') for w in M for t,r in M[w].items() for p in r['starters'] if p in P and P[p].get('position') in('QB','RB','WR','TE') and not gsis(p)}
print('ohne ID:',miss)
