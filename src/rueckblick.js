/* ===== Saisonrückblick: Vollbild-Story je Team und Bild zum Teilen =====
   Alles kommt aus den Daten der Seite (D, G, T, PO, ALL.h2h), nichts ist fest eingetragen. Award-Namen über nick() (NICK).
   Champion, Platzierung und Goldene Flöte erscheinen erst, wenn Sleeper das Spiel als entschieden meldet (g.w in PO). */
const RBON=G[0].length>=14;
const rbSum=a=>a.reduce((s,x)=>s+x,0),rbTop=(l,fn)=>l.slice().sort((a,b)=>fn(b)-fn(a))[0];
const rbShort=t=>D.then?D.then[t]:N[t];
const RBF=[];
/* alle Fakten eines Teams aus der Regular Season */
const rbFacts=t=>RBF[t]=RBF[t]||(()=>{const x=T[t],n=G[t].length,gs=G[t].map((g,w)=>({w,o:g.op.t,p:g.me.pts,q:g.op.pts,d:g.me.pts-g.op.pts,best:bestLineup(g.me,w),g:g.me}));
const win=gs.filter(g=>g.d>0),los=gs.filter(g=>g.d<0),tot={},st={};
gs.forEach(g=>g.g.s.forEach(i=>{if(!P[i])return;tot[i]=(tot[i]||0)+P[i].w[g.w];(st[i]=st[i]||[]).push([g.w,P[i].w[g.w]])}));
const top=Object.keys(tot).sort((a,b)=>tot[b]-tot[a]),m=top[0],bench=rbTop(gs.flatMap(g=>g.g.b.filter(i=>P[i]).map(i=>({i,w:g.w,v:P[i].w[g.w],g}))),y=>y.v);
/* schwächster Starter auf derselben Position in der Woche der Bank-Bestleistung */
if(bench)bench.st=rbTop(bench.g.g.s.filter(i=>P[i]&&P[i].p===P[bench.i].p),i=>-P[i].w[bench.w]);
const v=gs.map(g=>g.p),avg=x.pf/n,aw=D.awards.filter(a=>a.team===t).sort((a,b)=>FAV.includes(b.title)-FAV.includes(a.title));
return{t,x,n,gs,win,los,best:rbTop(win,g=>g.p),bit:rbTop(los,g=>g.p),mvp:m&&{i:m,v:tot[m],n:st[m].length,share:tot[m]/x.pf*100,top:rbTop(st[m],y=>y[1])},top3:top.slice(0,3).map(i=>[i,tot[i]]),bench,
left:rbSum(gs.map(g=>g.best-g.p)),avoid:los.filter(g=>g.best>g.q).length,exp:x.all/9,luck:x.W-x.all/9,sd:Math.sqrt(rbSum(v.map(y=>(y-avg)**2))/n),lo:Math.min(...v),hi:Math.max(...v),
close:los.filter(g=>g.d>-10).length,late:gs.slice(-5).filter(g=>g.d>0).length,early:gs.slice(0,5).filter(g=>g.d>0).length,el:aw.filter(a=>!a.bad),tr:aw.filter(a=>a.bad)}})();
/* Stand in den Playoffs: k = champ, second, third, fourth, fifth, sixth, flute, saved (Flöte entkommen), alive, out, flutelive, none */
const rbPO=t=>{const mine=PO.filter(g=>g.a===t||g.b===t).sort((a,b)=>a.wk[0]-b.wk[0]);if(!mine.length)return{k:'none',mine};
const up=mine.some(g=>g.k==='w'),end=mine.find(g=>g.p&&g.w!=null),open=mine.find(g=>g.w==null);let k;
if(end)k=up?{1:['champ','second'],3:['third','fourth'],5:['fifth','sixth']}[end.p][end.w===t?0:1]:end.p===1&&end.w!==t?'flute':'saved';
else if(!up)k='flutelive';else k=mine.some(g=>g.w!=null&&g.w!==t)?'out':mine.some(g=>g.w==null&&g.pa!=null&&g.pb!=null&&(g.a===t?g.pa<g.pb:g.pb<g.pa))?'behind':'alive';
return{k,mine,open}};
const RBPO={champ:['Champion','Der Ring sitzt. Ab jetzt darfst du ein Jahr lang unerträglich sein.'],second:['Finale verloren','Zweiter Platz. Also bester aller Verlierer.'],third:['Platz 3','Podium. Der Pokal stand direkt nebenan.'],fourth:['Platz 4','Knapp am Treppchen vorbei. Von da aus sieht man es aber gut.'],fifth:['Platz 5','Früh raus und trotzdem mit einem Sieg nach Hause.'],sixth:['Platz 6','Dabei sein ist alles. Sagt man so, wenn sonst nichts bleibt.'],
flute:['Goldene Flöte','Letzter. Das Instrument gehört jetzt dir. Üben kannst du bis September.'],saved:['Flöte entkommen','Keine Playoffs, aber auch keine Flöte. Das kleinste Glück der Liga.'],alive:['Noch im Rennen','Der Ring ist noch zu haben. Diese Seite schreibt sich nach dem Finale selbst fertig.'],behind:['Sieht nicht gut aus','Nach Punkten liegst du hinten. Offiziell wird es, sobald Sleeper das Spiel abschließt.'],out:['Titel futsch','Der Ring geht woanders hin. Um die Ehre geht es noch.'],flutelive:['Flöten-Bowl','Für dich geht es nur noch um eins: bloß nicht Letzter werden.'],none:['Playoffs','Noch keine Playoff-Daten. Kommt.']};
/* Schlusssatz: jedes Team bekommt den Satz zu dem Wert, mit dem es am stärksten aus der Liga heraussticht, jeder Satz nur einmal.
   [Wert, Satz, nur wenn das Team darin wirklich die Nummer 1 ist] */
const RBEND=[
[f=>f.luck,f=>`${fw(f.x.W)} geholt, verdient waren eher ${fz(f.exp)}. Glück ist auch ein Skill.`,f=>f.luck>=1],
[f=>-f.luck,f=>`${fw(f.x.W)} geholt, verdient waren eher ${fz(f.exp)}. Der Spielplan schuldet dir ein Bier.`,f=>f.luck<=-1],
[f=>f.left,f=>`${f_(f.left)} Punkte auf der Bank gelassen. Deine Bank braucht ein eigenes Team.`],
[f=>-f.left,f=>f.x.rank<=6?'Kaum jemand stellt so sauber auf. Aufstellen kannst du, angeben jetzt auch.':'Kaum jemand stellt so sauber auf. Leider muss der Kader dann auch punkten.'],
[f=>f.avoid,f=>`${f.avoid} Niederlagen hätte die richtige Aufstellung verhindert. Aber klar, es lag am Schiri.`,f=>f.avoid>1],
[f=>f.mvp.share,f=>`${f_(f.mvp.share)} % deiner Punkte kamen von ${P[f.mvp.i].n}. Schick Blumen.`],
[f=>f.sd,f=>`Von ${f_(f.lo)} bis ${f_(f.hi)} Punkte war alles dabei. Das ist kein Team, das ist eine Achterbahn.`],
[f=>-f.sd,()=>'Verlässlich wie der Tatort am Sonntag. Und ungefähr so aufregend.'],
[f=>f.tr.length,f=>`${f.tr.length} Trash-Awards. Andere sammeln Briefmarken.`,f=>f.tr.length>2],
[f=>f.el.length,f=>`${f.el.length} Elite-Awards. Räum schon mal ein Regal frei.`,f=>f.el.length>2],
[f=>f.close,f=>`${f.close} Niederlagen mit weniger als 10 Punkten Abstand. Das ist kein Pech mehr, das ist ein Hobby.`,f=>f.close>1],
[f=>f.x.pf,()=>rbDone()?'Die meisten Punkte der Liga. Ein Ring ist da leider nicht automatisch dabei.':'Die meisten Punkte der Liga. Jetzt bloß nicht im letzten Moment stolpern.',f=>rbFirst(f,g=>g.x.pf)],
[f=>-f.x.pf,()=>'Die wenigsten Punkte der Liga. Immerhin hast du niemandem falsche Hoffnungen gemacht.',f=>rbFirst(f,g=>-g.x.pf)],
[f=>f.x.pa,()=>'Gegen niemanden wurde mehr gepunktet. Alle freuen sich, wenn du im Spielplan stehst.',f=>rbFirst(f,g=>g.x.pa)],
[f=>-f.x.pa,()=>'Gegen niemanden wurde weniger gepunktet. Gute Defense oder gutes Karma, wir fragen nicht nach.',f=>rbFirst(f,g=>-g.x.pa)],
[f=>f.late-f.early,f=>`${f.late} der letzten 5 Spiele gewonnen, am Anfang nur ${f.early} von 5. Stell den Wecker nächstes Jahr früher.`,f=>f.late-f.early>1],
[f=>f.early-f.late,f=>`${f.early} der ersten 5 Spiele gewonnen, am Ende nur noch ${f.late} von 5. Winterschlaf ist auch ein Plan.`,f=>f.early-f.late>1]];
const f_=v=>f(v,0),fz=v=>f(v,1),fw=n=>n===1?'1 Sieg':n+' Siege',rbDone=()=>{const g=poFinal(PO,'w');return !!g&&g.w!=null},rbFirst=(a,fn)=>N.every((_,o)=>fn(rbFacts(o))<=fn(a));
let RBL=null;
const rbLines=()=>{if(RBL)return RBL;const F=N.map((_,t)=>rbFacts(t)),all=[];
RBEND.forEach(([val,say,ok],k)=>{const v=F.map(val),m=rbSum(v)/v.length,sd=Math.sqrt(rbSum(v.map(x=>(x-m)**2))/v.length)||1;F.forEach((x,t)=>{if(!ok||ok(x))all.push({t,k,z:(v[t]-m)/sd,say})})});
all.sort((a,b)=>b.z-a.z||a.k-b.k||a.t-b.t);const out=[],used=new Set();
all.forEach(x=>{if(out[x.t]||used.has(x.k)||x.z<=0)return;used.add(x.k);out[x.t]=x.say(F[x.t])});
return RBL=N.map((_,t)=>out[t]||'Nicht aufgefallen, nicht abgestürzt. Das perfekte Alibi.')};
const rbEnd=t=>({champ:'Champion. Genieß es, nächstes Jahr jagen dich neun Leute.',second:'Ein Spiel zu wenig gewonnen. Leider war es das Finale.',flute:'Die Goldene Flöte ist deine. Spiel uns was Trauriges.'})[rbPO(t).k]||rbLines()[t];

const rbDuel=(a,b,pa,pb)=>`<div class="rb-duel">${[[a,pa,pb],[b,pb,pa]].map(([t,x,y])=>`${lg(t,34)}<span>${esc(N[t])}</span><b class="n ${x>y?'g':'o'}">${f(x,2)}</b>`).join('')}</div>`;
/* die Seiten der Story: [Hintergrundwort, Klasse, Inhalt] */
const rbPages=t=>{const F=rbFacts(t),x=F.x,po=rbPO(t),c=info(t,'coach'),out=[],add=(g,h,cls='')=>out.push([g,cls,h]);
add(YEAR.slice(2),`<img class="rb-logo" src="${D.logos[t]}" alt=""><p class="eye">Saisonrückblick ${YEAR}</p><h2>${esc(rbShort(t))}</h2><p class="rb-say">${c?`Coach ${esc(c)}, `:''}${c?'das':'Das'} war deine Saison. Alles belegt, nichts beschönigt.</p>`);
const mx=F.hi,lk=F.luck;
add(x.W+'–'+x.L,`<p class="eye">${F.n} Wochen Regular Season</p><p class="rb-big">${x.W}–${x.L}<small>Platz ${x.rank}</small></p><div class="rb-bars" role="img" aria-label="Punkte je Woche: ${F.gs.map(g=>`Woche ${g.w+1} ${f(g.p,0)}`).join(', ')}">${F.gs.map(g=>`<i class="${g.d>0?'':'l'}" style="height:${Math.max(6,g.p/mx*100)}%"></i>`).join('')}</div><p class="rb-leg"><span>W1</span><span><b class="g">■</b> Sieg <b class="o">■</b> Niederlage</span><span>W${F.n}</span></p><p>${f(x.pf,0)} Punkte. Nach Leistung wären ${f(F.exp,1)} Siege fair gewesen.</p><p class="rb-say">${lk>=1?'Fortuna hat bei dir ein Zimmer.':lk<=-1?'Du wurdest beklaut. Vom Spielplan.':'Du hast also ziemlich genau bekommen, was du verdienst.'}</p>`,'alt');
if(F.best){const g=F.best,s=g.g.s.filter(i=>P[i]).sort((a,b)=>P[b].w[g.w]-P[a].w[g.w]).slice(0,3),r=1+N.filter((_,o)=>G[o][g.w].me.pts>g.p).length;
add('W'+(g.w+1),`<p class="eye">Dein bestes Spiel · Woche ${g.w+1}</p><p class="rb-big">${f(g.p,1)}</p>${rbDuel(t,g.o,g.p,g.q)}<div class="rb-list">${s.map(i=>`<div><span>${esc(P[i].n)}</span><b>${f(P[i].w[g.w],1)}</b></div>`).join('')}</div><p class="rb-say">${g.d>50?`${f(g.d,0)} Punkte Vorsprung. Das war kein Spiel, das war eine Ansage.`:g.d<10?`Und trotzdem nur ${f(g.d,1)} Punkte Vorsprung. Herzrasen inklusive.`:r===1?'Niemand hat in dieser Woche mehr geholt. Screenshot, einrahmen, aufhängen.':'So hätte es jede Woche laufen dürfen.'}</p>`)}
if(F.bit){const g=F.bit,b=N.filter((_,o)=>o!==t&&G[o][g.w].me.pts<g.p).length;
add('Aua',`<p class="eye">Deine bitterste Niederlage · Woche ${g.w+1}</p><p class="rb-big">${f(g.p,1)}</p>${rbDuel(t,g.o,g.p,g.q)}<p>${b===8?'Acht Teams hättest du in dieser Woche geschlagen. Gespielt hast du gegen das neunte.':b>=5?`Gegen ${b} andere Teams hätte das in dieser Woche gereicht.`:`Deine höchste Punktzahl ohne Sieg.`}</p><p class="rb-say">${g.best>g.q?`Mit deiner besten Aufstellung wären es ${f(g.best,1)} gewesen. Also Sieg. Nur mal so.`:-g.d<5?`Gefehlt haben ${f(-g.d,2)} Punkte. Einatmen. Ausatmen.`:'Selbst die perfekte Aufstellung hätte nichts geändert. Manchmal ist es einfach so.'}</p>`,'alt')}
if(F.mvp){const m=F.mvp,p=P[m.i];
add('MVP',`<p class="eye">Dein wichtigster Spieler</p><h2>${esc(p.n)}</h2><p class="rb-big">${f(m.v,0)}<small>Punkte</small></p><p>${POS[p.p]||p.p}, ${m.n} ${m.n===1?'Start':'Starts'} für dich. Bestes Spiel: ${f(m.top[1],1)} Punkte in Woche ${m.top[0]+1}.</p><div class="rb-list">${F.top3.slice(1).map(([i,v],k)=>`<div><span>${k+2}. ${esc(P[i].n)}</span><b>${f(v,0)}</b></div>`).join('')}</div><p class="rb-say">${m.share>=18?`${f(m.share,0)} % aller Punkte. Da hing die ganze Saison dran.`:`${f(m.share,0)} % deiner Punkte. Ein Dankeschön wäre angebracht.`}</p>`)}
if(F.bench&&F.bench.v>0){const b=F.bench,s=b.st&&P[b.st].w[b.w]<b.v?b.st:null;
add('Bank',`<p class="eye">Auf der Bank vergessen · Woche ${b.w+1}</p><h2>${esc(P[b.i].n)}</h2><p class="rb-big">${f(b.v,1)}<small>Punkte</small></p><p>${s?`Gestartet ist ${esc(P[s].n)}: ${f(P[s].w[b.w],1)} Punkte.`:'Die Startelf hat auf der Position trotzdem noch mehr geholt.'}</p><p class="rb-say">Über die Saison blieben ${f(F.left,0)} Punkte liegen, die mit der besten Aufstellung drin waren. ${F.avoid?`Das hat dich ${F.avoid===1?'einen Sieg':F.avoid+' Siege'} gekostet.`:'Gekostet hat es dich keinen einzigen Sieg.'}</p>`,'alt')}
const k=kry(t),l=fav(t);
if(k||l)add('Kryp',`<p class="eye">Alle Duelle seit ${kryYears()}</p><h2>Dein Kryptonit</h2>${(k||[]).slice(0,2).map(o=>`<div class="rb-duel">${lg(o.o,34)}<span>${esc(nowName(o.o))}</span><b class="n o">${o.w}–${o.l}</b></div>`).join('')}<p class="rb-say">${!k?'Hast du nicht. Verdächtig.':k[0].w===0?'Noch nie gewonnen. Vielleicht einfach mal krankmelden.':k[0].l-k[0].w>=2?'Wenn dieser Name im Spielplan steht, darfst du kurz seufzen.':'Tut weh, ist aber noch zu drehen.'}</p>${l?`<p class="eye" style="margin-top:20px">Dein Lieblingsgegner</p>${l.slice(0,2).map(o=>`<div class="rb-duel">${lg(o.o,34)}<span>${esc(nowName(o.o))}</span><b class="n g">${o.w}–${o.l}</b></div>`).join('')}`:''}`);
const card=a=>`<div class="rb-aw ${a.bad?'bad':''}"><b class="${a.bad?'o':'g'}">${esc(nick(a.title))}</b><span>${esc(a.why)}</span></div>`,e2=F.el.slice(0,2),t2=F.tr.slice(0,2),more=F.el.length+F.tr.length-e2.length-t2.length;
add(String(F.el.length+F.tr.length),`<p class="eye">Deine Awards</p><h2><span class="g">${F.el.length}× Elite</span> <br><span class="o">${F.tr.length}× Trash</span></h2>${e2.map(card).join('')}${t2.map(card).join('')}<p class="rb-say">${more?`Und ${more===1?'noch einer':more+' weitere'}. `:''}${!F.el.length?'Kein einziger Elite-Award. Muss man auch erst mal schaffen.':!F.tr.length?'Kein einziger Trash-Award. Langweilig, aber beeindruckend.':F.tr.length>F.el.length?'Die Vitrine riecht ein bisschen.':F.tr.length===F.el.length?'Ausgeglichen. Genie und Wahnsinn halt.':'Die Vitrine kann sich sehen lassen.'}</p>`,'alt');
if(po.k!=='none'){const [h,s]=RBPO[po.k],nm=g=>g.a===t?[g.a,g.b,g.pa,g.pb]:[g.b,g.a,g.pb,g.pa];
add(po.k==='champ'?'Ring':'Win',`<p class="eye">Playoffs ${YEAR}</p><h2>${h}</h2>${po.mine.map(g=>{const [a,b,pa,pb]=nm(g);return `<p class="eye" style="margin:0 0 4px;color:#C5D2D9">${poName(g)} · Woche ${g.wk.join(' + ')}${g.w!=null?'':g.lead!=null?' · vorläufig':' · offen'}</p>`+(b==null?(g.pend!=null?`<div class="rb-duel">${lg(g.pend,34)}<span>vermutlich vs. ${esc(N[g.pend])}</span><b class="n">?</b></div>`:`<p>Gegner steht noch nicht fest.</p>`):`<div class="rb-duel">${lg(b,34)}<span>vs. ${esc(N[b])}</span><b class="n ${g.w==null?'':g.w===t?'g':'o'}">${pa==null||pb==null?'?':`${f(pa,1)} : ${f(pb,1)}`}</b></div>`)}).join('')}<p class="rb-say">${s}</p>`,po.k==='champ'?'gold':'')}
add('Ende',`<p class="eye">Das letzte Wort zur Saison ${YEAR}</p><h2 class="rb-end">${esc(rbEnd(t))}</h2><p>${rbLive()?'Vorläufig. Die Playoffs laufen noch.':'Mehr gibt es dazu nicht zu sagen.'}</p>`,po.k==='champ'?'gold':'alt');
add('',`<p class="eye" style="text-align:center">Für den Liga-Chat</p><img class="rb-img" alt="Rückblick ${YEAR} für ${esc(N[t])}: ${x.W}–${x.L}, Platz ${x.rank}. ${esc(rbEnd(t))}"><div class="rb-act"><button type="button" class="on" id="rbshare" disabled>Bild wird gemalt …</button><button type="button" onclick="rbClose();go('rueck')">Rückblick eines anderen Teams</button></div>`,'gold');
return out};

/* Bild zum Teilen: 1080 × 1350 (4:5, füllt im WhatsApp-Chat die Breite) */
async function rbImage(t){const F=rbFacts(t),x=F.x,po=rbPO(t),W=1080,H=1350,cv=document.createElement('canvas');cv.width=W;cv.height=H;const c=cv.getContext('2d');
const load=s=>new Promise(r=>{const i=new Image();i.onload=()=>r(i);i.onerror=()=>r(null);i.src=s});
const [logo,liga]=await Promise.all([load(D.logos[t]),load(D.logos[10]),...['800 40px Bricolage','400 30px Bricolage','700 30px Bricolage'].map(z=>document.fonts.load(z,'Aä–9'))]);
const A=s=>`800 ${s}px Bricolage, sans-serif`,I=(s,b=400)=>`${b} ${s}px Bricolage, sans-serif`;
const txt=(s,X,Y,font,col,al='left')=>{c.font=font;c.fillStyle=col;c.textAlign=al;c.fillText(s,X,Y)};
const fit=(s,X,Y,max,size,mk,col,al)=>{c.font=mk(size);while(size>18&&c.measureText(s).width>max)c.font=mk(--size);txt(s,X,Y,mk(size),col,al);return size};
const wrap=(s,max,font)=>{c.font=font;const o=[];let l='';for(const w of s.split(' ')){const n=l?l+' '+w:w;if(l&&c.measureText(n).width>max){o.push(l);l=w}else l=n}o.push(l);return o};
const box=(X,Y,w,h,r,col,line)=>{c.beginPath();c.roundRect(X,Y,w,h,r);c.fillStyle=col;c.fill();if(line){c.strokeStyle=line;c.lineWidth=2;c.stroke()}};
const FG='#F2F0E4',MU='#C5D2D9',GO='#E3BC63',GR='#39ff88',OR='#ff7a1a';
c.fillStyle='#04263A';c.fillRect(0,0,W,H);let g=c.createLinearGradient(0,0,W*.8,H*.75);g.addColorStop(0,TC[t]);g.addColorStop(1,TC[t]+'00');c.globalAlpha=.72;c.fillStyle=g;c.fillRect(0,0,W,H);c.globalAlpha=1;
g=c.createLinearGradient(0,H*.6,0,H);g.addColorStop(0,'#02182400');g.addColorStop(1,'#021824');c.fillStyle=g;c.fillRect(0,0,W,H);
c.font=A(470);c.textAlign='right';c.strokeStyle='#ffffff1c';c.lineWidth=4;c.strokeText(YEAR.slice(2),W+14,410);
/* Kopf */
if(logo){c.save();c.shadowColor='#000a';c.shadowBlur=30;c.shadowOffsetY=12;c.drawImage(logo,60,64,240,240);c.restore()}
const co=info(t,'coach');fit(`SAISONRÜCKBLICK ${YEAR}${co?' · COACH '+co.toUpperCase():''}`,336,104,W-396,28,z=>I(z,700),GO);
const nmL=(()=>{const s=rbShort(t).toUpperCase();for(let z=92;z>50;z-=4){const l=wrap(s,W-336-60,A(z));if(l.length<=2&&l.every(q=>c.measureText(q).width<=W-396))return[l,z]}return[[s],50]})();
nmL[0].forEach((l,i)=>fit(l,336,(nmL[0].length>1?202:226)+i*nmL[1]*1.12,W-396,nmL[1],A,FG));
/* Zahlen */
const stamp={champ:'CHAMPION',second:'PLATZ 2',third:'PLATZ 3',fourth:'PLATZ 4',fifth:'PLATZ 5',sixth:'PLATZ 6',flute:'GOLDENE FLÖTE',saved:'FLÖTE ENTKOMMEN',alive:'PLAYOFFS LAUFEN',behind:'PLAYOFFS LAUFEN',out:'PLAYOFFS LAUFEN',flutelive:'FLÖTEN-BOWL LÄUFT'}[po.k];
[[`${x.W}–${x.L}`,'Bilanz'],[x.rank+'.','Platz Regular Season'],[f(x.pf,0),'Punkte']].forEach(([v,l],i)=>{const X=60+i*325;box(X,346,310,150,26,'#021824a6','#ffffff26');fit(v,X+155,428,280,72,A,FG,'center');txt(l,X+155,472,I(25),MU,'center')});
/* Wochen als Balken, nur die Balken selbst tragen Grün/Orange */
F.gs.forEach((q,i)=>{const w=960/F.n,h=Math.max(8,q.p/F.hi*120);c.beginPath();c.roundRect(60+i*w+4,650-h,w-8,h,[8,8,2,2]);c.fillStyle=q.d>0?GR:OR;c.fill()});
txt('Woche 1',60,686,I(23),MU);txt('grün = Sieg, orange = Niederlage',W/2,686,I(23),MU,'center');txt('Woche '+F.n,W-60,686,I(23),MU,'right');
/* Höhepunkte */
const k=kry(t),rows=[F.best&&['Bestes Spiel',`${f(F.best.p,2)} : ${f(F.best.q,2)}`,`W${F.best.w+1} vs. ${N[F.best.o]}`,GR],F.bit&&['Bitterste Niederlage',`${f(F.bit.p,2)} : ${f(F.bit.q,2)}`,`W${F.bit.w+1} vs. ${N[F.bit.o]}`,OR],F.mvp&&['Wichtigster Spieler',P[F.mvp.i].n,`${f(F.mvp.v,0)} Punkte in ${F.mvp.n} Starts`,FG],k&&['Kryptonit',nowName(k[0].o),`${k[0].w}–${k[0].l} seit ${kryYears()}`,FG]].filter(Boolean);
rows.forEach(([l,v,s,col],i)=>{const X=60+(i%2)*488,Y=716+(i>>1)*156;box(X,Y,472,142,24,'#021824a6','#ffffff26');txt(l,X+26,Y+38,I(24,700),GO);fit(v,X+26,Y+86,420,44,A,col);fit(s,X+26,Y+122,420,25,I,MU)});
/* je ein Award */
[[F.el[0],'Elite',GR,F.el.length],[F.tr[0],'Trash',OR,F.tr.length]].forEach(([a,l,col,n],i)=>{const X=60+i*488;c.fillStyle=col;c.fillRect(X,1040,6,70);txt(`${n}× ${l}`,X+24,1062,I(24,700),col);fit(a?nick(a.title):'Keiner. Auch eine Leistung.',X+24,1104,440,36,a?A:I,FG)});
/* Schlusssatz */
let z=46,ls;do{ls=wrap(rbEnd(t),960,A(z))}while(ls.length>2&&(z-=2)>30);const y0=ls.length>1?1184:1206;ls.forEach((l,i)=>txt(l,60,y0+i*z*1.25,A(z),GO));
if(liga){c.save();c.beginPath();c.roundRect(60,1272,52,52,12);c.clip();c.drawImage(liga,60,1272,52,52);c.restore()}txt('Fantasy Football · Premier League',128,1307,I(25),MU);
if(stamp){c.font=I(24,700);const w=c.measureText(stamp).width+44;box(W-60-w,1274,w,48,24,po.k==='champ'?GO:'#ffffff1f');txt(stamp,W-60-w/2,1307,I(24,700),po.k==='champ'?'#04263A':FG,'center')}
return new Promise((r,no)=>cv.toBlob(b=>b?r(b):no(new Error('Bild')),'image/png'))}

let RB=null;
function rbOpen(t){rbClose();closeSheet();const d=document.createElement('div');d.id='rb';d.setAttribute('role','dialog');d.setAttribute('aria-modal','true');d.setAttribute('aria-label',`Saisonrückblick ${YEAR}: ${N[t]}`);document.body.append(d);document.body.style.overflow='hidden';
RB={t,i:0,p:rbPages(t),from:document.activeElement,url:null};rbHide(true);rbShow();
let x0=null;d.addEventListener('touchstart',e=>{x0=e.touches.length===1?[e.touches[0].clientX,e.touches[0].clientY]:null},{passive:true});
d.addEventListener('touchend',e=>{if(!x0)return;const q=e.changedTouches[0],dx=q.clientX-x0[0],dy=q.clientY-x0[1];x0=null;if(Math.abs(dx)>50&&Math.abs(dx)>Math.abs(dy)*1.5){RB.sw=Date.now();rbGo(dx<0?1:-1)}},{passive:true});
d.addEventListener('click',e=>{if(!RB||e.target.closest('button,.rb-img')||RB.sw&&Date.now()-RB.sw<400)return;const b=e.target.closest('.rb-b');if(!b)return;const r=b.getBoundingClientRect();rbGo(e.clientX-r.left<r.width*.3?-1:1)})}
const rbHide=on=>['#app','#nav','#fab','#back'].forEach(s=>{const e=$(s);if(e)e.inert=on});
function rbClose(){if(!RB)return;const {url,from}=RB;RB=null;$('#rb')?.remove();document.body.style.overflow='';rbHide(false);if(url)URL.revokeObjectURL(url);if(from&&from.isConnected)from.focus({preventScroll:true})}
function rbGo(n){if(!RB)return;const i=RB.i+n;if(i<0||i>=RB.p.length)return;RB.i=i;rbShow()}
function rbShow(){const {t,i,p}=RB,[gh,cls,h]=p[i],last=i===p.length-1;
$('#rb').innerHTML=`<div class="rb-s ${cls}" ${tc(t)} tabindex="-1"><div class="rb-prog" aria-hidden="true">${p.map((_,k)=>`<i class="${k<=i?'on':''}"></i>`).join('')}</div><div class="rb-top">${lg(t,30)}<span>${esc(N[t])}</span><button type="button" aria-label="Rückblick schließen" onclick="rbClose()">✕</button></div>${last?'':`<div class="rb-ghost" aria-hidden="true">${gh}</div>`}<div class="rb-b"><div class="rb-in">${h}</div></div><div class="rb-nav"><button type="button" aria-label="Zurück" onclick="rbGo(-1)"${i?'':' disabled'}>←</button><span>${i?`${i+1} von ${p.length}`:'Tippen zum Weiterblättern'}</span><button type="button" aria-label="Weiter" onclick="rbGo(1)"${last?' disabled':''}>→</button></div></div>`;
$('.rb-s').focus({preventScroll:true});if(last)rbPaint()}
async function rbPaint(){const me_=RB;try{if(!me_.blob)me_.blob=await rbImage(me_.t)}catch(e){const b=$('#rbshare');if(RB===me_&&b)b.textContent='Das Bild hat nicht geklappt';return}
if(RB!==me_||!$('.rb-img'))return;me_.url=me_.url||URL.createObjectURL(me_.blob);$('.rb-img').src=me_.url;
const file=new File([me_.blob],`rueckblick-${YEAR}-${rbShort(me_.t).toLowerCase().replace(/[^a-z0-9]+/g,'-')}.png`,{type:'image/png'}),can=!!(navigator.canShare&&navigator.canShare({files:[file]})),b=$('#rbshare');
b.disabled=false;b.textContent=can?'Im Liga-Chat teilen':'Bild speichern';
b.onclick=async()=>{if(can)try{await navigator.share({files:[file]});return}catch(e){if(e.name==='AbortError')return}const a=document.createElement('a');a.href=me_.url;a.download=file.name;a.click()}}
document.addEventListener('keydown',e=>{if(!RB)return;if(e.key==='Escape')rbClose();else if(e.key==='ArrowRight'&&!e.metaKey&&!e.altKey)rbGo(1);else if(e.key==='ArrowLeft'&&!e.metaKey&&!e.altKey)rbGo(-1)});
/* Einstiege: Start, Teamseite und Mehr */
const rbLive=()=>!!PO.length&&!rbDone();
const rbCard=t=>!RBON?'':t<0?`<button type="button" class="rb-card" style="--t:#D2A346" data-go="rueck"><span><b>Rückblick ${YEAR}</b><span class="mut">Zu jedem Team eine Story zum Durchtippen</span></span><span aria-hidden="true" style="flex:none;color:var(--cy)">›</span></button>`:`<button type="button" class="rb-card" ${tc(t)} onclick="rbOpen(${t})">${lg(t,44)}<span><b>${t===myT?'Dein Rückblick':'Rückblick'} ${YEAR}</b><span class="mut">${t===myT?'Deine':'Die'} Saison zum Durchtippen, mit Bild für den Chat</span></span><span aria-hidden="true" style="flex:none;color:var(--cy)">›</span></button>`;
V.rueck=()=>RBON?`<h2>Rückblick ${YEAR}</h2><p class="mut">Team antippen, Story ansehen, Bild in den Liga-Chat werfen.${rbLive()?' Die Playoffs laufen noch, das Ende trägt sich nach dem Finale von selbst ein.':''}</p><div class="grid pick">${order(T).map(x=>`<button type="button" class="tb${x.t===myT?' cur':''}" onclick="rbOpen(${x.t})" ${tc(x.t)}><img src="${D.logos[x.t]}" alt=""><b>${esc(rbShort(x.t))}</b><span class="mut">${esc(info(x.t,'coach'))}</span></button>`).join('')}</div>`:`<h2>Rückblick ${YEAR}</h2><p class="mut">Kommt, sobald die Regular Season durch ist.</p>`;
