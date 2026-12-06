/* Bundle the local viewer and regenerate the two source projections.
   Dependencies live in .build-tools (three, esbuild, @mlightcad/libredwg-web). */
const fs=require('node:fs');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
const deps=path.join(root,'.build-tools','node_modules');
const {buildSync}=require(path.join(deps,'esbuild'));
const db=JSON.parse(fs.readFileSync(path.join(root,'.build-tools/dwg.json')));
const num=v=>Number(v.toFixed(3));
const point=p=>num(p.x)+' '+num(-p.y);
function renderEntity(e){
 const p=e.startPoint||e.center||e.vertices?.[0]||e.subDefinitionPoint1;
 if(!p||p.x<205||p.x>820)return '';
 if(e.type==='TEXT'&&!/^\d+$/.test(e.text))return '';
 let el='';
 if(e.type==='LINE')el='<path d="M'+point(e.startPoint)+' L'+point(e.endPoint)+'"/>';
 if(e.type==='CIRCLE')el='<circle cx="'+num(e.center.x)+'" cy="'+num(-e.center.y)+'" r="'+num(e.radius)+'"/>';
 if(e.type==='ARC'){
   const at=a=>point({x:p.x+e.radius*Math.cos(a),y:p.y+e.radius*Math.sin(a)});
   el='<path d="M'+at(e.startAngle)+' A'+num(e.radius)+' '+num(e.radius)+' 0 0 0 '+at(e.endAngle)+'"/>';
 }
 if(e.type==='LWPOLYLINE'){
   const vs=e.vertices,n=vs.length,closed=Boolean(e.flag&512);
   let d='M'+point(vs[0]);
   for(let i=0;i<n-1+(closed?1:0);i++){
     const a=vs[i],b=vs[(i+1)%n],t=a.bulge;
     if(t){const r=num(Math.hypot(a.x-b.x,a.y-b.y)*(1+t*t)/(4*Math.abs(t)));d+=' A'+r+' '+r+' 0 '+(+Math.abs(t)>1?1:0)+' '+(t>0?0:1)+' '+point(b)}
     else d+=' L'+point(b)
   }
   el='<path d="'+d+(closed?' Z':'')+'"/>'
 }
 if(e.type==='TEXT')el='<text x="'+num(p.x)+'" y="'+num(-p.y)+'" fill="#326548" stroke="none" font-family="Arial" font-size="'+num(e.textHeight)+'">'+e.text+'</text>';
 if(e.type==='DIMENSION'){
   const a=e.subDefinitionPoint1,b=e.subDefinitionPoint2,at=e.definitionPoint,t=e.textPoint;
   const vertical=e.rotationAngle>1;
   const v1=vertical?{x:at.x,y:a.y}:{x:a.x,y:at.y},v2=vertical?{x:at.x,y:b.y}:{x:b.x,y:at.y};
   const val=e.name==='*D12'?'Ø40k6':(e.text||Math.round(e.measurement).toString()).replace('%%C','Ø');
   const tick=v=>'<path d="M'+num(v.x-1.6)+' '+num(-v.y+1.6)+' l3.2 -3.2"/>';
   el='<path d="M'+point(a)+' L'+point(v1)+' L'+point(v2)+' L'+point(b)+'"/>'+tick(v1)+tick(v2)+'<text transform="translate('+point(t)+') rotate('+(vertical?-90:0)+')" text-anchor="middle" fill="#386e4d" stroke="none" font-family="Arial" font-size="5">'+val+'</text>';
 }
 const c={CONTUR:'#263b31',AXE:'#73917b',SUBTIRE:'#78867a',COTE:'#64906b'}[e.layer]||'#718774';
 return '<g fill="none" stroke="'+c+'" stroke-width="'+(e.layer==='CONTUR'?.85:.43)+'" '+(e.layer==='AXE'?'stroke-dasharray="6 1.5 1 1.5"':'')+'>'+el+'</g>';
}
for(const [name,vb,min,max] of [['side','225 -833 590 390',445,838],['plan','225 -446 590 443',0,445]]){
 const entities=db.entities.filter(e=>{
   const p=e.startPoint||e.center||e.vertices?.[0]||e.subDefinitionPoint1;
   return p&&p.y>=min&&p.y<max&&e.layer!=='CHENAR'
 });
 fs.writeFileSync(path.join(__dirname,name+'.svg'),'<svg xmlns="http://www.w3.org/2000/svg" viewBox="'+vb+'"><title>RC-00 — '+name+' projection</title>'+entities.map(renderEntity).join('')+'</svg>');
}
fs.writeFileSync(path.join(__dirname,'geometry.js'),'window.RC_GEOMETRY="'+fs.readFileSync(path.join(root,'model/RC-00.glb')).toString('base64')+'";');
buildSync({entryPoints:[path.join(__dirname,'studio.js')],outfile:path.join(__dirname,'app.js'),bundle:true,minify:true,nodePaths:[deps],legalComments:'eof',target:'es2020'});
fs.copyFileSync(path.join(deps,'three/LICENSE'),path.join(__dirname,'Three-LICENSE.txt'));
