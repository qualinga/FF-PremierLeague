import collections,json
exec(open('/tmp/nflcode/sim.py').read().split("# Liga-Quote")[0])
inv={g:p for w in M for t,r in M[w].items() for p in r['starters'] for g in [gsis(p)] if g}
C=collections.defaultdict(collections.Counter)
for r in plays:
    if f(r['two_point_attempt']): continue
    st=start[int(r['week'])]
    for k in('1','2'):
        pid=r.get(f'fumbled_{k}_player_id')
        if pid and st.get(pid): c=C[pid,st[pid]-1];c['fum']+=1;c['lost']+=bool(f(r['fumble_lost']))
    i=info(r)
    if not i: continue
    pid,kind=i;t=st.get(pid)
    if not t: continue
    c=C[pid,t-1]
    if kind=='pass': c['tgt']+=1;c['rec']+=int(f(r['complete_pass']))
    if not td(r) and (kind=='run' or f(r['complete_pass'])) and not f(r['fumble_lost']) and 0<f(r['yardline_100'])-f(r['yards_gained'])<=5: c['stop']+=1
def top(key,val,note,rev=True,flt=lambda c:True):
    l=[(val(c),inv[p],t,note(c)) for (p,t),c in C.items() if key(c) and flt(c)]
    l.sort(key=lambda x:(-x[0] if rev else x[0],x[1]))
    return [list(x) for x in l[:10]]
out={'fum':top(lambda c:c['fum'],lambda c:c['fum'],lambda c:f"{c['lost']} verloren"),
 'stop':top(lambda c:c['stop'],lambda c:c['stop'],lambda c:''),
 'catch':top(lambda c:c['tgt']>=30,lambda c:round(c['rec']/c['tgt']*100,1),lambda c:f"{c['rec']} von {c['tgt']}",rev=False)}
json.dump(out,open('/home/claude/app/prank.json','w'))
for k,v in out.items(): print(k,v[:3])
