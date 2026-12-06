import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';

const $ = id => document.getElementById(id);
const paths = {
 model:'M3 9 12 4l9 5-9 5z M3 9v8l9 5 9-5V9 M12 14v8 M7 7l9 5',
 cube:'M3.5 7.5 12 3l8.5 4.5v9L12 21l-8.5-4.5z M3.5 7.5 12 12l8.5-4.5 M12 12v9',
 drawing:'M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z M9 4v14 M15 6v14',
 download:'M12 3v12 M7 10l5 5 5-5 M4 16v4h16v-4',
 down:'m6 9 6 6 6-6',right:'m9 6 6 6-6 6',layers:'m3 8 9-5 9 5-9 5z M3 12l9 5 9-5 M3 16l9 5 9-5',
 ruler:'m3 16 13-13 5 5L8 21z M7 12l2 2 M10 9l2 2 M13 6l2 2',
 fit:'M4 9V4h5 M15 4h5v5 M20 15v5h-5 M9 20H4v-5',
 grid:'M4 4h16v16H4z M4 9h16 M4 15h16 M9 4v16 M15 4v16',
 edges:'M3 7l9-4 9 4v10l-9 4-9-4z M3 7l9 5 9-5 M12 12v9 M3 17l9-5 9 5',
 file:'M6 3h8l4 4v14H6z M14 3v5h4 M9 12h6 M9 16h6',
 eye:'M2 12s4-6.5 10-6.5S22 12 22 12s-4 6.5-10 6.5S2 12 2 12z M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
 hidden:'m3 3 18 18 M8 6q8-3 14 6l-3 4 M15 18Q7 21 2 12l3-4',
 housing:'M3 19V9l4-3 7-2 5 4 2 5v6z M3 14h18 M6 20h12',
 gear:'M9 3h6l.6 2.7 2 .9 2.6-.7 2 4-2.1 2 .1 2.1 1.4 1.9-2.7 3.4-2.6-.7-2 .9-.6 2.5H9l-.6-2.5-2-.9-2.5.7-2.1-3.8 1.8-2-.1-2.1L2 9.2l2.2-3.3 2.4.7 2-.9z M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
 bearing:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0 M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0',
 covers:'M20 12a8 8 0 1 1-16 0 8 8 0 0 1 16 0 M14 12a2 2 0 1 1-4 0 2 2 0 0 1 4 0 M8 7l1 1 M15 16l1 1 M7 16l1-1 M16 8l1-1',
 bolt:'m5 17 9-9 M7 20 17 10 M3 18l3 3 M12 7l4-4 5 5-4 4z M7 15l3 3 M9 13l3 3',
 key:'m3 15 11-11 7 6-11 11z M3 15l7 6 M6 13l7 5',tool:'m14 4 1 4 3 1 3-3c2 6-2 10-7 9L7 22l-4-4 8-8c-1-3 0-5 3-6z',
 close:'m6 6 12 12 M18 6 6 18'
};
function icon(name){return '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="'+paths[name]+'"/></svg>'}
document.querySelectorAll('[data-icon]').forEach(n=>n.innerHTML=icon(n.dataset.icon));
const categories = [
 ['Housing','housing'],['Transmission','gear'],['Bearings','bearing'],['Bearing covers','covers'],
 ['Seals and keys','key'],['Flange hardware','bolt'],['Accessories','tool']
];
const specRows=[
 ['Operating data',[['Rated power','22.5 kW'],['Nominal ratio','4.5 : 1'],['Input speed','1,318 rpm'],['Output speed','307 rpm'],['Input torque','247.5 N·m'],['Output torque','1,113.75 N·m']]],
 ['Drawing dimensions',[['Shaft centres','160 mm'],['Input end','Ø40 k6'],['Output end','Ø50 k6'],['Nominal width','444 mm'],['Nominal height','353 mm']]],
 ['Bearing pairs',[['Input','2 × 30206'],['Output','2 × 30208']]]
];
$('specs-panel').innerHTML=specRows.map(([name,rows])=>'<h3>'+name+'</h3><dl>'+rows.map(([k,v])=>'<div><dt>'+k+'</dt><dd>'+v+'</dd></div>').join('')+'</dl>').join('');
function inspector(specs){
 $('tab-specs').setAttribute('aria-pressed',specs);$('tab-assembly').setAttribute('aria-pressed',!specs);
 $('specs-panel').hidden=!specs;$('assembly-panel').hidden=specs;
}
$('tab-specs').onclick=()=>inspector(true);$('tab-assembly').onclick=()=>inspector(false);
$('files').onclick=()=>{const el=$('downloads');el.hidden=!el.hidden;$('files').setAttribute('aria-expanded',!el.hidden)};
document.addEventListener('click',e=>{if(!e.target.closest('.file-wrap')){$('downloads').hidden=true;$('files').setAttribute('aria-expanded',false)}});
$('drawing').onclick=()=>$('reference').showModal();$('close').onclick=()=>$('reference').close();
$('reference').addEventListener('click',e=>{if(e.target===$('reference')&&e.offsetX<0)$('reference').close()});
document.querySelectorAll('[data-ref]').forEach(btn=>btn.onclick=()=>{
 const id=btn.dataset.ref;
 document.querySelectorAll('[data-ref]').forEach(b=>b.setAttribute('aria-pressed',b===btn));
 $('sheet').hidden=id==='notes';$('model-notes').hidden=id!=='notes';
 if(id!=='notes'){$('sheet-img').src='viewer/'+id+'.svg';$('sheet-img').alt=id==='side'?'Side elevation extracted from the source DWG':'Sectional plan extracted from the source DWG'}
});
async function start(){
 const host=$('viewport'), scene=new THREE.Scene();
 const renderer=new THREE.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true});
 renderer.setPixelRatio(Math.min(window.devicePixelRatio,2));
 renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFShadowMap;
 renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.12;
 host.appendChild(renderer.domElement);
 const env=new RoomEnvironment(), pmrem=new THREE.PMREMGenerator(renderer);
 const reflection=pmrem.fromScene(env,.04);scene.environment=reflection.texture;scene.environmentIntensity=.85;
 env.dispose();pmrem.dispose();
 const sun=new THREE.DirectionalLight(0xfff7df,2.25);sun.position.set(-420,760,500);
 sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);
 Object.assign(sun.shadow.camera,{left:-510,right:510,top:520,bottom:-520,near:1,far:2000});
 sun.shadow.normalBias=.28;sun.shadow.bias=-.00015;sun.shadow.radius=3;
 sun.target.position.set(105,135,0);scene.add(sun,sun.target,new THREE.HemisphereLight(0xfffdf3,0x939e8f,.9));
 const floor=new THREE.Mesh(new THREE.PlaneGeometry(6000,6000),new THREE.ShadowMaterial({opacity:.16}));
 floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;scene.add(floor);
 const grid=new THREE.GridHelper(1800,72,0x98a99a,0x9dab9d);
 grid.material.transparent=true;grid.material.opacity=.27;grid.material.depthWrite=false;scene.add(grid);
 const raw=Uint8Array.from(atob(window.RC_GEOMETRY),c=>c.charCodeAt(0));
 delete window.RC_GEOMETRY;
 const asset=await new GLTFLoader().parseAsync(raw.buffer,'');
 const model=asset.scene;model.scale.setScalar(1000);scene.add(model);
 const components=[];model.traverse(m=>{if(m.isMesh){m.material=m.material.clone();m.castShadow=true;m.receiveShadow=true;m.geometry.computeBoundingBox();components.push(m)}});
 const orth=new THREE.OrthographicCamera(-1,1,1,-1,.1,12000);
 const persp=new THREE.PerspectiveCamera(33,1,.1,12000);
 let camera=orth,control,mode='Assembled',chosen=null,isolated=false,edgeMode=false;
 const expanded=new Set(),overrides=new Map();
 let frame=0, width=1,height=1;
 function draw(){if(frame)return;frame=requestAnimationFrame(()=>{frame=0;renderer.render(scene,camera);axes()})}
 const origin=new THREE.Vector3();
 function axes(){
   const inv=camera.quaternion.clone().invert();
   const ends=[['X',1,0,0,'#a04c3a'],['Y',0,0,-1,'#55844c'],['Z',0,1,0,'#507da0']].map(([label,x,y,z,color])=>{
     const v=new THREE.Vector3(x,y,z).applyQuaternion(inv);return {label,v,color}
   }).sort((a,b)=>a.v.z-b.v.z);
   $('axes').innerHTML=ends.map(({label,v,color})=>'<line x1="30" y1="31" x2="'+(30+19*v.x)+'" y2="'+(31-19*v.y)+'" stroke="'+color+'" stroke-width="1.7"/><text text-anchor="middle" x="'+(30+25*v.x)+'" y="'+(34-25*v.y)+'" fill="'+color+'">'+label+'</text>').join('')+'<circle cx="30" cy="31" r="2" fill="#627867"/>';
   const pxPerMm=camera.isOrthographicCamera?height*camera.zoom/(camera.top-camera.bottom):height/(2*camera.position.distanceTo(control.target)*Math.tan(THREE.MathUtils.degToRad(camera.fov/2)));
   const mm=[1,2,5,10,20,50,100,200,500,1000].find(v=>v*pxPerMm>=35)??1000;
   $('scale').firstElementChild.textContent=mm+' mm';$('scale').lastElementChild.style.width=mm*pxPerMm+'px';
 }
 function controls(target){
   if(control)control.dispose();
   control=new OrbitControls(camera,renderer.domElement);control.target.copy(target);
   control.minDistance=40;control.maxDistance=6500;control.maxZoom=16;control.minZoom=.12;
   control.maxPolarAngle=Math.PI*.98;control.addEventListener('change',draw);
   control.update();
 }
 controls(origin);
 function corners(){
   model.updateMatrixWorld(true);
   const result=[];
   components.filter(m=>m.visible).forEach(m=>{
     const {min,max}=m.geometry.boundingBox;
     for(const x of [min.x,max.x])for(const y of [min.y,max.y])for(const z of [min.z,max.z])
       result.push(new THREE.Vector3(x,y,z).applyMatrix4(m.matrixWorld))
   });
   return result.length?result:[new THREE.Vector3(-100,0,-115),new THREE.Vector3(344,353,115)];
 }
 const directions={'Isometric':[-1,1,1],'Front perspective':[-.58,.44,1.4],'Rear perspective':[.68,.46,-1.35],'Top':[0,1,0],'Side elevation':[0,0,1]};
 function fit(name=null){
   const points=corners(),target=new THREE.Box3().setFromPoints(points).getCenter(new THREE.Vector3());
   const previousDirection=camera.position.clone().sub(control.target).normalize();
   if(name){camera=name.includes('perspective')?persp:orth;$('camera').value=name}
   const direction=name?new THREE.Vector3(...directions[name]).normalize():previousDirection;
   if(direction.lengthSq()<.1)direction.set(-1,1,1).normalize();
   camera.up.set(0,1,0);if(direction.y>.999)camera.up.set(0,0,-1);
   camera.position.copy(target).addScaledVector(direction,1200);camera.lookAt(target);camera.updateMatrixWorld();
   const inv=camera.quaternion.clone().invert();
   const local=points.map(p=>p.clone().sub(target).applyQuaternion(inv));
   const b=new THREE.Box3().setFromPoints(local),mid=b.getCenter(new THREE.Vector3());
   target.add(new THREE.Vector3(mid.x,mid.y,0).applyQuaternion(camera.quaternion));
   const aspect=width/height;
   if(camera.isOrthographicCamera){
     const frustum=Math.max((b.max.y-b.min.y)/.76,(b.max.x-b.min.x)/(.81*aspect),45);
     camera.left=-frustum*aspect/2;camera.right=-camera.left;camera.top=frustum/2;camera.bottom=-camera.top;camera.zoom=1;
     camera.position.copy(target).addScaledVector(direction,1400);
   }else{
     camera.aspect=aspect;const tan=Math.tan(THREE.MathUtils.degToRad(camera.fov/2));
     const distance=Math.max(...local.map(v=>v.z+Math.max(Math.abs(v.x-mid.x)/(.81*aspect*tan),Math.abs(v.y-mid.y)/(.76*tan))));
     camera.position.copy(target).addScaledVector(direction,Math.max(distance,75));
   }
   camera.updateProjectionMatrix();controls(target);draw();
 }
 function modeVisible(m){
   if(mode==='Drivetrain')return ['Transmission','Bearings','Seals and keys'].includes(m.userData.category);
   if(mode==='Open housing')return !(m.userData.positionNumber===2||m.userData.positionNumber===17||
     (m.userData.positionNumber===18&&!/sight glass|drain/i.test(m.userData.label)));
   return true;
 }
 function applyVisibility(){
   components.forEach(m=>{
      m.visible=isolated?m===chosen:(overrides.get(m.userData.category)??modeVisible(m));
      const d=m.userData.explode;m.position.set(...d).multiplyScalar(mode==='Exploded'?.001:0);
   });
   floor.position.y=mode==='Exploded'?-40.5:-.5;grid.position.y=floor.position.y+.1;
 }
 function select(m,open=true){
    if(chosen)chosen.material.emissive.setHex(0);
    chosen=m;isolated=false;
    if(m){m.material.emissive.setHex(0x295a20);if(open){expanded.add(m.userData.category);inspector(false)}}
    applyVisibility();tree();draw();
 }
 function tree(){
   const visible=components.filter(m=>m.visible).length;
   $('component-count').textContent=visible===components.length?visible:visible+' / '+components.length;
   $('tree').replaceChildren();
   categories.forEach(([name,glyph])=>{
      const all=components.filter(m=>m.userData.category===name),shown=all.some(m=>m.visible),opened=expanded.has(name);
      const group=document.createElement('div'),row=document.createElement('div');
      row.className='group-header'+(opened?' opened':'')+(shown?'':' off');
      const toggle=document.createElement('button');toggle.className='group-toggle';toggle.setAttribute('aria-expanded',opened);
      toggle.innerHTML='<i data-icon>'+icon('right')+'</i><i data-icon>'+icon(glyph)+'</i><span>'+name+'</span>';
      toggle.onclick=()=>{if(opened)expanded.delete(name);else expanded.add(name);tree()};
      const count=document.createElement('span');count.className='group-count';count.textContent=all.length;
      const eye=document.createElement('button');eye.className='eye';eye.innerHTML='<i data-icon>'+icon(shown?'eye':'hidden')+'</i>';eye.title=(shown?'Hide ':'Show ')+name;eye.setAttribute('aria-label',eye.title);
      eye.onclick=()=>{isolated=false;overrides.set(name,!shown);if(chosen?.userData.category===name&&shown){chosen.material.emissive.setHex(0);chosen=null}applyVisibility();tree();draw()};
      row.append(toggle,count,eye);group.append(row);
      if(opened)for(const m of all){
         const button=document.createElement('button');button.className='part-row'+(chosen===m?' active':'')+(m.visible?'':' off');
         button.innerHTML='<small>'+String(m.userData.positionNumber).padStart(2,'0')+'</small><span>'+m.userData.label+'</span>';
         button.onclick=()=>select(m,false);group.append(button)
      }
      $('tree').append(group)
   });
   const sel=$('selection');sel.hidden=!chosen;
   if(chosen){sel.innerHTML='<small>DWG POSITION '+String(chosen.userData.positionNumber).padStart(2,'0')+'</small><strong>'+chosen.userData.label+'</strong><button>'+(isolated?'Return to assembly':'Isolate component')+'</button> &nbsp; <button>Clear</button>';
     sel.querySelector('button').onclick=()=>{isolated=!isolated;applyVisibility();tree();fit()};
     sel.querySelector('button:last-child').onclick=()=>{const was=isolated;select(null);if(was)fit()}
   }
 }
 function changeMode(value){
   mode=value;overrides.clear();select(null,false);
   document.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.mode===mode));
   fit();
 }
 $('modes').onclick=e=>{const b=e.target.closest('[data-mode]');if(b)changeMode(b.dataset.mode)};
 $('camera').onchange=()=>fit($('camera').value);$('fit').onclick=()=>fit();
 $('grid').onclick=()=>{grid.visible=!grid.visible;$('grid').setAttribute('aria-pressed',grid.visible);draw()};
 $('edges').onclick=()=>{edgeMode=!edgeMode;$('edges').setAttribute('aria-pressed',edgeMode);
    for(const m of components){
      if(!m.userData.edgeLines&&edgeMode){
         const lines=new THREE.LineSegments(new THREE.EdgesGeometry(m.geometry,32),new THREE.LineBasicMaterial({color:0x152921,transparent:true,opacity:.32,depthWrite:false}));
         m.add(lines);m.userData.edgeLines=lines;
      }
      if(m.userData.edgeLines)m.userData.edgeLines.visible=edgeMode;
    }draw()
 };
 let press=null;
 host.addEventListener('pointerdown',e=>{press={x:e.clientX,y:e.clientY,button:e.button}});
 host.addEventListener('pointermove',e=>{if(press&&press.button===0&&Math.hypot(e.clientX-press.x,e.clientY-press.y)>4)$('camera').value='Custom view'});
 window.addEventListener('pointerup',e=>{
    if(!press)return;
    const click=press.button===0&&Math.hypot(e.clientX-press.x,e.clientY-press.y)<4;press=null;
    if(!click||!host.contains(e.target))return;
    const r=host.getBoundingClientRect(),ray=new THREE.Raycaster();
    ray.setFromCamera(new THREE.Vector2((e.clientX-r.left)/r.width*2-1,-(e.clientY-r.top)/r.height*2+1),camera);
    const hit=ray.intersectObjects(components.filter(m=>m.visible),false)[0];select(hit?.object??null);
 });
 document.addEventListener('keydown',e=>{if($('reference').open||e.target.tagName==='SELECT')return;if(e.key.toLowerCase()==='f')fit();if(e.key==='Escape'){const was=isolated;select(null);if(was)fit()}});
 function resize(){width=host.clientWidth;height=host.clientHeight;renderer.setSize(width,height,false);fit($('camera').value==='Custom view'?null:$('camera').value)}
 new ResizeObserver(resize).observe(host);tree();resize();$('notice').hidden=true;
}
start().catch(e=>{console.error(e);$('notice').textContent='The 3D view could not start. Enable WebGL 2 or open the STEP or GLB from Model files.'});
