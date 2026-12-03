import * as THREE from 'three';

// Original, articulated character. Face is +Z; soles rest on Y=0.
export function createAvatar() {
  const root = new THREE.Group(); root.name = 'Mini Kevin';
  const materials = {};
  const mat = (name, color, flat=false) => materials[name] ||= new THREE.MeshStandardMaterial({color, roughness:.9, metalness:0, flatShading:flat});
  const skin=mat('skin','#f7bb90'), inner=mat('innerEar','#e8a16c'), hair=mat('hair','#353135',false);
  const gray=mat('hoodie','#797a7e',false), graySmooth=mat('cuffs','#727378'), seam=mat('seam','#626368');
  const black=mat('pants','#25262a',false), pocketMat=mat('pockets','#292a2d',false), pocketEdge=mat('pocketedge','#2e2e32');
  const canvas=mat('canvas','#202127'), rubber=mat('rubber','#f2eee5'), stripe=mat('stripe','#292a2c'), white=mat('tee','#f5f1e9');
  const metal=mat('zip','#d4d0c7'), faceMat=new THREE.MeshBasicMaterial({color:'#30251f',side:THREE.DoubleSide});
  const mouthMat=new THREE.MeshBasicMaterial({color:'#74351f',side:THREE.DoubleSide});
  function mesh(geo, material, parent, pos=[0,0,0], scale=[1,1,1]) { const m=new THREE.Mesh(geo,material);m.position.set(...pos);m.scale.set(...scale);m.castShadow=true;m.receiveShadow=true;parent.add(m);return m; }
  function ball(parent,material,pos,scale,segments=24) { return mesh(new THREE.SphereGeometry(1,segments,16),material,parent,pos,scale); }
  function group(parent,pos=[0,0,0]) {const g=new THREE.Group();g.position.set(...pos);parent.add(g);return g;}
  function line(parent,pts,r,material) { const curve=new THREE.CatmullRomCurve3(pts.map(p=>new THREE.Vector3(...p)));return mesh(new THREE.TubeGeometry(curve,Math.max(8,pts.length*5),r,6,false),material,parent); }
  function roundBox(parent,w,h,d,r,material,pos=[0,0,0]) {
    const s=new THREE.Shape();const x=-w/2,y=-h/2; r=Math.min(r,w/2,h/2);
    s.moveTo(x+r,y);s.lineTo(x+w-r,y);s.quadraticCurveTo(x+w,y,x+w,y+r);s.lineTo(x+w,y+h-r);s.quadraticCurveTo(x+w,y+h,x+w-r,y+h);s.lineTo(x+r,y+h);s.quadraticCurveTo(x,y+h,x,y+h-r);s.lineTo(x,y+r);s.quadraticCurveTo(x,y,x+r,y);
    const geom=new THREE.ExtrudeGeometry(s,{depth:Math.max(.001,d-r),bevelEnabled:true,bevelThickness:r/2,bevelSize:r/2,bevelSegments:2,steps:1,curveSegments:3});geom.translate(0,0,-d/2);
    return mesh(geom,material,parent,pos);
  }
  // Ring loft creates flowing clothing silhouettes, including deliberate low-poly folds.
  function loft(parent,sections,material,n=16,fold=.02) {
    sections=[...sections].sort((a,b)=>a[0]-b[0]);
    const p=[],idx=[];
    sections.forEach(([y,rx,rz,cx=0,cz=0],j)=>{for(let i=0;i<n;i++){const a=i/n*Math.PI*2;const f=1+fold*Math.sin(a*5+j*1.7);p.push(cx+Math.cos(a)*rx*f,y,cz+Math.sin(a)*rz*f);}});
    for(let j=0;j<sections.length-1;j++)for(let i=0;i<n;i++){const a=j*n+i,b=j*n+(i+1)%n,c=a+n,d=b+n;idx.push(a,c,b,b,c,d);}
    const bot=p.length/3;p.push(sections[0][3]||0,sections[0][0],sections[0][4]||0);const top=p.length/3;const last=sections.at(-1);p.push(last[3]||0,last[0],last[4]||0);
    for(let i=0;i<n;i++){idx.push(bot,i,(i+1)%n);const a=(sections.length-1)*n+i,b=(sections.length-1)*n+(i+1)%n;idx.push(top,b,a);}
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setIndex(idx);g.computeVertexNormals();return mesh(g,material,parent);
  }
  const rig=group(root,[0,1.14,0]);rig.name='hips';
  const torso=group(rig);torso.name='body';
  loft(torso,[[.03,.43,.29],[.1,.5,.32],[.22,.53,.34],[.45,.5,.32],[.7,.46,.29],[.88,.4,.25],[1.0,.26,.2]],gray,20,.025);
  loft(torso,[[.015,.435,.292],[.035,.465,.31],[.12,.47,.312],[.15,.46,.306]],graySmooth,24,0);
  // Fine ribbing remains subtle at ordinary viewing distance.
  for(let i=0;i<38;i++){const a=i/38*Math.PI*2;line(torso,[[Math.cos(a)*.466,.035,Math.sin(a)*.314],[Math.cos(a)*.469,.12,Math.sin(a)*.316]],.003,seam);}
  ball(torso,skin,[0,1.015,.015],[.155,.19,.145]);
  // Hood has a rounded collar opening and a gathered back volume.
  const hood=ball(torso,gray,[0,.83,-.2],[.46,.34,.29],20);
  const hoodOpening=ball(torso,seam,[0,1.015,-.11],[.29,.105,.19],20);
  line(torso,[[-.34,.81,.04],[-.34,1.00,-.04],[0,1.075,-.28],[.34,1.0,-.04],[.34,.81,.04]],.075,graySmooth);
  // White shirt and open upper hoodie panels. Surface points sit in front of torso.
  const shirtShape=new THREE.Shape();shirtShape.moveTo(-.24,.94);shirtShape.quadraticCurveTo(0,.82,.24,.94);shirtShape.lineTo(.28,.84);shirtShape.lineTo(.035,.44);shirtShape.quadraticCurveTo(0,.39,-.035,.44);shirtShape.lineTo(-.28,.84);shirtShape.closePath();
  const shirtGeo=new THREE.ShapeGeometry(shirtShape,12);const sp=shirtGeo.attributes.position;for(let i=0;i<sp.count;i++){const y=sp.getY(i);sp.setZ(i,.352-(y-.45)*.12);}shirtGeo.computeVertexNormals();mesh(shirtGeo,white,torso);
  line(torso,[[-.23,.94,.298],[-.12,.9,.310],[0,.885,.313],[.12,.9,.310],[.23,.94,.298]],.008,mat('collar','#dedbd4'));
  // Zipper is continuous from hem, then splits toward shoulders.
  line(torso,[[0,.035,.321],[0,.22,.346],[0,.43,.339]],.014,seam);
  for(let y=.045;y<.44;y+=.026){roundBox(torso,.031,.014,.014,.003,metal,[.003,y,.352]);}
  for(const side of [-1,1]){
    const pts=[[side*.01,.44,.346],[side*.14,.65,.326],[side*.29,.88,.284],[side*.29,.95,.25]];
    line(torso,pts,.025,graySmooth);
    const path=new THREE.CatmullRomCurve3(pts.map(p=>new THREE.Vector3(...p)));
    for(let i=0;i<18;i++){const p=path.getPoint(i/18);const tooth=roundBox(torso,.025,.014,.013,.003,metal,[p.x,p.y,p.z+.023]);tooth.rotation.z=-side*.48;}
  }
  const zip=roundBox(torso,.055,.105,.028,.008,metal,[0,.442,.377]);zip.rotation.x=.12;
  roundBox(torso,.026,.038,.005,.004,seam,[0,.424,.398]);
  // Two separate angled front pockets, with curved hand openings.
  for(const side of [-1,1]){
    const p=roundBox(torso,.29,.29,.025,.035,graySmooth,[side*.236,.277,.321]);p.rotation.z=-side*.07;
    line(torso,[[side*.39,.44,.30],[side*.32,.33,.35],[side*.245,.225,.355]],.012,seam);
    line(torso,[[side*.09,.14,.341],[side*.35,.14,.303]],.006,seam);
  }
  const arms=[];
  for(const side of [-1,1]) {
    const shoulder=group(torso,[side*.43,.8,0]);shoulder.name=side<0?'left shoulder':'right shoulder';
    loft(shoulder,[[.15,.025,.03],[.125,.13,.15],[.075,.20,.215],[0,.245,.25],[-.14,.275,.265],[-.29,.255,.25],[-.42,.20,.21]],gray,14,.05);
    const elbow=group(shoulder,[0,-.34,0]);
    loft(elbow,[[.05,.20,.22],[-.05,.265,.26],[-.18,.24,.235],[-.28,.155,.16]],gray,14,.04);
    loft(elbow,[[-.27,.153,.16],[-.30,.151,.158],[-.37,.139,.149]],graySmooth,20,0);
    for(let i=0;i<18;i++){const a=i/18*Math.PI*2;line(elbow,[[Math.cos(a)*.153,-.29,Math.sin(a)*.16],[Math.cos(a)*.14,-.36,Math.sin(a)*.15]],.003,seam);}
    const hand=ball(elbow,skin,[0,-.405,-.042],[.105,.115,.075],20);
    ball(elbow,skin,[-side*.078,-.395,-.015],[.033,.055,.035],16);
    arms.push({shoulder,elbow,hand,side});
  }
  const legs=[];
  for(const side of [-1,1]){
    const leg=group(rig,[side*.245,-.025,0]);leg.name=side<0?'left leg':'right leg';
    loft(leg,[[.04,.255,.27],[-.08,.27,.275],[-.25,.305,.29],[-.43,.31,.285],[-.53,.31,.28]],black,14,.065);
    const knee=group(leg,[0,-.51,0]);
    // Hidden knee articulation moves foot and lower cuff independently.
    loft(knee,[[.03,.31,.28],[-.12,.325,.28],[-.25,.28,.245],[-.34,.19,.19]],black,14,.05);
    for(const [level,width] of [[-.18,.30],[-.49,.29]]){
      const pocket=roundBox(leg,width,.23,.027,.025,pocketMat,[side*.045,level,.28]);pocket.rotation.z=side*.10;
      const flap=roundBox(leg,width+.025,.085,.029,.017,pocketEdge,[side*.045,level+.084,.302]);flap.rotation.z=side*.10;
      const out=roundBox(leg,.18,.24,.045,.018,pocketMat,[side*.26,level-.01,-.015]);out.rotation.y=side*Math.PI/2;out.rotation.z=side*.08;
      const outFlap=roundBox(leg,.2,.085,.052,.014,pocketEdge,[side*.283,level+.08,-.015]);outFlap.rotation.y=side*Math.PI/2;
    }
    const backPocket=roundBox(leg,.25,.23,.04,.02,pocketMat,[0,-.17,-.265]);backPocket.rotation.y=Math.PI;
    // Sole shape is rounded at the toe and flattened at heel, built from an elliptical loft.
    const foot=group(knee,[0,-.605,.075]);
    loft(foot,[[.005,.218,.345,0,.045],[.025,.24,.365,0,.045],[.13,.24,.365,0,.045],[.16,.225,.35,0,.045]],rubber,24,0);
    loft(foot,[[.065,.242,.367,0,.045],[.082,.242,.367,0,.045]],stripe,24,0);
    ball(foot,canvas,[0,.205,.025],[.215,.18,.31],24);
    // Raised ankle canvas and creamy toe shell.
    ball(foot,canvas,[0,.30,-.11],[.174,.22,.18],20);
    const cap=ball(foot,rubber,[0,.18,.263],[.205,.105,.14],24);
    line(foot,[[-.192,.162,.26],[-.15,.16,.365],[0,.16,.40],[.15,.16,.365],[.192,.162,.26]],.009,stripe);
    const tongue=roundBox(foot,.16,.24,.02,.025,canvas,[0,.31,.13]);tongue.rotation.x=-.66;
    for(let i=0;i<4;i++){
      const z=.235-i*.066,y=.274+i*.033;
      for(const s of [-1,1]){ball(foot,metal,[s*.098,y,z],[.019,.012,.018],12);}
      line(foot,[[-.097,y+.009,z],[0,y+.027,z-.023],[.097,y+.04,z-.055]],.012,rubber);
      line(foot,[[.097,y+.009,z],[0,y+.027,z-.023],[-.097,y+.04,z-.055]],.012,rubber);
    }
    for(const s of [-1,1])line(foot,[[s*.18,.19,.20],[s*.19,.28,.05],[s*.15,.43,-.10]],.004,mat('stitch','#bdbbb6'));
    // Round ankle patch on the outer side.
    const patch=mesh(new THREE.CircleGeometry(.063,20),rubber,foot,[side*.176,.33,-.12]);patch.rotation.y=side*Math.PI/2;
    legs.push({leg,knee,foot,side});
  }
  const headPivot=group(torso,[0,1.035,0]);headPivot.name='head pivot';
  const head=group(headPivot,[0,.635,.015]);head.scale.x=1.1;
  const rx=.785,ry=.715,rz=.625;
  ball(head,skin,[0,0,0],[rx,ry,rz],48);
  for(const side of [-1,1]){
    const ear=ball(head,skin,[side*.738,-.09,-.005],[.18,.23,.13],24);
    ball(head,inner,[side*.79,-.085,.088],[.086,.129,.018],20);
    ball(head,skin,[side*.80,-.13,.103],[.056,.068,.015],20);
  }
  function facePatch(shape,material,cx,cy) {
    const geom=new THREE.ShapeGeometry(shape,20),p=geom.attributes.position;
    for(let i=0;i<p.count;i++){const x=p.getX(i)+cx,y=p.getY(i)+cy; const z=rz*Math.sqrt(Math.max(.01,1-x*x/(rx*rx)-y*y/(ry*ry)))+.006;p.setXYZ(i,x,y,z);}
    geom.computeVertexNormals();return mesh(geom,material,head);
  }
  const eyeObjects=[];
  for(const x of [-.265,.265]){
    const s=new THREE.Shape();s.moveTo(-.083,.038);s.lineTo(.083,.038);s.lineTo(.083,-.025);s.bezierCurveTo(.081,-.14,-.081,-.14,-.083,-.025);s.closePath();
    eyeObjects.push(facePatch(s,faceMat,x,-.09));
    const lid=new THREE.Shape();lid.moveTo(-.112,.029);lid.quadraticCurveTo(-.125,.03,-.125,.046);lid.quadraticCurveTo(-.125,.06,-.112,.06);lid.lineTo(.112,.06);lid.quadraticCurveTo(.126,.06,.126,.046);lid.quadraticCurveTo(.126,.029,.112,.029);lid.closePath();facePatch(lid,faceMat,x,-.09);
  }
  const mouthShape=new THREE.Shape();mouthShape.absellipse(0,0,.055,.074,0,Math.PI*2,false);facePatch(mouthShape,mouthMat,0,-.342);
  const lowerMouth=new THREE.Shape();lowerMouth.absellipse(0,0,.034,.018,0,Math.PI*2,false);facePatch(lowerMouth,new THREE.MeshBasicMaterial({color:'#a35131',side:THREE.DoubleSide}),0,-.38);
  // Hair cap follows the skull with a lower back hairline and a high front hairline.
  const hv=[],hi=[],seg=32,rows=14;
  for(let j=0;j<=rows;j++)for(let i=0;i<=seg;i++){
    const a=i/seg*Math.PI*2;const front=Math.max(0,Math.sin(a));const maxTheta=2.25-.97*Math.pow(front,2);const th=.001+j/rows*maxTheta;
    hv.push(.823*Math.sin(th)*Math.cos(a),.06+.758*Math.cos(th),.68*Math.sin(th)*Math.sin(a)-.025);
  }
  for(let j=0;j<rows;j++)for(let i=0;i<seg;i++){const a=j*(seg+1)+i,b=a+seg+1;hi.push(a,a+1,b,a+1,b+1,b);}
  const hg=new THREE.BufferGeometry();hg.setAttribute('position',new THREE.Float32BufferAttribute(hv,3));hg.setIndex(hi);hg.computeVertexNormals();mesh(hg,hair,head);
  // Wide tapered curved locks, sculpted rather than conical spikes.
  function lock(points,width,depth=.1){
    const curve=new THREE.CatmullRomCurve3(points.map(p=>new THREE.Vector3(...p)));const vertices=[],inds=[],rings=12,n=12;
    for(let j=0;j<=rings;j++){
      const t=j/rings,p=curve.getPoint(t),tan=curve.getTangent(t);const across=new THREE.Vector3(0,0,1).cross(tan).normalize();if(across.length()<.5)across.set(1,0,0);const normal=new THREE.Vector3().crossVectors(tan,across).normalize();
      const size=Math.pow(Math.sin(Math.PI*Math.pow(t,.78)),.65);const w=Math.max(.003,width*size),d=Math.max(.003,depth*size*.48);
      for(let k=0;k<n;k++){const a=k/n*Math.PI*2;const v=p.clone().addScaledVector(across,Math.cos(a)*w).addScaledVector(normal,Math.sin(a)*d);vertices.push(v.x,v.y,v.z);}
    }
    for(let j=0;j<rings;j++)for(let k=0;k<n;k++){const a=j*n+k,b=j*n+(k+1)%n;inds.push(a,b,a+n,b,b+n,a+n);}
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(vertices,3));g.setIndex(inds);g.computeVertexNormals();mesh(g,mat('hairLocks','#353135'),head);
  }
  lock([[.03,.79,.03],[-.24,.68,.49],[-.48,.43,.62],[-.68,.32,.55]],.23,.12);
  lock([[.07,.79,.03],[.25,.62,.52],[.13,.38,.67],[.02,.16,.68]],.20,.115);
  lock([[-.35,.57,.47],[-.40,.33,.64],[-.43,.09,.65],[-.55,-.15,.50]],.19,.10);
  lock([[-.18,.57,.56],[-.16,.32,.68],[-.21,.14,.67],[-.30,-.015,.62]],.16,.10);
  lock([[.27,.59,.48],[.38,.34,.62],[.36,.15,.66],[.32,.035,.65]],.17,.10);
  lock([[.49,.51,.34],[.57,.28,.52],[.65,.08,.47],[.81,.045,.29]],.18,.10);
  lock([[-.58,.38,.27],[-.70,.19,.39],[-.80,.13,.25],[-.91,.18,.09]],.16,.09);
  lock([[.60,.34,.14],[.75,.11,.20],[.82,.01,.11],[.92,.07,-.01]],.15,.08);
  // Layered back locks keep silhouette complete during rotation.
  for(const side of [-1,1]){
    lock([[side*.3,.66,-.39],[side*.62,.35,-.48],[side*.76,-.04,-.28],[side*.83,-.17,-.16]],.19,.10);
    lock([[side*.22,.46,-.62],[side*.38,.05,-.67],[side*.42,-.30,-.53],[side*.50,-.40,-.36]],.20,.10);
    lock([[side*.05,.35,-.70],[side*.15,-.04,-.72],[side*.17,-.37,-.56],[side*.21,-.48,-.38]],.17,.085);
  }
  root.traverse(o=>{if(o.isMesh){o.frustumCulled=false;}});
  let active='idle',lastTime=null;const blend={idle:1,wave:0,walk:0,dance:0,sleep:0};
  const names=Object.keys(blend);
  function setPose(name){if(names.includes(name))active=name;}
  const lerp=(a,b,t)=>a+(b-a)*t;
  function update(time=0,{reducedMotion=false}={}){
    const dt=lastTime===null?1/60:Math.min(.1,Math.max(0,time-lastTime));lastTime=time;
    for(const n of names)blend[n]=lerp(blend[n],n===active?1:0,1-Math.exp(-dt*8));
    const t=reducedMotion?0:time, idle=blend.idle,wave=blend.wave,walk=blend.walk,dance=blend.dance,sleep=blend.sleep;
    const gait=Math.sin(t*5.5),beat=Math.sin(t*6.2),breath=Math.sin(t*1.65);
    rig.position.y=1.14+idle*.012*breath+wave*.009*breath+walk*.025*Math.abs(gait)+dance*.065*Math.abs(beat)-sleep*.035;
    rig.rotation.y=dance*.12*Math.sin(t*3.1);rig.rotation.z=dance*.08*Math.sin(t*3.1);
    torso.rotation.x=sleep*.09+walk*.025;torso.rotation.z=idle*.013*Math.sin(t*.8);
    headPivot.rotation.x=idle*.015*Math.sin(t*.7)+wave*-.04+walk*.02*Math.sin(t*5.5)+dance*.10*Math.sin(t*3.1)+sleep*(.17+.07*Math.sin(t*1.4));
    headPivot.rotation.y=idle*.035*Math.sin(t*.6)+wave*.055*Math.sin(t*1.4)+dance*.15*Math.sin(t*3.1);
    headPivot.rotation.z=wave*-.075+dance*-.09*Math.sin(t*3.1)+sleep*.07;
    arms.forEach(({shoulder,elbow,side},i)=>{
      const isWave=side===1?wave:0;
      shoulder.rotation.z=side*(-.08+isWave*2.43+dance*(.5+.22*Math.sin(t*3.1+side)));
      shoulder.rotation.x=-.1+walk*side*.43*gait+dance*.15*Math.sin(t*6.2+side)-isWave*.15;
      elbow.rotation.x=-1.0+walk*(.85-side*.1*gait)+isWave*.2;
      elbow.rotation.z=isWave*.28*Math.sin(t*8)+dance*side*.22*Math.sin(t*6.2);
    });
    legs.forEach(({leg,knee,side})=>{
      leg.rotation.x=walk*side*.40*gait+dance*.16*Math.sin(t*6.2+side);
      leg.rotation.z=side*(.025+dance*.07*(1+Math.sin(t*3.1)));
      knee.rotation.x=walk*.25*Math.max(0,-side*gait)+dance*.08*(1+beat);
    });
    // Keep the lowest sole on the floor throughout the motion loops.
    root.updateMatrixWorld(true);
    let soleMin=Infinity;
    const point=new THREE.Vector3();
    for(const {foot} of legs)for(const [y,rx,rz] of [[.005,.218,.345],[.025,.24,.365],[.13,.24,.365],[.16,.225,.35]])for(let i=0;i<24;i++){
      const a=i/24*Math.PI*2;
      point.set(Math.cos(a)*rx,y,.045+Math.sin(a)*rz).applyMatrix4(foot.matrixWorld);
      soleMin=Math.min(soleMin,point.y);
    }
    if(soleMin<.002)rig.position.y+=.002-soleMin;
    root.updateMatrixWorld(true);
    // Blink is kept brief and only affects dark eye shapes, never introducing brows.
    const cycle=t%5.2;const blink=cycle>4.95?Math.sin((cycle-4.95)/.25*Math.PI):0;
    eyeObjects.forEach(e=>{e.visible=!(blink>.8)||reducedMotion;});
  }
  update(0);
  return {root,setPose,update,animations:names,rig:{hips:rig,torso,head:headPivot,arms,legs},get pose(){return active;}};
}
