"use client";

import { useFrame } from "@react-three/fiber";
import { useMemo } from "react";
import * as THREE from "three";

import lines from "./air.json";
import { live, ramp } from "./story";

/** Smoke lines of the wind tunnel. They were measured on the model, so they really follow its skin. */
export default function Air() {
  const { geometry, material } = useMemo(() => {
    const position: number[] = [], along: number[] = [], seed: number[] = [], index: number[] = [];
    lines.forEach((line, n) => {
      const curve = new THREE.CatmullRomCurve3(line.map(([x, y, z]) => new THREE.Vector3(x, y, z)));
      const tube = new THREE.TubeGeometry(curve, 150, 0.0075, 5), start = position.length / 3, p = tube.attributes.position, uv = tube.attributes.uv;
      for (let i = 0; i < p.count; i++) { position.push(p.getX(i), p.getY(i), p.getZ(i)); along.push(uv.getX(i)); seed.push((n * 0.618) % 1); }
      for (const i of tube.index!.array) index.push(start + i);
      tube.dispose();
    });
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
    geometry.setAttribute("along", new THREE.Float32BufferAttribute(along, 1));
    geometry.setAttribute("seed", new THREE.Float32BufferAttribute(seed, 1));
    geometry.setIndex(index);
    const material = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, uniforms: { time: { value: 0 }, show: { value: 0 } },
      vertexShader: "attribute float along;attribute float seed;varying float a;varying float n;void main(){a=along;n=seed;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
      fragmentShader: `varying float a;varying float n;uniform float time;uniform float show;
        void main(){
          float front=smoothstep(a-.04,a+.02,show*1.15-n*.12);
          float puff=.42+.58*smoothstep(.35,.95,.5+.5*sin((a*3.2-time*.55-n)*6.2832));
          float edge=smoothstep(0.,.08,a)*smoothstep(1.,.72,a);
          gl_FragColor=vec4(mix(vec3(.07,.20,.62),vec3(.55,.16,.42),smoothstep(.45,.85,a)),front*puff*edge*.85);
        }`,
    });
    return { geometry, material };
  }, []);

  useFrame((_, delta) => {
    const show = ramp(live.s, 0.45, 0.95) * (1 - ramp(live.s, 1.35, 1.6));
    material.uniforms.show.value = show;
    material.visible = show > 0.01;
    if (!live.calm) material.uniforms.time.value += Math.min(delta, 0.05);
  });
  return <mesh geometry={geometry} material={material} frustumCulled={false} />;
}
