/* Rekordbuch über alle Jahre (Daten aus rekorde.py). Reiter „Rekorde“ = Bestenlisten, „Ranglisten“ = Summen und Quoten je Team.
   Immer Team zuerst, dann Gegner, dann Spieler. Jede Zahl führt zum Spiel oder zur Kennzahl der jeweiligen Saison. */
let REK_=null;
const REK=()=>REK_=REK_||JSON.parse(document.getElementById('rekdata')?.textContent||'{"r":[],"s":{},"p":[]}');
const RKY=()=>Object.keys(ALL.pages).sort(),rkSpan=ys=>ys.length<2?String(ys[0]||''):ys.length===+ys[ys.length-1]-+ys[0]+1?ys[0]+' bis '+ys[ys.length-1]:ys.join(', ');
/* Name, der in der Saison galt, mit dem Coach der Saison */
const rkName=(y,t)=>{const c=coachOf(String(y),t);return ((ALL.then||{})[y]||ALL.names)[t]+(c?` (${c})`:'')};
/* Welche Kennzahl einer Saison steckt hinter welchem Rekord; Bilanz-Werte stehen in der Ewigen Tabelle */
const RKKZ={wk_hi:'hi',wk_lo:'lo',gap_max:'win',streak_w:'streak_w',streak_l:'streak_l',single_hi:'one',single_lo:'bad',waiver:'waiver',redrop:'redrop',coin:'coin',star:'star'},RKEW={wins:'w',pts:'pf',pa:'pa',allplay:'all'};
/* In eine andere Saison springen: gleiche Seite direkt, sonst die Seite des Jahres. Der Zurück-Pfeil führt wieder ins Rekordbuch. */
const rkApply=h=>{let m;if(m=h.match(/^m(\d+)-(\d+)-(\d+)$/)){S.mt=`${m[1]},${m[2]},${m[3]}`;view='match';return true}
if((m=h.match(/^kz-(\w+)-(\d+)$/))&&KZ[m[1]]){S.kz=m[1];S.kv='team';S.kzt=+m[2];view='kz';return true}
if(m=h.match(/^po-(\d+)-(\d+)-(\d+)$/)){const i=PO.findIndex(g=>g.wk.includes(+m[1])&&[g.a,g.b].includes(+m[2])&&[g.a,g.b].includes(+m[3]));if(i<0)return false;S.mt='p'+i;view='match';return true}
if(m=h.match(/^s(\d+)$/)){me=+m[1];S.team='Spiele';view='team';return true}return false};
const rkState=()=>({view,rt:S.rt,ro:S.ro,ra:S.ra,rx:S.rx,rm:S.rm,ry:S.ry,ph:PH,y:scrollY});
function rkGo(y,h){if(String(y)===YEAR){if(rkApply(h))render(true);return}try{sessionStorage.setItem('pl-rk',JSON.stringify(rkState()))}catch(e){}location.href=ALL.pages[y]+'#'+h}
/* Aufruf mit Sprungziel (von start): erst das Rekordbuch als vorherige Seite merken, dann das Ziel zeigen */
function rkStart(h){if(!/^(m\d+-\d+-\d+|po-\d+-\d+-\d+|kz-\w+-\d+|s\d+)$/.test(h))return false;let o={view:'rekord'};try{o=JSON.parse(sessionStorage.getItem('pl-rk'))||o}catch(e){}
const {view:v,y,ph,...s}=o,keep={view,me};view=V[v]?v:'rekord';if(PHN[ph])PH=ph;const prev={view,me,S:JSON.stringify({...S,...s}),y:y||0};
if(!rkApply(h)){view='rekord';me=keep.me;return true}cur=prev;return true}
const rkVal=(v,d)=>f(v,d);
/* Phase: Gesamt (Playoffs zählen mit), nur Regular Season oder nur Playoffs. Eine Wahl gilt für Rekordbuch, Ewige Tabelle und Kryptonit. */
let PH='all';const PHN={all:'Gesamt',reg:'Regular Season',po:'Playoffs'};
function phSet(p){PH=p;render()}
const phChips=()=>`<div class="chips ph" role="group" aria-label="Welche Spiele zählen">${Object.entries(PHN).map(([k,l])=>`<button type="button" class="${PH===k?'on':''}" aria-pressed="${PH===k}" onclick="phSet('${k}')">${l}</button>`).join('')}</div>`;
/* Satz unter jeder Auswertung: was gezählt ist und was noch fehlt */
const phNote=()=>{const o=REK().o||[];return PH==='reg'?'Gezählt wird nur die Regular Season (Woche 1 bis 14).':(PH==='po'?'Gezählt werden nur Playoff-Spiele, auch der Flöten-Bowl.':'Regular Season und Playoffs zusammen, auch der Flöten-Bowl.')+(o.length?` Playoffs ${o.join(', ')} laufen noch: Ein Spiel zählt, sobald der Sieger feststeht.`:'')};
const rkTop=r=>r.top[PH]||null,rkAnyTop=r=>rkTop(r)||r.top.all||r.top.reg;
const rkNb=x=>esc(String(x).replace(/ : /g,'\u00a0:\u00a0'));
const rkWhen=x=>x[2]?`Woche ${x[2]}, ${x[1]}`:String(x[1]);
const rkHash=x=>x[2]>14?`po-${x[2]}-${x[3]}-${x[4]}`:x[2]?`m${x[2]-1}-${x[3]}-${x[4]}`:`s${x[3]}`;
function rkOpen(id){S.ro=S.ro===id?null:id;render()}
function rkTab(t){S.rt=t;render(true)}
function rkRang(id,y){closeSheet();if(y)S.ry=[y];S.ra=id;S.rx=null;view='rang';render(true)}
function rkRecord(id){closeSheet();S.rt='rec';S.ro=id;if(!REK().r.find(r=>r.id===id)?.top[PH])PH='all';view='rekord';render(true);document.getElementById('rk-'+id)?.scrollIntoView({block:'center'})}
function rkEwig(k){hTab='ewig';eS=k;view='hall';render(true)}
const rkFirst=r=>rkTop(r).filter(x=>x[0]===rkTop(r)[0][0]);
const rkCard=r=>{const TP=rkTop(r),only=PH==='all'&&!r.top.po?'<span class="mut">nur Regular Season</span>':'',F_=rkFirst(r),x=F_[0],on=S.ro===r.id,p=REK().p,all=r.id==='franchise';
return `<button type="button" class="rk${on?' open':''}" id="rk-${r.id}" aria-expanded="${on}" onclick="rkOpen('${r.id}')"><span class="rk-h"><span class="eye">${esc(r.n)}</span><span style="color:var(--cy)" aria-hidden="true">${on?'▾':'›'}</span></span><span class="rk-b">${lg(x[3],40)}<span class="rk-t"><b>${esc(rkName(x[1],x[3]))}</b>${x[4]!=null?`<span class="mut">gegen ${esc(rkName(x[1],x[4]))}</span>`:''}${x[5]!=null?`<span>${esc(p[x[5]])}</span>`:''}<span class="mut">${all?'':rkWhen(x)}${x[6]?(all?'':' · ')+rkNb(x[6]):''}</span>${only}${F_.length>1?`<span class="mut">geteilt, ${F_.length}-mal erreicht</span>`:''}</span><span class="rk-v ${r.good?'g':'o'}">${rkVal(x[0],r.d)}</span></span></button>${on?`<div class="rk-l"><p class="mut" style="margin:4px 0">${esc(r.e)}${all?'':' Zeile antippen: '+(TP[0][2]?'zum Matchup.':'zur Saison des Teams.')}</p>${TP.map(x=>{const n=1+TP.filter(q=>TP[0][0]>x[0]?q[0]>x[0]:q[0]<x[0]).length,tag=all?'div':'button';
return `<${tag} class="rk-r${x[3]===myT?' me':''}"${all?'':` type="button" onclick="rkGo('${x[1]}','${rkHash(x)}')"`}>${rp(n,n+'.')}${lg(x[3],26)}<span class="rk-t"><b>${esc(rkName(x[1],x[3]))}</b>${x[4]!=null?`<span class="mut">gegen ${esc(rkName(x[1],x[4]))}</span>`:''}${x[5]!=null?`<span>${esc(p[x[5]])}</span>`:''}<span class="mut">${all?'':rkWhen(x)}${x[6]?(all?'':' · ')+rkNb(x[6]):''}</span></span><span class="rk-v">${rkVal(x[0],r.d)}</span>${all?'':'<span class="chv" aria-hidden="true">›</span>'}</${tag}>`}).join('')}</div>`:''}`};
/* Wer hält wie viele Rekorde (nur Platz 1, geteilte zählen für jedes Team einmal) */
const rkHold=()=>{const c=ALL.names.map((_,t)=>({t,g:0,b:0}));REK().r.filter(rkTop).forEach(r=>new Set(rkFirst(r).map(x=>x[3])).forEach(t=>c[t][r.good?'g':'b']++));return c.sort((a,b)=>b.g-a.g||a.b-b.b||a.t-b.t)};
const rkRecords=()=>{const R=REK().r.filter(rkTop),gs=[...new Set(R.map(r=>r.g))],on=S.ro==='hold';
return `<button type="button" class="rk${on?' open':''}" aria-expanded="${on}" onclick="rkOpen('hold')"><span class="rk-h"><b>Wer hält die meisten Rekorde?</b><span style="color:var(--cy)" aria-hidden="true">${on?'▾':'›'}</span></span><span class="mut">Zum Angeben und zum Schämen, je Team gezählt.</span></button>${on?`<div class="rk-l">${rkHold().map(x=>`<div class="rk-r${x.t===myT?' me':''}">${lg(x.t,26)}<span class="rk-t"><b>${esc(nowName(x.t))}</b></span><span style="flex:none;text-align:right;font-size:13px"><b class="g">${x.g} Ruhm</b><br><b class="o">${x.b} Schande</b></span></div>`).join('')}</div>`:''}${gs.map(g=>`<h2 class="sec" style="margin-bottom:8px">${esc(g)}</h2>${R.filter(r=>r.g===g).map(rkCard).join('')}`).join('')}`};
/* ---------- Ranglisten ---------- */
const rkYears=e=>Object.keys(e.y).sort(),rkPick=e=>{const a=rkYears(e),s=(S.ry||[]).filter(y=>a.includes(y));return s.length?s:a};
const rkQ=(e,a,b)=>!b?null:e.root?Math.sqrt(a/b):a/b*(e.pc?100:1);
/* Werte je Team in einer Phase. Ohne Playoff-Werte (e.p=0) zählt immer die Regular Season, die Seite sagt das dazu. */
const rkPh=e=>e.p?PH:'reg';
const rkRaw=(e,y,t,ph)=>{const r=ph!=='po',p=ph!=='reg';if(e.q){let a=0,b=0;if(r){a+=e.q[y][0][t];b+=e.q[y][1][t]}if(p&&e.pq?.[y]){a+=e.pq[y][0][t];b+=e.pq[y][1][t]}return [a,b]}
const v=r?e.y[y][t]:null,w=p?e.py?.[y]?.[t]:null;return v==null&&w==null?null:(v||0)+(w||0)};
/* Starts je Team auf der Position (nur Kennzahlen einer Flex-Position): Nenner für „Ø pro Start“, dort die Voreinstellung */
const rkSt=(e,y,t,ph)=>(ph!=='po'?e.st[y]?.[t]||0:0)+(ph!=='reg'?e.ps?.[y]?.[t]||0:0);
const rkMd=e=>e.q?'sum':['avg','game','sum'].includes(S.rm)?S.rm:e.st?'start':'sum';
const rkGames=(y,t,ph)=>(ph!=='po'?REK().g[y][t]:0)+(ph!=='reg'?REK().gp[y][t]:0);
const rkCalc=(e,ys,m,ph=rkPh(e))=>ALL.names.map((_,t)=>{const l=ys.map(y=>rkRaw(e,y,t,ph));if(e.q)return rkQ(e,l.reduce((s,x)=>s+x[0],0),l.reduce((s,x)=>s+x[1],0));
const v=l.filter(x=>x!=null);if(!v.length)return null;const s=v.reduce((a,b)=>a+b,0),n=m==='avg'?v.length:m==='start'?ys.reduce((a,y,i)=>a+(l[i]==null?0:rkSt(e,y,t,ph)),0):m==='game'?ys.reduce((a,y,i)=>a+(l[i]==null?0:rkGames(y,t,ph)),0):1;return n?s/n:null});
const rkRound=(x,d)=>Math.round(x*10**d)/10**d;
const rkRank=(v,t,low,d)=>1+v.filter(x=>x!=null&&(low?rkRound(x,d)<rkRound(v[t],d):rkRound(x,d)>rkRound(v[t],d))).length;
const rkOrd=(v,low)=>v.map((_,t)=>t).filter(t=>v[t]!=null).sort((a,b)=>(low?1:-1)*(v[a]-v[b])||a-b);
const rkF=(e,x,d)=>x==null?'–':(e.sign&&x>0?'+':'')+f(x,d)+(e.pc?' %':'');
const rkDec=(e,m)=>m==='start'?e.ad:e.q&&e.d>1&&!e.pc&&!e.root?2:e.q||m==='avg'?1:m==='game'?2:Math.min(e.d,1);
const rkList=()=>{const B=REK().s,gs=[...new Set(Object.values(B).filter(e=>PH!=='po'||e.p).map(e=>e.g))],row=(on,a,b,c)=>`<button type="button" class="rk-r" onclick="${on}"><span class="rk-t"><b style="font-weight:500">${esc(a)}</b>${b?`<span class="mut">${esc(b)}</span>`:''}</span>${c||''}<span class="chv" aria-hidden="true">›</span></button>`;
return `<p class="mut">Rechts ${myT>=0?'steht der Platz deines Teams':'steht das beste Team'}.</p>`+
grp('Bilanz und Punkte',Object.entries(RKEW).map(([k,s])=>row(`rkEwig('${s}')`,{w:'Siege',pf:'Punkte',pa:'Gegnerpunkte',all:'Siege gegen alle'}[s],'Ewige Tabelle')).join(''),1)+
gs.map((g,i)=>grp(g,Object.entries(B).filter(([,e])=>e.g===g&&(PH!=='po'||e.p)).map(([id,e])=>{const dm=e.st?'start':'sum',v=rkCalc(e,rkYears(e),dm),d=rkDec(e,dm),o=rkOrd(v,e.low),t=myT>=0&&v[myT]!=null?myT:o[0],n=v[t]==null?0:rkRank(v,t,e.low,d),ys=rkYears(e);return row(`rkRang('${id}')`,e.n,[e.st?'Ø pro Start':'',ys.length<RKY().length?'nur '+rkSpan(ys):'',PH==='all'&&!e.p?'nur Regular Season':''].filter(Boolean).join(' · '),lg(t,22)+(n?rp(n,n+'.'):''))}).join(''),i)).join('')};
function rkYear(y){const e=REK().s[S.ra],c=rkPick(e);S.ry=c.includes(y)?(c.length>1?c.filter(x=>x!==y):c):[...c,y].sort();render()}
function rkMode(m){S.rm=m;render()}
function rkTeam(t){S.rx=S.rx===t?null:t;render()}
const rkSum=(e,k,ys,t)=>{const m={},ph=rkPh(e),add=l=>(l||[]).forEach(([i,v])=>{if(v)m[i]=(m[i]||0)+v});ys.forEach(y=>{if(ph!=='po')add(k==='o'?e.o[y][t].map((v,o)=>[o,v]):e.w[y][t]);if(ph!=='reg')add(k==='o'?e.po?.[y]?.[t].map((v,o)=>[o,v]):e.pw?.[y]?.[t])});return Object.entries(m).filter(x=>rkRound(x[1],1)).sort((a,b)=>b[1]-a[1]||a[0]-b[0])};
const rkIn=(id,e,ys,t)=>{const top=(k,lab,cell)=>{if(!e[k])return '';const l=rkSum(e,k,ys,t);return l.length?`<p class="eye">${lab}</p>${l.slice(0,5).map(([i,v])=>`<div class="rk-p">${cell(+i)}<b>${f(v,v%1?1:0)}</b></div>`).join('')}${l.length>5?`<p class="mut" style="margin:2px 0 0">und ${l.length-5} weitere</p>`:''}`:''};
return `<div class="rk-in" ${tc(t)}><p class="eye" style="margin-top:2px">Je Saison</p>${ys.slice().reverse().map(y=>{const ph=rkPh(e),sm=rkMd(e)==='start'?'start':'sum',sd_=rkDec(e,sm),v=rkCalc(e,[y],sm,ph),x=v[t],n=x==null?0:rkRank(v,t,e.low,sm==='start'?e.ad:e.q?sd_:e.d),pp=ph==='all'?rkCalc(e,[y],sm,'po')[t]:null,can=id in KZ||y!==YEAR,nm=((ALL.then||{})[y]||ALL.names)[t];return `<${can?`button type="button" onclick="rkGo('${y}','kz-${id}-${t}')"`:'div'} class="rk-r"><span class="rk-t"><b>${y}</b>${nm!==ALL.names[t]?`<span class="mut">als ${esc(rkName(y,t))}</span>`:''}${pp!=null?`<span class="mut">Playoffs ${rkF(e,pp,sd_)}</span>`:''}${sm==='start'&&x!=null?`<span class="mut">${f(rkCalc(e,[y],'sum',ph)[t],0)} in ${rkSt(e,y,t,ph)} Starts</span>`:''}</span><b>${rkF(e,x,sd_)}</b>${n?rp(n,n+'.'):''}${can?'<span class="chv" aria-hidden="true">›</span>':''}</${can?'button':'div'}>`}).join('')}${top('o','Gegen wen',i=>`${lg(i,22)}<span>${esc(nowName(i))}</span>`)}${top('w','Spieler',i=>`<span>${esc(REK().p[i])}</span>`)}</div>`};
V.rang=()=>{const id=S.ra,e=REK().s[id];if(!e){S.rt='rang';return V.rekord()}
const ys=rkPick(e),all=RKY(),ph=rkPh(e),md=rkMd(e),sm=md==='start'?'start':'sum',v=rkCalc(e,ys,md),d=rkDec(e,md),pv=ph==='all'?rkCalc(e,ys,md==='sum'?'sum':md,'po'):[],gap=e.pbp&&ph!=='reg'?ys.filter(y=>(REK().m||{})[y]):[],o=rkOrd(v,e.low),miss=all.filter(y=>!(y in e.y));
const one=ys.flatMap(y=>rkCalc(e,[y],sm).map((x,t)=>({x,y,t}))).filter(q=>q.x!=null),ext=s=>{const b=one.reduce((a,q)=>s*(q.x-a.x)>0?q:a),n=one.filter(q=>q.x===b.x).length;return {b,n}},best=one.length&&ext(e.low?-1:1),worst=one.length&&ext(e.low?1:-1);
const ex=(lab,{b,n},c)=>`<div class="rk-p">${lg(b.t,26)}<span><span class="mut">${lab}</span><br><b>${esc(rkName(b.y,b.t))}</b><br><span class="mut">${b.y}${n>1?`, insgesamt ${n}-mal`:''}</span></span><b class="rk-v ${c}" style="font-size:18px">${rkF(e,b.x,rkDec(e,sm))}</b></div>`;
return `<p class="eye" style="margin-top:12px">${esc(e.g)} · ${rkSpan(ys)}</p><h2>${esc(e.n)}</h2><p class="mut">${esc(e.e)} ${e.low?'Weniger ist besser.':'Mehr ist besser.'}${e.q&&!['ease','rank_opp','rank_diff'].includes(id)&&!e.root?' Über mehrere Jahre neu gerechnet, nicht als Schnitt der Jahre.':''}</p>
${e.p?phChips():'<p class="mut"><b>Diese Statistik gibt es nur für die Regular Season.</b></p>'}<div class="chips" role="group" aria-label="Jahre">${rkYears(e).map(y=>`<button type="button" class="${ys.includes(y)?'on':''}" aria-pressed="${ys.includes(y)}" onclick="rkYear('${y}')">${y}</button>`).join('')}</div>${e.q?'':`<div class="chips ph" role="group" aria-label="Rechnung">${[...(e.st?[['start','Ø pro Start']]:[]),['sum','Summe'],['avg','Ø pro Saison'],['game','Ø pro Spiel']].map(([k,l])=>`<button type="button" class="${k===md?'on':''}" aria-pressed="${k===md}" onclick="rkMode(${k==='start'?'null':`'${k}'`})">${l}</button>`).join('')}</div>`}
${e.p?`<p class="mut">${phNote()}${ph!=='reg'&&!e.q&&md==='sum'?' In den Playoffs spielt nicht jedes Team gleich oft, fairer ist dann „Ø pro Spiel“.':''}${gap.length?` Für die Playoffs ${gap.join(', ')} fehlen noch Spielzug-Daten.`:''}</p>`:''}${miss.length?`<p class="mut">Für ${miss.join(', ')} gibt es diese Zahl nicht.</p>`:''}<div class="box">${o.map(t=>{const n=rkRank(v,t,e.low,d),on=S.rx===t;return `<button type="button" class="rk-r${t===myT?' me':''}" aria-expanded="${on}" onclick="rkTeam(${t})">${rp(n,n+'.')}${lg(t,28)}<span class="rk-t"><span>${esc(nowName(t))}</span>${md==='start'?`<span class="mut">${f(rkCalc(e,ys,'sum')[t],0)} in ${ys.reduce((a,y)=>a+rkSt(e,y,t,ph),0)} Starts</span>`:''}${pv[t]!=null&&md!=='avg'?`<span class="mut">${md==='sum'&&!e.q?'davon ':''}Playoffs ${rkF(e,pv[t],d)}</span>`:''}</span><span class="rk-v">${rkF(e,v[t],d)}</span><span class="chv" aria-hidden="true">${on?'▾':'›'}</span></button>${on?rkIn(id,e,ys,t):''}`}).join('')}</div>
${one.length?`<div class="box"><h3 style="margin-top:0">Saison-Rekorde</h3>${ph!=='reg'&&(REK().o||[]).some(y=>ys.includes(y))?`<p class="mut">${REK().o.filter(y=>ys.includes(y)).join(', ')} zählt mit dem bisherigen Stand.</p>`:''}${ex('Bester Wert einer Saison',best,'g')}${ex('Schwächster Wert einer Saison',worst,'o')}</div>`:''}`};
V.rekord=()=>{const rt=S.rt||'rec';return `<h2>Rekordbuch</h2><div class="chips">${[['rec','Rekorde'],['rang','Ranglisten']].map(([k,l])=>`<button type="button" class="${rt===k?'on':''}" aria-pressed="${rt===k}" onclick="rkTab('${k}')">${l}</button>`).join('')}</div>${phChips()}<p class="mut">${phNote()}</p>${rt==='rec'?rkRecords():rkList()}<p class="mut">Alle Jahre heißt ${rkSpan(RKY())}. Die Jahre bei NFL Fantasy fehlen noch.</p>`};
/* Knopf auf der Detailseite einer Kennzahl. Die Saisonseiten zählen Woche 1 bis 14, weil danach die Awards vergeben werden. */
const rkLink=id=>{const e=REK().s[id],b=(t,on)=>`<button type="button" style="width:100%;margin:0 0 8px;text-align:left" onclick="${on}">${t} →</button>`;
return e?(e.p&&(REK().gp[YEAR]||[]).some(Boolean)?b(`<b>${YEAR} mit Playoffs</b>`,`PH='all';rkRang('${id}','${YEAR}')`):'')+b('<b>Alle Jahre</b> zusammen',`S.ry=null;rkRang('${id}')`):RKKZ[id]?b('<b>Liga-Rekord</b> aller Jahre',`rkRecord('${RKKZ[id]}')`):RKEW[id]?b('<b>Alle Jahre</b> zusammen',`rkEwig('${RKEW[id]}')`):''};
