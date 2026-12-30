"use client";

import { useFrame } from "@react-three/fiber";
import { useMemo, useRef } from "react";
import * as THREE from "three";

import { live, night, ramp, speed, startLights } from "./story";

const LENGTH = 260, GAP = 26, GANTRIES = 9, STREAKS = 90;
const wrap = (x: number, size: number) => ((x % size) + size) % size;

/** The circuit at dusk. The car stays where it is and the ground runs below it. */
export default function Track() {
  const group = useRef<THREE.Group>(null), gantries = useRef<THREE.Group>(null), streaks = useRef<THREE.InstancedMesh>(null), start = useRef<THREE.Group>(null);
  const lamps = useRef<THREE.PointLight[]>([]);
  const way = useRef(0);

  const road = useMemo(() => new THREE.ShaderMaterial({
    transparent: true, uniforms: { way: { value: 0 }, show: { value: 0 }, blur: { value: 0 } },
    vertexShader: "varying vec3 p;void main(){vec4 w=modelMatrix*vec4(position,1.);p=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}",
    fragmentShader: `varying vec3 p;uniform float way;uniform float show;uniform float blur;
      float hash(vec2 q){return fract(sin(dot(q,vec2(12.9898,78.233)))*43758.5453);}
      float noise(vec2 q){vec2 i=floor(q),f=fract(q);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
      float on(float v,float a,float b,float w){return smoothstep(a-w,a+w,v)*(1.-smoothstep(b-w,b+w,v));}
      void main(){
        float x=p.x+way,z=p.z,az=abs(z),w=fwidth(z)*.7+.004;
        float grain=noise(vec2(x*mix(9.,.35,blur),z*26.));
        vec3 c=vec3(.030,.034,.050)*(.72+.6*grain);
        c*=1.-.35*(on(az,.55,1.15,.25));
        c=mix(c,vec3(.62,.62,.66),on(az,5.55,5.70,w));
        float dash=mix(step(.5,fract(x/9.)),.5,blur);
        c=mix(c,vec3(.55,.55,.6),on(az,2.9,2.99,w)*dash*.55);
        float k=mix(step(.5,fract(x/2.6)),.5,smoothstep(.25,.8,blur));
        c=mix(c,mix(vec3(.72,.30,.12),vec3(.75,.73,.72),k),on(az,5.75,6.55,w));
        c=mix(c,vec3(.022,.034,.040)*(.6+.8*grain),smoothstep(6.55,6.65,az));
        float far=smoothstep(95.,18.,length(p.xz-vec2(0.)));
        vec2 q=p.xz/vec2(2.9,1.05);c*=mix(1.,.28,exp(-dot(q,q)*1.1));
        gl_FragColor=vec4(c,far*show);
        #include <colorspace_fragment>
      }`,
  }), []);

  const seeds = useMemo(() => Array.from({ length: STREAKS }, (_, i) => {
    const r = (n: number) => { const v = Math.sin(i * 127.1 + n * 311.7) * 43758.5453; return v - Math.floor(v); };
    return { x: r(1) * LENGTH, y: 0.5 + r(2) * 4.6, z: (r(3) > 0.5 ? 1 : -1) * (7.2 + r(4) * 7), size: 0.6 + r(5), warm: r(6) > 0.45 };
  }), []);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const glow = useMemo(() => ({ strip: new THREE.MeshBasicMaterial({ color: "#ffe2c4", toneMapped: false }), post: new THREE.MeshStandardMaterial({ color: "#10131d", roughness: 0.6 }), off: new THREE.MeshStandardMaterial({ color: "#1a0808", roughness: 0.4 }), on: new THREE.MeshBasicMaterial({ color: new THREE.Color(5, 0.22, 0.12), toneMapped: false }) }), []);

  useFrame((_, delta) => {
    const s = live.s, show = night(s), v = speed(s);
    if (!group.current) return;
    group.current.visible = show > 0.01;
    if (show <= 0.01) return;
    way.current += (v / 3.6) * Math.min(delta, 0.05);
    road.uniforms.way.value = way.current % 936; // fits 9 and 2.6, so the marks do not jump
    road.uniforms.show.value = show;
    road.uniforms.blur.value = live.calm ? 0 : Math.min(1, v / 210);

    gantries.current?.children.forEach((g, i) => { g.position.x = wrap(i * GAP - way.current, GANTRIES * GAP) - 90; g.visible = s > 6.3 || g.position.x > 24; });
    lamps.current.forEach((lamp, i) => { lamp.position.x = wrap(i * GAP - way.current, 3 * GAP) - 1.5 * GAP; lamp.intensity = 95 * show * ramp(s, 6.3, 6.7); });

    if (streaks.current) {
      const long = live.calm ? 0.4 : 0.25 + (v / 330) * 9;
      seeds.forEach((seed, i) => {
        dummy.position.set(wrap(seed.x - way.current * 1.0, LENGTH) - 110, seed.y, seed.z);
        dummy.scale.set(long * seed.size, 0.035 * seed.size, 0.035 * seed.size);
        dummy.updateMatrix();
        streaks.current!.setMatrixAt(i, dummy.matrix);
      });
      streaks.current.instanceMatrix.needsUpdate = true;
      (streaks.current.material as THREE.MeshBasicMaterial).opacity = show * 0.9 * Math.min(1, v / 110);
    }
    if (start.current) {
      const on = startLights(s);
      start.current.position.x = 20 - Math.max(0, way.current - (start.current.userData.from ?? way.current));
      if (v < 1) start.current.userData.from = way.current;
      start.current.visible = start.current.position.x > -40 && s < 7.5;
      start.current.children.forEach((c) => { if (c.userData.n !== undefined) (c as THREE.Mesh).material = c.userData.n < on ? glow.on : glow.off; });
    }
  });

  return (
    <group ref={group} visible={false}>
      <mesh rotation-x={-Math.PI / 2} position-y={-0.004} material={road}><planeGeometry args={[LENGTH, 60]} /></mesh>
      <group ref={gantries}>
        {Array.from({ length: GANTRIES }, (_, i) => (
          <group key={i}>
            <mesh material={glow.post} position={[0, 2.9, 7.4]}><boxGeometry args={[0.16, 5.8, 0.16]} /></mesh>
            <mesh material={glow.post} position={[0, 2.9, -7.4]}><boxGeometry args={[0.16, 5.8, 0.16]} /></mesh>
            <mesh material={glow.post} position={[0, 5.75, 0]}><boxGeometry args={[0.2, 0.16, 15]} /></mesh>
            <mesh material={glow.strip} position={[0, 5.62, 0]}><boxGeometry args={[0.12, 0.05, 11]} /></mesh>
          </group>
        ))}
      </group>
      {[0, 1, 2].map((i) => <pointLight key={i} ref={(l) => { if (l) lamps.current[i] = l; }} color="#ffd9b0" position={[0, 4.6, 0]} intensity={0} distance={17} decay={1.6} />)}
      <instancedMesh ref={streaks} args={[undefined, undefined, STREAKS]} frustumCulled={false}
        onUpdate={(m) => seeds.forEach((seed, i) => m.setColorAt(i, new THREE.Color(seed.warm ? "#ffb27a" : "#8fb4ff")))}>
        <boxGeometry args={[1, 1, 1]} /><meshBasicMaterial transparent toneMapped={false} />
      </instancedMesh>
      {/* The lights hang on the right, so that the post of the halo does not hide one. */}
      <group ref={start} position={[20, 0, 0]}>
        <mesh material={glow.post} position={[0.1, 3.2, 3.15]}><boxGeometry args={[0.2, 1.2, 4.4]} /></mesh>
        <mesh material={glow.post} position={[0.15, 3.9, 0]}><boxGeometry args={[0.16, 0.16, 15]} /></mesh>
        {[7.4, -7.4].map((z) => <mesh key={z} material={glow.post} position={[0.15, 1.95, z]}><boxGeometry args={[0.18, 3.9, 0.18]} /></mesh>)}
        {[0, 1, 2, 3, 4].flatMap((n) => [2.93, 3.45].map((y) => <mesh key={`${n}${y}`} userData={{ n }} material={glow.off} position={[0, y, 3.15 + (n - 2) * 0.86]} rotation-z={Math.PI / 2}><cylinderGeometry args={[0.21, 0.21, 0.08, 28]} /></mesh>))}
      </group>
    </group>
  );
}
