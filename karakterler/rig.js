/* ---------- Blender'da üretilen iskeletli karakterler (karakterler.js) ---------- */
const RL={x:0,z:0,kab:9,g:1,t:0};const RIGD={},RIGG={},RIGS=new Set(),RID={girl:'insan_cocuk',boy:'insan_cocuk'};
const hasRig=id=>!!(window.MYCAT_MODELS&&window.THREE&&window.MYCAT_MODELS[RID[id]||id]);
function rigParts(k){if(RIGD[k])return RIGD[k];const m=window.MYCAT_MODELS[k],o={};m.parts.forEach(p=>{const b=atob(p.d),u=new Uint8Array(b.length);for(let i=0;i<u.length;i++)u[i]=b.charCodeAt(i);const B=u.buffer,n=p.n;let q=0;
    const P=new Int16Array(B,0,n*3);q=n*6;const N=new Int8Array(B,q,n*3);q+=n*3;const C=new Uint8Array(B,q,n*4);q+=n*4;const I=new Uint8Array(B,q,n*4);q+=n*4;const W=new Uint8Array(B,q,n*4);q+=n*4;q+=q%2;const F=new Uint16Array(B,q,p.t*3);(o[p.ad]=o[p.ad]||[]).push({n,t:p.t,s:p.s,P,N,C,I,W,F,k:p.ad==='ayakkabi'||p.ad.startsWith('sac')?2:1})});return RIGD[k]=o}
const sl=v=>v<=0?0:Math.pow(v,2.2),hexL=h=>{const n=typeof h==='string'?parseInt(h.slice(1),16):h;return [sl((n>>16&255)/255),sl((n>>8&255)/255),sl((n&255)/255)]};
/* seçilen parçaları tek ağda birleştir: [ad, renk çarpanı] */
function rigGeo(k,list,key){const ck=k+'|'+key;if(RIGG[ck])return RIGG[ck];const T=window.THREE,D=rigParts(k),ps=[];list.forEach(([a,c,ym,xi,xo])=>(D[a]||[]).forEach(p=>{if(ym!=null){const lim=ym/p.s*32767,F=[];for(let i=0;i<p.t*3;i+=3)if(p.P[p.F[i]*3+1]<lim&&p.P[p.F[i+1]*3+1]<lim&&p.P[p.F[i+2]*3+1]<lim)F.push(p.F[i],p.F[i+1],p.F[i+2]);p=Object.assign({},p,{F,t:F.length/3})}if(xi!=null){const u=p.s/32767,F=[],ok=v=>{const x=Math.abs(p.P[v*3]*u);return x<xi&&p.P[v*3+2]>0||xo!=null&&x>xo};for(let i=0;i<p.t*3;i+=3)if(ok(p.F[i])&&ok(p.F[i+1])&&ok(p.F[i+2]))F.push(p.F[i],p.F[i+1],p.F[i+2]);p=Object.assign({},p,{F,t:F.length/3})}ps.push([p,c?hexL(c):[1,1,1]])}));let n=0,t=0;ps.forEach(([p])=>{n+=p.n;t+=p.t});
  const P=new Float32Array(n*3),N=new Float32Array(n*3),C=new Float32Array(n*3),U=new Float32Array(n),I=new Uint16Array(n*4),W=new Float32Array(n*4),F=n>65535?new Uint32Array(t*3):new Uint16Array(t*3);let v=0,f=0;
  ps.forEach(([p,c])=>{for(let i=0;i<p.n;i++){for(let j=0;j<3;j++){P[(v+i)*3+j]=p.P[i*3+j]/32767*p.s;N[(v+i)*3+j]=p.N[i*3+j]/127;C[(v+i)*3+j]=sl(p.C[i*4+j]/255*p.k)*c[j]}U[v+i]=p.C[i*4+3]/255;for(let j=0;j<4;j++){I[(v+i)*4+j]=p.I[i*4+j];W[(v+i)*4+j]=p.W[i*4+j]/255}}for(let i=0;i<p.t*3;i++)F[f+i]=p.F[i]+v;v+=p.n;f+=p.t*3});
  const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(P,3));g.setAttribute('normal',new T.BufferAttribute(N,3));g.setAttribute('color',new T.BufferAttribute(C,3));g.setAttribute('fur',new T.BufferAttribute(U,1));g.setAttribute('skinIndex',new T.BufferAttribute(I,4));g.setAttribute('skinWeight',new T.BufferAttribute(W,4));g.setIndex(new T.BufferAttribute(F,1));g.computeBoundingSphere();return RIGG[ck]=g}
/* kürk: üst üste kabuklar, her kılı gölgelendirici keser */
function furMat(h,len){const m=new THREE.MeshStandardMaterial({vertexColors:true,skinning:true,roughness:0.95,metalness:0});m.onBeforeCompile=s=>{s.uniforms.uH={value:h};s.uniforms.uL={value:len};
    s.vertexShader='attribute float fur;uniform float uH;uniform float uL;varying vec3 vB;varying float vF;\n'+s.vertexShader.replace('#include <begin_vertex>','vec3 transformed=position+normal*uH*uL*fur;transformed.y-=uH*uH*uL*fur*0.45;transformed.z-=uH*uH*uL*fur*0.35;vB=position;vF=fur;');
    s.fragmentShader='uniform float uH;varying vec3 vB;varying float vF;\nfloat hs(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.x+p.y)*p.z);}\n'+s.fragmentShader.replace('#include <color_fragment>','vec3 q=vB*52.0;float r=hs(floor(q)+7.0);if(uH>0.0){if(vF<0.02)discard;float d=length(fract(q)-0.5);if(r<uH*0.92||d>0.78-uH*0.42)discard;}\n#include <color_fragment>\ndiffuseColor.rgb*=mix(0.62,1.16,uH)*(0.9+0.2*r)*(uH>0.0||vF<0.02?1.0:0.95);')};return m}
let RM=null;const rigMats=()=>RM||(RM={body:new THREE.MeshStandardMaterial({vertexColors:true,skinning:true,roughness:0.78}),eye:new THREE.MeshStandardMaterial({vertexColors:true,skinning:true,roughness:0.04,metalness:0.05,envMapIntensity:1.6}),hair:new THREE.MeshStandardMaterial({vertexColors:true,skinning:true,roughness:0.5}),fur:{}});
/* kumaş: 0 düz, 1 çizgili, 2 kareli, 3 kot */
const CLM={};function clothMat(k){if(CLM[k])return CLM[k];const m=new THREE.MeshStandardMaterial({vertexColors:true,skinning:true,roughness:0.88});m.defines=Object.assign(m.defines||{},{DESEN:k});m.onBeforeCompile=s=>{s.vertexShader='varying vec3 vB;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvB=position;');
    s.fragmentShader='varying vec3 vB;\n'+s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
float w=sin(vB.y*420.0)*sin((vB.x+vB.z)*420.0);float fa=clamp(1.0-fwidth(vB.y)*110.0,0.0,1.0);diffuseColor.rgb*=1.0+0.09*w*fa;
#if DESEN==1
diffuseColor.rgb=mix(diffuseColor.rgb,vec3(0.80,0.79,0.75),smoothstep(-0.12,0.12,sin(vB.y*58.0)));
#elif DESEN==2
float px=smoothstep(0.25,0.4,sin(vB.x*52.0)),py=smoothstep(0.25,0.4,sin(vB.y*52.0));diffuseColor.rgb*=1.0-0.42*px-0.42*py*(1.0-0.4*px);diffuseColor.rgb+=0.16*step(0.985,sin(vB.x*52.0+1.9))+0.16*step(0.985,sin(vB.y*52.0+1.9));
#elif DESEN==3
diffuseColor.rgb*=1.0+0.22*sin((vB.y+vB.x*0.8+vB.z*0.8)*300.0)*fa;diffuseColor.rgb*=1.0+0.35*smoothstep(0.10,0.0,abs(vB.y-0.95))*step(0.05,vB.z);
#endif
`)};return CLM[k]=m}
function rigCloth(c){const m=new THREE.MeshStandardMaterial({roughness:0.85,side:THREE.DoubleSide});if(c)m.color.setRGB(...hexL(c));else m.vertexColors=true;return m}
const SKINT=[0xEDC2A2,0xDFAE8A,0xCB9470,0xAE7850];
/* look: hero/oyuncu görünümü; o.npc: {ust,alt,sac,sacTip,ten,etek} */
function makeRig(id,look,o){o=o||{};const T=window.THREE,k=o.npc?(o.kid?'insan_cocuk':'insan_yetiskin'):(RID[id]||id),D=window.MYCAT_MODELS[k],inf=D.info,mt=rigMats(),g=new T.Group(),L=look||{},hum=!!inf.insan;
  const bones=D.bones.map(([n,p,v])=>{const b=new T.Bone();b.name=n;const q=p<0?[0,0,0]:D.bones[p][2];b.position.set(v[0]-(p<0?0:q[0]),v[1]-(p<0?0:q[1]),v[2]-(p<0?0:q[2]));return b}),B={};D.bones.forEach(([n,p],i)=>{B[n]=bones[i];if(p>=0)bones[p].add(bones[i])});
  /* kök dışındaki bağımsız kemikler gövdeye bağlı olsun */
  D.bones.forEach(([n,p,v],i)=>{if(p<0&&n!=='kok'){const r=D.bones[0][2];bones[i].position.set(v[0]-r[0],v[1]-r[1],v[2]-r[2]);bones[0].add(bones[i])}});
  g.add(bones[0]);g.updateMatrixWorld(true);const sk=new T.Skeleton(bones);
  const put=(geo,mat,sh)=>{const m=new T.SkinnedMesh(geo,mat);m.bind(sk,new T.Matrix4());m.frustumCulled=false;m.castShadow=sh!==false;m.receiveShadow=true;g.add(m);return m};
  if(hum){const n=o.npc,ten=n?n.ten:(id==='boy'?SKINT[1]:SKINT[0]),oc=n?n.ust:(L.renkHex||'#C8574B'),hc=n?n.sac:(L.sacHex||'#3B2416'),st=n?n.sacTip:({kisa:'kisa',uzun:'uzun',orgu:'orgu',atkuyrugu:'atkuyrugu',kivircik:'kivircik'}[L.hair]||'kisa'),of=n?(n.kisa?'tisort':'uzun'):L.outfit;
    const el=D.bones.find(b=>b[0]==='dirsek_sol')[2][1],ls=!(of==='tisort'||of==='elbise'||n&&['tisort','cizgili'].includes(n.giy)),kl=rigParts(k).kol,mn=kl?Math.min(...kl.map(p=>{let m=9;for(let i=0;i<p.n;i++)m=Math.min(m,p.P[i*3+1]/32767*p.s);return m})):0;const li=[['bas',ten],['kol',ten,ls?mn+(el-mn)*0.5:null],['kas',0x2A1B12],['ayakkabi',n?(n.ayak||0x2E2A28):0xD9D6D0]];
    const cl=[],yk=n&&n.giy&&!o.kid?n.giy:null,ic=n&&n.ic||0xE6E1D6;let ds=0;
    if(yk==='ceket'||yk==='hirka')cl.push(['ust_kisa',ic,null,0.115],['ceket',oc],['yaka',ic]);else if(yk==='onluk')cl.push(['ust_kisa',oc,null,0.115],['onluk',0xF0EEE8],['yaka',oc]);else if(yk==='yelek')cl.push(['ust_uzun',ic,null,0.115,0.165],['yelek',oc],['yaka',ic]);
    else if(yk){ds={kareli:2,cizgili:1}[yk]||0;cl.push([yk==='tisort'||yk==='cizgili'?'ust_kisa':'ust_uzun',oc]);if(yk==='gomlek'||yk==='kareli')cl.push(['yaka',oc])}
    else if(of==='elbise')cl.push(['elbise',oc]);else{if(n&&n.giy==='cizgili')ds=1;cl.push([of==='tisort'||n&&n.giy==='cizgili'?'ust_kisa':'ust_uzun',oc])}
    if(of==='elbise')li.push(['bacak',ten]);else if(n&&n.etek&&!o.kid)li.push(['bacak',n.corap||ten]);
    const alt=n?n.alt:of==='esofman'?oc:0x3A4F72;if(of!=='elbise'){const pl=[[n&&n.etek&&!o.kid?'etek':'pantolon',alt]];put(rigGeo(k,pl,JSON.stringify(pl)),clothMat(n&&n.etek||of==='esofman'?0:3))}
    if(n&&n.canta)li.push(['canta',n.cantaR||0x4A5A3C]);put(rigGeo(k,cl,JSON.stringify(cl)),clothMat(ds));
    put(rigGeo(k,li,JSON.stringify(li)),mt.body);put(rigGeo(k,[['goz']],'goz'),mt.eye,false).userData.kucuk=1;const hl=(n&&!o.kid&&n.sakal?[['sac_sakal',hc]]:[]).concat(n&&!o.kid&&n.biyik?[['sac_biyik',hc]]:[],[[st==='sapka'?'sapka':'sac_'+st,st==='sapka'?(n&&n.sapR||oc):hc]]);put(rigGeo(k,hl,JSON.stringify(hl)),mt.hair);
    if(st==='sapka'){const h2=[['sac_kisa',hc]];put(rigGeo(k,h2,JSON.stringify(h2)),mt.hair)}
  }else{const geo=rigGeo(k,[['govde']],'g'),N=o.fur==null?5:o.fur,key=inf.tuy+'|'+N;const fm=mt.fur[key]||(mt.fur[key]=Array.from({length:N+1},(_,i)=>furMat(N?i/N:0,inf.tuy)));put(geo,fm[0]);for(let i=1;i<=N;i++){const m=put(geo,fm[i],false);m.renderOrder=i}
    put(rigGeo(k,[['goz']],'goz'),mt.eye,false).userData.kucuk=1;if(rigParts(k).biyik)put(rigGeo(k,[['biyik']],'b'),mt.hair,false)}
  /* aksesuarlar */
  const at=(bn,m,x,y,z)=>{const v=D.bones.find(b=>b[0]===bn)[2];m.position.set(x-v[0],y-v[1],z-v[2]);m.castShadow=true;B[bn].add(m);return m},MS=(c,r,me)=>{const m=new T.MeshStandardMaterial({roughness:r==null?0.8:r,metalness:me||0});m.color.setRGB(...hexL(c));return m},me=(ge,ma)=>new T.Mesh(ge,ma);
  const hc=inf.bas,R=inf.basr,ge=inf.goz,an=!hum,top=hc[1]+R*(an?0.72:0.52),hr=R*(an?0.62:1.04),hz=hc[2]-(an?R*0.12:R*0.08);
  const gc={yuvarlak:0x1C1C20,yildiz:0xC9A227,kalp:0xC2476A,gunes:0x111114}[L.glasses];
  if(gc!=null){const r=an?ge[0]*0.62:ge[0]*0.74,z=ge[2]+(an?R*0.12:R*0.10);[-1,1].forEach(s=>{at('bas',me(new T.TorusGeometry(r,r*0.1,8,22),MS(gc,0.25,0.6)),ge[0]*s,ge[1],z);at('bas',me(new T.CircleGeometry(r,22),L.glasses==='gunes'?MS(0x0B0C10,0.05,0.5):new T.MeshStandardMaterial({color:0xBFD8E6,transparent:true,opacity:0.22,roughness:0.02})),ge[0]*s,ge[1],z).castShadow=false;const a=me(new T.CylinderGeometry(r*0.08,r*0.08,R*0.95,6),MS(gc,0.3,0.5));a.rotation.x=Math.PI/2;at('bas',a,(ge[0]+r)*s,ge[1],z-R*0.46)});const br=me(new T.CylinderGeometry(r*0.08,r*0.08,(ge[0]-r)*2,6),MS(gc,0.3,0.5));br.rotation.z=Math.PI/2;at('bas',br,0,ge[1],z)}
  const ht=L.hat;
  if(ht==='kep'){at('bas',me(new T.SphereGeometry(hr*1.02,20,10,0,6.283,0,1.571),MS(0x2B5C9A)),0,top-hr*0.35,hz);const b=me(new T.CylinderGeometry(hr*0.8,hr*0.8,hr*0.07,20,1,false,-1.35,2.7),MS(0x234C80));b.scale.z=1.5;at('bas',b,0,top-hr*0.30,hz+hr*0.42)}
  if(ht==='fes'){at('bas',me(new T.CylinderGeometry(hr*0.62,hr*0.8,hr*1.0,20),MS(0x8E1B22)),0,top+hr*0.25,hz);at('bas',me(new T.CylinderGeometry(hr*0.02,hr*0.05,hr*0.7,6),MS(0x14141A)),hr*0.62,top+hr*0.4,hz)}
  if(ht==='cicek'){const t=me(new T.TorusGeometry(hr*0.92,hr*0.09,8,24),MS(0x4F7A3A));t.rotation.x=1.571;at('bas',t,0,top-hr*0.05,hz);for(let i=0;i<9;i++){const a=i*0.698;at('bas',me(new T.IcosahedronGeometry(hr*0.19,1),MS([0xE39AB0,0xE8C15A,0xF2EEE6,0xC96A74][i%4])),Math.cos(a)*hr*0.92,top,hz+Math.sin(a)*hr*0.92)}}
  if(ht==='sihirbaz'){at('bas',me(new T.CylinderGeometry(hr*1.6,hr*1.7,hr*0.06,28),MS(0x2B2350)),0,top-hr*0.12,hz);const c=me(new T.ConeGeometry(hr*0.92,hr*2.4,24),MS(0x3A2F70));c.rotation.x=-0.12;at('bas',c,0,top+hr*1.05,hz-hr*0.1)}
  if(ht==='tac'||o.tac){const gm=MS(0xD9A520,0.22,1);at('bas',me(new T.CylinderGeometry(hr*0.82,hr*0.74,hr*0.4,20,1,true),Object.assign(gm,{side:T.DoubleSide})),0,top+hr*0.1,hz);for(let i=0;i<8;i++){const a=i*0.785;at('bas',me(new T.ConeGeometry(hr*0.13,hr*0.4,6),gm),Math.cos(a)*hr*0.82,top+hr*0.48,hz+Math.sin(a)*hr*0.82)}}
  if(o.atki&&!hum){const t=me(new T.TorusGeometry(inf.boyr*1.04,inf.boyr*0.13,10,28),MS(o.atki,0.9));t.rotation.x=inf.dik?1.571:0.75;at(inf.dik?'bas':'kok',t,...inf.boyun);at(inf.dik?'bas':'kok',me(new T.SphereGeometry(inf.boyr*0.17,12,10),MS(0xD9A520,0.25,1)),0,inf.boyun[1]-inf.boyr*0.80,inf.boyun[2]+inf.boyr*(inf.dik?1.1:0.86))}
  const cp=(typeof CAPES!=='undefined'?CAPES:[]).find(c=>c[0]===L.cape),cc=cp&&cp[0]!=='yok'?cp:o.pel?['x','',0,0,o.pel]:null;
  if(cc){const rb=cc[0]==='gokkusagi',ge=new T.PlaneGeometry(1,1,18,14),P=ge.attributes.position,up=hum||inf.dik,co=[],rc=['#C8453B','#D98A2B','#D9C13B','#3F8F54','#2F66A8','#6A4AA0'];
    for(let i=0;i<P.count;i++){const u=P.getX(i)*2,v=0.5-P.getY(i);if(up){const w=inf.gen*(0.72+v*0.75),y=inf.sirt+0.02-v*(inf.sirt-(inf.kalca?inf.kalca*0.55:0.25));P.setXYZ(i,u*w,y,(inf.sirtz||-0.36)-v*0.26-Math.cos(u*1.5)*0.05-Math.sin(u*9+v*2)*0.02*v)}else{const a=u*1.25,ra=inf.gen*(1.16+v*0.06);P.setXYZ(i,Math.sin(a)*ra,inf.sirt+0.08-(1-Math.cos(a))*ra*1.15+Math.sin(v*3)*0.02,0.46-v*1.42+Math.sin(u*8)*0.015)}if(rb)co.push(...hexL(rc[Math.min(5,Math.floor((u+1)*2.999))]))}
    if(rb)ge.setAttribute('color',new T.Float32BufferAttribute(co,3));ge.computeVertexNormals();const m=me(ge,rigCloth(rb?null:cc[4]));at('kok',m,0,0,0)}
  if(hum&&!o.npc&&L.outfit==='super'){const e=me(new T.CylinderGeometry(0.085,0.085,0.02,24),MS(0xD9A520,0.25,1));e.rotation.x=1.571-0.08;at('kok',e,...inf.gogus);inf.gogus&&(e.position.z+=0.012)}
  const leg=hum?['bacak_sol','bacak_sag','kol_sag','kol_sol']:inf.dik?['ayak_sol','ayak_sag','kanat_sag','kanat_sol']:['on_sol','arka_sol','arka_sag','on_sag'];
  g.userData.legs=leg.map(n=>B[n]);g.userData.human=hum;if(hum){g.userData.L=[B.bacak_sol,B.bacak_sag,B.kol_sol,B.kol_sag];B.kol_sol.rotation.z=-0.05;B.kol_sag.rotation.z=0.05}
  g.userData.rig={B,hum,dik:!!inf.dik,t:Math.random()*9,low:leg.map(n=>B[{bacak_sol:'diz_sol',bacak_sag:'diz_sag',kol_sol:'dirsek_sol',kol_sag:'dirsek_sag'}[n]||n+'2']),pr:[0,0,0,0]};RIGS.add(g);return g}
/* diz, kuyruk, baş: her karede küçük canlı hareketler */
/* uzaklığa göre sadeleştir: kürk katmanı, gölge, küçük parçalar */
function rigLod(g){const e=g.matrixWorld.elements,d=Math.hypot(e[12]-RL.x,e[14]-RL.z),n=d<10?RL.kab:d<18?Math.min(3,RL.kab):d<32?1:0;let m=0;g.children.forEach(c=>{if(c.isMesh)m=Math.max(m,c.renderOrder)});if(m<1)m=1;const ad=Math.max(1,Math.round(m/Math.max(1,n)));g.children.forEach(c=>{if(!c.isMesh)return;if(c.renderOrder>0)c.visible=n>0&&(c.renderOrder%ad===0||c.renderOrder===m);else{if(c.userData.sh==null)c.userData.sh=c.castShadow;c.castShadow=c.userData.sh&&d<22;if(c.userData.kucuk)c.visible=d<26}})}
function rigTick(dt){RL.t-=dt;const lod=RL.t<=0;if(lod)RL.t=0.3;RIGS.forEach(g=>{let p=g;while(p.parent)p=p.parent;if(!p.isScene){if(g.userData.rig.seen)RIGS.delete(g);return}if(lod)rigLod(g);const r=g.userData.rig,B=r.B;r.seen=1;r.t+=dt;let mv=0;
    g.userData.legs.forEach((l,i)=>{const v=(l.rotation.x-r.pr[i])/Math.max(dt,0.008);r.pr[i]=l.rotation.x;mv+=Math.abs(v);const w=r.low[i];if(!w)return;const arm=r.hum&&i>1,tg=arm?-0.18-Math.min(0.7,Math.abs(l.rotation.x)*0.7):Math.min(1.1,Math.max(0,-v)*0.14)+(l.rotation.x>0?l.rotation.x*0.35:0);w.rotation.x+=(tg-w.rotation.x)*Math.min(1,dt*14)});
    const s=Math.sin(r.t*1.7),m=Math.min(1,mv/12);if(B.kuyruk1){B.kuyruk1.rotation.y=s*0.22;if(B.kuyruk2)B.kuyruk2.rotation.y=Math.sin(r.t*1.7-0.7)*0.28;if(B.kuyruk3)B.kuyruk3.rotation.y=Math.sin(r.t*1.7-1.4)*0.34;B.kuyruk1.rotation.x=m*0.35}
    if(B.bas){B.bas.rotation.y=(1-m)*Math.sin(r.t*0.55)*0.22;B.bas.rotation.x=Math.sin(r.t*1.7)*0.02+(r.hum?0:m*0.10)}
    if(r.dik){g.rotation.z=m*Math.sin(r.t*9)*0.09}})}
