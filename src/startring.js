/* Champion-Ring: eigener Entwurf nach dem Aufbau echter Meisterringe (grosser eckiger Kopf, Pavé-Diamanten,
   farbige Steine rundherum, Schrift an der Kopfkante, zum Kopf hin breiter werdende Schiene). */
function ringBau(T,LOGO,W,H){const PI=Math.PI;
 const cv=document.createElement('canvas');cv.id='ring3d';cv.setAttribute('aria-hidden','true');
 const ren=new T.WebGLRenderer({canvas:cv,antialias:true,alpha:true});ren.setPixelRatio(Math.min(2,devicePixelRatio,Math.sqrt(3e6/(W*H))));ren.setSize(W,H,false);
 ren.outputEncoding=T.sRGBEncoding;ren.toneMapping=T.ACESFilmicToneMapping;ren.toneMappingExposure=1.25;
 const scene=new T.Scene(),cam=new T.PerspectiveCamera(40,W/H,.05,100);
 // Studio: dunkel mit hellen Lichtflächen, daraus entstehen Goldglanz und Funkeln
 const ec=document.createElement('canvas');ec.width=1024;ec.height=512;const g=ec.getContext('2d');
 const gr=g.createLinearGradient(0,0,0,512);[[0,'#fff6e2'],[.3,'#bfa878'],[.5,'#6b5533'],[.62,'#2c2115'],[1,'#8a6f45']].forEach(c=>gr.addColorStop(...c));g.fillStyle=gr;g.fillRect(0,0,1024,512);
 g.fillStyle='#fff';[[60,60,150,60],[300,30,50,190],[430,140,190,36],[690,50,60,200],[830,120,150,50],[180,330,120,40],[560,340,60,90],[880,350,90,40]].forEach(r=>g.fillRect(...r));
 g.fillStyle='#0b0805';[[230,40,40,220],[380,20,30,240],[640,60,34,200],[780,30,30,240]].forEach(r=>g.fillRect(...r));
 const et=new T.CanvasTexture(ec);et.mapping=T.EquirectangularReflectionMapping;et.encoding=T.sRGBEncoding;
 scene.environment=new T.PMREMGenerator(ren).fromEquirectangular(et).texture;
 const dc=document.createElement('canvas');dc.width=512;dc.height=256;const h=dc.getContext('2d');h.fillStyle='#aebfd2';h.fillRect(0,0,512,256);
 for(let y=0;y<8;y++)for(let x=0;x<16;x++){h.fillStyle=['#ffffff','#ffffff','#e9f3ff','#8fa3bb','#3d4c60','#ffffff','#c9dcf2'][(x*5+y*3+x*y)%7];h.fillRect(x*32,y*32,32,32)}
 const dt=new T.CanvasTexture(dc);dt.mapping=T.EquirectangularReflectionMapping;dt.encoding=T.sRGBEncoding;const ice=new T.PMREMGenerator(ren).fromEquirectangular(dt).texture;
 const key=new T.DirectionalLight(0xffffff,1.2);key.position.set(2,4,6);scene.add(key);
 // Herauskristallisieren läuft komplett auf der Grafikkarte: uF ist der Radius, bis zu dem der Ring schon da ist
 const uF={value:9},uG={value:-1},CREME='vec3(.9529,.9373,.9098)';
 const wachse=m=>{m.onBeforeCompile=s=>{s.uniforms.uF=uF;s.vertexShader='attribute float aD;uniform float uF;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\ntransformed*=max(.0001,smoothstep(aD,aD+.26,uF));')};return m};
 const goldK=new T.MeshStandardMaterial({color:0xF0BE5E,metalness:1,roughness:.2,side:T.DoubleSide});
 goldK.onBeforeCompile=s=>{s.uniforms.uF=uF;s.vertexShader='varying float vD;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvD=pow(pow(abs(position.x),4.2)+pow(abs(position.z),4.2),1./4.2);');
  s.fragmentShader='varying float vD;uniform float uF;\n'+s.fragmentShader.replace('#include <dithering_fragment>','#include <dithering_fragment>\nfloat kr=smoothstep(vD-.02,vD+.3,uF);gl_FragColor.rgb=mix('+CREME+',gl_FragColor.rgb,kr)+vec3(.5,.45,.32)*kr*(1.-kr);')};
 goldK.customProgramCacheKey=()=>'goldK';
 const gold=new T.MeshStandardMaterial({color:0xF0BE5E,metalness:1,roughness:.2,side:T.DoubleSide}),
    dia=wachse(new T.MeshStandardMaterial({color:0xffffff,metalness:1,roughness:.03,flatShading:true,envMap:ice,envMapIntensity:1.5})),
  sap=wachse(new T.MeshStandardMaterial({color:new T.Color('#1a49a8').convertSRGBToLinear(),metalness:1,roughness:.06,flatShading:true,envMap:ice,envMapIntensity:1.7})),
  rub=wachse(new T.MeshStandardMaterial({color:new T.Color('#a01a40').convertSRGBToLinear(),metalness:1,roughness:.06,flatShading:true,envMap:ice,envMapIntensity:1.7}));
 const ring=new T.Group(),band=new T.Group(),head=new T.Group();scene.add(ring);ring.add(band,head);
 // Steine: [Position, Richtung nach aussen, Grösse, Verzögerung]
 const cut=new T.CylinderGeometry(.55,1,.55,8,1),bag=new T.CylinderGeometry(.6,.85,.5,4,1);bag.rotateY(PI/4);
 const up=new T.Vector3(0,1,0),sets=[];
 function stones(parent,geo,mat,list){const m=new T.InstancedMesh(geo,mat,list.length);m.frustumCulled=false;m.geometry=geo.clone();
  m.geometry.setAttribute('aD',new T.InstancedBufferAttribute(new Float32Array(list.map(s=>parent===band?-9:Math.pow(Math.pow(Math.abs(s[0].x),4.2)+Math.pow(Math.abs(s[0].z),4.2),1/4.2)+rnd()*.1)),1));parent.add(m);sets.push({m,list});return m}
 let seed=7;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
 const V=(x,y,z)=>new T.Vector3(x,y,z),jit=v=>v.clone().add(V((rnd()-.5)*.35,(rnd()-.5)*.35,(rnd()-.5)*.35)).normalize();
 // Kopf: abgerundetes Quadrat
 const N=4.2,sq=(a,r)=>{const c=Math.cos(a),n=Math.sin(a),k=r/Math.pow(Math.pow(Math.abs(c),N)+Math.pow(Math.abs(n),N),1/N);return [c*k,n*k]};
 const even=(r,n)=>{const p=[];let L=0;for(let i=0;i<=720;i++){const q=sq(i/720*2*PI,r);if(i)L+=Math.hypot(q[0]-p[i-1][0],q[1]-p[i-1][1]);p.push([q[0],q[1],L])}
  const o=[];let j=0;for(let i=0;i<n;i++){const t=i/n*L;while(p[j+1][2]<t)j++;o.push(p[j])}return o};
 const HY=1.12,TOP=.5; // Kopfansatz, Kopfhöhe
 head.position.y=HY;
 // Kopfprofil als gestapelte Stufen: [Radius, Höhe]
 const prof=[[.6,-.12],[.8,.02],[.86,.06],[.86,.36],[.9,.38],[.9,.42],[.84,.47],[.76,.5],[.74,.47],[0,.47]],seg=144,pos=[],idx=[];
 prof.forEach(([r,y])=>{for(let i=0;i<=seg;i++){const q=sq(i/seg*2*PI,Math.max(r,.0001));pos.push(q[0],y,q[1])}});
 for(let j=0;j<prof.length-1;j++)for(let i=0;i<seg;i++){const a=j*(seg+1)+i,b=a+seg+1;idx.push(a,b,a+1,b,b+1,a+1)}
 let hg=new T.BufferGeometry();hg.setAttribute('position',new T.Float32BufferAttribute(pos,3));hg.setIndex(idx);hg=hg.toNonIndexed();hg.computeVertexNormals();head.add(new T.Mesh(hg,goldK));
 // Logo als Relief
 const LP=1.12,tex=new T.Texture(LOGO);tex.needsUpdate=true;tex.encoding=T.sRGBEncoding;tex.anisotropy=8;
 const rand=new T.MeshBasicMaterial({map:tex,toneMapped:false,transparent:true,depthWrite:false,opacity:0}),platte=new T.MeshBasicMaterial({map:tex,transparent:true,toneMapped:false});rand.color.set(0x6a5530);
 // Silberstreif über das Logo
 platte.onBeforeCompile=s=>{s.uniforms.uG=uG;s.fragmentShader='uniform float uG;\n'+s.fragmentShader.replace('#include <encodings_fragment>','#include <encodings_fragment>\nfloat gx=(vUv.x-.36*(vUv.y-.5)-uG)/.15;gl_FragColor.rgb=mix(gl_FragColor.rgb,vec3(1.),.92*exp(-gx*gx));')};
 for(let i=0;i<7;i++){const top=i===6,p=new T.Mesh(new T.PlaneGeometry(LP,LP),top?platte:rand);p.rotation.x=-PI/2;p.position.y=TOP+.02+i*.009;p.renderOrder=top?5:1;head.add(p)}
 // Pavé rund um das Logo
 const pv=[],st=.058;for(let r=0,z=-.66;z<=.66;z+=st*.87,r++)for(let x=-.66+(r%2)*st/2;x<=.66;x+=st){if(Math.pow(Math.pow(Math.abs(x),N)+Math.pow(Math.abs(z),N),1/N)<.64)pv.push([V(x,.485,z),jit(up),st*.56,Math.hypot(x,z)])}
 stones(head,cut,dia,pv);
 // Farbige Steine im Kranz: Blau und Weinrot wie im Logo
 const fr=even(.7,44);const mk=(f)=>fr.map((q,i)=>[V(q[0],.49,q[1]),V(0,1,0),.068,.8,(i%11>=4&&i%11<=6)?0:1,Math.atan2(Math.sign(q[0])*Math.pow(Math.abs(q[0]),N-1),Math.sign(q[1])*Math.pow(Math.abs(q[1]),N-1))]).filter(f);
 stones(head,bag,sap,mk(q=>q[4]===1));stones(head,bag,rub,mk(q=>q[4]===0));
 stones(head,cut,dia,even(.815,70).map(q=>[V(q[0],.49,q[1]),jit(V(q[0]*.5,1,q[1]*.5).normalize()),.046,.95]));
 stones(head,cut,dia,even(.905,88).map(q=>{const n=V(q[0],0,q[1]).normalize();return [V(q[0],.4,q[1]),jit(n),.038,1.05]}));
 stones(head,cut,dia,even(.865,72).map(q=>{const n=V(q[0],0,q[1]).normalize();return [V(q[0],.075,q[1]),jit(n),.034,1.1]}));
 // Schrift vorn und hinten an der Kopfkante
 const tc=document.createElement('canvas');tc.width=1024;tc.height=176;const c=tc.getContext('2d');c.fillStyle='#062234';c.fillRect(0,0,1024,176);
 c.font='900 128px "Arial Black",Impact,Arial,sans-serif';c.textAlign='center';c.textBaseline='middle';const lg=c.createLinearGradient(0,30,0,146);lg.addColorStop(0,'#fff3c9');lg.addColorStop(.5,'#e9b850');lg.addColorStop(1,'#a87420');
 c.lineWidth=8;c.strokeStyle='#5c3d0e';c.strokeText('CHAMPION',512,94,960);c.fillStyle=lg;c.fillText('CHAMPION',512,94,960);
 const tt=new T.CanvasTexture(tc);tt.encoding=T.sRGBEncoding;tt.anisotropy=8;
 const tg=new T.PlaneGeometry(1.3,.2234,48,1),tp=tg.attributes.position;for(let i=0;i<tp.count;i++)tp.setZ(i,.86*Math.pow(1-Math.pow(Math.abs(tp.getX(i))/.86,N),1/N)+.008);
 [1,-1].forEach(d=>{const p=new T.Mesh(tg,new T.MeshBasicMaterial({map:tt,toneMapped:false}));p.position.set(0,.235,0);if(d<0)p.rotation.y=PI;head.add(p)});
 // Schiene: unten schmal, zu den Schultern hin breit und hoch
 const RI=.8,A=180,sh=a=>Math.pow((1+Math.sin(a))/2,1.6),ro=a=>1.0+.24*sh(a),wd=a=>.24+.5*sh(a),bp=[],bi=[];
 const sec=(a)=>{const o=ro(a),w=wd(a),i=RI,e=.05;return [[i,-w+e],[i+e,-w],[o-e,-w],[o,-w+e],[o+.02,0],[o,w-e],[o-e,w],[i+e,w],[i,w-e],[i,-w+e]]};
 for(let i=0;i<=A;i++){const a=i/A*2*PI;sec(a).forEach(([r,z])=>bp.push(Math.cos(a)*r,Math.sin(a)*r,z))}
 for(let i=0;i<A;i++)for(let j=0;j<9;j++){const a=i*10+j,b=a+10;bi.push(a,b,a+1,b,b+1,a+1)}
 let bg=new T.BufferGeometry();bg.setAttribute('position',new T.Float32BufferAttribute(bp,3));bg.setIndex(bi);bg.computeVertexNormals();band.add(new T.Mesh(bg,gold));
 // Diamanten auf der Stirnseite und auf den Schultern
 const fs=[],ss=[],sb=[];
 for(let i=0;i<76;i++){const a=i/76*2*PI,o=ro(a),mid=(RI+o)/2,zf=wd(a);[1,-1].forEach(d=>fs.push([V(Math.cos(a)*mid,Math.sin(a)*mid,d*zf),jit(V(0,0,d)),.036+.02*sh(a),0]))}
 for(let i=0;i<64;i++){const a=-.55+i/63*1.35;[0,PI].forEach(m=>{const aa=m?PI-a:a,o=ro(aa)+.012,w=wd(aa);for(let k=-3;k<=3;k++){if(i%2)continue;const n=V(Math.cos(aa),Math.sin(aa),0);(k===0?sb:ss).push([V(n.x*o,n.y*o,k*w*.25),jit(n),w*.1,0])}})}
 stones(band,cut,dia,fs);stones(band,cut,dia,ss);stones(band,bag,sap,sb);
 // Loch: stanzt die Creme-Fläche exakt aus, dahinter liegt die App
 const hole=new T.Mesh(new T.CircleGeometry(RI+.03,96),new T.ShaderMaterial({vertexShader:'void main(){gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'void main(){gl_FragColor=vec4(0.);}',blending:T.NoBlending,depthWrite:false,depthTest:false}));
 hole.renderOrder=-10;band.add(hole);
 // Funkelsterne
 const sc=document.createElement('canvas');sc.width=sc.height=128;const k=sc.getContext('2d');k.translate(64,64);
 const rg=k.createRadialGradient(0,0,0,0,0,22);rg.addColorStop(0,'#fff');rg.addColorStop(1,'#fff0');k.fillStyle=rg;k.fillRect(-64,-64,128,128);k.fillStyle='#fff';
 for(let i=0;i<4;i++){k.rotate(PI/2);k.beginPath();k.moveTo(-4,0);k.lineTo(0,-62);k.lineTo(4,0);k.fill()}
 const gt=new T.CanvasTexture(sc),gl=[];
 [[-.7,.52,-.7],[.7,.52,-.5],[.62,.52,.7],[-.7,.52,.45],[.1,.52,-.8],[-.5,.4,.92],[.55,.4,.92],[0,.08,.9]].forEach((q,i)=>{const z=new T.Sprite(new T.SpriteMaterial({map:gt,transparent:true,depthTest:false,toneMapped:false}));z.position.set(...q);z.renderOrder=9;head.add(z);gl.push([z,i])});
 [-.5,-1.2,-1.9,-2.6,3.5].forEach((a,i)=>{const z=new T.Sprite(new T.SpriteMaterial({map:gt,transparent:true,depthTest:false,toneMapped:false}));z.position.set(Math.cos(a)*.95,Math.sin(a)*.95,wd(a)+.04);z.renderOrder=9;band.add(z);gl.push([z,i+8])});
 // Steine einmal setzen, danach rechnet nur noch die Grafikkarte
 const O=new T.Object3D();sets.forEach(({m,list})=>list.forEach((s,i)=>{O.position.copy(s[0]);O.quaternion.setFromUnitVectors(up,s[1]);if(s[5]!=null)O.rotateY(s[5]);O.scale.setScalar(s[2]);O.updateMatrix();m.setMatrixAt(i,O.matrix)}));
 // feste Teile brauchen keine neue Lage je Bild
 head.traverse(o=>{if(o!==head&&!o.isSprite){o.updateMatrix();o.matrixAutoUpdate=false}});
 return {cv,ren,scene,cam,ring,band,hole,gl,uF,uG,rand,HY,LP,FZ:HY+TOP+.02+6*.009}}
/* Ablauf auf einer Uhr, die Abschnitte überlappen und haben weiche Anfänge und Enden:
   Silberstreif, Ring kristallisiert vom Logo nach aussen heraus, Ring dreht sich auf, Kamera fliegt durch das Loch in die App. fertig() räumt auf. */
function ringLauf(r,W,H,fertig){const {cv,ren,scene,cam,ring,band,hole,gl,uF,uG,rand}=r,FZ=r.FZ,s=document.getElementById('splash');
 const lerp=(a,b,x)=>a+(b-a)*x,cl=x=>Math.max(0,Math.min(1,x)),glatt=x=>{x=cl(x);return x*x*x*(x*(x*6-15)+10)},teil=(e,a,d)=>cl((e-a)/d);
 const TG=Math.tan(20*Math.PI/180),L=s.querySelector('.spw').offsetWidth,DIST=r.LP*H/L/(2*TG);
 // ab diesem Abstand füllt das Loch den ganzen Bildschirm
 const NAH=.76/(TG*Math.hypot(1,W/H));
 const FADE=140,GLANZ=[60,900],KRI=[560,1400],DREH=[1500,1400],FLUG=[2380,1120],ENDE=FLUG[0]+FLUG[1];let uhr=0,vor=0,aus=false;
 function bild(e,still){
  if(!still)cv.style.opacity=e>=FADE?1:Math.max(.001,e/FADE);
  uG.value=lerp(-.5,1.5,(x=>x*x*(3-2*x))(teil(e,...GLANZ)));
  const kr=teil(e,...KRI);uF.value=lerp(.3,1.36,kr*kr*(3-2*kr)*.6+kr*.4);rand.opacity=glatt(kr*1.6);rand.visible=kr>0;
  const k=glatt(teil(e,...DREH)),b=lerp(.6,1,glatt(teil(e,DREH[0],DREH[1]*.8)));
  band.visible=e>DREH[0]-200;band.scale.setScalar(b);band.position.y=r.HY*(1-b);
  ring.rotation.set(lerp(Math.PI/2,0,k),Math.sin(k*Math.PI)*-.42,0);ring.position.set(0,0,-FZ);
  const f=teil(e,...FLUG),z=lerp(lerp(DIST,DIST+1.5,k),-FZ-1.3,f*f*(1.9-.9*f));
  cam.position.set(0,lerp(0,.22*k,1-f),z);
  const nah=f>0&&z+FZ<NAH;hole.visible=!nah;ren.setClearColor(0xF3EFE8,nah?0:1);
  gl.forEach(([q,i])=>{const w=Math.max(0,Math.sin(e/190+i*1.9));q.scale.setScalar(.0001+.26*Math.pow(w,5)*glatt(teil(e,KRI[0]+500,700)));q.material.rotation=e/1400});
  ren.render(scene,cam);
  if(!still)s.style.visibility=e>=FADE?'hidden':''}
 const ende=()=>{if(aus)return;aus=true;cv.style.display='none';fertig();setTimeout(()=>{cv.remove();ren.dispose();ren.forceContextLoss()},500)};
 // Stockt das Gerät kurz, geht die Uhr je Bild höchstens 34 ms weiter, damit nichts übersprungen wird (zusammen höchstens 0,5 s Rückstand)
 let rest=500;
 const lauf=now=>{if(aus)return;if(vor){const d=now-vor,zu=Math.min(rest,Math.max(0,d-34));rest-=zu;uhr+=d-zu}vor=now;if(uhr>=ENDE)return ende();bild(uhr);requestAnimationFrame(lauf)};
 // Vorwärmen: jede Phase einmal unsichtbar zeichnen, damit die Grafikkarte später nichts mehr vorbereiten muss. Ist sie zu langsam, sinkt die Auflösung
 const P=[0,900,1500,2200,2600,3000,3350,2700,2700,0],px=new Uint8Array(4),g=ren.getContext();let dauer=0;
 const probe=i=>{const t=performance.now();bild(P[i],true);g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,px);const d=performance.now()-t;if(i===7)dauer=d;if(i!==8)return;const m=Math.min(d,dauer);if(m>90&&!window.SPTEST)throw 0;if(m>11)ren.setPixelRatio(Math.max(1,ren.getPixelRatio()*.7))};
 return {bild,ende,probe,PROBEN:P.length,ENDE,start:()=>requestAnimationFrame(lauf)}}
