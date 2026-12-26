/* Historie: Ewige Tabelle, Kryptonit und die Bilanz eines Teams gegen alle neun anderen (V.bilanz).
   Dazu die Sprünge zwischen Seiten und Jahren: Zurück führt immer genau dahin, wo man war. */

/* ---------- Ewige Tabelle über frei wählbare Jahre ---------- */
/* eM = Sortierung je Ansicht: Summe oder Schnitt. Nur Playoffs: Voreinstellung Schnitt, weil dort nicht alle gleich oft spielen. */
let eY=Object.keys(ALL.years).sort(),eS='w',eM={};
const EW=[['w','Siege'],['pf','Punkte'],['pa','Gegnerpunkte'],['all','Gegen alle']];
const ewM=()=>eM[PH]||(PH==='po'?'avg':'sum');
function ewigY(y){eY=eY.includes(y)?(eY.length>1?eY.filter(x=>x!==y):eY):[...eY,y].sort();render()}
function ewigS(k){eS=k;render()}
function ewigM(m){eM={...eM,[PH]:m};render()}
/* Summen eines Teams in einer Phase: g = Spiele, vs = Vergleiche bei „Gegen alle“ (Regular Season 9 je Woche, Playoffs nur gegen Teams, die in der Woche auch gespielt haben) */
const ewSum=(t,ph)=>{const s={t,w:0,l:0,pf:0,pa:0,all:0,vs:0};eY.forEach(y=>{const r=ALL.years[y][t];
if(ph!=='po'){s.w+=r.w;s.l+=r.l;s.pf+=r.pf;s.pa+=r.pa;s.all+=r.all;s.vs+=(r.w+r.l)*(ALL.names.length-1)}
if(ph!=='reg'){s.w+=r.pw;s.l+=r.pl;s.pf+=r.ppf;s.pa+=r.ppa;s.all+=r.pall;s.vs+=r.pvs}});s.g=s.w+s.l;return s};
const ewAvg=(x,k)=>!x.g?null:k==='w'?x.w/x.g*100:k==='all'?x.all/x.vs*100:x[k]/x.g;
const ewig=()=>{const years=Object.keys(ALL.years).sort(),m=ewM(),pts=eS==='pf'||eS==='pa',low=eS==='pa'?1:-1,key=x=>m==='avg'?ewAvg(x,eS):x[eS];
const l=ALL.names.map((_,t)=>ewSum(t,PH)).sort((a,b)=>(b.g>0)-(a.g>0)||(a.g?low*(key(a)-key(b)):0)||b.pf-a.pf||a.t-b.t);
const sum=(x,k)=>k==='w'?`${x.w}–${x.l}`:k==='all'?`${x.all}–${x.vs-x.all}`:f(x[k]),avg=(x,k)=>k==='pf'||k==='pa'?`Ø ${f(ewAvg(x,k))}`:`${f(ewAvg(x,k),0)} %`;
const SN=pts?{sum:'Summe',avg:'Ø pro Spiel'}:{sum:'Siegen',avg:'Quote'};
const NM={w:'Siege',pf:'Eigene Punkte',pa:'Gegnerpunkte',all:'Gegen alle'},C=k=>k==='pf'?'c-own':k==='pa'?'c-opp':'';
const row=(k,x,lab,c)=>`<div class="${c}"><span>${lab}</span><b>${sum(x,k)}</b><span>${avg(x,k)}</span></div>`;
const val=x=>{if(!x.g)return '<span class="mut">Keine<br>Spiele</span>';const big=m==='avg'?avg(x,eS):sum(x,eS),sm=m==='avg'?sum(x,eS):avg(x,eS);
return `<small class="${C(eS)}">${NM[eS]}</small><b class="${C(eS)}">${big}</b><span>${sm}${pts?(m==='avg'?' gesamt':' pro Spiel'):m==='avg'?'':' Quote'}</span>`};
const foot=x=>{if(!x.g)return '';const p=PH==='all'?ewSum(x.t,'po'):null,o=eS==='pf'?'pa':'pf',h=(pts?row(o,x,NM[o],C(o)):eS==='w'?`<div class="ew-2"><span class="c-own">Punkte <b>${f(x.pf,0)}</b></span><span class="c-opp">Gegner <b>${f(x.pa,0)}</b></span></div>`:'')+(p?p.g?row(eS,p,`davon Playoffs <span class="mut">(${p.g} ${p.g===1?'Spiel':'Spiele'})</span>`,pts?C(eS):''):'<div><span class="mut">Keine Playoff-Spiele</span></div>':'');return h?`<div class="ew-f">${h}</div>`:''};
return `<div class="ew-c">${phChips()}<div class="chips" role="group" aria-label="Jahre">${years.map(y=>`<button type="button" class="${eY.includes(y)?'on':''}" aria-pressed="${eY.includes(y)}" onclick="ewigY('${y}')">${y}</button>`).join('')}</div><div class="chips">${EW.map(([k,n])=>`<button type="button" class="${eS===k?'on':''}" aria-pressed="${eS===k}" onclick="ewigS('${k}')">${n}</button>`).join('')}</div></div>
<p class="mut">${phNote()}${eS==='all'?' „Gegen alle“ vergleicht deine Punkte jede Woche mit allen, die auch gespielt haben. In den Playoffs sind das je nach Woche weniger Teams, fair ist dort die Quote.':PH==='reg'?'':` In den Playoffs spielt nicht jedes Team gleich oft, fairer ist dann ${pts?'der Schnitt':'die Quote'}.`}${eS==='pa'?' Oben steht, wer am wenigsten kassiert hat.':''}</p><button type="button" class="linkbtn" onclick="ewigM('${m==='avg'?'sum':'avg'}')">⇅ Sortiert nach ${SN[m]}, wechseln zu ${SN[m==='avg'?'sum':'avg']}</button>${l.map((x,i)=>`<div class="card ew${x.t===myT?' mine':''}" ${tc(x.t)}${eS==='w'?` data-bil="${x.t}" role="button" tabindex="0"`:''}><div class="ew-h">${rp(i+1,i+1+'.')}${lg(x.t,36)}<span class="ew-n"><b>${esc(nowName(x.t))}</b><span class="mut">${x.g?(eS==='w'?'':`Bilanz ${x.w}–${x.l} · `)+`${x.g} ${x.g===1?'Spiel':'Spiele'}`:''}</span></span><span class="ew-v">${val(x)}</span></div>${foot(x)}</div>`).join('')}${eS==='w'?'<p class="mut">Team antippen: Bilanz gegen alle neun Teams.</p>':''}`};

/* ---------- Kryptonit ---------- */
/* Kryptonit = das Team, gegen das man über alle Jahre (ab 2024) am häufigsten verloren hat; Lieblingsgegner = am häufigsten geschlagen */
const H2H=()=>ALL.h2h||[],h2hOf=(t,o,ph)=>{const x=H2H()[t][o];return{o,w:ph==='po'?x[2]:x[0]-(ph==='reg'?x[2]:0),l:ph==='po'?x[3]:x[1]-(ph==='reg'?x[3]:0),pw:x[2],pl:x[3],ph}};
const h2hTop=(t,k,o2,ph='all')=>{const r=(H2H()[t]||[]).map((_,o)=>h2hOf(t,o,ph)).filter(x=>x.o!==t&&x[k]>0).sort((a,b)=>b[k]-a[k]||a[o2]-b[o2]||a.o-b.o);return r.length?r.filter(x=>x[k]===r[0][k]&&x[o2]===r[0][o2]):null};
const kry=(t,ph)=>h2hTop(t,'l','w',ph),fav=(t,ph)=>h2hTop(t,'w','l',ph),kryYears=()=>Object.keys(ALL.pages).sort()[0];
/* „davon Playoffs 1–0“ oder ausdrücklich „Keine Playoff-Spiele“ */
const kryPo=x=>x.ph!=='all'?'':x.pw+x.pl?`davon Playoffs ${x.pw}–${x.pl}`:'Keine Playoff-Spiele';
const kryLine=(lab,xs,cls)=>xs?`<p class="eye" style="margin:8px 0 2px">${lab}</p>${xs.map(x=>`<div class="row" style="gap:8px;padding:3px 0">${lg(x.o,24)}<span style="flex:1;min-width:0">${esc(nowName(x.o))}${kryPo(x)?`<br><span class="mut">${kryPo(x)}</span>`:''}</span><b class="${cls}" style="flex:none">${x.w}–${x.l}</b></div>`).join('')}`:'';
/* Die beiden Endspiele als Paar: [Verlierer, Sieger]. Sieger nach Punkten (poGames), auch im Flöten-Bowl: Dort landet der Verlierer auf Platz 10. */
const ENDN={w:['Gollum','Bilbo'],l:['Theon','Ramsay Bolton']};
/* Sprüche je Endspiel (Chris, 26.12.): [du hast verloren, du hast gewonnen, zwei andere Teams]. {S} = Sieger, {V} = Verlierer. Ein Spruch je Jahr, 2024 = der erste, 2026 = der dritte (beide dritten von Chris für 2026 ausgesucht, Reihenfolge nicht ändern), nach fünf Jahren von vorn. */
const ENDS={w:[
['Was hat {S} aka Bilbo da in der Tasche? Deinen Ring, Gollum. Und du hattest sogar drei Versuche.','Was hast du da in der Tasche, Bilbo? Den Ring von {V} aka Gollum. Drei Versuche, alle daneben.','Was hat {S} aka Bilbo da in der Tasche? Den Ring von {V} aka Gollum. Drei Versuche, alle daneben.'],
['14 Wochen lang „mein Schatz“ geflüstert, Gollum. Dann kam {S} aka Bilbo vorbei und hat ihn einfach eingesteckt.','14 Wochen lang hat {V} aka Gollum „mein Schatz“ geflüstert. Dann kamst du vorbei, Bilbo, und hast ihn einfach eingesteckt.','14 Wochen lang hat {V} aka Gollum „mein Schatz“ geflüstert. Dann kam {S} aka Bilbo vorbei und hat ihn einfach eingesteckt.'],
['Der Ring für {S} aka Bilbo, kalter Fisch für dich, Gollum.','Der Ring für dich, Bilbo, kalter Fisch für {V} aka Gollum.','Der Ring für {S} aka Bilbo, kalter Fisch für {V} aka Gollum.'],
['Ruf ruhig „Dieb!“, Gollum. {S} aka Bilbo feiert schon und hört dich nicht mehr.','„Dieb!“, ruft {V} aka Gollum. Du feierst schon, Bilbo, und hörst nichts mehr.','„Dieb!“, ruft {V} aka Gollum. {S} aka Bilbo feiert schon und hört nichts mehr.'],
['{S} aka Bilbo trägt den Ring, du führst Selbstgespräche in der Höhle. Gute Nacht, Gollum.','Du trägst den Ring, Bilbo. {V} aka Gollum führt Selbstgespräche in der Höhle. Gute Nacht.','{S} aka Bilbo trägt den Ring, {V} aka Gollum führt Selbstgespräche in der Höhle. Gute Nacht.']],l:[
['Alle sagen, du hast jetzt die Flöte, Theon. {S} aka Ramsay Bolton weiß es besser.','Alle sagen, {V} aka Theon hat jetzt die Flöte. Du weißt es besser, Ramsay Bolton.','Alle sagen, {V} aka Theon hat jetzt die Flöte. {S} aka Ramsay Bolton weiß es besser.'],
['Wie heißt du? Falsch. Du heißt Platz 10. Braver Theon, sagt {S} aka Ramsay Bolton.','Wie heißt {V} aka Theon? Falsch. Platz 10. Gut abgerichtet, Ramsay Bolton.','Wie heißt {V} aka Theon? Falsch. Platz 10. Braver Theon, sagt {S} aka Ramsay Bolton.'],
['Du dachtest, du wärst entkommen, Theon. Doch dann ging die Tür auf, und {S} aka Ramsay Bolton saß schon da.','{V} aka Theon dachte, die Flucht hätte geklappt. Doch dann ging die Tür auf, und du saßt schon da, Ramsay Bolton.','{V} aka Theon dachte, die Flucht hätte geklappt. Doch dann ging die Tür auf, und {S} aka Ramsay Bolton saß schon da.'],
['{S} aka Ramsay Bolton isst genüsslich ein Würstchen und schaut dich dabei an. Guten Appetit, Theon.','Du isst genüsslich ein Würstchen, Ramsay Bolton, und schaust {V} aka Theon dabei an. Guten Appetit.','{S} aka Ramsay Bolton isst genüsslich ein Würstchen und schaut {V} aka Theon dabei an. Guten Appetit.'],
['Als Prinz in die Saison gestartet, im Hundezwinger aufgewacht. {S} aka Ramsay Bolton hat den Schlüssel, Theon.','{V} aka Theon ist als Prinz in die Saison gestartet und im Hundezwinger aufgewacht. Den Schlüssel hast du, Ramsay Bolton.','{V} aka Theon ist als Prinz in die Saison gestartet und im Hundezwinger aufgewacht. Den Schlüssel hat {S} aka Ramsay Bolton.']]};
const endSay=(e,t)=>{const nm=x=>`<b>${esc(rkName(e.y,x))}</b>`,[S_,V_]=e.win?[t,e.o]:[e.o,t],i=((+e.y-2024)%5+5)%5;return ENDS[e.k][i][myT<0?2:V_===myT?0:S_===myT?1:2].replace('{S}',()=>nm(S_)).replace('{V}',()=>nm(V_))};
/* Alle Endspiele eines Teams: win = gewonnen, me = eigene Rolle, op = Rolle des Gegners */
const endOf=t=>Object.keys(ALL.pages).sort().reverse().flatMap(y=>poGames((ALL.po||{})[y]).filter(g=>g.p===1&&g.w!=null&&(g.a===t||g.b===t)).map(g=>{const win=g.w===t,a=g.a===t;return{y,k:g.k,win,me:ENDN[g.k][+win],op:ENDN[g.k][+!win],o:a?g.b:g.a,x:a?g.pa:g.pb,z:a?g.pb:g.pa}}));
const endLine=(t,ph)=>ph==='reg'?'':endOf(t).map(e=>`<div class="row" style="gap:8px;margin:10px 0 2px"><span class="eye">${e.k==='w'?'Finale':'Flöten-Bowl-Finale'} ${e.y}</span><b class="${e.win?'g':'o'}" style="flex:none">${f(e.x)} : ${f(e.z)}</b></div><div class="row" style="gap:8px;padding:3px 0">${lg(e.o,24)}<span style="flex:1;min-width:0">${endSay(e,t)}</span></div>`).join('');
const krBox=(t,ph)=>{const k=kry(t,ph),v=fav(t,ph);return (k||v?kryLine('Kryptonit',k,'o')+kryLine('Lieblingsgegner',v,'g'):'<p class="mut" style="margin:6px 0 0">Keine Playoff-Spiele</p>')+endLine(t,ph)+'<p class="go">Bilanz gegen alle neun Teams ›</p>'};
/* Bezug eines Teams zu meinem Team, wichtigster zuerst */
const krRel=(t,ph)=>{if(myT<0||t===myT)return [];const has=(l,o)=>(l||[]).some(x=>x.o===o),nd=ph==='reg'?[]:endOf(myT);
return [has(kry(myT,ph),t)&&[0,'Dein Kryptonit'],has(kry(t,ph),myT)&&[1,'Du bist das Kryptonit'],has(fav(myT,ph),t)&&[2,'Dein Lieblingsgegner'],has(fav(t,ph),myT)&&[3,'Du bist der Lieblingsgegner'],...nd.filter(e=>e.o===t).map(e=>[4,`Dein ${e.op} ${e.y}`])].filter(Boolean)};
const kryList=()=>{const az=ALL.names.map((_,t)=>t).sort((a,b)=>nowName(a).localeCompare(nowName(b),'de')),R=az.map(t=>krRel(t,PH)),rel=az.filter(t=>R[az.indexOf(t)].length).sort((a,b)=>R[az.indexOf(a)][0][0]-R[az.indexOf(b)][0][0]),rest=az.filter(t=>t!==myT&&!rel.includes(t));
const card=t=>`<div class="box krc${t===myT?' mine':''}" data-bil="${t}" role="button" tabindex="0"><div class="krc-h">${lg(t,36)}<span><b>${esc(nowName(t))}</b>${t===myT?'<span class="rel me">Mein Team</span>':R[az.indexOf(t)].map(r=>`<span class="rel">${r[1]}</span>`).join('')}</span></div>${krBox(t,PH)}</div>`;
return `${phChips()}<p class="mut">Kryptonit = am häufigsten verloren, Lieblingsgegner = am häufigsten gewonnen, seit ${kryYears()}. ${phNote()}</p>${myT>=0?card(myT):''}${rel.length?`<h2 class="kr-g">Mit Bezug zu dir</h2>${rel.map(card).join('')}`:''}${rest.length?`${myT>=0?'<h2 class="kr-g">Alle anderen von A bis Z</h2>':''}${rest.map(card).join('')}`:''}`};

/* ---------- Bilanz eines Teams gegen alle neun anderen (S.bt = Team, S.bo = aufgeklappter Gegner) ---------- */
function bilOpen(o){S.bo=S.bo===o?null:o;render()}
/* Alle Spiele zweier Teams, neueste zuerst: Regular Season aus ALL.duels, Playoffs aus dem Turnierbaum (nur entschiedene) */
const bilGames=(t,o)=>Object.keys(ALL.pages).sort().reverse().flatMap(y=>{const mine=(a,b)=>a===t&&b===o||a===o&&b===t;
return [...poGames((ALL.po||{})[y]).filter(g=>g.w!=null&&mine(g.a,g.b)).map(g=>({y,wk:g.wk[0],po:poName(g),x:g.a===t?g.pa:g.pb,z:g.a===t?g.pb:g.pa,h:`po-${g.wk[0]}-${t}-${o}`})).sort((a,b)=>b.wk-a.wk),
...(ALL.duels[y]||[]).filter(g=>mine(g[1],g[2])).map(g=>({y,wk:g[0],po:'',x:g[1]===t?g[3]:g[4],z:g[1]===t?g[4]:g[3],h:`m${g[0]-1}-${t}-${o}`})).reverse()]});
V.bilanz=()=>{const t=S.bt;if(t==null||!ALL.names[t]){hTab='kry';view='hall';return V.hall()}
const az=(a,b)=>nowName(a.o).localeCompare(nowName(b.o),'de'),l=ALL.names.map((_,o)=>o).filter(o=>o!==t).map(o=>h2hOf(t,o,PH)).sort((a,b)=>(b.w+b.l>0)-(a.w+a.l>0)||(b.w-b.l)-(a.w-a.l)||b.w-a.w||az(a,b));
const k=(kry(t,PH)||[]).map(x=>x.o),v=(fav(t,PH)||[]).map(x=>x.o),e=PH==='reg'?[]:endOf(t),W=l.reduce((s,x)=>s+x.w,0),L=l.reduce((s,x)=>s+x.l,0),P_=l.reduce((s,x)=>[s[0]+x.pw,s[1]+x.pl],[0,0]);
const games=o=>bilGames(t,o).filter(g=>PH==='all'||(PH==='po')===!!g.po).map(g=>`<button type="button" class="rk-r" onclick="hop('${g.y}','${g.h}')"><span class="rk-t"><b>${g.po?`${g.po} ${g.y}`:`Saison ${g.y}`}</b><span class="mut">Woche ${g.wk}${ALL.then[g.y][o]!==ALL.names[o]?' · vs. '+esc(rkName(g.y,o)):''}</span></span><b class="${g.x>g.z?'g':'o'}" style="white-space:nowrap">${f(g.x)} : ${f(g.z)}</b><span class="chv" aria-hidden="true">›</span></button>`).join('');
return `<h2>Alle Duelle seit ${kryYears()}</h2><div class="krc-h" style="margin-bottom:10px">${lg(t,48)}<span><b style="font-size:17px">${esc(nowName(t))}</b>${t===myT?'<span class="rel me">Mein Team</span>':''}</span><span style="flex:none;text-align:right"><b class="vl" style="font-size:22px;white-space:nowrap">${W}–${L}</b>${PH==='all'?`<span class="mut">${P_[0]+P_[1]?`Playoffs ${P_[0]}–${P_[1]}`:'Keine Playoff-Spiele'}</span>`:''}</span></div>${phChips()}<p class="mut">Siege–Niederlagen aus Sicht von ${esc(ALL.names[t])}, beste Bilanz oben. Gegner antippen: jedes Spiel. ${phNote()}</p>
<div class="box">${l.map(x=>{const n=x.w+x.l,on=S.bo===x.o&&n>0,tag=[k.includes(x.o)&&'Kryptonit',v.includes(x.o)&&'Lieblingsgegner',...e.filter(q=>q.o===x.o).map(q=>`${q.op} ${q.y}`)].filter(Boolean),po=PH==='all'?kryPo(x):n?'':PH==='po'?'Keine Playoff-Spiele':'Keine Spiele';
return `<${n?`button type="button" aria-expanded="${on}" onclick="bilOpen(${x.o})"`:'div'} class="rk-r${x.o===myT?' me':''}">${lg(x.o,30)}<span class="rk-t"><b>${esc(nowName(x.o))}</b>${po?`<span class="mut">${po}</span>`:''}${tag.length?`<span>${tag.map(q=>`<span class="rel">${q}</span>`).join('')}</span>`:''}</span>${n?`<b class="rk-v ${x.w>x.l?'g':x.w<x.l?'o':''}">${x.w}–${x.l}</b><span class="chv" aria-hidden="true">${on?'▾':'›'}</span>`:''}</${n?'button':'div'}>${on?`<div class="rk-in" ${tc(x.o)}>${games(x.o)}</div>`:''}`}).join('')}</div>${e.length?`<div class="box">${endLine(t,PH)}</div>`:''}`};

/* ---------- Sprünge und Zurück ---------- */
/* Sprungziel anwenden. tN-K = Team N mit Reiter K (ohne K: Spiele), mWOCHE-A-B, po-WOCHE-A-B, kz-ID-TEAM, sN, sonst Name einer Rubrik */
const TSUB=['Saison','Spiele','Draft','Awards','Überall'];
function apply(h){const m=h.match(/^t(\d+)(?:-(\d))?$/);if(m&&N[+m[1]]){me=+m[1];S.team=TSUB[m[2]??1]||'Spiele';view='team';return true}
if(rkApply(h))return true;if(V[h]){view=h;return true}return false}
/* Merkzettel für eine Stelle: Seite, Team, Auswahl (S), Reiter der Historie (X), aufgeklappte Kästen (d), Scrollhöhe (y) und Jahr */
const opened=()=>[...document.querySelectorAll('#app details')].map(d=>d.open);
const snap=()=>({view,me,S:JSON.stringify(S),X:{hTab,eY,eS,eM,PH},yr:YEAR,root:cur?.root});
function restore(h){view=h.view;me=h.me;for(const k in S)delete S[k];Object.assign(S,JSON.parse(h.S));if(h.X)({hTab,eY,eS,eM,PH}=h.X);BK=[];
try{closeSheet();history.replaceState(null,'','#'+view)}catch(e){}backing=true;render(true);backing=false;cur.root=h.root;backBtn();
const pos=()=>scrollTo(0,h.y||0);document.querySelectorAll('#app details').forEach((d,i)=>{if(h.d&&i in h.d)d.open=h.d[i]});pos();return pos}
/* Andere Saison = eigene HTML-Datei: Der Weg zurück reist über sessionStorage mit. push=false: die aktuelle Stelle nicht merken */
function send(y,h,o){try{sessionStorage.setItem('pl-nav',JSON.stringify({pg:ALL.pages[y],...o}))}catch(e){}}
function hop(y,h,push=true){closeSheet();y=String(y);if(y===YEAR){if(apply(h))render(true);return false}
const p={...snap(),y:scrollY,d:opened()};send(y,h,{H:push?[...H,p].slice(-60):H,root:!push});
try{history.replaceState({p,H},'')}catch(e){} /* falls jemand am Handy zurückwischt */
location.href=ALL.pages[y]+'#'+h;return false}
/* Saison-Knopf: auf den Hauptreitern ohne Zurück, sonst wird die Stelle gemerkt */
const yHash=()=>view==='home'?'y':view==='team'&&me!==myT?`t${me}-${Math.max(0,TSUB.indexOf(S.team))}`:tabOf(view);
const yHop=y=>hop(y,yHash(),!(cur?.root&&tabs.some(([x])=>x===view)));
function goBack(){const h=H.pop();if(!h)return;if(h.yr!==YEAR){send(h.yr,'',{back:h,H});location.replace(ALL.pages[h.yr]+'#'+h.view);return}restore(h)}
/* Beim Laden: kommt der Aufruf aus einer anderen Saisonseite? */
function arrive(){let n=null;try{n=JSON.parse(sessionStorage.getItem('pl-nav'));sessionStorage.removeItem('pl-nav')}catch(e){}
if(n&&n.pg!==ALL.pages[YEAR])n=null;const st=history.state;if(!n&&st&&st.p)n={back:st.p,H:st.H};if(!n)return false;H=n.H||[];
if(n.back){try{history.scrollRestoration='manual'}catch(e){}const pos=restore(n.back);let still=true;const stop=()=>still=false;['touchstart','wheel','keydown'].forEach(k=>addEventListener(k,stop,{once:true,passive:true}));
const again=()=>still&&cur&&cur.view===n.back.view&&pos();requestAnimationFrame(again);document.fonts?.ready.then(again);addEventListener('load',()=>setTimeout(again,0),{once:true});return true}
navRoot=!!n.root;return false}
