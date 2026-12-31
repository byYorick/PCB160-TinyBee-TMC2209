"""Orthographic R02 sheet, rendered from the CAD tessellation. Requires Chromium + Playwright."""
import json,base64,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path(__file__).resolve().parent/'out'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=shutil.which("chromium"),args=['--no-sandbox'])
    page=browser.new_page()
    page.set_content('<canvas width="2400" height="1810"></canvas><script>const model='+ (out/'scene.json').read_text() +'</script>')
    image=page.evaluate(r"""()=>{
const canvas=document.querySelector('canvas'), c=canvas.getContext('2d'), [palette,parts]=model;
const ink='#173341',teal='#007972', light='#cddadb',muted='#486471';
const rect=(x,y,w,h,col)=>{c.fillStyle=col;c.fillRect(x,y,w,h)};
const line=(x,y,X,Y,col=light,width=2)=>{c.beginPath();c.moveTo(x,y);c.lineTo(X,Y);c.lineWidth=width;c.strokeStyle=col;c.stroke()};
const text=(s,x,y,size=23,col=ink,wt=500,align='left')=>{c.textAlign=align;c.fillStyle=col;c.font=wt+' '+size+'px Arial';c.fillText(s,x,y)};
rect(0,0,2400,1810,'white');rect(0,0,2400,14,teal);
text('PCB160',68,91,56,ink,700);text('Габаритные виды',342,90,46);
text('R02     /     ПРОЕКТ ДЛЯ ПРОВЕРКИ',2328,84,26,teal,700,'right');
line(68,127,2332,127);line(1200,161,1200,1640);line(68,905,2332,905);
function dim(x,y,x2,y2,s){
 c.save();c.translate(x,y);c.rotate(Math.atan2(y2-y,x2-x));let L=Math.hypot(x2-x,y2-y);
 line(0,0,L,0,teal,2.2);
 for(let a of [0,L]){line(a,-12,a,12,teal);line(a-7,7,a+7,-7,teal,3)}
 rect(L/2-55,-19,110,38,'white');text(s,L/2,9,27,teal,700,'center');c.restore()
}
function view(index,mode,title,left,top,scale,shell=false){
 const W=1020,H=574,buf=c.createImageData(W,H),depth=new Float32Array(W*H).fill(-1e6),idx=new Int16Array(W*H).fill(-1);
 buf.data.fill(255);
 const cx=mode==1?0:mode==2?39.5:shell?65:39.5, cy=shell?231:mode==2?0:185.25;
 text(index,left-21,top-28,25,teal,700);text(title,left+40,top-28,28,ink,700);
 function map([x,y,z]){
   let [u,v,t]=mode===0?[x,z,-y]:mode===1?[y,z,x]:[x,y,z];
   return [W/2+(u-cx)*scale,H/2-(v-cy)*scale,t]
 }
 for(let i=0;i<parts.length;i++){
   const [name,col,g,vertices,faces]=parts[i];
   if(!shell&&['shell','door'].includes(g)||col=='glass')continue;
   const vs=vertices.map(map),rgb=palette[col].match(/../g).map(h=>parseInt(h,16));
   for(const [a,b,d] of faces){
     const [u,v,w]=vs[a],[j,k,l]=vs[b],[q,r,s]=vs[d];
     const ux=j-u,uy=k-v,uz=l-w,vx=q-u,vy=r-v,vz=s-w;
     const area=ux*vy-uy*vx;if(Math.abs(area)<1e-6)continue;
     let A=Math.ceil(Math.min(u,j,q)),B=Math.floor(Math.max(u,j,q)),C=Math.ceil(Math.min(v,k,r)),D=Math.floor(Math.max(v,k,r));
     let nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,shade=.57+.43*Math.abs((area-.3*nx-.4*ny)/Math.hypot(area,nx,ny)/1.118);
     for(let y=C;y<=D;y++)for(let x=A;x<=B;x++){
       let p=(vy*(x-u)-vx*(y-v))/area,t=(ux*(y-v)-uy*(x-u))/area;
       if(p<0||t<0||p+t>1)continue;
       const z=w+uz*p+vz*t, f=x+W*y;
       if(z<depth[f])continue;
       depth[f]=z;idx[f]=i;
       for(let m=0;m<3;m++)buf.data[4*f+m]=rgb[m]*shade*.87+28;
       buf.data[4*f+3]=255
     }
   }
 }
 for(let h=W;h<idx.length;h++)if(idx[h]>=0&&(idx[h-1]!=idx[h]||idx[h-W]!=idx[h]||Math.abs(depth[h-1]-depth[h])>6||Math.abs(depth[h-W]-depth[h])>6)){
   buf.data.set([38,62,75,255],h*4)
 }
 c.putImageData(buf,left,top);
 const w=scale*(shell?730:mode===1?440:509),h=scale*(shell?546:mode===2?440:434.5);
 const x=left+(W-w)/2,y=top+(H-h)/2;
 line(x,y+h,x,top+H+44);line(x+w,y+h,x+w,top+H+44);
 line(x+w,y,left+W-24,y);line(x+w,y+h,left+W-24,y+h);
 dim(x,top+H+33,x+w,top+H+33,shell?'730':mode===1?'440':'509');
 dim(left+W-45,y+h,left+W-45,y,shell?'546':mode===2?'440':'434,5');
}
view('01',0,'Спереди',94,239,1.22);
view('02',1,'Справа',1288,239,1.22);
view('03',2,'Сверху',94,1000,1.22);
view('04',0,'В кожухе   /   глубина 642 мм',1288,1000,.98,true);
line(68,1662,2332,1662);
text('Все размеры в мм. Положение осей среднее. Для замеров использовать STEP.',68,1715,25,muted);
text('Вид 04 показан в меньшем масштабе. Прозрачные панели скрыты. Зона обслуживания и кабели не учтены.',68,1760,24,muted);
text('180 × 180 × 40',2330,1720,34,ink,700,'right');text('ХОДЫ  X / Y / Z',2330,1760,21,teal,700,'right');
return canvas.toDataURL('image/png').split(',')[1]
}""")
    (out/'dimensions.png').write_bytes(base64.b64decode(image))
    browser.close()
