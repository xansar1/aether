"use client";

import { useGLTF, useTexture } from "@react-three/drei";
import { useFrame, useThree } from "@react-three/fiber";
import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";

import { asphalt } from "./asphalt";
import { live, night, speed, startLights } from "./story";

const MODEL = "/track/track.glb", PIECE = 48, PIECES = 8, LOOP = PIECE * PIECES;
/** What stands beside the road, piece by piece: grandstands on the right, the pits on the left */
const RIGHT = ["Stand", "Stand", "Stand", "Stand", "Stand", "Stand", "Trees", "Stand"], LEFT = ["Pit", "Pit", "Pit", "Pit", "TreesPit", "TreesPit", "TreesPit", "Pit"];
/** Metres from the driver to the start lights */
const LIGHTS_AT = 32;
const wrap = (x: number, size: number) => ((x % size) + size) % size;
/** Everything of the circuit is on this layer, so that it can be blurred without the car. */
export const CIRCUIT = 1;

/** The ground: asphalt, lines, rubber, grass. It is painted from the place on the circuit, so it can run on for ever. */
function useRoad() {
  const gl = useThree((s) => s.gl);
  const road = useMemo(() => {
    const uniforms = { way: { value: 0 }, grid: { value: 0 }, show: { value: 0 }, tile: { value: null as THREE.Texture | null } };
    const material = new THREE.MeshStandardMaterial({ color: "#ffffff", roughness: 1, metalness: 0, transparent: true });
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, uniforms);
      shader.vertexShader = shader.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vRoad;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvRoad=(modelMatrix*vec4(position,1.)).xyz;");
      shader.fragmentShader = shader.fragmentShader
        .replace("#include <common>", `#include <common>
          varying vec3 vRoad;uniform float way;uniform float grid;uniform float show;uniform sampler2D tile;
          float h1(vec2 q){q=fract(q*vec2(.1031,.1130));q+=dot(q,q.yx+33.33);return fract((q.x+q.y)*q.y);}
          float nz(vec2 q){vec2 i=floor(q),f=fract(q);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
          float fb(vec2 q){return nz(q)*.55+nz(q*2.1+7.)*.28+nz(q*4.3+3.)*.17;}
          float band(float v,float a,float b,float w){return smoothstep(a-w,a+w,v)*(1.-smoothstep(b-w,b+w,v));}
          vec4 stone;float gloss;float isRoad;`)
        .replace("#include <map_fragment>", `
          vec2 P=vec2(vRoad.x+way,vRoad.z);float az=abs(P.y),px=fwidth(vRoad.x)*.7+.004,pz=fwidth(vRoad.z)*.7+.004;
          stone=texture2D(tile,P/1.6);vec4 stone2=texture2D(tile,mat2(.8,.6,-.6,.8)*P/2.7);
          float far=smoothstep(6.,45.,length(vRoad-cameraPosition));
          float big=fb(P*vec2(.045,.22)),mid=fb(P*vec2(.35,.9)+20.),fine=fb(P*3.1);
          // Asphalt: grey stones, lighter where it is worn, dark seams where two lanes of tar meet
          vec3 c=vec3(.066,.068,.074)*mix(.45+1.1*stone.r+.25*stone2.r,1.12,far*.75)*(.72+.32*big+.24*mid)*(.93+.14*fine);
          float seam=0.;for(int i=0;i<3;i++){float z=-3.7+float(i)*3.7+.03*(nz(vec2(P.x*.7,float(i)))-.5);seam=max(seam,1.-smoothstep(.012,.03+pz,abs(P.y-z)));}
          c*=1.-.45*seam;
          float across=1.-smoothstep(.02,.05+px,abs(mod(P.x+40.,96.)-48.));c*=1.-.35*across;
          // A repair now and then
          vec2 cell=vec2(floor(P.x/31.),floor(P.y/3.7+.0));float pr=h1(cell+3.);vec2 q=vec2(fract(P.x/31.)*31.,fract(P.y/3.7)*3.7);
          float patch_=step(.80,pr)*band(q.x,4.,9.+pr*8.,px+.02)*band(q.y,.35,3.1,pz+.02);c*=1.-.24*patch_;
          // Rubber: two dark, shiny lanes and a few black stripes from braking
          float lane=exp(-pow((az-.82)/.42,2.))*(.75+.5*nz(vec2(P.x*.05,3.)))+.55*exp(-pow((az-1.0)/1.3,2.));
          float streak=smoothstep(.45,.85,nz(vec2(P.x*.12,P.y*16.)));lane*=.72+.42*streak;
          float mark=0.;for(int i=0;i<4;i++){float f=float(i),k=floor(P.x/70.+f*.37),r=h1(vec2(k,f+9.)),x=fract(P.x/70.+f*.37)*70.,z0=(r-.5)*9.;
            float on=band(x,6.+r*20.,24.+r*40.,2.5);for(int s=0;s<2;s++){float z=z0+(s==0?-.78:.78)+.0016*r*x;mark=max(mark,on*step(.45,r)*(1.-smoothstep(.10,.15+pz,abs(P.y-z)))*(.55+.45*nz(vec2(P.x*5.,P.y*30.))));}}
          c*=1.-.62*clamp(lane,0.,1.);c*=1.-.60*mark;
          gloss=clamp(lane*.8+mark*.7,0.,1.);
          // Paint, worn where the tyres go
          float worn=.62+.38*smoothstep(.25,.6,stone.r+.55*fine);vec3 white=vec3(.66,.665,.67)*worn*(.86+.2*mid);
          float line=band(az,6.86,7.02,pz);
          float gx=vRoad.x+grid,row=0.;
          if(gx<14.){
            float start=band(gx,10.6,11.1,px)*step(az,6.86);
            // the car's own box, then two columns behind it
            float own=band(gx,3.15,3.33,px)*band(az,0.,1.32,pz)+band(gx,1.6,3.33,px)*band(az,1.20,1.32,pz);
            for(int s=0;s<2;s++){float sg=s==0?1.:-1.,x=mod(-gx+(s==0?0.:8.)-4.67,16.),z=P.y-sg*3.6;if(gx<-3.&&gx>-90.)row+=band(x,0.,.18,px)*band(abs(z),0.,1.25,pz)+band(x,0.,1.7,px)*band(abs(z),1.13,1.25,pz);}
            line=max(line,max(start,max(own,row)));
          }
          c=mix(c,white,clamp(line,0.,1.)*worn);
          isRoad=1.-smoothstep(8.55,8.62,az);
          // Red and white kerb, then grass up to the wall; the pit lane is concrete
          float k=smoothstep(-px,px,(abs(fract(P.x/3.2)-.5)-.25)*3.2);
          vec3 kerb=mix(vec3(.42,.035,.028),vec3(.60,.60,.59),k)*(.55+.5*mid)*(.8+.4*stone.r)*(1.-.55*smoothstep(.35,.75,fb(P*vec2(.5,3.))));
          c=mix(c,kerb,band(az,7.12,8.05,pz));
          vec3 grass=mix(vec3(.030,.052,.016),vec3(.066,.082,.026),fb(P*vec2(2.2,2.6)))*(.55+.9*mix(nz(P*vec2(38.,26.)),.5,far));grass=mix(grass,vec3(.085,.070,.042),.55*smoothstep(.56,.8,fb(P*.8+50.)));
          c=mix(c,grass,smoothstep(8.5,8.62+.1*nz(P*9.),az)*(1.-smoothstep(10.6,10.62,az)));
          vec3 slab=vec3(.17,.17,.175)*(.72+.35*big+.2*mid)*(.8+.35*stone.r)*(1.-.35*step(.992,fract(P.x/6.))),outside=P.y<0.?slab:vec3(.05,.052,.055);
          c=mix(c,outside,smoothstep(10.6,10.62,az));
          // The shadow below the car
          vec2 u=vRoad.xz/vec2(2.75,.98);float under=exp(-pow(dot(u,u),1.6)*1.1);c*=1.-.80*under;gloss*=1.-under;
          diffuseColor=vec4(c,show);`)
        .replace("#include <roughnessmap_fragment>", "float roughnessFactor=mix(mix(.62+.36*stone.a,.86,far*.6),.46,gloss*.85*isRoad);roughnessFactor=mix(.97,roughnessFactor,isRoad);")
        .replace("#include <normal_fragment_maps>", `
          vec2 slope=(stone.gb-.5)*1.25*isRoad*(1.-.85*far)*(1.-.5*gloss);slope+=vec2(nz(P*vec2(.5,.9))-.5,nz(P*vec2(.5,.9)+30.)-.5)*.035;
          normal=normalize((viewMatrix*vec4(normalize(vec3(slope.x,1.,slope.y)),0.)).xyz);`);
    };
    return { material, uniforms };
  }, []);
  useEffect(() => {
    const tile = asphalt(gl);
    road.uniforms.tile.value = tile;
    return () => tile.dispose();
  }, [gl, road]);
  return road;
}

/** The circuit at dusk. The car stays where it is and everything else comes towards it. */
export default function Track() {
  const { nodes } = useGLTF(MODEL, false, true) as unknown as { nodes: Record<string, THREE.Object3D> };
  const [sky, sheet, fence] = useTexture(["/track/sky.webp", "/track/sheet.webp", "/track/fence.png"]);
  const group = useRef<THREE.Group>(null), dome = useRef<THREE.Mesh>(null), pieces = useRef<THREE.Group>(null);
  const way = useRef(0), from = useRef(0);
  const road = useRoad();

  const { items, lamps, skyMaterial, solid } = useMemo(() => {
    for (const t of [sky, sheet, fence]) { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.needsUpdate = true; }
    sheet.flipY = false; fence.flipY = false;
    fence.wrapS = fence.wrapT = THREE.RepeatWrapping;
    const made = new Map<string, THREE.Material>();
    const material = (old: THREE.MeshStandardMaterial) => {
      let m = made.get(old.name);
      if (m) return m;
      if (old.name === "SHEET") m = new THREE.MeshStandardMaterial({ map: sheet, alphaTest: 0.45, roughness: 0.9, side: THREE.DoubleSide, emissive: "#ffffff", emissiveMap: sheet, emissiveIntensity: 0.05 });
      else if (old.name === "BOARD") m = new THREE.MeshStandardMaterial({ map: sheet, roughness: 0.55, emissive: "#ffffff", emissiveMap: sheet, emissiveIntensity: 0.16 });
      else if (old.name === "GLOW") m = new THREE.MeshBasicMaterial({ map: sheet, color: new THREE.Color(1.15, 1.12, 1.08) });
      else if (old.name === "FLOOD") m = new THREE.MeshBasicMaterial({ color: new THREE.Color(7, 6.8, 6.3) });
      else if (old.name === "FENCE") m = new THREE.MeshStandardMaterial({ map: fence, color: "#8b919c", roughness: 0.6, metalness: 0.3, side: THREE.DoubleSide, depthWrite: false });
      else { m = old.clone(); if (old.name === "LEAF" || old.name === "ROOF") m.side = THREE.DoubleSide; }
      m.name = old.name;
      m.transparent = true;
      made.set(old.name, m);
      return m;
    };
    const copy = (name: string) => {
      const o = nodes[name].clone(true);
      o.traverse((x) => { if (x instanceof THREE.Mesh) { x.material = material(x.material); if (x.material.name === "FENCE") x.renderOrder = 5; } });
      return o;
    };
    const items: { object: THREE.Object3D; at: number; once?: boolean }[] = [], lamps: THREE.Mesh[][] = [];
    const add = (name: string, at: number, once = false) => { const g = new THREE.Group(); g.add(copy(name)); items.push({ object: g, at, once }); return g; };
    // The grid is in front of the stands and next to the pits.
    RIGHT.forEach((name, i) => add(name, i * PIECE - 72));
    LEFT.forEach((name, i) => add(name, i * PIECE - 72));
    add("Bridge", 5 * PIECE);
    const start = add("Start", LIGHTS_AT, true);
    for (let n = 0; n < 5; n++) {
      const lamp = copy(`Lamp${n}`), meshes: THREE.Mesh[] = [];
      lamp.traverse((x) => { if (x instanceof THREE.Mesh) meshes.push(x); });
      start.add(lamp);
      lamps.push(meshes);
    }
    const skyMaterial = new THREE.MeshBasicMaterial({ map: sky, color: new THREE.Color(0.5, 0.52, 0.6), side: THREE.BackSide, fog: false, depthWrite: false, transparent: true });
    return { items, lamps, skyMaterial, solid: [...made.values()] };
  }, [nodes, sky, sheet, fence]);

  // A band of sky from 3 degrees below the horizon to 72 above it, and a lid in its last colour
  const domeGeometry = useMemo(() => {
    const g = new THREE.SphereGeometry(1, 96, 40, Math.PI, Math.PI * 2, 0, THREE.MathUtils.degToRad(93)), p = g.attributes.position, uv = g.attributes.uv;
    for (let i = 0; i < p.count; i++) uv.setY(i, Math.min(0.995, (THREE.MathUtils.radToDeg(Math.asin(p.getY(i))) + 3) / 75));
    return g;
  }, []);
  const lit = useMemo(() => new THREE.MeshBasicMaterial({ color: new THREE.Color(1.1, 0, 0), transparent: true }), []);
  const unlit = useRef<THREE.Material | null>(null);

  useEffect(() => { group.current?.traverse((o) => o.layers.set(CIRCUIT)); }, [items]);

  useFrame(({ camera }, delta) => {
    const s = live.s, show = night(s), v = speed(s);
    if (!group.current) return;
    group.current.visible = show > 0.005 || live.warm;
    if (!group.current.visible) return;
    way.current += (v / 3.6) * Math.min(delta, 0.05);
    if (v < 1) from.current = way.current;
    const gone = way.current - from.current;
    road.uniforms.way.value = way.current % 5952; // 62 times 96 m: far enough for the marks not to jump often
    road.uniforms.grid.value = s > 7.8 ? 999 : gone;
    road.uniforms.show.value = show;
    skyMaterial.opacity = show;
    lit.opacity = show;
    for (const m of solid) m.opacity = show;
    dome.current?.position.copy(camera.position);
    // On the grid the pieces stand in their first places; the loop goes on from there.
    items.forEach(({ object, at, once }) => {
      if (once) { object.position.x = at - gone; object.visible = object.position.x > -90 && s < 7.8; }
      else { object.position.x = wrap(at - gone + 150, LOOP) - 150; object.visible = true; }
    });
    const on = startLights(s);
    lamps.forEach((meshes, n) => meshes.forEach((m) => { unlit.current ??= m.material as THREE.Material; m.material = n < on ? lit : unlit.current; }));
  }, -1);

  return (
    <group ref={group} visible={false}>
      <mesh ref={dome} geometry={domeGeometry} material={skyMaterial} scale={400} renderOrder={-20} frustumCulled={false} />
      <mesh rotation-x={-Math.PI / 2} position={[60, -0.004, 0]} material={road.material} receiveShadow renderOrder={-10}><planeGeometry args={[560, 120]} /></mesh>
      <group ref={pieces}>{items.map(({ object }, i) => <primitive key={i} object={object} />)}</group>
    </group>
  );
}
