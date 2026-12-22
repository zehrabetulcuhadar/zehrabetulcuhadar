// The commit planet: a cat-headed world whose collar is your contribution year and whose tree grows with it.
// Ported from the approved preview (2026-12-17). Original design: not GitHub's logo.
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';

export const TAU=Math.PI*2;
// LOOP: when set (seconds), every motion repeats exactly after LOOP seconds, so a recording loops without a seam.
export let LOOP=null; export function setLoop(p){ LOOP=p }
const fq=w=>LOOP?Math.max(1,Math.round(w*LOOP/TAU))*TAU/LOOP:w;
let rnd=Math.random;
export const HEX=['#161b22','#0e4429','#006d32','#26a641','#39d353'];
export const rng=s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const lvl=c=>c<=0?0:c<3?1:c<6?2:c<10?3:4, lvd=d=>d.l??lvd(d);

// ---------- data: planet.json -> one year for the world ----------
// Y = {y, n, limit, days:[{i,c,l,dow,week,m,d,r1,r2,r3}]}: limit is "today" (last day with data)
export function yearFromPlanet(py){
  const r=rng(py.year*7919), start=new Date(Date.UTC(py.year,0,1)).getUTCDay(), n=(py.year%4===0&&py.year%100!==0)||py.year%400===0?366:365;
  const days=[]; for(let i=0;i<n;i++){ const dt=new Date(Date.UTC(py.year,0,1+i)), [c,l]=py.days[i]??[0,0];
    days.push({i,c,l,dow:dt.getUTCDay(),week:Math.floor((i+start)/7),m:dt.getUTCMonth(),d:dt.getUTCDate(),r1:r(),r2:r(),r3:r()}) }
  return {y:py.year,days,n,limit:Math.max(0,py.days.length-1)};
}
export function stats(Y,lim){
  let tot=0,act=0,best=0,run=0,streaks=0; const mt=Array(12).fill(0);
  for(const d of Y.days){ if(d.i>lim)break; tot+=d.c; mt[d.m]+=d.c; if(d.c){act++;run++;if(run===5)streaks++;best=Math.max(best,run)}else run=0 }
  let recent=0; for(let i=Math.max(0,lim-6);i<=lim;i++)recent+=Y.days[i].c;
  return {tot,act,best,streaks,mt,recent};
}

// ---------- shared assets ----------
function spriteTex(){ const c=document.createElement('canvas'); c.width=c.height=64; const x=c.getContext('2d');
  const g=x.createRadialGradient(32,32,0,32,32,32); g.addColorStop(0,'rgba(255,255,255,1)'); g.addColorStop(.25,'rgba(255,255,255,.6)'); g.addColorStop(1,'rgba(255,255,255,0)');
  x.fillStyle=g; x.fillRect(0,0,64,64); return new THREE.CanvasTexture(c) }
function wingTex(hue){ const c=document.createElement('canvas'); c.width=c.height=128; const x=c.getContext('2d');
  const g=x.createRadialGradient(10,64,4,40,64,120); g.addColorStop(0,'#ffffff'); g.addColorStop(.35,hue); g.addColorStop(.85,hue); g.addColorStop(1,'#1a1630');
  x.fillStyle=g; x.fillRect(0,0,128,128);
  x.strokeStyle='rgba(20,18,40,.55)'; x.lineWidth=2; for(let k=0;k<5;k++){ x.beginPath(); x.moveTo(0,64); x.quadraticCurveTo(60,64+(k-2)*30,128,64+(k-2)*55); x.stroke() }
  x.fillStyle='rgba(255,255,255,.9)'; x.beginPath(); x.arc(95,40,7,0,TAU); x.fill(); x.beginPath(); x.arc(80,95,5,0,TAU); x.fill();
  const t=new THREE.CanvasTexture(c); t.colorSpace=THREE.SRGBColorSpace; return t }
const ZTEX=(()=>{const c=document.createElement('canvas');c.width=c.height=64;const x=c.getContext('2d');x.fillStyle='#fff';x.font='bold 48px system-ui,sans-serif';x.textAlign='center';x.textBaseline='middle';x.fillText('z',32,34);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t})();
export const MOUSE={x:0,y:0};
const IRIS=(()=>{const c=document.createElement('canvas');c.width=c.height=256;const x=c.getContext('2d');const g=x.createRadialGradient(128,128,10,128,128,128);g.addColorStop(0,'#e4fff4');g.addColorStop(.3,'#7cf0c8');g.addColorStop(.62,'#2fbf98');g.addColorStop(.86,'#0f6b58');g.addColorStop(1,'#04201b');x.fillStyle=g;x.fillRect(0,0,256,256);x.strokeStyle='rgba(255,255,255,.12)';for(let k=0;k<48;k++){const a=k/48*Math.PI*2;x.beginPath();x.moveTo(128+Math.cos(a)*40,128+Math.sin(a)*40);x.lineTo(128+Math.cos(a)*110,128+Math.sin(a)*110);x.stroke()}const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t})();
export const GALAXY=(()=>{const c=document.createElement('canvas');c.width=c.height=256;const x=c.getContext('2d');const r=rng(11);const g=x.createRadialGradient(128,128,0,128,128,40);g.addColorStop(0,'rgba(255,240,220,.55)');g.addColorStop(1,'rgba(255,240,220,0)');x.fillStyle=g;x.fillRect(0,0,256,256);
 for(let i=0;i<2600;i++){const arm=i%2,t=r()*3.4,a=t*1.9+arm*Math.PI+(r()-.5)*.5,rad=8+t*34+(r()-.5)*10;const px=128+Math.cos(a)*rad,py=128+Math.sin(a)*rad*.42;x.fillStyle=`rgba(${190+r()*60|0},${190+r()*50|0},255,${.25+r()*.5})`;x.fillRect(px,py,1.3,1.3)}
 const tx=new THREE.CanvasTexture(c);tx.colorSpace=THREE.SRGBColorSpace;return tx})();
const BAND=-.45; // day band sits under the chin like a collar
const SQ=new THREE.Vector3(1.06,.93,1.0); // cat head, a little wider than tall
// rounded-square head: superellipse radius for a direction (1 on the axes, a little more toward the corners)
const BOXP=2.7; function boxR(x,y,z){ const l=Math.hypot(x,y,z)||1; return Math.pow(Math.abs(x/l)**BOXP+Math.abs(y/l)**BOXP+Math.abs(z/l)**BOXP,-1/BOXP) }
THREE.Vector3.prototype.headify=function(){ const k=boxR(this.x,this.y,this.z); return this.multiply(SQ).multiplyScalar(k) };
export const SPRITE=spriteTex(); const WINGS=['#ffffff','#f0f3f6','#e6edf3','#ffffff'].map(wingTex);

// value noise
const P=new Uint8Array(512); {const r=rng(7); const p=[...Array(256).keys()]; for(let i=255;i>0;i--){const j=Math.floor(r()*(i+1));[p[i],p[j]]=[p[j],p[i]]} for(let i=0;i<512;i++)P[i]=p[i&255]}
const fade=t=>t*t*(3-2*t), hsh=(x,y,z)=>P[P[P[x&255]+(y&255)]+(z&255)]/255;
function noise(x,y,z){ const X=Math.floor(x),Y=Math.floor(y),Z=Math.floor(z),u=fade(x-X),v=fade(y-Y),w=fade(z-Z);
  const L=(a,b,t)=>a+(b-a)*t;
  return L(L(L(hsh(X,Y,Z),hsh(X+1,Y,Z),u),L(hsh(X,Y+1,Z),hsh(X+1,Y+1,Z),u),v),L(L(hsh(X,Y,Z+1),hsh(X+1,Y,Z+1),u),L(hsh(X,Y+1,Z+1),hsh(X+1,Y+1,Z+1),u),v),w) }
const fbm=(x,y,z)=>{let s=0,a=.5,f=1;for(let i=0;i<5;i++){s+=a*noise(x*f,y*f,z*f);a*=.5;f*=2.03}return s};

function taperTube(curve,r0,r1,seg,rad){
  const fr=curve.computeFrenetFrames(seg,false), pos=[], nor=[], idx=[];
  for(let i=0;i<=seg;i++){ const u=i/seg, p=curve.getPointAt(u), r=r0+(r1-r0)*u, N=fr.normals[i], B=fr.binormals[i];
    for(let j=0;j<=rad;j++){ const v=j/rad*TAU, nx=Math.cos(v)*N.x+Math.sin(v)*B.x, ny=Math.cos(v)*N.y+Math.sin(v)*B.y, nz=Math.cos(v)*N.z+Math.sin(v)*B.z;
      pos.push(p.x+nx*r,p.y+ny*r,p.z+nz*r); nor.push(nx,ny,nz) } }
  for(let i=0;i<seg;i++)for(let j=0;j<rad;j++){ const a=i*(rad+1)+j,b=a+rad+1; idx.push(a,b,a+1,b,b+1,a+1) }
  const g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3)); g.setAttribute('normal',new THREE.Float32BufferAttribute(nor,3)); g.setIndex(idx); return g }

const leafGeo=(()=>{ const s=new THREE.Shape(); s.moveTo(0,0); s.quadraticCurveTo(.55,.45,0,1.25); s.quadraticCurveTo(-.55,.45,0,0); const g=new THREE.ShapeGeometry(s,5); g.scale(.05,.05,.05); return g })();
const wingGeo=(()=>{ const s=new THREE.Shape(); s.moveTo(0,0); s.bezierCurveTo(.15,.7,.95,1.0,1.0,.45); s.bezierCurveTo(1.05,.15,.6,.02,.5,0); s.bezierCurveTo(.85,-.25,.75,-.75,.45,-.75); s.bezierCurveTo(.2,-.75,.05,-.35,0,0);
  const g=new THREE.ShapeGeometry(s,10); const uv=g.attributes.uv; for(let i=0;i<uv.count;i++)uv.setXY(i,uv.getX(i),(uv.getY(i)+.8)/1.8); g.rotateX(Math.PI/2); return g })();
const plotGeo=new RoundedBoxGeometry(1,1,1,2,.18);
const barkMat=new THREE.MeshStandardMaterial({color:'#8a6a50',roughness:.85,emissive:'#1b120b'});
const leafMat=new THREE.MeshStandardMaterial({color:'#ffffff',roughness:.55,side:THREE.DoubleSide,emissive:'#0b2414',emissiveIntensity:.6});
const blossomMat=new THREE.MeshBasicMaterial({color:new THREE.Color('#f778ba').multiplyScalar(2.2)});
const grassMat=new THREE.MeshStandardMaterial({color:'#3f7a55',roughness:.9,emissive:'#0d2216'});
const plotMat=new THREE.MeshStandardMaterial({color:'#ffffff',roughness:.45,metalness:.1});

function glowPoints(n,place,color,size,lite){
  const pos=new Float32Array(n*3), ph=new Float32Array(n); for(let i=0;i<n;i++){ const p=place(i); pos.set([p.x,p.y,p.z],i*3); ph[i]=rnd() }
  const g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.BufferAttribute(pos,3)); g.setAttribute('phase',new THREE.BufferAttribute(ph,1));
  const m=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,uniforms:{t:{value:0},col:{value:new THREE.Color(color)},sz:{value:size},map:{value:SPRITE}},
    vertexShader:`attribute float phase;uniform float t;uniform float sz;varying float vA;void main(){vec3 p=position+vec3(sin(t*${fq(.5)}+phase*40.),sin(t*${fq(.7)}+phase*23.),cos(t*${fq(.4)}+phase*31.))*.04;vA=.25+.75*max(0.,sin(t*${fq(2.2)}+phase*6.28));vec4 mv=modelViewMatrix*vec4(p,1.);gl_PointSize=sz*(.5+vA)*(300./-mv.z);gl_Position=projectionMatrix*mv;}`,
    fragmentShader:`uniform vec3 col;uniform sampler2D map;varying float vA;void main(){float a=texture2D(map,gl_PointCoord).a;gl_FragColor=vec4(col*2.4,a*vA);}`});
  return new THREE.Points(g,m);
}

// ---------- a world (planet + tree + life) ----------
const EARS=[-1,1].map(sg=>{ const th=.6, e=new THREE.Vector3(sg*Math.sin(th),Math.cos(th),0), a1=new THREE.Vector3(0,0,1), a2=new THREE.Vector3().crossVectors(e,a1).normalize(); return {e,a1,a2} });
function earLocal(v){ for(const E of EARS){ const d=v.dot(E.e); if(d<.76)continue; const o=v.clone().addScaledVector(E.e,-d), z=o.dot(E.a1), x=o.dot(E.a2); return {z,x,dist:Math.hypot(z*1.55,x)} } return null }
function earH(v){ const L=earLocal(v); if(!L)return 0; const w=.43, a=.2; if(L.dist>=w)return 0; const x=L.dist/w, xr=(Math.hypot(x,a)-a)/(Math.hypot(1,a)-a); return .52*Math.pow(1-xr,1.35) } // soft ear: rounded tip, gentle base
function earInW(v){ const L=earLocal(v); if(!L||L.z<0)return 0; const d=Math.hypot(L.z*1.2,L.x)/.3; return Math.max(0,Math.min(1,(1-d)*3))*Math.min(1,L.z*30) }
// ---- surface baked once into a texture: colour is decided per texel, so coast lines, rivers and ear edges stay smooth
const SURF=(()=>{ let tex=null; return ()=>{ if(tex)return tex;
  const W=1536,H=768, GW=384,GH=192, F=8; // coarse noise grid, bilinear up to texel size
  const fields=new Float32Array((GW+1)*(GH+1)*F), v=new THREE.Vector3();
  const dirOf=(u,vv,out)=>{ const phi=u*TAU, th=vv*Math.PI; return out.set(-Math.cos(phi)*Math.sin(th),Math.cos(th),Math.sin(phi)*Math.sin(th)) };
  for(let j=0;j<=GH;j++)for(let i=0;i<=GW;i++){ dirOf(i/GW,j/GH,v); const o=(j*(GW+1)+i)*F;
    fields[o]=fbm(v.x*3+3,v.y*3,v.z*3); fields[o+1]=fbm(v.x*1.7+11,v.y*1.7+2,v.z*1.7); fields[o+2]=fbm(v.x*2.6+21,v.y*2.6,v.z*2.6+5);
    fields[o+3]=earH(v); fields[o+4]=earInW(v); let d=0,a=.5,f=9; for(let k=0;k<3;k++){d+=a*noise(v.x*f+40,v.y*f,v.z*f+7);a*=.5;f*=2.1} fields[o+5]=d/.875;
    let g=0; a=.5; f=26; for(let k=0;k<2;k++){g+=a*noise(v.x*f+70,v.y*f*3.2,v.z*f);a*=.5;f*=2.2} fields[o+6]=g/.75 }
  const cv=document.createElement('canvas'); cv.width=W; cv.height=H; const ctx=cv.getContext('2d'), img=ctx.createImageData(W,H), px=img.data;
  const sm=(a,b,x)=>{const t=Math.max(0,Math.min(1,(x-a)/(b-a)));return t*t*(3-2*t)};
  const C=h=>new THREE.Color(h), rock=C('#30363d'), rockL=C('#4d5560'), belt=C('#22272e'), grassC=C('#2f6b35'), grassL=C('#62b257'), soil=C('#5a4a3a'), water=C('#1b6f80'), waterL=C('#49d3dc'), muzzle=C('#565f6a'), moss=C('#2f6b35'), earC=C('#2a3038'), innerC=C('#4a3d44'), crack=C('#161b22'), socketC=C('#0d1117'), lidC=C('#3a414b');
  const MZ=new THREE.Vector3(0,Math.sin(.05),Math.cos(.05)).normalize(), FACE=new THREE.Vector3(0,Math.sin(.12),Math.cos(.12)).normalize();
  const EYEN=[-1,1].map(sg=>new THREE.Vector3(Math.cos(.24)*Math.sin(sg*.42),Math.sin(.24),Math.cos(.24)*Math.cos(sg*.42)).normalize());
  const blush=C('#e57b96'), BL=[-1,1].map(sg=>new THREE.Vector3(Math.cos(.04)*Math.sin(sg*.58),Math.sin(.04),Math.cos(.04)*Math.cos(sg*.58)).normalize());
  const c=new THREE.Color(), t1=new THREE.Color(), fv=new Float32Array(F), rr=rng(3);
  for(let y=0;y<H;y++){ const vv=(y+.5)/H, gy=vv*GH, j0=Math.min(GH-1,Math.floor(gy)), fy=gy-j0;
    for(let x=0;x<W;x++){ const u=(x+.5)/W, gx=u*GW, i0=Math.min(GW-1,Math.floor(gx)), fx=gx-i0;
      const o00=(j0*(GW+1)+i0)*F, o10=o00+F, o01=o00+(GW+1)*F, o11=o01+F;
      for(let k=0;k<F;k++)fv[k]=(fields[o00+k]*(1-fx)+fields[o10+k]*fx)*(1-fy)+(fields[o01+k]*(1-fx)+fields[o11+k]*fx)*fy;
      const [n0,n1,n2,ear,earIn,det,fur]=fv; dirOf(u,vv,v); const lat=Math.asin(v.y), polar=Math.max(0,(lat-1.15)/.42);
      const fd=v.dot(FACE), free=fd<=.76&&Math.abs(lat-BAND)>.3&&polar===0;
      c.copy(rock).lerp(rockL,Math.max(0,n0-.4)*2.2);
      const fr=free?sm(.28,.36,Math.abs(lat-BAND))*(1-sm(.7,.76,fd)):0;
      const gw=fr*sm(.43,.47,n1), coast=fr*sm(.41,.435,n1)*(1-sm(.44,.47,n1)), ww=fr*Math.max(sm(.345,.315,n1),n1>.38?sm(.014,.007,Math.abs(n2-.5)):0);
      if(coast>0)c.lerp(soil,coast*.8);
      if(gw>0)c.lerp(t1.copy(grassC).lerp(grassL,Math.min(1,Math.max(0,(n1-.45)*5+ (det-.5)*.8))),gw);
      if(ww>0)c.lerp(t1.copy(water).lerp(waterL,Math.min(1,Math.max(0,n0*1.3-.2+(det-.5)))),ww);
      if(Math.abs(lat-BAND)<.3)c.lerp(belt,.75*sm(.3,.27,Math.abs(lat-BAND)));
      const mz=v.dot(MZ); if(mz>.95)c.lerp(muzzle,Math.min(1,(mz-.95)*25));
      if(polar>0)c.lerp(moss,Math.min(1,polar*1.6));
      for(const En of EYEN){ const ang=Math.acos(Math.min(1,v.dot(En))); if(ang<.225){ c.lerp(ang<.18?socketC:lidC,ang<.18?1:.8*sm(.225,.195,ang)) } }
      for(const B of BL){ const bl=Math.acos(Math.min(1,v.dot(B))); if(bl<.13)c.lerp(blush,.6*sm(.13,.04,bl)) }
      if(ear>.003){ const k=sm(.003,.03,ear); t1.copy(earC).lerp(rockL,(n0-.5)*.4); c.lerp(t1,k); c.lerp(innerC,earIn*k); if(ear<.09&&n0>.45)c.lerp(grassC,Math.min(1,(n0-.45)*6)*(1-ear/.09)) }
      // cracks on bare rock, fine fur grain everywhere but water
      const rockness=(1-gw)*(1-ww); const cr=sm(.012,.004,Math.abs(det-.5))*rockness*(fd>.8?0:1)*(ear>.003?0:1); if(cr>0)c.lerp(crack,cr*.75);
      const grain=(fur-.5)*.22*(1-ww)+(rr()-.5)*.05; c.r=Math.max(0,c.r*(1+grain)); c.g=Math.max(0,c.g*(1+grain)); c.b=Math.max(0,c.b*(1+grain));
      c.convertLinearToSRGB(); const q=(y*W+x)*4; px[q]=Math.min(255,c.r*255); px[q+1]=Math.min(255,c.g*255); px[q+2]=Math.min(255,c.b*255); px[q+3]=255 } }
  ctx.putImageData(img,0,0); tex=new THREE.CanvasTexture(cv); tex.colorSpace=THREE.SRGBColorSpace; tex.anisotropy=8; tex.wrapS=THREE.RepeatWrapping; return tex } })();
// cartoon shading: soft 5-step ramp, rim light, dark outline
const RAMP=(()=>{ const d=new Uint8Array([38,80,135,195,235]); const t=new THREE.DataTexture(d,5,1,THREE.RedFormat); t.minFilter=t.magFilter=THREE.LinearFilter; t.needsUpdate=true; return t })();
function toonMat(o){ const m=new THREE.MeshToonMaterial({gradientMap:RAMP,...o});
  m.onBeforeCompile=sh=>{ sh.fragmentShader=sh.fragmentShader.replace('#include <opaque_fragment>','float rimF=pow(1.0-abs(dot(normalize(normal),normalize(vViewPosition))),4.0); outgoingLight+=vec3(0.45,0.95,0.85)*rimF*0.28;\n#include <opaque_fragment>') }; return m }
function outlineOf(geo,w){ const m=new THREE.MeshBasicMaterial({color:'#05070a',side:THREE.BackSide});
  m.onBeforeCompile=sh=>{ sh.vertexShader=sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\ntransformed+=normal*'+w.toFixed(4)+';') }; return new THREE.Mesh(geo,m) }

export function buildWorld(Y,lite){
  rnd=rng(Y.y*31+7);
  const root=new THREE.Group(), spin=new THREE.Group(); root.add(spin);
  const segs=lite?64:220;
  // planet
  const pg=new THREE.SphereGeometry(1,segs,Math.round(segs*.75)), pp=pg.attributes.position, cols=new Float32Array(pp.count*3), v=new THREE.Vector3(), c=new THREE.Color();
  const rock=new THREE.Color('#30363d'), rockL=new THREE.Color('#484f58'), belt=new THREE.Color('#22272e'), grassC=new THREE.Color('#2f6b35'), grassL=new THREE.Color('#57a34f'), water=new THREE.Color('#1b6f80'), waterL=new THREE.Color('#3fc6d0'), muzzle=new THREE.Color('#545d68'), moss=new THREE.Color('#2f6b35'), earC=new THREE.Color('#2d333b'), innerC=new THREE.Color('#4a3d44');
  const MZ=new THREE.Vector3(0,Math.sin(.05),Math.cos(.05)).normalize(), FACE=new THREE.Vector3(0,Math.sin(.12),Math.cos(.12)).normalize();
  const EYEN=[-1,1].map(sg=>new THREE.Vector3(Math.cos(.24)*Math.sin(sg*.42),Math.sin(.24),Math.cos(.24)*Math.cos(sg*.42)).normalize()), socketC=new THREE.Color('#0d1117'), lidC=new THREE.Color('#3a414b');
  const isles=[];
  for(let i=0;i<pp.count;i++){ v.fromBufferAttribute(pp,i).normalize(); const lat=Math.asin(v.y);
    const n0=fbm(v.x*3+3,v.y*3,v.z*3), n1=fbm(v.x*1.7+11,v.y*1.7+2,v.z*1.7), n2=fbm(v.x*2.6+21,v.y*2.6,v.z*2.6+5), polar=Math.max(0,(lat-1.15)/.42);
    const face=v.dot(FACE)>.76, free=!face&&Math.abs(lat-BAND)>.3&&polar===0;
    let e=1+(n0-.5)*.02, kind=0;
    if(free&&n1>.45){ kind=1; e+=Math.min(.03,(n1-.45)*.25) } else if(free&&(n1<.33||(Math.abs(n2-.5)<.013&&n1>.38))){ kind=2; e-=.006 }
    let sock=0; for(const En of EYEN){ const ang=Math.acos(Math.min(1,v.dot(En))); if(ang<.225){ sock=ang; e-= ang<.175?.05*(1-(ang/.175)**2):0; e+= ang>.16?.012*Math.sin((ang-.16)/.065*Math.PI):0 } else if(!sock)sock=0 }
    const ear=earH(v); e+=ear; const bk=boxR(v.x,v.y,v.z); pp.setXYZ(i,v.x*e*SQ.x*bk,v.y*e*SQ.y*bk,v.z*e*SQ.z*bk);
    c.copy(rock).lerp(rockL,Math.max(0,n0-.42)*2);
    const sm=(a,b,x)=>{const t=Math.max(0,Math.min(1,(x-a)/(b-a)));return t*t*(3-2*t)}, fr=free?sm(.28,.36,Math.abs(lat-BAND))*(1-sm(.83,.88,v.dot(FACE))):0;
    const gw=fr*sm(.42,.48,n1), ww=fr*Math.max(sm(.36,.31,n1),n1>.38?sm(.016,.008,Math.abs(n2-.5)):0);
    if(gw>0){ c.lerp(grassC.clone().lerp(grassL,Math.min(1,Math.max(0,(n1-.45)*6))),gw); if(kind===1&&i%37===0)isles.push(v.clone().multiplyScalar(e)) }
    if(ww>0)c.lerp(water.clone().lerp(waterL,Math.min(1,n0*1.2)),ww);
    if(Math.abs(lat-BAND)<.3)c.lerp(belt,.75);
    const mz=v.dot(MZ); if(mz>.95)c.lerp(muzzle,Math.min(1,(mz-.95)*25));
    if(polar>0)c.lerp(moss,Math.min(1,polar*1.6)); if(sock>0){ c.lerp(sock<.16?socketC:lidC,sock<.16?1:.8) } if(ear>.005){ c.lerp(earC,Math.min(1,ear*25)).lerp(rockL,(n0-.5)*.4); c.lerp(innerC,earInW(v)); if(ear<.09&&n0>.45)c.lerp(grassC,Math.min(1,(n0-.45)*6)*(1-ear/.09)) } cols.set([c.r,c.g,c.b],i*3) }
  pg.computeVertexNormals();
  spin.add(new THREE.Mesh(pg,toonMat({map:SURF()}))); spin.add(outlineOf(pg,lite?.02:.012));
  // forest clumps on the islands
  { const n=Math.min(isles.length,lite?50:220), fm=new THREE.InstancedMesh(new THREE.IcosahedronGeometry(.028,1),toonMat({color:'#3b8f45',emissive:'#0b2a12'}),Math.max(1,n)), m4=new THREE.Matrix4(), rr=rng(Y.y+5);
    for(let k=0;k<n;k++){ const p=isles[Math.floor(rr()*isles.length)].clone().headify(); const sc=.6+rr()*1.1; m4.compose(p,new THREE.Quaternion(),new THREE.Vector3(sc,sc*1.3,sc)); fm.setMatrixAt(k,m4) } spin.add(fm) }
  // glowing circuit traces
  { const rr=rng(Y.y+9), mat=new THREE.LineBasicMaterial({color:new THREE.Color('#39d353').multiplyScalar(1.8),transparent:true,opacity:.85}), nodeG=new THREE.SphereGeometry(.011,8,6), nodeM=new THREE.MeshBasicMaterial({color:new THREE.Color('#39d353').multiplyScalar(2)});
    const S=(la,lo)=>new THREE.Vector3(Math.cos(la)*Math.sin(lo),Math.sin(la),Math.cos(la)*Math.cos(lo)).multiplyScalar(1.013).headify();
    for(let k=0;k<(lite?6:18);k++){ let la=(rr()<.5?-1:1)*(.45+rr()*.55), lo=rr()*TAU; if(Math.cos(lo)>.55&&la>0)lo+=Math.PI; const pts=[S(la,lo)];
      for(let st=0;st<7;st++){ const L=.05+rr()*.09; if(st%2)lo+=(rr()<.5?-1:1)*L*1.4; else la+=(rr()<.5?-1:1)*L; la=Math.max(-1.2,Math.min(1.1,la)); if(Math.abs(la-BAND)<.34)la=BAND+Math.sign(la-BAND||1)*.34;
        const a=pts.at(-1); const b=S(la,lo); for(let q=1;q<=6;q++)pts.push(a.clone().lerp(b,q/6).normalize().multiplyScalar(a.length())) }
      spin.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts),mat)); for(const pnt of [pts[0],pts.at(-1)]){ const nd=new THREE.Mesh(nodeG,nodeM); nd.position.copy(pnt); spin.add(nd) } } }
  // cat face: big glossy eyes that blink, follow the cursor and close in sleep
  const irisM=new THREE.MeshStandardMaterial({map:IRIS,emissiveMap:IRIS,emissive:'#ffffff',emissiveIntensity:.8,roughness:.18,metalness:0}), pupil=new THREE.MeshBasicMaterial({color:'#03110d'}), lidMat=new THREE.MeshBasicMaterial({color:new THREE.Color('#5ff0b4').multiplyScalar(1.3)}), hiM=new THREE.MeshBasicMaterial({color:new THREE.Color('#ffffff').multiplyScalar(1.15)});
  const eyeGeo=new THREE.SphereGeometry(.17,40,20,0,TAU,0,Math.PI/2); eyeGeo.rotateX(Math.PI/2);
  const eyes=[];
  for(const sg of [-1,1]){ const n=new THREE.Vector3(Math.cos(.24)*Math.sin(sg*.42),Math.sin(.24),Math.cos(.24)*Math.cos(sg*.42)).normalize();
    const g=new THREE.Group(); g.position.copy(n).multiplyScalar(.972).headify(); g.lookAt(g.position.clone().add(n)); spin.add(g);
    const open=new THREE.Group(); g.add(open); const dome=new THREE.Mesh(eyeGeo,irisM); dome.scale.set(1,.96,.26); open.add(dome);
    const pu=new THREE.Mesh(new THREE.CircleGeometry(.082,32),pupil); pu.scale.y=1.12; pu.position.z=.046; open.add(pu);
    const h1=new THREE.Mesh(new THREE.CircleGeometry(.04,20),hiM); h1.position.set(-.05,.055,.048); open.add(h1); const h3=new THREE.Mesh(new THREE.CircleGeometry(.012,10),hiM); h3.position.set(.055,.04,.048); open.add(h3);
    const h2=new THREE.Mesh(new THREE.CircleGeometry(.02,14),hiM); h2.position.set(.04,-.045,.048); open.add(h2);
    const lid=new THREE.Mesh(new THREE.TorusGeometry(.115,.01,8,32,Math.PI),lidMat); lid.rotation.z=Math.PI; lid.scale.y=.55; lid.position.set(0,.0,.052); lid.visible=false; g.add(lid);
    const rim=new THREE.Mesh(new THREE.TorusGeometry(.172,.016,8,40),new THREE.MeshStandardMaterial({color:'#0d1117',roughness:.9})); rim.scale.y=.9; rim.position.z=.006; g.add(rim);
    const shut=new THREE.Mesh(eyeGeo,toonMat({color:'#3a414b'})); shut.scale.set(1.02,.92,.3); shut.visible=false; g.add(shut);
    eyes.push({open,pu,lid,shut,sg});
    for(const k of [-1,0,1]){ const a=new THREE.Vector3(Math.cos(.03)*Math.sin(sg*.2),Math.sin(.03),Math.cos(.03)*Math.cos(sg*.2)).multiplyScalar(1.02).headify();
      const b=a.clone().add(new THREE.Vector3(sg*.42,k*.07+.02,-.02)); spin.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([a,a.clone().lerp(b,.5).add(new THREE.Vector3(0,.02,0)),b]),new THREE.LineBasicMaterial({color:'#c9d1d9',transparent:true,opacity:.7}))) } }
  const nose=new THREE.Mesh(new THREE.SphereGeometry(.035,16,12),new THREE.MeshStandardMaterial({color:'#f778ba',roughness:.4})); nose.position.copy(MZ).multiplyScalar(1.02).headify(); nose.scale.set(1.3,.8,.6); spin.add(nose);
  // ":3" mouth
  { const mn=new THREE.Vector3(0,Math.sin(-.02),Math.cos(-.02)).normalize(), mg=new THREE.Group(); mg.position.copy(mn).multiplyScalar(1.012).headify(); mg.lookAt(mg.position.clone().add(mn)); spin.add(mg);
    const mm=new THREE.MeshBasicMaterial({color:'#0d1117'}); for(const sg of [-1,1]){ const arc=new THREE.Mesh(new THREE.TorusGeometry(.03,.0065,6,20,Math.PI),mm); arc.rotation.z=Math.PI; arc.position.x=sg*.03; mg.add(arc) } }
  // Zzz while asleep
  const zz=[0,1,2].map(k=>{ const sp=new THREE.Sprite(new THREE.SpriteMaterial({map:ZTEX,transparent:true,depthWrite:false,color:'#c9d1d9'})); sp.visible=false; root.add(sp); return sp });
  // atmosphere
  const atm=new THREE.Mesh(new THREE.SphereGeometry(1.16,64,48),new THREE.ShaderMaterial({side:THREE.BackSide,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,
    vertexShader:`varying vec3 n;void main(){n=normalize(normalMatrix*normal);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`varying vec3 n;void main(){float i=pow(max(0.,.62-dot(n,vec3(0,0,1.))),2.5);gl_FragColor=vec4(vec3(.35,.8,.55)*i*.7,i);}`}));
  atm.scale.copy(SQ); root.add(atm);
  // day plots on the equator belt
  const plots=new THREE.InstancedMesh(plotGeo,plotMat,Y.days.length); plots.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  const plotInfo=Y.days.map(d=>{ const lon=(d.week+.5)/53*TAU, lat=BAND+(d.dow-3)*.072, n=new THREE.Vector3(Math.cos(lat)*Math.sin(lon),Math.sin(lat),Math.cos(lat)*Math.cos(lon)); return {d,n} });
  spin.add(plots);
  // tree
  const tree=new THREE.Group(); tree.position.set(0,.985*SQ.y,0); spin.add(tree);
  const st0=stats(Y,Y.n-1), maxM=Math.max(1,...st0.mt), L=.95;
  const trunkCurve=new THREE.CatmullRomCurve3([new THREE.Vector3(0,0,0),new THREE.Vector3(.05,L*.3,.02),new THREE.Vector3(-.04,L*.62,-.03),new THREE.Vector3(.02,L,0)]);
  tree.add(new THREE.Mesh(taperTube(trunkCurve,.06,.014,40,lite?8:14),barkMat));
  for(let k=0;k<5;k++){ const a=k/5*TAU+.4, rc=new THREE.CatmullRomCurve3([new THREE.Vector3(0,.04,0),new THREE.Vector3(Math.cos(a)*.08,.0,Math.sin(a)*.08),new THREE.Vector3(Math.cos(a)*.17,-.03,Math.sin(a)*.17)]); tree.add(new THREE.Mesh(taperTube(rc,.025,.004,10,6),barkMat)) }
  const branches=[], leafSets=[], r=rng(Y.y);
  for(let m=0;m<12;m++){
    const u=.28+.62*m/11, base=trunkCurve.getPointAt(u), az=m*2.39996+.3, el=.25+.55*(m/11), len=L*(.32+.42*st0.mt[m]/maxM)*(1-.25*m/11);
    const dir=new THREE.Vector3(Math.cos(az)*Math.cos(el),Math.sin(el),Math.sin(az)*Math.cos(el));
    const g=new THREE.Group(); g.position.copy(base); tree.add(g);
    const p1=dir.clone().multiplyScalar(len*.5).add(new THREE.Vector3(0,len*.06,0)), p2=dir.clone().multiplyScalar(len).add(new THREE.Vector3(0,len*.22,0));
    const cv=new THREE.CatmullRomCurve3([new THREE.Vector3(),p1,p2]); g.add(new THREE.Mesh(taperTube(cv,.02*(1-m/16),.004,18,lite?5:8),barkMat));
    const subs=[]; for(const [su,sa] of [[.45,.8],[.72,-.7]]){ const sp=cv.getPointAt(su), d2=dir.clone().applyAxisAngle(new THREE.Vector3(0,1,0),sa).add(new THREE.Vector3(0,.35,0)).normalize();
      const sc=new THREE.CatmullRomCurve3([sp,sp.clone().add(d2.clone().multiplyScalar(len*.22)),sp.clone().add(d2.clone().multiplyScalar(len*.42)).add(new THREE.Vector3(0,len*.08,0))]);
      g.add(new THREE.Mesh(taperTube(sc,.008,.002,10,5),barkMat)); subs.push(sc) }
    // leaves for this month
    const mdays=Y.days.filter(d=>d.m===m&&d.c>0), per=d=>lite?1:2+lvd(d)*2, total=mdays.reduce((s,d)=>s+per(d),0);
    const im=new THREE.InstancedMesh(leafGeo,leafMat,Math.max(1,total)); im.count=total; im.instanceMatrix.setUsage(THREE.DynamicDrawUsage); g.add(im);
    const leaves=[]; let k=0;
    for(const d of mdays){ const curve=d.r1<.45?cv:subs[d.r1<.2?0:1], uu=.25+.75*Math.min(1,d.d/31), anchor=curve.getPointAt(uu); const col=new THREE.Color(HEX[lvd(d)]); if(lvd(d)===4)col.multiplyScalar(1.9);
      for(let j=0;j<per(d);j++){ const off=new THREE.Vector3(r()-.5,r()-.35,r()-.5).multiplyScalar(len*.22); const q=new THREE.Quaternion().setFromEuler(new THREE.Euler(r()*TAU,r()*TAU,r()*TAU));
        leaves.push({k,day:d.i,pos:anchor.clone().add(off),q,s:.7+r()*.6+lvd(d)*.12,ph:r()*TAU,born:-1}); im.setColorAt(k,col); k++ } }
    if(im.instanceColor)im.instanceColor.needsUpdate=true;
    branches.push(g); leafSets.push({im,leaves});
  }
  // blossoms
  const strong=Y.days.filter(d=>lvd(d)===4&&d.i>300); const bl=new THREE.InstancedMesh(new THREE.SphereGeometry(.012,8,6),blossomMat,Math.max(1,strong.length)); bl.count=0; tree.add(bl);
  // grass around the tree
  const gN=lite?60:220, grass=new THREE.InstancedMesh(new THREE.ConeGeometry(.008,.06,4),grassMat,gN); const gm=new THREE.Matrix4(), gq=new THREE.Quaternion(), up=new THREE.Vector3(0,1,0);
  for(let i=0;i<gN;i++){ const a=r()*TAU, rr=.05+r()*.42, n=new THREE.Vector3(Math.sin(rr)*Math.cos(a),Math.cos(rr),Math.sin(rr)*Math.sin(a)); gq.setFromUnitVectors(up,n); gm.compose(n.clone().headify(),gq,new THREE.Vector3(1,.6+r()*1.2,1)); grass.setMatrixAt(i,gm) }
  spin.add(grass);
  // data rings with commits flying around + satellites
  const ringG=new THREE.Group(); ringG.rotation.set(.32,0,.12); ringG.position.y=-.38; root.add(ringG);
  ringG.add(glowPoints(lite?120:420,i=>{const a=rnd()*TAU, rr=1.45+rnd()*.2; return new THREE.Vector3(Math.cos(a)*rr,(rnd()-.5)*.03,Math.sin(a)*rr)},'#c9d1d9',lite?.025:.04));
  for(const [R,op] of [[1.75,.55],[1.95,.3],[2.08,.18]]){ ringG.add(new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints([...Array(200)].map((_,i)=>new THREE.Vector3(Math.cos(i/200*TAU)*R,0,Math.sin(i/200*TAU)*R))),new THREE.LineBasicMaterial({color:new THREE.Color('#39d353').multiplyScalar(1.4),transparent:true,opacity:op}))) }
  const nodeM2=new THREE.MeshBasicMaterial({color:new THREE.Color('#39d353').multiplyScalar(2)}); for(let k=0;k<(lite?4:10);k++){ const a=k/10*TAU+.3, R=k%2?1.75:1.95, nd=new THREE.Mesh(new THREE.TorusGeometry(.02,.005,6,16),nodeM2); nd.position.set(Math.cos(a)*R,0,Math.sin(a)*R); nd.rotation.x=Math.PI/2; ringG.add(nd) }
  const nCubes=LOOP?36:lite?8:30, cubes=new THREE.InstancedMesh(plotGeo,new THREE.MeshStandardMaterial({color:'#ffffff',roughness:.4}),nCubes); const cubeInfo=[]; { const rr=rng(Y.y+3); for(let k=0;k<nCubes;k++){
    if(LOOP){ const lane=Math.floor(k/12), j=k%12, p=k%4; cubeInfo.push({a:j/12*TAU+lane*.9,R:[1.72,1.88,2.03][lane],sp:TAU/3/LOOP,y:[-.02,.02,0][lane],s:[.05,.04,.06,.045][p],ph:p}) }
    else cubeInfo.push({a:rr()*TAU,R:1.68+rr()*.45,sp:.08+rr()*.12,y:(rr()-.5)*.08,s:.04+rr()*.03,ph:k});
    cubes.setColorAt(k,new THREE.Color(HEX[1+(k%4)]).multiplyScalar(k%4===3?1.9:1.1)) } }
  ringG.add(cubes);
  const sats=[]; if(!lite){ const panelTex=(()=>{const c=document.createElement('canvas');c.width=64;c.height=32;const x=c.getContext('2d');x.fillStyle='#1f3a68';x.fillRect(0,0,64,32);x.strokeStyle='#6ea8ff';x.lineWidth=1;for(let k=0;k<=8;k++){x.beginPath();x.moveTo(k*8,0);x.lineTo(k*8,32);x.stroke()}for(let k=0;k<=4;k++){x.beginPath();x.moveTo(0,k*8);x.lineTo(64,k*8);x.stroke()}const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t})();
    for(let k=0;k<3;k++){ const pivot=new THREE.Group(); pivot.rotation.set(.5-k*.45,k*1.3,.3*k); root.add(pivot); const sat=new THREE.Group(); pivot.add(sat);
      sat.add(new THREE.Mesh(new THREE.BoxGeometry(.06,.06,.09),new THREE.MeshStandardMaterial({color:'#c9d1d9',metalness:.8,roughness:.3})));
      for(const sg of [-1,1]){ const pn=new THREE.Mesh(new THREE.PlaneGeometry(.16,.06),new THREE.MeshStandardMaterial({map:panelTex,side:THREE.DoubleSide,metalness:.5,roughness:.3,emissive:'#0d2244'})); pn.position.x=sg*.12; sat.add(pn) }
      const dish=new THREE.Mesh(new THREE.ConeGeometry(.025,.03,12,1,true),new THREE.MeshStandardMaterial({color:'#e6edf3',side:THREE.DoubleSide})); dish.position.z=.06; dish.rotation.x=-Math.PI/2; sat.add(dish);
      sats.push({pivot,sat,R:2.3+k*.25,sp:.12-.025*k,ph:k*2.1}) } }
  // fireflies
  const ff=glowPoints(lite?14:70,()=>{const a=rnd()*TAU, rr=.15+rnd()*.6; return new THREE.Vector3(Math.cos(a)*rr,1.25+rnd()*.85,Math.sin(a)*rr)},'#e3b341',lite?.06:.09); root.add(ff);
  // butterflies
  const flies=[]; for(let i=0;i<(lite?3:16);i++){ const b=new THREE.Group(), mat=new THREE.MeshBasicMaterial({map:WINGS[i%4],side:THREE.DoubleSide,transparent:true,alphaTest:.05});
    mat.color.setScalar(lite?.9:1.05); const R=new THREE.Mesh(wingGeo,mat), Lw=new THREE.Mesh(wingGeo,mat); Lw.scale.x=-1;
    const body=new THREE.Mesh(new THREE.CapsuleGeometry(.04,.5,4,6),new THREE.MeshBasicMaterial({color:'#15131f'})); body.rotation.x=Math.PI/2;
    b.add(R,Lw,body); b.scale.setScalar(lite?.12:.1); b.visible=false; root.add(b); flies.push({b,R,Lw,ph:i*1.9,sp:.32+(i%5)*.06,rad:.45+(i%4)*.12}) }
  const plotM=new THREE.Matrix4(), q=new THREE.Quaternion(), tmp=new THREE.Matrix4(), sv=new THREE.Vector3(), Z=new THREE.Vector3(0,0,1);
  let lim=Y.limit, st=stats(Y,lim), nFly=0, extra=0, asleepData=false, forceSleep=false, asleep=false, happy=-9;
  function setDay(l,ex=extra){ lim=l; extra=ex; st=stats(Y,lim);
    asleepData=[0,1,2].every(k=>lim-k<0||Y.days[lim-k].c===0); asleep=asleepData||forceSleep;
    plotInfo.forEach(({d,n},i)=>{ const fut=d.i>lim, L=fut?0:lvd(d), h=.012+L*.028; q.setFromUnitVectors(Z,n);
      plotM.compose(n.clone().multiplyScalar(1.0+h/2-.004).headify(),q,sv.set(.088,.058,h)); plots.setMatrixAt(i,plotM);
      const col=new THREE.Color(fut?'#0d1117':HEX[L]); if(L===4)col.multiplyScalar(2.1); if(L===3)col.multiplyScalar(1.25); if(d.i===lim)col.set('#e6edf3').multiplyScalar(2.5); plots.setColorAt(i,col) });
    plots.instanceMatrix.needsUpdate=true; plots.instanceColor.needsUpdate=true;
    const cm=Y.days[lim].m;
    branches.forEach((g,m)=>{ const s=m<cm?1:m===cm?Math.max(.25,Y.days[lim].d/31):0; g.visible=s>0; g.userData.s=s });
    tree.userData.s=.55+.45*Math.min(1,st.act/220);
    let b=0; const mm=new THREE.Matrix4(); for(const d of strong){ if(d.i>lim)continue; const lf=leafSets[d.m].leaves.find(x=>x.day===d.i); if(!lf)continue; const wp=lf.pos.clone().add(branches[d.m].position); mm.makeTranslation(wp.x,wp.y+.01,wp.z); bl.setMatrixAt(b++,mm) } bl.count=b; bl.instanceMatrix.needsUpdate=true;
    nFly=Math.min(flies.length,st.streaks+extra);
    ff.material.uniforms.sz.value=(lite?.06:.09)*(.4+Math.min(1,st.recent/40));
    return st }
  // tail: grows from the back of the planet and curls up behind it
  { const curve=new THREE.CatmullRomCurve3([[.1,-.4,-.82],[.22,-.74,-1.1],[.45,-.86,-1.42],[.78,-.66,-1.62],[.95,-.28,-1.6],[.9,.02,-1.42],[.74,.06,-1.3],[.66,-.08,-1.36]].map(a=>new THREE.Vector3(...a))), TS=lite?40:120, RS=lite?8:16;
    const tg=new THREE.TubeGeometry(curve,TS,.12,RS,false), tp=tg.attributes.position, tc=new Float32Array(tp.count*3), P=new THREE.Vector3(), w=new THREE.Vector3(), cc=new THREE.Color();
    for(let i=0;i<=TS;i++){ const u=i/TS; curve.getPointAt(u,P); const k=1-.55*u;
      for(let j=0;j<=RS;j++){ const id=i*(RS+1)+j; w.fromBufferAttribute(tp,id).sub(P).multiplyScalar(k).add(P); tp.setXYZ(id,w.x,w.y,w.z);
        const nn=fbm(w.x*5+1,w.y*5,w.z*5+2), side=w.y-P.y; cc.copy(rock).lerp(rockL,Math.max(0,nn-.45)*2);
        if(nn>.55&&side>0)cc.lerp(grassC.clone().lerp(grassL,.4),Math.min(1,(nn-.55)*8)); if(Math.abs(nn-.42)<.012)cc.copy(waterL);
        tc.set([cc.r,cc.g,cc.b],id*3) } }
    tg.setAttribute('color',new THREE.BufferAttribute(tc,3)); tg.computeVertexNormals();
    const tm=toonMat({vertexColors:true}); spin.add(new THREE.Mesh(tg,tm)); spin.add(outlineOf(tg,lite?.016:.01));
    const tip=new THREE.Mesh(new THREE.SphereGeometry(.12*.45,16,12),toonMat({color:'#2d333b'})); tip.position.copy(curve.getPointAt(1)); spin.add(tip) }
  const crown=new THREE.Vector3(0,1.7,0);
  function update(t,dt){
    const blink=LOOP?(t%LOOP)>LOOP*.55&&(t%LOOP)<LOOP*.55+.13:((t+(lite?Y.y%7:0))%4.7)<.13, wide=t-happy<1.6;
    for(const E of eyes){ E.open.visible=!asleep; E.lid.visible=asleep; E.shut.visible=asleep; E.open.scale.set(wide?1.15:1,blink&&!wide?.08:(wide?1.15:1),1);
      if(!lite){ E.pu.position.x=THREE.MathUtils.lerp(E.pu.position.x,MOUSE.x*.05,.15); E.pu.position.y=THREE.MathUtils.lerp(E.pu.position.y,MOUSE.y*.04,.15); E.pu.scale.x=wide?1.8:1 } }
    zz.forEach((z,k)=>{ z.visible=asleep; if(!asleep)return; const ph=((t*fq(.35*TAU)/TAU+k/3)%1); z.position.set(.55+ph*.5+Math.sin(t*fq(1)+k)*.05,1.25+ph*.9,.35); z.scale.setScalar(.08+ph*.14); z.material.opacity=Math.sin(ph*Math.PI) });
    spin.rotation.y=LOOP?Math.sin(t*fq(.18))*.1:Math.sin(t*.18)*.22; ringG.rotation.y=LOOP?0:t*.03;
    cubeInfo.forEach((c,k)=>{ const a=c.a+t*c.sp; plotM.compose(sv.set(Math.cos(a)*c.R,c.y+Math.sin(t*fq(1.3)+c.ph)*.02,Math.sin(a)*c.R),q.setFromEuler(new THREE.Euler(t*fq(.5)+c.ph,t*fq(.3),0)),new THREE.Vector3(c.s,c.s,c.s)); cubes.setMatrixAt(k,plotM) }); cubes.instanceMatrix.needsUpdate=true;
    for(const S of sats){ const a=LOOP?S.ph+Math.sin(t*fq(.5)+S.ph)*.25:t*S.sp+S.ph; S.sat.position.set(Math.cos(a)*S.R,0,Math.sin(a)*S.R); S.sat.rotation.y=-a; }
    tree.scale.setScalar(LOOP?tree.userData.s:THREE.MathUtils.lerp(tree.scale.x||.01,tree.userData.s,.06));
    tree.rotation.z=Math.sin(t*fq(.6))*.015; tree.rotation.x=Math.sin(t*fq(.45))*.012;
    branches.forEach((g,m)=>{ const s=LOOP?g.userData.s:THREE.MathUtils.lerp(g.scale.x||.001,g.userData.s,.08); g.scale.setScalar(Math.max(.001,s)); g.rotation.z=Math.sin(t*fq(.9)+m)*.03 });
    for(const {im,leaves} of leafSets){ if(!im.parent.visible)continue;
      for(const lf of leaves){ const on=lf.day<=lim; if(on&&lf.born<0)lf.born=LOOP?-99:t; if(!on)lf.born=-1;
        const grow=on?Math.min(1,(t-lf.born)*2.5):0, s=lf.s*(grow<1?grow*(1.25-.25*grow):1);
        tmp.makeRotationFromQuaternion(lf.q); const w=new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.sin(t*fq(1.7)+lf.ph)*.25,0,Math.cos(t*fq(1.3)+lf.ph)*.2)).premultiply(lf.q);
        plotM.compose(lf.pos,w,sv.set(s,s,s)); im.setMatrixAt(lf.k,plotM) }
      im.instanceMatrix.needsUpdate=true }
    // crown centre follows tree size
    crown.set(0,.985*SQ.y+tree.scale.x*.62,0);
    flies.forEach((f,i)=>{ f.b.visible=i<nFly; if(!f.b.visible)return;
      const a=t*fq(f.sp)+f.ph, k1=LOOP?2:2.3, k2=LOOP?2:1.6, p=new THREE.Vector3(Math.cos(a)*f.rad*(1+.25*Math.sin(a*k1+i)),Math.sin(a*k2+i)*.22+.05*Math.sin(t*fq(3)+i),Math.sin(a)*f.rad).multiplyScalar(tree.scale.x).add(crown);
      const nx=new THREE.Vector3(Math.cos(a+.05)*f.rad,Math.sin((a+.05)*k2+i)*.22,Math.sin(a+.05)*f.rad).multiplyScalar(tree.scale.x).add(crown);
      f.b.position.copy(p); f.b.lookAt(nx); const fl=Math.sin(t*fq(14)+i*2)*.9+.2; f.R.rotation.z=fl; f.Lw.rotation.z=-fl });
    ff.position.y=(tree.scale.x-1)*.6; ff.scale.setScalar(tree.scale.x);
    for(const o of [ff,ringG.children[0]])o.material.uniforms.t.value=t;
  }
  setDay(lim);
  return {root,plots,plotInfo,setDay,update,poke(t){happy=t},sleep(on){forceSleep=on; asleep=asleepData||on},get lim(){return lim},stats:()=>st,dispose(){root.traverse(o=>{o.geometry&&o.geometry!==plotGeo&&o.geometry!==leafGeo&&o.geometry!==wingGeo&&o.geometry.dispose()})}};
}

