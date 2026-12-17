'use strict';
{
const $=id=>document.getElementById(id),PI=Math.PI,cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),mix=(a,b,t)=>a+(b-a)*t;
const ss=(a,b,x)=>{const t=cl((x-a)/(b-a));return t*t*(3-2*t);};
let kind='in';const NAME=n=>({front:TR('앞판','front'),base:TR('바닥','base'),back:TR('뒤판','back'),flap:kind==='in'?TR('날개','flap'):TR('뚜껑','flap')})[n];
let W,H,D,w,P,L,T=2,yaw=.34,pit=0,F=10;
/* 치수는 위 계산기 값. 겉봉투에는 작품이 든 속봉투가 들어간다 */
function size(){const c=cur;if(!c||c.H>400)return false;const o=kind==='out';W=c.W+(o?1:0);H=c.H+(o?1:0);D=cl(c.d+(o?.6:0),1,60);
 w=o?c.ow:c.iw;P=o?c.oh:c.ih;F=o?c.flap:10;L=P*2+2+F;return true;}

/* 장면: T 0 펼침 · 1 접음 · 2 테이프 · 3 작품 넣음 · 4 덮음 */
const pose=T=>({fold:ss(0,1,T),tape:ss(1.2,2,T),seam:ss(1,1.3,T),stand:ss(2,2.4,T),open:ss(2.1,2.5,T),art:ss(2.5,3,T),artIn:ss(2.35,2.5,T),shut:ss(3,3.4,T),flap:ss(3.3,4,T)});

/* 옆에서 본 단면: 바닥 가운데에서 앞·뒤로 걸어가며 꺾임을 쌓는다 */
const N=900;let pf,pb;
function profile(p){
 const hd=D/2,B=mix(1,hd+.3,p.open),qt=B+H+.4,qf=P+1,room=Math.max(.6,qf-qt),tilt=Math.asin(cl((hd-.1)/(room+.05),0,.95));
 const bend=(q,at,len)=>ss(at-len/2,at+len/2,q);
 const run=back=>{const end=back?qf+F:qf,ds=end/N,A=new Float32Array((N+1)*4),sg=back?-1:1;let y=0,z=0;
  for(let i=0;i<=N;i++){const q=i*ds;let a=PI/2*p.fold*bend(q,B,mix(.8,Math.min(2.4,hd),p.open))+tilt*p.shut*bend(q,qt,1);
   if(back&&q>qf)a+=mix(-.95*p.open*bend(q,qf+1.5,4),(1.5*PI-tilt*p.shut*bend(2*qf-q+1,qt,1)-PI/2-tilt*p.shut*bend(q,qt,1))*ss(qf,qf+1.3,q),p.flap);
   const dy=Math.sin(a),dz=Math.cos(a),off=back?.5*Math.max(1,L/110)*p.flap*ss(qf-.6,qf+.8,q):0; /* 바깥쪽 방향 = (-dz, dy) */
   A[i*4]=y-dz*off;A[i*4+1]=sg*(z+dy*off);A[i*4+2]=-dz;A[i*4+3]=sg*dy;
   y+=dy*ds;z+=dz*ds;}
  return {A,end};};
 pf=run(false);pb=run(true);p.hd=hd;p.qf=qf;
 /* 꺾이는 자리는 촘촘하게 나눈다: 큰 작품에서도 뚜껑이 앞판을 파고들지 않게 */
 const a=[],end=qf+F;for(const c of [-qt,-B,B,qt,qf+.6,2*qf-qt+1])for(let i=0;i<14;i++)a.push(cl(c+(i-6.5)*.22,-qf,end));
 const n=200-a.length;for(let i=0;i<=n;i++)a.push(-qf+i/n*(end+qf));p.vs=a.sort((x,y)=>x-y);}
const O=[0,0,0];
function surf(p,s,v,lift){ /* s 가로 자리, v 바닥 가운데에서 잰 길이(뒤쪽이 +) */
 const R=v<0?pf:pb,f=cl(Math.abs(v)/R.end)*N,i=Math.min(N-1,f|0),k=f-i,A=R.A,g=j=>mix(A[i*4+j],A[i*4+4+j],k);
 let y=g(0)+g(2)*lift,z=g(1)+g(3)*lift,x=s;
 const over=v>p.qf?mix(1-ss(0,6,v-p.qf),1,p.flap):1,wall=mix(1,p.hd+.2,p.open)*p.seam*over;
 if(wall>.02){const r=wall*.5,st=wall-r,arc=PI*r/2,e=w/2-Math.abs(s),X=w/2-st-arc+r,sg=Math.sign(s);let zz=wall;
  if(e<st){x=sg*X;zz=e;}else if(e<st+arc){const a=(e-st)/r;x=sg*(X-r+r*Math.cos(a));zz=st+r*Math.sin(a);}
  z=v<=p.qf||Math.abs(z)<wall?z*zz/wall:z-Math.sign(z)*(wall-zz);if(e<st+arc)x+=sg*(lift+(v>p.qf?.3*p.flap:0));}
 O[0]=x;O[1]=y;O[2]=z;return O;}

/* 3D */
let R;try{R=new THREE.WebGLRenderer({canvas:$('gl'),antialias:true,alpha:true});}catch(e){$('err').hidden=false;throw e;}
R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFSoftShadowMap;
const S=new THREE.Scene(),C=new THREE.PerspectiveCamera(26,1,5,4000),G=new THREE.Group();S.add(G);
S.add(new THREE.HemisphereLight(0xffffff,0xd8d2c8,2.0));
const sun=new THREE.DirectionalLight(0xffffff,1.35);sun.castShadow=true;sun.shadow.mapSize.set(1024,1024);sun.shadow.radius=5;sun.shadow.bias=-.002;sun.shadow.normalBias=.6;S.add(sun,sun.target);
const floor=new THREE.Mesh(new THREE.PlaneGeometry(4000,4000),new THREE.ShadowMaterial({opacity:.16}));floor.rotation.x=-PI/2;floor.position.y=-.15;floor.receiveShadow=true;S.add(floor);
function grid(nx,ny){const g=new THREE.BufferGeometry(),id=[],n=(nx+1)*(ny+1);g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(n*3),3));g.setAttribute('uv',new THREE.BufferAttribute(new Float32Array(n*2),2));
 for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const a=j*(nx+1)+i,b=a+1,c=a+nx+1,d=c+1;id.push(a,b,c,b,d,c);}g.setIndex(id);g.nx=nx;g.ny=ny;return g;}
const sheet=grid(44,200),cv=[0,1].map(()=>document.createElement('canvas')),tx=cv.map(c=>{const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;return t;});
/* 은박: 작은 조명 방을 비춰서 반짝이게 */
const room=new THREE.Scene();room.background=new THREE.Color(0x9c9fa3);
[[0,9,2,14,1,9,1.9],[-11,3,3,1,9,7,2.4],[10,1,6,1,10,3,2],[-4,-3,12,5,9,1,1.5],[5,-4,11,3,9,1,.9],[0,-9,0,24,1,24,.42]].forEach(([x,y,z,a,b,c,k])=>{const m=new THREE.Mesh(new THREE.BoxGeometry(a,b,c),new THREE.MeshBasicMaterial({color:new THREE.Color(k,k,k)}));m.position.set(x,y,z);room.add(m);});
const pm=new THREE.PMREMGenerator(R),env=pm.fromScene(room,.03).texture;pm.dispose();
const bc=document.createElement('canvas');bc.width=bc.height=256;{const c=bc.getContext('2d');c.fillStyle='#808080';c.fillRect(0,0,256,256);let r=7;const rnd=()=>(r=r*16807%2147483647)/2147483647;
 for(let i=0;i<520;i++){const x=rnd()*256,y=rnd()*256,l=8+rnd()*26,g=rnd()<.5?0:255;c.strokeStyle=`rgba(${g},${g},${g},.16)`;c.lineWidth=1.5+rnd()*3;for(const dx of[-256,0,256])for(const dy of[-256,0,256]){c.beginPath();c.moveTo(x+dx,y+dy);c.lineTo(x+dx+l,y+dy+(i%9-4));c.stroke();}}}
const bump=new THREE.CanvasTexture(bc);bump.wrapS=bump.wrapT=THREE.RepeatWrapping;
const foam=[[THREE.FrontSide,0],[THREE.BackSide,1]].map(([side,k])=>new THREE.MeshLambertMaterial({map:tx[k],side,shadowSide:THREE.DoubleSide}));
const foil=new THREE.MeshStandardMaterial({map:tx[1],side:THREE.BackSide,shadowSide:THREE.DoubleSide,metalness:.92,roughness:.3,envMap:env,envMapIntensity:.95,bumpMap:bump,bumpScale:2.4});
const skin=foam.map((mt,k)=>{const m=new THREE.Mesh(sheet,mt);m.frustumCulled=false;m.castShadow=!k;m.receiveShadow=true;G.add(m);return m;});
/* 테이프: 옆선, 입구, 날개(뚜껑) 세 변 */
const duct=new THREE.MeshLambertMaterial({color:0x8b8f94,side:THREE.DoubleSide,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2});
const strip=(nx,ny,fs,fv,up)=>{const g=grid(nx,ny),m=new THREE.Mesh(g,duct);m.frustumCulled=false;m.receiveShadow=true;G.add(m);return {g,m,fs,fv,up};};
const across=t=>{const c=t*2-1;return w/2*Math.sign(c)*(1-(1-Math.abs(c))**1.5);};
const tapes=[-1,1].flatMap(s=>[-1,1].map(v=>strip(8,90,(t,tw)=>s*(w/2-tw*t),(t,p)=>v*(.2+t*(P+.8)*p.tape),1))).concat([1,-1].flatMap(u=>[
 strip(44,4,(t,tw,p)=>across(t*p.tape),(t,p,tw)=>-(P+1)+t*tw,u),
 strip(44,4,(t,tw,p)=>across(t*p.tape),(t,p,tw)=>P+1+F-t*tw,u),
 ...[-1,1].map(s=>strip(6,40,(t,tw)=>s*(w/2-tw*t),(t,p)=>P+1+t*F*p.tape,u))]));
/* 예시 작품: 작품 크기와 비율이 가까운 것을 골라, 늘이거나 자르지 않고 빈 캔버스 가운데에 놓는다 */
const ac=document.createElement('canvas'),at=new THREE.CanvasTexture(ac);at.colorSpace=THREE.SRGBColorSpace;at.anisotropy=8;
const ART=[['art-e.jpg',1],['art-o.jpg',.6]].map(([u,r])=>({u,r,im:null}));
function hang(){const r=W/H,a=ART.reduce((x,y)=>Math.abs(Math.log(r/y.r))<Math.abs(Math.log(r/x.r))?y:x),k=1024/Math.max(W,H);
 if(!a.im){a.im=new Image();a.im.onload=()=>{hang();ask();};a.im.src=a.u;}
 ac.width=Math.round(W*k);ac.height=Math.round(H*k);const c=ac.getContext('2d');c.fillStyle='#f3efe6';c.fillRect(0,0,ac.width,ac.height);
 if(a.im.complete&&a.im.naturalWidth){const full=Math.abs(Math.log(r/a.r))<.03,m=full?0:Math.min(ac.width,ac.height)*.065,z=Math.min((ac.width-2*m)/a.im.naturalWidth,(ac.height-2*m)/a.im.naturalHeight),x=a.im.naturalWidth*z,y=a.im.naturalHeight*z;c.drawImage(a.im,(ac.width-x)/2,(ac.height-y)/2,x,y);}
 at.dispose();at.needsUpdate=true;}
const sc=document.createElement('canvas');sc.width=sc.height=512;{const c=sc.getContext('2d');c.fillStyle='#f6f6f3';c.fillRect(0,0,512,512);c.fillStyle='#8b8f94';c.fillRect(0,0,20,512);c.fillRect(492,0,20,512);c.fillRect(0,84,512,18);}
const st=new THREE.CanvasTexture(sc);st.colorSpace=THREE.SRGBColorSpace;
const wood=new THREE.MeshLambertMaterial({color:0xb98f5c}),face=new THREE.MeshLambertMaterial({map:at}),art=new THREE.Mesh(new THREE.BoxGeometry(1,1,1),[wood,wood,wood,wood,face,wood]);G.add(art);

/* 판마다 이름: 접어도 어느 판인지 알 수 있게 */
function paint(){const k=Math.min(1024/w,2048/L);cv.forEach((c,out)=>{c.width=Math.round(w*k);c.height=Math.round(L*k);const x=c.getContext('2d'),Y=u=>c.height-u*k;
 const o=kind==='out'&&out;x.fillStyle=o?'#d9dbdd':'#f6f6f3';x.fillRect(0,0,c.width,c.height);
 if(!out){x.strokeStyle='#8a8a86';x.lineWidth=.35*k;x.setLineDash([2*k,1.4*k]);[P,P+2,2*P+2].forEach(u=>{x.beginPath();x.moveTo(0,Y(u));x.lineTo(c.width,Y(u));x.stroke();});}
 const word=(n,u,fs,fx,fy)=>{x.save();x.translate(c.width/2,Y(u));x.scale(fx,fy);x.fillStyle=o?'#26282b':'#55565a';x.textAlign='center';x.textBaseline='middle';x.font=`700 ${fs*k}px Pretendard,"Apple SD Gothic Neo","Malgun Gothic",sans-serif`;x.fillText(NAME(n),0,0);x.restore();};
 const fs=Math.min(w*.17,P*.2);word('front',P/2,fs,1,out?-1:1);word('back',P*1.5+2,fs,out?-1:1,1);word('flap',L-F*.6,Math.min(fs,F*.38),1,out?-1:1);tx[out].dispose();tx[out].needsUpdate=true;});
 $('legend').innerHTML=[['front',P],['base',2],['back',P],['flap',F]].map(([n,v])=>`<li>${NAME(n)} <b>${v}</b></li>`).join('');}

const box=new THREE.Box3(),V=new THREE.Vector3(),M=new THREE.Matrix4();
function shape(T){const p=pose(T);profile(p);
 const rot=-PI/2*p.fold*(1-p.stand);G.rotation.x=rot;M.makeRotationX(rot);box.makeEmpty();
 const fill=(g,fs,fv,lift,uv)=>{const a=g.attributes.position.array,U=g.attributes.uv.array;let n=0;for(let j=0;j<=g.ny;j++)for(let i=0;i<=g.nx;i++,n++){const s=fs(i/g.nx),v=fv(j/g.ny),o=surf(p,s,v,lift);a[n*3]=o[0];a[n*3+1]=o[1];a[n*3+2]=o[2];if(uv){U[n*2]=s/w+.5;U[n*2+1]=(v+P+1)/L;box.expandByPoint(V.set(o[0],o[1],o[2]).applyMatrix4(M));}}
  g.attributes.position.needsUpdate=true;g.attributes.uv.needsUpdate=true;g.computeVertexNormals();};
 fill(sheet,t=>{const c=t*2-1;return w/2*Math.sign(c)*(1-(1-Math.abs(c))**1.5);},t=>p.vs[Math.round(t*200)],0,true);
 const tw=Math.min(2.5,w*.09,F*.3);tapes.forEach(({g,m,fs,fv,up})=>{m.visible=p.tape>.01;if(m.visible)fill(g,t=>fs(t,tw,p),t=>fv(t,p,tw),up*.14*Math.max(1,L/110));});
 art.visible=p.artIn>.01;art.scale.set(W,H,Math.max(.6,D-.6));art.position.set(0,H/2+.5+(1-p.art)*(H*1.2+16),0);
 G.position.y=-box.min.y;box.max.y-=box.min.y;box.min.y=0;box.max.y+=p.artIn*(1-p.art)*(H+12);return p;}
function aim(p,asp,yw,pt){const c=box.getCenter(new THREE.Vector3()),sz=box.getSize(new THREE.Vector3()),el=mix(1,.4,p.stand)+pt;
 const dir=new THREE.Vector3(Math.sin(yw)*Math.cos(el),Math.sin(el),Math.cos(yw)*Math.cos(el)),rt=new THREE.Vector3(Math.cos(yw),0,-Math.sin(yw)),upv=dir.clone().cross(rt);
 const tv=Math.tan(C.fov*PI/360),th=tv*asp;let dist=0;const A=sheet.attributes.position.array,n=A.length/3;for(let i=0;i<n+4;i+=i<n?11:1){if(i<n)V.set(A[i*3],A[i*3+1],A[i*3+2]).applyMatrix4(M);else V.set((i&1?.5:-.5)*W,box.max.y-G.position.y,(i&2?.5:-.5)*D);V.y+=G.position.y;V.sub(c);const d=V.dot(dir);dist=Math.max(dist,d+Math.abs(V.dot(rt))/th*1.1,d+Math.abs(V.dot(upv))/tv*1.16);}
 C.aspect=asp;C.position.copy(c).addScaledVector(dir,dist);C.lookAt(c);C.near=Math.max(1,dist-L*2);C.far=dist+L*4;C.updateProjectionMatrix();
 const r=Math.max(sz.x,sz.y,sz.z)*.8;sun.target.position.copy(c);sun.position.copy(c).add(V.set(-.6*r,1.05*r,1.5*r));const k=sun.shadow.camera;k.left=k.bottom=-r*1.2;k.right=k.top=r*1.2;k.near=.1;k.far=r*4;k.updateProjectionMatrix();}
const TXT=[[()=>TR('펼치기','Lay flat'),()=>TR(`${w} × ${L}로 잘라 펼쳐 놓습니다.`,`Cut to ${w} × ${L} and lay it flat.`)],
 [()=>TR('바닥 접기','Fold the base'),()=>TR('앞판을 뒤판 위로 접습니다. 바닥은 2cm 남깁니다.','Fold the front over the back. Leave 2 cm for the base.')],
 [()=>TR('양옆 붙이기','Tape the sides'),()=>TR('양옆을 테이프로 감싸 붙입니다.','Wrap both sides with tape.')],
 [()=>kind==='in'?TR('작품 넣기','Put the work in'):TR('속봉투 넣기','Put the sleeve in'),()=>kind==='in'?TR('세워서 작품을 위에서 넣습니다.','Stand it up and slide the work in from the top.'):TR('작품이 든 속봉투를 세워서 넣습니다.','Slide in the sleeve with the work inside.')],
 [()=>kind==='in'?TR('날개 덮기','Close the flap'):TR('뚜껑 덮기','Close the flap'),()=>kind==='in'?TR('날개를 앞으로 넘겨 덮습니다. 테이프는 안 붙입니다.','Fold the flap over the front. No tape.'):TR('뚜껑을 앞으로 넘겨 덮고 테이프로 닫습니다.','Fold the flap over the front and close it with tape.')]];
let now=-1,q=0;
function draw(){const g=$('gl'),cw=g.clientWidth,ch=g.clientHeight;if(!cw)return;R.setPixelRatio(Math.min(devicePixelRatio,2));R.setSize(cw,ch,false);aim(shape(T),cw/ch,yaw,pit);R.render(S,C);
 const k=T<.02?0:T<=1.02?1:T<=2.02?2:T<=3.02?3:4;if(k!==now){now=k;$('sayT').textContent=TXT[k][0]();$('sayD').textContent=TXT[k][1]();}}
const ask=()=>{if(!q)q=requestAnimationFrame(()=>{q=0;draw();});};
function all(){if(!size()){$('cut').textContent='–';return;}$('cut').textContent=`${w} × ${L}`;const o=kind==='out';if(!o)hang();face.map=o?st:at;wood.color.set(o?0x8b8f94:0xb98f5c);skin[1].material=o?foil:foam[1];paint();now=-1;draw();}

let on=false,last=0;const set=v=>{T=v;$('t').value=v;ask();},stop=()=>{on=false;$('play').textContent=TR('재생','Play');};
function tick(ms){if(!on)return;const dt=Math.min(.05,Math.max(0,ms-last)/1000);last=ms;set(Math.min(4,T+dt*(Math.abs(T-Math.round(T))<.04&&T>.04?.09:.5)));if(T>=4)stop();else requestAnimationFrame(tick);}
function go(){if(T>=4)T=0;on=true;$('play').textContent=TR('멈춤','Pause');last=performance.now();requestAnimationFrame(tick);}
$('play').onclick=()=>on?stop():go();$('langBtn').addEventListener('click',()=>{$('play').textContent=on?TR('멈춤','Pause'):TR('재생','Play');});
$('t').oninput=e=>{stop();T=+e.target.value;ask();};
let dr=null;const g=$('gl');g.onpointerdown=e=>{dr=[e.clientX,e.clientY];g.setPointerCapture(e.pointerId);};g.onpointermove=e=>{if(!dr)return;yaw-=(e.clientX-dr[0])*.008;if(e.pointerType==='mouse')pit=cl(pit+(e.clientY-dr[1])*.006,-.28,.6);dr=[e.clientX,e.clientY];ask();};g.onpointerup=g.onpointercancel=()=>{dr=null;};
g.onkeydown=e=>{const k={ArrowLeft:.15,ArrowRight:-.15}[e.key];if(k){yaw+=k;e.preventDefault();ask();}};
const ro=new ResizeObserver(ask);ro.observe(g);
let deb;window.pouch3d=k=>{if(k)kind=k;if(!on)stop();clearTimeout(deb);deb=setTimeout(all,k?0:200);};window.pouch=(v,y)=>{stop();yaw=y;set(v);};
kind=document.querySelector('.tabs [aria-pressed=true]').dataset.c;all();
}
