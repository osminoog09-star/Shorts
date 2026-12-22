import * as T from './three.module.js'; import {toCreasedNormals} from './bgu.js';
const W=1080,H=1920,FPS=30,PI=Math.PI,D=PI/180,S20=Math.sin(20*D),C20=Math.cos(20*D);
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),mix=(a,b,t)=>a+(b-a)*t,ss=(a,b,x)=>{x=cl((x-a)/(b-a));return x*x*(3-2*x)},ez=(a,b,x)=>{x=cl((x-a)/(b-a));return x<.5?16*x**5:1-(-2*x+2)**5/2},out=(a,b,x)=>1-(1-cl((x-a)/(b-a)))**3;
const back=(a,b,x)=>{x=cl((x-a)/(b-a));const c=1.6;return 1+(c+1)*(x-1)**3+c*(x-1)**2};
const rnd=(i,k=0)=>{const v=Math.sin(i*127.1+k*311.7+1.3)*43758.5453;return v-Math.floor(v)};
const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true,powerPreference:'high-performance'});
R.setPixelRatio(1);R.setSize(W,H,false);R.shadowMap.enabled=true;R.shadowMap.type=T.PCFShadowMap;R.toneMapping=T.ACESFilmicToneMapping;R.toneMappingExposure=1.05;R.localClippingEnabled=true;
const sc=new T.Scene(),cam=new T.PerspectiveCamera(28,W/H,50,9000);cam.up.set(0,0,1);
// studio env
{const e=new T.Scene();const g=new T.SphereGeometry(10,32,16);e.add(new T.Mesh(g,new T.ShaderMaterial({side:T.BackSide,vertexShader:'varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec3 p;void main(){vec3 d=normalize(p);float u=d.z*.5+.5;gl_FragColor=vec4(mix(vec3(.05,.055,.07),vec3(.32,.36,.44),u*u),1.);}'})));
const box=(x,y,z,w,h,c,i)=>{const m=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color:new T.Color(c).multiplyScalar(i),side:T.DoubleSide}));m.position.set(x,y,z);m.lookAt(0,0,0);e.add(m)};
box(-4,-5,6,5,3,'#fff4e6',9);box(-7,3,2,2,7,'#bcd6ff',5);box(6,-5,2,1.5,7,'#ffc79a',5);box(0,6,5,7,2,'#dfe9ff',6);box(-7,-3,-1,1,6,'#ffffff',4);box(3,-7,0,1,5,'#ffffff',3);
const p=new T.PMREMGenerator(R);sc.environment=p.fromScene(e,.03).texture;sc.environmentIntensity=.85;}
// backdrop
const bg=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({depthTest:false,depthWrite:false,uniforms:{h:{value:new T.Color('#0d1a2e')},f:{value:0}},vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,1.,1.);}',fragmentShader:'varying vec2 u;uniform vec3 h;uniform float f;float r(vec2 p){return fract(sin(dot(p,vec2(12.9,78.2)))*43758.5);}void main(){vec2 q=(u-vec2(.5,.52))*vec2(1.,1.5);float d=length(q);vec3 c=mix(vec3(.075,.13,.21),vec3(.008,.012,.022),smoothstep(.0,.95,d));c+=f*vec3(.5,.2,.05)*exp(-d*d*5.);c+=(r(gl_FragCoord.xy)-.5)*.006;gl_FragColor=vec4(pow(c,vec3(1./2.2))*.92,1.);}'}));bg.frustumCulled=false;bg.renderOrder=-10;sc.add(bg);
const key=new T.DirectionalLight('#fff6ec',2.3);key.castShadow=true;key.shadow.mapSize.set(2048,2048);Object.assign(key.shadow.camera,{left:-560,right:560,top:760,bottom:-760,near:100,far:4000});key.shadow.bias=-.0006;key.shadow.normalBias=1.2;key.shadow.radius=3;sc.add(key,key.target);
const rim=new T.DirectionalLight('#7fb2ff',1.6);sc.add(rim,rim.target);const warm=new T.DirectionalLight('#ff8a3c',.45);sc.add(warm,warm.target);
// blueprint floor
const floor=new T.Mesh(new T.PlaneGeometry(5000,5000),new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{a:{value:1}},vertexShader:'varying vec3 p;void main(){vec4 w=modelMatrix*vec4(position,1.);p=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}',fragmentShader:'varying vec3 p;uniform float a;float g(vec2 q,float s,float w){vec2 f=abs(fract(q/s-.5)-.5)*s;vec2 d=fwidth(q)*1.+w;vec2 l=1.-smoothstep(vec2(0.),d,f);return max(l.x,l.y);}void main(){float r=length(p.xy);float v=g(p.xy,100.,.6)*.22+g(p.xy,500.,1.2)*.35;float k=exp(-r*r/7e5);float sh=exp(-pow(length(p.xy/vec2(300.,170.)),4.)*.7)*.75;gl_FragColor=vec4(mix(vec3(.25,.55,1.)*v*k,vec3(0.),sh),max(v*k,sh)*a);}'}));floor.position.z=-141;sc.add(floor);
const meta=await(await fetch('m.json')).json(),buf=await(await fetch('m.bin')).arrayBuffer();
const mat=(c,m,r,x={})=>new T.MeshStandardMaterial({color:c,metalness:m,roughness:r,...x});
const cast=(c,m,r)=>{const q=mat(c,m,r);q.onBeforeCompile=s=>{s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 oP;').replace('#include <begin_vertex>','#include <begin_vertex>\noP=position;');
s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 oP;float hh(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5);}float nn(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(hh(i),hh(i+vec3(1,0,0)),f.x),mix(hh(i+vec3(0,1,0)),hh(i+vec3(1,1,0)),f.x),f.y),mix(mix(hh(i+vec3(0,0,1)),hh(i+vec3(1,0,1)),f.x),mix(hh(i+vec3(0,1,1)),hh(i+vec3(1,1,1)),f.x),f.y),f.z);}').replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nfloat n1=nn(oP*.55),n2=nn(oP*.02+7.);roughnessFactor=clamp(roughnessFactor+(n1-.5)*.12+(n2-.5)*.16,.12,1.);diffuseColor.rgb*=.92+.05*n1+.11*n2;').replace('#include <normal_fragment_maps>','#include <normal_fragment_maps>\nnormal=normalize(normal+(vec3(nn(oP*.6+3.),nn(oP*.6+19.),nn(oP*.6+41.))-.5)*.055);')};return q};
const cutM=mat('#c4200d',.0,.7,{envMapIntensity:.45,side:T.DoubleSide});
const Mt={block:cast('#8b929b',.75,.42),head:cast('#a7adb5',.8,.38),cover:mat('#d2331a',.12,.3),pan:cast('#3b4149',.6,.45),crank:mat('#b9c0c8',1,.24),cam:mat('#c4cad1',1,.22),piston:mat('#e4e8ec',.95,.26),rings:mat('#3b4046',.9,.35),rod:mat('#76808d',1,.36),valve:mat('#dfe4e8',1,.18),bucket:mat('#8c949c',1,.28),spring:mat('#f0a92e',.6,.32),cam_gear:mat('#e29a35',.85,.3),dark:mat('#23272d',.6,.38),fly:mat('#7e858d',1,.34),spark:mat('#f6f5f0',.05,.25),coil:mat('#1b1e22',.1,.45),intake:cast('#b9bfc6',.8,.33),filter:mat('#1c5fe0',.2,.28),alt:cast('#9da3aa',.8,.38),bolt:mat('#e3e7eb',1,.22),plug:mat('#d9ac3e',.95,.25),ex:mat('#ffffff',.95,.27,{vertexColors:true}),belt:mat('#1a1c20',0,.6,{side:T.DoubleSide}),mk1:mat('#f2c14a',0,.5,{emissive:'#5a3a00'}),mk2:mat('#d8dde2',0,.5),tooth:mat('#2a2d31',0,.7)};
const map={block:'block',head:'head',cover:'cover',pan:'pan',crank:'crank',cam_in:'cam',cam_ex:'cam',piston:'piston',rings:'rings',rod:'rod',valve:'valve',bucket:'bucket',cam_gear:'cam_gear',crank_gear:'dark',alt_pulley:'dark',flywheel:'fly',spark:'spark',coil:'coil',intake:'intake',filter:'filter',alternator:'alt',bolt:'bolt',plug:'plug',exhaust:'ex',filler:'coil'};
const G={};for(const n in meta){const[o,l]=meta[n];const a=new Float32Array(buf,o,l);const ax=n.endsWith('_x')?0:n.endsWith('_y')?1:-1;const A=[],B=[];
 for(let i=0;i<l;i+=9){let c=false;if(ax==0){const v=n.startsWith('crank')?-150.5:n.startsWith('cam')?-162.5:-154;c=[0,3,6].every(k=>Math.abs(a[i+k]-v)<.05)||(/head|cover/.test(n)&&([0,3,6].every(k=>Math.abs(a[i+k]+138)<.05&&Math.abs(a[i+k+1])<13.2)||[1,4,7].every(k=>Math.abs(Math.abs(a[i+k])-13)<.05)&&[0,3,6].every(k=>a[i+k]<-137.9)))}
  if(ax==1)c=[1,4,7].every(k=>Math.abs(a[i+k])<.05);const t=c?B:A;for(let k=0;k<9;k++)t.push(a[i+k])}
 const mk=x=>{let g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(x,3));return toCreasedNormals(g,.62)};
 G[n]=[mk(A),B.length?mk(B):null];
 if(n=='exhaust'){const p=G[n][0].attributes.position,c=new Float32Array(p.count*3),st=[[284,'#c9a15a'],[250,'#b9763a'],[215,'#8a4a6a'],[175,'#3f5fa8'],[130,'#6f8fb0'],[60,'#a9a498'],[-40,'#b5b0a6']].map(([z,h])=>[z,new T.Color(h)]);for(let i=0;i<p.count;i++){const z=p.getZ(i);let k=0;while(k<st.length-2&&z<st[k+1][0])k++;const q=st[k][1].clone().lerp(st[k+1][1],cl((st[k][0]-z)/(st[k][0]-st[k+1][0])));q.toArray(c,i*3)}G[n][0].setAttribute('color',new T.BufferAttribute(c,3))}}
const mesh=(n,mm)=>{const g=new T.Group();g.userData.geo=n;const b=n.replace(/_[xy]$/,'');const m=new T.Mesh(G[n][0],mm||Mt[map[b]]);m.castShadow=m.receiveShadow=true;g.add(m);if(G[n][1]){const c=new T.Mesh(G[n][1],cutM);c.receiveShadow=true;g.add(c)}return g};
const E=new T.Group();sc.add(E);const P={};const add=(k,o,par=E)=>{P[k]=o;par.add(o);return o};
for(const n of['block','head','cover','pan','exhaust','intake','filter','alternator','filler'])add(n,mesh(n));
for(const n of['block','head','cover','pan'])for(const v of'xy')add(n+'_'+v,mesh(n+'_'+v)).visible=false;
const X=[-138,-46,46,138],OFF=[0,540,180,360],PH=[0,180,180,0];
add('crankG',new T.Group());P.crankG.add(P.crankF=mesh('crank'),P.crankX=mesh('crank_x'));add('crank_gear',mesh('crank_gear'),P.crankG);add('fly',mesh('flywheel'),P.crankG);
const cams={};for(const[s,g]of[['in',1],['ex',-1]]){const q=add('cam_'+s,new T.Group());q.userData.p=[0,g*55.33,330.06];q.add(P['camF'+s]=mesh('cam_'+s),P['camX'+s]=mesh('cam_'+s+'_x'),P['gear_'+s]=mesh('cam_gear'))}
add('altp',mesh('alt_pulley'));
P.cyl=X.map((x,i)=>{const o={};o.piston=mesh('piston');o.piston.add(mesh('rings'));o.rod=mesh('rod');E.add(o.piston,o.rod);o.spark=mesh('spark');o.coil=mesh('coil');o.spark.position.x=o.coil.position.x=x;E.add(o.spark,o.coil);return o});
const helix=(()=>{const pts=[];const n=5.6;for(let i=0;i<=110;i++){const u=i/110,a=u*n*2*PI;pts.push(new T.Vector3(10*Math.cos(a),10*Math.sin(a),u))}const c=new T.CatmullRomCurve3(pts);const g=new T.BufferGeometry();const pos=[],idx=[];const N=150,M=7;for(let i=0;i<=N;i++){const u=i/N,a=u*n*2*PI;for(let j=0;j<M;j++){const b=j/M*2*PI,r=10+1.5*Math.cos(b);pos.push(r*Math.cos(a),r*Math.sin(a),u*26+1.5*Math.sin(b)+1.5);if(i<N){const p=i*M+j,q=i*M+(j+1)%M;idx.push(p,p+M,q,q,p+M,q+M)}}}g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setIndex(idx.map((_,k)=>idx[k-k%3+[0,2,1][k%3]]));g.computeVertexNormals();return g})();
P.val=[];for(let i=0;i<4;i++)for(const[s,g]of[['in',1],['ex',-1]])for(const d of[-16,16]){const q=new T.Group();q.position.set(X[i]+d,g*16,222);q.rotation.x=-g*20*D;const v=mesh('valve'),b=mesh('bucket'),sp=new T.Mesh(helix,Mt.spring);sp.castShadow=sp.receiveShadow=true;v.add(b);q.add(v,sp);E.add(q);P.val.push({q,v,sp,i,s,g,d})}
P.bolts=new T.Group();for(const y of[-98,98])for(let i=0;i<5;i++){const b=mesh('bolt');b.position.set(-184+92*i,y,338.4);P.bolts.add(b)}E.add(P.bolts);
P.plugs=new T.Group();for(const x of[-138,46,138]){const b=mesh('plug');b.position.set(x,-58,158);P.plugs.add(b)}E.add(P.plugs);
// belts
function belt(cs,x0,w,tn,th){const n=cs.length,seg=[];const dir=a=>[-Math.sin(a),Math.cos(a)];const nn=[];for(let i=0;i<n;i++){const a=cs[i],b=cs[(i+1)%n],dx=b[0]-a[0],dz=b[1]-a[1],L=Math.hypot(dx,dz),u=[dx/L,dz/L],A=(a[2]-b[2])/L;for(const s of[1,-1]){const B=s*Math.sqrt(1-A*A),N=[A*u[0]-B*u[1],A*u[1]+B*u[0]];if(-N[1]*dx+N[0]*dz>0)nn[i]=N}}
 const pts=[];for(let i=0;i<n;i++){const Np=nn[(i+n-1)%n],Nn=nn[i];let a0=Math.atan2(-Np[0],Np[1]),a1=Math.atan2(-Nn[0],Nn[1]);while(a1<a0)a1+=2*PI;const k=Math.max(3,Math.ceil((a1-a0)*14));for(let j=0;j<=k;j++){const d=dir(a0+(a1-a0)*j/k);pts.push([cs[i][0]+cs[i][2]*d[0],cs[i][1]+cs[i][2]*d[1],d[0],d[1]])}}
 const m=pts.length,len=[0];for(let i=0;i<m;i++){const a=pts[i],b=pts[(i+1)%m];len.push(len[i]+Math.hypot(a[0]-b[0],a[1]-b[1]))}const LL=len[m];
 const pos=[],idx=[];for(let i=0;i<=m;i++){const p=pts[i%m];for(const[x,r]of[[x0,0],[x0,th],[x0+w,th],[x0+w,0]])pos.push(x,p[0]+p[2]*r,p[1]+p[3]*r)}for(let i=0;i<m;i++)for(let j=0;j<4;j++){const a=i*4+j,b=i*4+(j+1)%4;idx.push(a,b,a+4,b,b+4,a+4)}
 let g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setIndex(idx);g=toCreasedNormals(g.toNonIndexed(),.6);const grp=new T.Group(),me=new T.Mesh(g,Mt.belt);me.castShadow=me.receiveShadow=true;grp.add(me);
 const at=s=>{s=((s%LL)+LL)%LL;let i=0,hi=m;while(hi-i>1){const q=(i+hi)>>1;if(len[q]<=s)i=q;else hi=q}const a=pts[i],b=pts[(i+1)%m],t=(s-len[i])/Math.max(1e-6,len[i+1]-len[i]);return[mix(a[0],b[0],t),mix(a[1],b[1],t),mix(a[2],b[2],t),mix(a[3],b[3],t)]};
 const im=new T.InstancedMesh(new T.BoxGeometry(tn.w,tn.a,tn.b),tn.m,tn.n);grp.add(im);const M4=new T.Matrix4(),Q=new T.Quaternion(),ax=new T.Vector3(1,0,0),V=new T.Vector3(),O=new T.Vector3(1,1,1);
 grp.userData.set=s=>{for(let i=0;i<tn.n;i++){const p=at(s+i*LL/tn.n);Q.setFromAxisAngle(ax,Math.atan2(-p[2],p[3]));V.set(x0+w/2,p[0]+p[2]*tn.r,p[1]+p[3]*tn.r);M4.compose(V,Q,O);im.setMatrixAt(i,M4)}im.instanceMatrix.needsUpdate=true;im.computeBoundingSphere()};return grp}
P.belt1=belt([[0,0,26.3],[55.33,330.06,51.3],[-55.33,330.06,51.3]],-221,16,{n:112,w:15,a:3.4,b:2.2,r:-.7,m:Mt.tooth},3);
{const mk=belt([[0,0,26.3],[55.33,330.06,51.3],[-55.33,330.06,51.3]],-221,16,{n:14,w:10,a:7,b:.6,r:3.1,m:Mt.mk1},3);mk.children[0].visible=false;P.belt1b=mk}
P.belt2=belt([[0,0,59.5],[158,92,25.5]],-247,17,{n:10,w:12,a:9,b:.6,r:4.4,m:Mt.mk2},4.2);
E.add(P.belt1,P.belt1b,P.belt2);
// gas sheets
const gasFS='varying vec3 p;uniform vec3 c;uniform float a,t,burn;uniform vec4 b;float h(vec2 q){return fract(sin(dot(q,vec2(127.1,311.7)))*43758.5);}float n(vec2 q){vec2 i=floor(q),f=fract(q);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}void main(){vec2 q=p.xy;float v=n(q*.06+vec2(0.,-t*2.))*.6+n(q*.13+vec2(t*1.5,-t*3.))*.4;vec3 k=c*(.75+.5*v);float al=a*(.7+.5*v);if(burn>0.){float z=(q.y-b.x)/max(1.,b.y-b.x);float f=smoothstep(1.35-burn*1.6,1.6-burn*1.0,z+v*.35-.1+burn*.2);vec3 fire=mix(vec3(1.,.22,.02),vec3(1.,.86,.45),smoothstep(.35,.95,v+z*.35));k=mix(k,fire*1.5,f);al=mix(al,.93,f);}gl_FragColor=vec4(k,al);}';
const mkGas=()=>{const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(new Float32Array(15),3));g.setIndex([0,1,2,0,2,3,3,2,4]);const m=new T.Mesh(g,new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,uniforms:{c:{value:new T.Color()},a:{value:.5},t:{value:0},burn:{value:0},b:{value:new T.Vector4()}},vertexShader:'varying vec3 p;attribute vec2 k;void main(){p=vec3(k,0.);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:gasFS}));m.frustumCulled=false;g.setAttribute('k',new T.Float32BufferAttribute(new Float32Array(10),2));E.add(m);return m};
const gas=[0,1,2,3].map(mkGas),gasX=mkGas();
function setGas(m,axis,cx,crown,w,cyc,t,op){const p=m.geometry.attributes.position,k=m.geometry.attributes.k;const L=[[-w,crown],[w,crown],[w,214],[-w,214],[0,227.5]];if(axis=='y'){L[4]=null}const v=axis=='x'?L:[[-w,crown],[w,crown],[w,226],[-w,226],[0,226]];v.forEach(([a,z],i)=>{axis=='x'?p.setXYZ(i,-153.6,a,z):p.setXYZ(i,cx+a,-.4,z);k.setXY(i,a+cx,z)});p.needsUpdate=k.needsUpdate=true;const u=m.material.uniforms;u.t.value=t;u.b.value.set(crown,227,0,0);
 const blue=new T.Color('#2f8dff'),pur=new T.Color('#7a5cff'),hot=new T.Color('#ff5a12'),gr=new T.Color('#8b8f98');let c,a,b=0;if(cyc<180){b=cl(cyc/22+.12);c=hot;a=.8*(1-ss(110,185,cyc)*.45);b*=1-ss(95,180,cyc)*.75}else if(cyc<360){c=hot.clone().lerp(gr,ss(180,235,cyc));a=mix(.5,.3,ss(180,330,cyc))}else if(cyc<540){c=blue;a=.38*ss(360,400,cyc)}else{c=blue.clone().lerp(pur,ss(560,715,cyc));a=mix(.38,.8,ss(540,715,cyc))}
 u.c.value.copy(c);u.a.value=a*op;u.burn.value=b;m.visible=op>0;m.material.opacity=op}
// particles
const NP=190,pg=new T.IcosahedronGeometry(1,1),pm=new T.InstancedMesh(pg,new T.MeshStandardMaterial({roughness:.35,metalness:0,emissive:'#ffffff',emissiveIntensity:0}),NP);pm.material=new T.MeshBasicMaterial({toneMapped:false});pm.frustumCulled=false;for(let i=0;i<NP;i++)pm.setColorAt(i,new T.Color());E.add(pm);
const portPath=[[150,277],[88,264],[40,253],[27,246],[17,222],[12,210]];const pp=u=>{const k=cl(u)*(portPath.length-1),i=Math.min(portPath.length-2,Math.floor(k)),f=k-i;return[mix(portPath[i][0],portPath[i+1][0],f),mix(portPath[i][1],portPath[i+1][1],f)]};
function particles(cyc,crown,t,op){const M=new T.Matrix4(),h=214-crown;for(let i=0;i<NP;i++){const fuel=i%6==0,ry=(rnd(i,1)*2-1)*33,rz=.06+.9*rnd(i,2),x=-158-10*rnd(i,3);let y,z,s=fuel?2.7:2.1,c;const wob=1.6;const iy=ry+wob*Math.sin(t*3+i),iz=crown+rz*h+wob*Math.cos(t*2.6+i*1.7)*Math.min(1,h/30);
 let vis=1;if(cyc>=360&&cyc<560){const e=368+165*rnd(i,4),u=(cyc-e+60)/60;if(u<0){vis=0;y=z=0}else if(u<1){const q=pp(u);const j=(rnd(i,5)-.5)*13*(1-u*.5);y=q[0]+j*.35;z=q[1]+j}else{const k=ss(1,1.9,u);const q=pp(1);y=mix(q[0]+(rnd(i,5)-.5)*16,iy,k);z=mix(Math.max(q[1],crown+3),iz,k)}c=fuel?'#ffb52e':'#6db8ff'}
 else if(cyc>=560||cyc<200){y=iy;z=iz;const b=cyc<200?ss(2,26,cyc):0;c=new T.Color(fuel?'#ffb52e':'#8a86ff');if(cyc<560||cyc>700||cyc<200)c.lerp(new T.Color('#fff0b0'),b);if(cyc<200)c.lerp(new T.Color('#ff7a2a'),ss(70,190,cyc));if(cyc<200)s*=1+.4*b}
 else{const e=196+140*(1-rnd(i,6)),u=(cyc-e)/52;c=new T.Color('#ff7a2a').lerp(new T.Color('#9aa0aa'),ss(195,250,cyc));if(u<0){y=iy;z=iz}else if(u<.45){const k=ss(0,.45,u);y=mix(iy,-12,k);z=mix(iz,Math.max(210,crown+3),k)}else if(u<1.35){const q=pp(1-(u-.45)/.9);const j=(rnd(i,5)-.5)*13;y=-q[0]+j*.3;z=q[1]+j;s*=1.15}else{vis=0;y=z=0}}
 s*=vis*op;M.makeScale(s,s,s);M.setPosition(x,y,z);pm.setMatrixAt(i,M);pm.setColorAt(i,c instanceof T.Color?c:new T.Color(c||'#fff'))}pm.instanceMatrix.needsUpdate=pm.instanceColor.needsUpdate=true;pm.visible=op>0}
const flash=new T.PointLight('#ff9a40',0,700,1.4);E.add(flash);
const glowTex=(()=>{const c=document.createElement('canvas');c.width=c.height=256;const x=c.getContext('2d'),g=x.createRadialGradient(128,128,0,128,128,128);g.addColorStop(0,'rgba(255,255,255,1)');g.addColorStop(.18,'rgba(255,215,140,.75)');g.addColorStop(.5,'rgba(255,120,30,.22)');g.addColorStop(1,'rgba(255,80,0,0)');x.fillStyle=g;x.fillRect(0,0,256,256);return new T.CanvasTexture(c)})();
const glows=[0,1,2,3].map(()=>{const s=new T.Sprite(new T.SpriteMaterial({map:glowTex,blending:T.AdditiveBlending,depthWrite:false,depthTest:false,transparent:true}));E.add(s);return s});
const slicer=new T.Mesh(new T.PlaneGeometry(560,760),new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,blending:T.AdditiveBlending,uniforms:{a:{value:0}},vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec2 u;uniform float a;void main(){vec2 e=min(u,1.-u);float b=1.-smoothstep(0.,.012,min(e.x*.74,e.y));vec2 g=abs(fract(u*vec2(14.,19.))-.5);float l=smoothstep(.46,.5,max(g.x,g.y));gl_FragColor=vec4(vec3(1.,.42,.2),(.10+b*.9+l*.2)*a);}'}));slicer.rotation.y=PI/2;slicer.position.set(-154,0,110);E.add(slicer);
const clip=new T.Plane(new T.Vector3(1,0,0),1e4);for(const k in Mt)Mt[k].clippingPlanes=null;
// ---------- timeline
const WP=await(await fetch('warp.json')).json();const tau=window.tau=t=>{const n=WP.n,o=WP.o;let i=0;while(i<n.length-2&&t>=n[i+1])i++;return o[i]+(t-n[i])/(n[i+1]-n[i])*(o[i+1]-o[i])};let RT=0;
const V=window.VO={hook:.25,hook2:3.95,ex1:7.0,ex2:10.55,cut:14.7,s1:17.6,s2:22.2,s3:25.6,s4:30.8,all:34.6,end:39.7},DUR=window.DUR=45;
const TX=await(await fetch('subs.json')).json();
const key4=(t,k)=>{let i=0;while(i<k.length-1&&t>=k[i+1][0])i++;if(i==k.length-1)return k[i].slice(1);if(t<k[0][0])return k[0].slice(1);const e=ez(k[i][0],k[i+1][0],t);return k[i].slice(1).map((v,j)=>mix(v,k[i+1][j+1],e))};
// crank angle over time
const FAST=1250; // deg/s
function theta(t){const S1=17.6;
 if(t<4.4)return t*FAST; let a=4.4*FAST;
 if(t<6){const u=t-4.4;const v=FAST*(u-u*u/3.2);return a+v} a+=FAST*.8; // slow to stop at 6
 const base=Math.ceil((a-360)/720)*720+360; // land at intake TDC
 if(t<S1){return mix(a,base,ez(13.9,16.4,t))}
 const K=[[17.6,360],[18.3,372],[21.55,540],[22.0,546],[25.0,716],[26.75,720],[27.25,748],[29.9,892],[30.7,900],[31.2,908],[34.1,1076],[34.6,1090]];
 if(t<34.6){let i=0;while(t>=K[i+1][0])i++;const u=(t-K[i][0])/(K[i+1][0]-K[i][0]);const sm=(n)=>{const g=(j)=>j<=0||j>=K.length-1?0:(K[j+1][1]-K[j-1][1])/(K[j+1][0]-K[j-1][0]);return g(n)};const h=K[i+1][0]-K[i][0],m0=sm(i)*h,m1=sm(i+1)*h,u2=u*u,u3=u2*u;let m0c=m0,m1c=m1;const d=K[i+1][1]-K[i][1];m0c=Math.min(m0,3*d);m1c=Math.min(m1,3*d);return base-360+(2*u3-3*u2+1)*K[i][1]+(u3-2*u2+u)*m0c+(-2*u3+3*u2)*K[i+1][1]+(u3-u2)*m1c}
 a=base+730; // scene E, fires: 1,3,4,2 at words
 const F=window.FIRE,b0=base-360+1080; // cyl1 fire at multiple of 720 => b0+360
 if(t<40.15){const k=[[34.6,b0+10],[35.9,b0+360-50],[F[0],b0+360],[F[1],b0+540],[F[2],b0+720],[F[3],b0+900],[40.15,b0+900+400]];let i=0;while(i<k.length-2&&t>=k[i+1][0])i++;return mix(k[i][1],k[i+1][1],cl((t-k[i][0])/(k[i+1][0]-k[i][0])))}
 const u=t-40.15,b=b0+1300;const rev=Math.max(0,u-3.1);return b+u*FAST+ (rev>0?FAST*.9*(rev-Math.sin(rev*2.2)/2.2*.6):0)}
window.FIRE=[36.5,37.0,37.5,38.05];window.theta=theta;
const vis=(o,b)=>{o.visible=b};
const cv=document.createElement('canvas');cv.width=W;cv.height=H;document.body.append(cv);const c2=cv.getContext('2d');await document.fonts.load('800 40px M');await document.fonts.load('900 40px M');
const wp=(x,y,z)=>{const v=new T.Vector3(x,y,z).project(cam);return[(v.x*.5+.5)*W,(-v.y*.5+.5)*H]};
function draw3d(t){const th=theta(t),mode=t<16.35?'full':t<34.45?'x':t<40.15?'y':'full';
 const ex=t>3.9&&t<16?back(4.3,6.6,t)*(1-ez(13.9,15.3,t)):0, e2=t>3.9&&t<16?ez(4.0,5.4,t)*(1-ez(14.2,15.5,t)):0;
 const run=mode=='full'&&ex<.001;
 for(const n of['block','head','cover','pan']){vis(P[n],mode=='full');vis(P[n+'_x'],mode=='x');vis(P[n+'_y'],mode=='y')}
 vis(P.crankF,mode!='x');vis(P.crankX,mode=='x');vis(P.crank_gear,mode!='x');vis(P.fly,mode!='x');
 for(const s of['in','ex']){vis(P['camF'+s],mode!='x');vis(P['camX'+s],mode=='x');vis(P['gear_'+s],mode!='x')}
 vis(P.cam_ex,mode!='y');for(const k of['exhaust','filter','plugs'])vis(P[k],mode=='full');for(const k of['intake','alternator','altp'])vis(P[k],mode=='full');vis(P.filler,mode=='full'||mode=='y');vis(P.bolts,mode=='full');vis(P.belt1,mode=='full'&&ex<.02);vis(P.belt1b,mode=='full'&&ex<.02);vis(P.belt2,mode=='full'&&ex<.02);
 // exploded offsets
 const Z={pan:-260,crank:-150,pist:285,head:330,val:455,cam:560,cover:660,spark:560,coil:830};
 P.pan.position.z=Z.pan*ex;P.crankG.position.z=Z.crank*ex;P.crankG.rotation.x=th*D;P.fly.position.x=110*ex;P.crank_gear.position.x=-70*ex;
 P.head.position.z=Z.head*ex;P.cover.position.z=P.filler.position.z=P.bolts.position.z=Z.cover*ex;P.bolts.position.z+=40*ex;
 P.exhaust.position.set(-900*e2,-160*Math.min(1,e2*3),-0*e2);P.intake.position.set(900*e2,200*e2,150*e2);P.filter.position.set(500*e2,-200*Math.min(1,e2*3),-300*e2);P.alternator.position.set(-700*e2,300*e2,-100*e2);P.plugs.position.y=0;
 P.altp.position.copy(P.alternator.position).add(new T.Vector3(0,158,92));P.altp.rotation.x=th*D*2.3;vis(P.exhaust,P.exhaust.visible&&e2<.97);vis(P.intake,P.intake.visible&&e2<.97);vis(P.filter,P.filter.visible&&e2<.97);vis(P.alternator,P.alternator.visible&&e2<.97);vis(P.altp,P.altp.visible&&e2<.97);
 for(const s of['in','ex']){const q=P['cam_'+s];q.position.set(...q.userData.p);q.position.z+=Z.cam*ex;q.position.y+=(s=='in'?40:-40)*ex;q.rotation.x=th*D/2;P['gear_'+s].position.x=-40*ex}
 const crowns=[];P.cyl.forEach((o,i)=>{const a=(th+PH[i])*D,y=-42*Math.sin(a),z=42*Math.cos(a),pz=z+Math.sqrt(19600-y*y);crowns.push(pz+32);o.piston.position.set(X[i],0,pz+Z.pist*ex);o.rod.position.set(X[i],y,z+Z.pist*ex);o.rod.rotation.x=Math.asin(y/140);o.spark.position.z=Z.spark*ex;o.coil.position.z=Z.coil*ex;const hid=mode=='x'&&i>0;vis(o.piston,!hid);vis(o.rod,!hid);vis(o.spark,!hid);vis(o.coil,!hid)});
 const cy=i=>(((th-OFF[i])%720)+720)%720;
 for(const v of P.val){let d=(cy(v.i)-(v.s=='in'?465:255))/2;while(d>180)d-=360;while(d<-180)d+=360;const l=Math.max(0,18*Math.cos(d*D)-9)*(Math.abs(d)<61?1:0);v.v.position.z=-l;v.sp.position.z=47;v.sp.scale.z=(30-l-1)/30;v.q.position.set(X[v.i]+v.d,v.g*(16+30*ex),222+Z.val*ex);vis(v.q,!(mode=='y'&&v.g<0)&&!(mode=='x'&&v.i>0))}
 if(P.belt1.visible){P.belt1.userData.set(th*D*26.3);P.belt1b.userData.set(th*D*26.3);P.belt2.userData.set(th*D*59.5)}
 // slicing
 const sl=ez(15.35,16.3,t);if(t>15.2&&t<16.35){clip.constant=mix(300,154,sl);for(const k in Mt)Mt[k].clippingPlanes=[clip]}else for(const k in Mt)if(Mt[k].clippingPlanes)Mt[k].clippingPlanes=null;
 slicer.position.x=mix(-300,-155,sl);slicer.material.uniforms.a.value=ss(15.2,15.45,t)*(1-ss(16.35,16.9,t));slicer.visible=slicer.material.uniforms.a.value>0;
 // gas
 gasX.visible=pm.visible=false;gas.forEach(g=>g.visible=false);glows.forEach(g=>g.visible=false);flash.intensity=0;bg.material.uniforms.f.value=0;let shake=0;
 if(mode=='x'){const c=cy(0),o=ss(17.2,17.7,t);setGas(gasX,'x',0,crowns[0],36.4,c,t,o);particles(c,crowns[0],t,o);
  const sp=t>26.3&&t<30.8;if(sp){const u=t-26.72,f=u<0?.28*(Math.sin(t*90)>0?1:.35)*ss(-.4,-.2,u):Math.exp(-u*1.5);const g=glows[0];g.visible=true;g.position.set(-175,0,u<0?219:Math.max(crowns[0]+8,200));const s=u<0?46:80+150*Math.exp(-u*2.4);g.scale.set(s,s,1);g.material.opacity=cl(u<0?.95*f*3:f*1.1);flash.position.set(-190,0,205);flash.intensity=u<0?1e4*f:7e4*f;bg.material.uniforms.f.value=u<0?0:.45*Math.exp(-u*3);shake=u>0?9*Math.exp(-u*5):0}}
 if(mode=='y'){const o=ss(34.5,34.9,t);let mx=0;for(let i=0;i<4;i++){const c=cy(i);setGas(gas[i],'y',X[i],crowns[i],39.6,c,t+i,o);const f=c<150?Math.exp(-c/45):0;const g=glows[i];g.visible=f>.02;g.position.set(X[i],-30,212);const s=60+95*f;g.scale.set(s,s,1);g.material.opacity=cl(f*.95);if(f>mx){mx=f;flash.position.set(X[i],-60,205);flash.intensity=2.6e4*f}}shake=mx*2.5}
 if(run&&(t<4.3||t>40.15))shake=1.1;
 E.position.set(0,shake*Math.sin(t*131)*.6,shake*Math.sin(t*157+1));
 // camera: az, el, dist, tx, tz, fov
 let C;if(t<16.4)C=key4(t,[[0,-146,13,1900,0,205],[3.9,-124,18,2100,0,185],[6.7,-124,14,3150,0,235],[7.0,-124,13,2350,10,60],[10.35,-117,12,2250,10,70],[11.3,-119,17,2050,0,745],[13.8,-125,20,1980,0,760],[15.3,-150,16,1950,-40,125],[16.4,-170,7,1700,-100,125]]);
 else if(t<34.45)C=key4(t,[[16.4,-170,7,1700,-100,125],[17.6,-173.5,5,1440,-154,172],[21.7,-177,4.5,1400,-154,176],[25.2,-180,4,1080,-154,214],[26.7,-181.5,3.5,940,-154,232],[27.5,-182,4,1360,-154,178],[30.7,-185,4.5,1400,-154,176],[34.45,-188,5,1440,-154,172]]);
 else if(t<40.15)C=key4(t,[[34.45,-104,9,1980,-6,150],[36.4,-91,5,1860,-6,150],[40.15,-86,7,1830,-6,150]]);
 else C=key4(t,[[40.15,-66,14,2150,0,185],[45,-142,17,2020,0,190]]);
 if(t<4){const p=1-out(0,.55,t);C[2]+=p*-420}
 const[az,el,d,tx,tz]=C;cam.position.set(tx+d*Math.cos(az*D)*Math.cos(el*D),d*Math.sin(az*D)*Math.cos(el*D),tz+d*Math.sin(el*D));cam.lookAt(tx,0,tz);cam.updateMatrixWorld();cam.updateProjectionMatrix();
 const lz=ex>.3?tz:120;key.target.position.set(0,0,lz);if(mode=='x'){key.position.set(-1500,500,lz+1100);rim.position.set(-700,900,200);warm.position.set(-600,-900,100)}else{key.position.set(-900,-1300,lz+1500);rim.position.set(900,700,500);warm.position.set(900,-900,-100)}
 floor.position.z=-141+Z.pan*ex*1.0;floor.material.uniforms.a.value=mode=='x'?0:1;
 return{th,mode,ex,crowns,cy}}
const rr=(x,y,w,h,r)=>{c2.beginPath();c2.roundRect(x,y,w,h,r)};
function txt(s,x,y,z,{w=900,c='#fff',a='center',sh=1,sp=0}={}){c2.font=`${w} ${z}px M`;c2.textAlign=a;c2.textBaseline='middle';c2.letterSpacing=sp+'px';if(sh){c2.shadowColor='rgba(0,0,0,.65)';c2.shadowBlur=z*.25;c2.shadowOffsetY=z*.05}c2.fillStyle=c;c2.fillText(s,x,y);c2.shadowColor='transparent';c2.shadowBlur=0;c2.shadowOffsetY=0;c2.letterSpacing='0px'}
function pop(t,a,b,f){if(t<a||t>b)return;const s=back(a,a+.32,t),o=ss(a,a+.12,t)*(1-ss(b-.18,b,t));c2.save();c2.globalAlpha=o;f(s);c2.restore()}
function label(t,a,b,s,p3,lx,ly){pop(t,a,b,k=>{const p=wp(...p3);c2.font='800 42px M';const w=c2.measureText(s).width+52;const left=lx<W/2;const ex=left?lx+w:lx;c2.strokeStyle='#ff6a3c';c2.lineWidth=4;c2.beginPath();c2.moveTo(ex,ly);const g=out(a,a+.4,t);c2.lineTo(mix(ex,p[0],g),mix(ly,p[1],g));c2.stroke();c2.fillStyle='#ff6a3c';c2.beginPath();c2.arc(p[0],p[1],10*k,0,7);c2.fill();c2.save();c2.translate(lx+w/2,ly);c2.scale(k,k);rr(-w/2,-38,w,76,18);c2.fillStyle='rgba(10,16,28,.88)';c2.fill();c2.strokeStyle='#ff6a3c';c2.lineWidth=3;c2.stroke();txt(s,0,3,42,{w:800,sh:0});c2.restore()})}
const ST=[['1','ВПУСК','#4aa3ff'],['2','СЖАТИЕ','#9a7dff'],['3','РАБОЧИЙ ХОД','#ff7a2a'],['4','ВЫПУСК','#b4bac4']];
function overlay(t,I){
 pop(t,.1,3.7,k=>{c2.save();c2.translate(W/2,330);c2.scale(k,k);txt('100',0,0,250,{c:'#ff5a34'});c2.restore();txt('ВЗРЫВОВ В СЕКУНДУ',W/2,482,68);txt('на 3000 об/мин',W/2,554,38,{w:700,c:'#a9c4e8'})});
 pop(t,3.95,6.75,k=>{c2.save();c2.translate(W/2,300);c2.scale(k,k);txt('РАЗБИРАЕМ',0,0,112);c2.restore()});
 const e=I.ex;
 label(t,7.25,10.4,'КОЛЕНВАЛ',[-46,-50,-160],60,1370);label(t,8.45,10.4,'ШАТУНЫ',[138,P.cyl[3].rod.position.y,P.cyl[3].rod.position.z+72],690,1020);label(t,9.2,10.4,'4 ПОРШНЯ',[-138,-36,P.cyl[0].piston.position.z+4],60,330);
 label(t,11.35,13.85,'16 КЛАПАНОВ',[-62,-62,745],50,1270);label(t,12.35,13.85,'СВЕЧИ',[138,0,830],780,1270);label(t,12.95,13.85,'2 РАСПРЕДВАЛА',[-110,-95,890],50,330);
 pop(t,14.75,17.2,k=>{c2.save();c2.translate(W/2,300);c2.scale(k,k);txt('РАЗРЕЗ',0,0,150,{c:'#ff5a34'});c2.restore()});
 const sT=[17.45,21.75,25.2,30.72,34.45];for(let i=0;i<4;i++)pop(t,sT[i],sT[i+1],k=>{const[n,s,c]=ST[i];c2.save();c2.translate(W/2,262);c2.scale(k,k);c2.font='900 92px M';const w=c2.measureText(s).width,tw=w+150;c2.fillStyle=c;c2.beginPath();c2.arc(-tw/2+58,0,58,0,7);c2.fill();txt(n,-tw/2+58,5,76,{c:'#0a1020',sh:0});txt(s,-tw/2+150,4,92,{a:'left'});c2.restore()});
 if(t>17.6&&t<34.45){const o=ss(17.6,17.9,t)*(1-ss(34.2,34.45,t));c2.globalAlpha=o;for(let i=0;i<4;i++){const x=140+i*204,f=cl((t-sT[i])/(sT[i+1]-sT[i]));rr(x,366,188,12,6);c2.fillStyle='rgba(255,255,255,.18)';c2.fill();if(f>0){rr(x,366,Math.max(12,188*f),12,6);c2.fillStyle=ST[i][2];c2.fill()}}c2.globalAlpha=1}
 pop(t,18.4,21.6,k=>{const p=wp(-154,112,300);txt('воздух',60,p[1]-20,44,{w:800,c:'#8cc6ff',a:'left'});txt('+ топливо',60,p[1]+30,44,{w:800,c:'#ffc45a',a:'left'})});
 pop(t,23.2,25.15,k=>{const p=wp(-154,0,150);c2.save();c2.translate(W-150,1000);c2.scale(k,k);txt('×10',0,0,130,{c:'#c0adff'});txt('давим',0,-92,40,{w:800});c2.restore()});
 pop(t,26.72,28.3,k=>{c2.save();c2.translate(W/2,560);c2.rotate(-.05);c2.scale(k,k);txt('БАХ!',0,0,190,{c:'#ffd45c'});c2.restore()});
 pop(t,31.4,34.2,k=>{const p=wp(-154,-112,300);txt('дым',W-60,p[1]-20,44,{w:800,c:'#d5dae2',a:'right'});txt('наружу',W-60,p[1]+30,44,{w:800,c:'#d5dae2',a:'right'})});
 if(t>34.6&&t<40.15){pop(t,34.7,40.1,k=>{c2.save();c2.translate(W/2,262);c2.scale(k,k);txt('ПОРЯДОК РАБОТЫ',0,0,80);c2.restore()});const F=window.FIRE,ord=[0,2,3,1];for(let i=0;i<4;i++){const o=ord.indexOf(i),p=wp(X[i],-10,412),c=I.cy(i),hot=t>F[0]-.02&&c<170?Math.exp(-c/90):0,done=t>F[o]-.02;const k=back(34.8+i*.08,35.15+i*.08,t)*(1+.3*hot);if(k<=0)continue;c2.save();c2.translate(p[0],p[1]);c2.scale(k,k);c2.beginPath();c2.arc(0,0,48,0,7);c2.fillStyle=hot>.08?'#ff5a34':'rgba(12,20,34,.9)';c2.fill();c2.lineWidth=5;c2.strokeStyle=done?'#ff7a4a':'#5f7fa8';c2.stroke();txt(''+(i+1),0,4,58,{sh:0});c2.restore()}
  let xs=W/2-300;for(let o=0;o<4;o++){pop(t,F[o]-.03,40.1,k=>{c2.save();c2.translate(xs+o*200,1350);c2.scale(k,k);txt(''+(ord[o]+1),0,0,130,{c:'#ff7a4a'});c2.restore();if(o<3)txt('›',xs+o*200+100,1343,80,{c:'#ffffff'})})}}
 pop(t,40.4,45.3,k=>{c2.save();c2.translate(W/2,290);c2.scale(k,k);txt('M1LASH',0,0,170,{c:'#ff5a34',sp:4});c2.restore()});
 pop(t,42.4,45.3,k=>{const b=1+.04*Math.max(0,Math.sin((t-42.4)*7));c2.save();c2.translate(W/2,452);c2.scale(k*b,k*b);rr(-265,-56,530,112,56);c2.fillStyle='#fff';c2.fill();txt('ПОДПИШИСЬ',0,4,64,{c:'#0b1424',sh:0});c2.restore()});
 // captions
 {const t0=t;t=RT;for(const s of TX){if(t<s.a||t>=s.b)continue;const k=.86+.14*back(s.a,s.a+.18,t);c2.save();c2.translate(W/2,t0>34.5&&t0<40.15?1512:1500);c2.scale(k,k);let z=62;c2.font=`800 ${z}px M`;const ws=s.w;const words=ws.map(w=>w[0]);const sp=c2.measureText(' ').width;const lines=[[]];let lw=0;ws.forEach((w,i)=>{const m=c2.measureText(w[0]).width;if(lw+m>860&&lines.at(-1).length){lines.push([]);lw=0}lines.at(-1).push([w[0],w[1],m]);lw+=m+sp});lines.forEach((L,j)=>{const tot=L.reduce((a,b)=>a+b[2]+sp,-sp);let x=-tot/2;const y=(j-(lines.length-1)/2)*76;for(const[w,at,m]of L){c2.lineJoin='round';c2.lineWidth=14;c2.strokeStyle='rgba(6,10,18,.92)';c2.font=`800 ${z}px M`;c2.textAlign='left';c2.textBaseline='middle';c2.strokeText(w,x,y);c2.fillStyle=t>=at?'#ffffff':'#8fa3bf';c2.fillText(w,x,y);x+=m+sp}});c2.restore()}}
}
window.frame=(i,sub=1)=>{const t=i/FPS;let I;c2.globalAlpha=1;c2.globalCompositeOperation='source-over';for(let s=0;s<sub;s++){R.shadowMap.autoUpdate=false;R.shadowMap.needsUpdate=s==0;I=draw3d(t+(s/sub-.0)*(.55/FPS));R.render(sc,cam);c2.globalAlpha=1/(s+1);c2.drawImage(R.domElement,0,0)}c2.globalAlpha=1;
 const g=c2.createRadialGradient(W/2,H*.47,H*.28,W/2,H*.5,H*.66);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,'rgba(0,0,0,.5)');c2.fillStyle=g;c2.fillRect(0,0,W,H);
 const fl=t>26.72&&t<27.1?Math.exp(-(t-26.72)*14)*.5:0;if(fl>.01){c2.fillStyle=`rgba(255,226,170,${fl})`;c2.fillRect(0,0,W,H)}
 overlay(t,I);if(t>44.6){c2.fillStyle=`rgba(0,0,0,${ss(44.6,45,t)})`;c2.fillRect(0,0,W,H)}return cv.toDataURL('image/jpeg',.93)};
// ---- state export for Blender/Cycles
{let id=0;const reg=[];E.traverse(o=>{if(o.userData.geo)reg.push([o,o.userData.geo]);else if(o.geometry===helix)reg.push([o,'spring'])});for(const k of['belt1','belt2'])reg.push([P[k].children[0],k]);
const inst=[['tooth',P.belt1.children[1]],['mk1',P.belt1b.children[1]],['mk2',P.belt2.children[1]]];
const gj=g=>({p:Array.from(g.attributes.position.array).map(v=>+v.toFixed(3)),i:g.index?Array.from(g.index.array):null});
window.staticState=()=>({names:reg.map(r=>r[1]),spring:gj(helix),belt1:gj(P.belt1.children[0].geometry),belt2:gj(P.belt2.children[0].geometry),inst:inst.map(([n,m])=>({n,c:m.count,s:Object.values(m.geometry.parameters).slice(0,3)}))});
const V=o=>{for(let p=o;p;p=p.parent)if(!p.visible)return false;return true};
window.state=rt=>{const I=draw3d(tau(rt));sc.updateMatrixWorld(true);const o={v:[],m:[],inst:[],gas:null};reg.forEach(([q],i)=>{if(V(q)){o.v.push(i);const e=q.matrixWorld.elements;for(const k of[0,4,8,12,1,5,9,13,2,6,10,14])o.m.push(+e[k].toFixed(5))}});
if(P.belt1.visible)for(const[n,m]of inst){const a=m.instanceMatrix.array,L=[];for(let i=0;i<m.count;i++)L.push(+a[i*16+13].toFixed(3),+a[i*16+14].toFixed(3),+Math.atan2(a[i*16+6],a[i*16+5]).toFixed(4));o.inst.push({n,x:+a[12].toFixed(2),L})}
if(pm.visible){const L=[],c=new T.Color();const a=pm.instanceMatrix.array;for(let i=0;i<NP;i++){if(a[i*16]<=0){L.push(0,0,0,0,0,0,0);continue}pm.getColorAt(i,c);L.push(+a[i*16+12].toFixed(2),+a[i*16+13].toFixed(2),+a[i*16+14].toFixed(2),+a[i*16].toFixed(3),+c.r.toFixed(3),+c.g.toFixed(3),+c.b.toFixed(3))}o.pt=L}
o.mode=I.mode;o.ex=+I.ex.toFixed(4);o.crowns=I.crowns.map(v=>+v.toFixed(3));o.cyc=[0,1,2,3].map(i=>+I.cy(i).toFixed(2));const e=cam.matrixWorld.elements;o.cam=[0,4,8,12,1,5,9,13,2,6,10,14].map(k=>+e[k].toFixed(6));o.floor=floor.position.z;o.clip=(Mt.block.clippingPlanes?clip.constant:null);o.slice=slicer.visible?[slicer.position.x,slicer.material.uniforms.a.value]:null;o.flash=[flash.intensity,...flash.position.toArray()];return o}}
window.overlayPNG=i=>{RT=i/FPS;const t=tau(RT);const I=draw3d(t);cam.updateMatrixWorld();c2.clearRect(0,0,W,H);overlay(t,I);return cv.toDataURL('image/png')};
window.stateAll=(a,b)=>{const o={};for(let i=a;i<b;i++)o[i]=[state(i/FPS),state((i+.5)/FPS)];return JSON.stringify(o)};
window.ready=true;
