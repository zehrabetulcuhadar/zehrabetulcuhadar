// Renders one commit planet. Two modes:
//   - live: index.html opened in a browser, animates on its own
//   - loop (?loop=6): renders nothing by itself; record.mjs calls window.planetScene.frame(t) for each frame
import * as THREE from 'three';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/addons/postprocessing/RenderPass.js';
import {UnrealBloomPass} from 'three/addons/postprocessing/UnrealBloomPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';
import {buildWorld, yearFromPlanet, setLoop, LOOP, TAU, rng, SPRITE, GALAXY} from './world.js';

const params=new URLSearchParams(location.search);
const loop=Number(params.get('loop'))||null;
setLoop(loop);
const fq=w=>LOOP?Math.max(1,Math.round(w*LOOP/TAU))*TAU/LOOP:w;

async function start(){
  const planet=await (await fetch(params.get('data')||'../data/planet.json',{cache:'no-store'})).json();
  const canvas=document.getElementById('planet');
  const renderer=new THREE.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:!!loop});
  renderer.toneMapping=THREE.ACESFilmicToneMapping; renderer.toneMappingExposure=1.3; renderer.outputColorSpace=THREE.SRGBColorSpace;
  const scene=new THREE.Scene(), cam=new THREE.PerspectiveCamera(36,1,.05,200);
  cam.position.set(1.75,1.1,5.6); const target=new THREE.Vector3(0,.56,0); cam.lookAt(target);
  scene.add(new THREE.HemisphereLight('#c9d1d9','#21262d',1.1));
  const sun=new THREE.DirectionalLight('#fff1de',3.2); sun.position.set(-4,5,3); scene.add(sun);
  const rim=new THREE.DirectionalLight('#58a6ff',1.6); rim.position.set(4,1,-5); scene.add(rim);
  const treeLight=new THREE.PointLight('#39d353',.9,2.5); treeLight.position.set(0,1.75,0); scene.add(treeLight);
  // stars: each twinkles at a whole number of cycles per loop
  const n=3500,pos=new Float32Array(n*3),ph=new Float32Array(n),sz=new Float32Array(n); const r=rng(3);
  for(let i=0;i<n;i++){ const u=r()*2-1,a=r()*TAU,s=Math.sqrt(1-u*u),R=60+r()*40; pos.set([Math.cos(a)*s*R,u*R,Math.sin(a)*s*R],i*3); ph[i]=r(); sz[i]=.4+r()**4*3.2 }
  const sg=new THREE.BufferGeometry(); sg.setAttribute('position',new THREE.BufferAttribute(pos,3)); sg.setAttribute('phase',new THREE.BufferAttribute(ph,1)); sg.setAttribute('sz',new THREE.BufferAttribute(sz,1));
  const speed=LOOP?`(floor(1.+phase*2.)*${fq(1)})`:'(.6+phase*2.)';
  const stars=new THREE.Points(sg,new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,uniforms:{t:{value:0},map:{value:SPRITE}},
    vertexShader:`attribute float phase;attribute float sz;uniform float t;varying float a;varying vec3 c;void main(){a=.45+.55*sin(t*${speed}+phase*40.);c=mix(vec3(.8,.85,1.),vec3(1.,.9,.8),step(.8,phase));vec4 mv=modelViewMatrix*vec4(position,1.);gl_PointSize=sz*2.2;gl_Position=projectionMatrix*mv;}`,
    fragmentShader:`uniform sampler2D map;varying float a;varying vec3 c;void main(){gl_FragColor=vec4(c*1.4,texture2D(map,gl_PointCoord).a*a);}`}));
  scene.add(stars);
  const neb=new THREE.Mesh(new THREE.SphereGeometry(110,48,32),new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,
    vertexShader:`varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`varying vec3 d;float h(vec3 p){return fract(sin(dot(p,vec3(12.9898,78.233,45.164)))*43758.5453);}
    float n(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z);}
    float f(vec3 p){float s=0.,a=.5;for(int i=0;i<6;i++){s+=a*n(p);p*=2.1;a*=.5;}return s;}
    void main(){float v=f(d*2.6+vec3(4.));float w=f(d*5.+v*1.5);float band=exp(-pow((d.y+d.x*.4-.1)*2.4,2.));
    vec3 c=vec3(.025,.032,.045)+vec3(.30,.36,.45)*pow(w,3.)*band*.22+vec3(.10,.40,.22)*pow(v,4.)*band*.16;gl_FragColor=vec4(c,1.);}`}));
  scene.add(neb);
  const gx=new THREE.Sprite(new THREE.SpriteMaterial({map:GALAXY,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,opacity:.55})); gx.position.set(-30,13,-52); gx.scale.set(10,10,1); gx.material.rotation=-.35; scene.add(gx);

  const year=yearFromPlanet(planet.years.at(-1));
  const world=buildWorld(year,false); scene.add(world.root);
  world.setDay(year.limit);

  const composer=new EffectComposer(renderer); composer.addPass(new RenderPass(scene,cam));
  const bloom=new UnrealBloomPass(new THREE.Vector2(256,256),.7,.5,.88); composer.addPass(bloom); composer.addPass(new OutputPass());
  function resize(){ const w=canvas.clientWidth,h=canvas.clientHeight; renderer.setPixelRatio(loop?1:Math.min(2,devicePixelRatio||1)); renderer.setSize(w,h,false); composer.setPixelRatio(renderer.getPixelRatio()); composer.setSize(w,h); cam.aspect=w/h; cam.updateProjectionMatrix() }
  resize(); addEventListener('resize',resize);
  function frame(t){ world.update(t,1/30); stars.material.uniforms.t.value=t; composer.render() }
  window.planetScene={planet,frame,asleep:planet.stats.asleep};
  if(!loop){ const clock=new THREE.Clock(); const tick=()=>{ frame(clock.getElapsedTime()); requestAnimationFrame(tick) }; tick() }
  document.documentElement.dataset.ready='1';
}
start().catch(e=>{ document.documentElement.dataset.error=String(e&&e.stack||e); console.error(e) });
