"use client";

import { useGLTF } from "@react-three/drei";
import { useFrame } from "@react-three/fiber";
import { useMemo, useRef } from "react";
import * as THREE from "three";

import { apart, lift, live, PARTS, ramp, speed } from "./story";

const MODEL = "/models/aether-07.glb";
const AXLES: Record<string, [number, number, number]> = { WheelFL: [1.72, 0.36, -0.8], WheelFR: [1.72, 0.36, 0.8], WheelRL: [-1.72, 0.36, -0.755], WheelRR: [-1.72, 0.36, 0.755] };

/** The weave of carbon fibre, drawn here to save a picture file */
function weave() {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 64;
  const c = canvas.getContext("2d")!;
  for (let y = 0; y < 4; y++)
    for (let x = 0; x < 4; x++) {
      const over = (x + y) % 4 < 2, g = c.createLinearGradient(x * 16, y * 16, over ? x * 16 + 16 : x * 16, over ? y * 16 : y * 16 + 16);
      g.addColorStop(0, over ? "#c9c9c9" : "#7d7d7d");
      g.addColorStop(0.5, over ? "#ffffff" : "#a5a5a5");
      g.addColorStop(1, over ? "#c9c9c9" : "#7d7d7d");
      c.fillStyle = g;
      c.fillRect(x * 16, y * 16, 16, 16);
    }
  const texture = new THREE.CanvasTexture(canvas);
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.repeat.set(5, 5);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}

/** The display on the steering wheel: gear, speed and a bar for the revs */
function Display() {
  const texture = useMemo(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 344; canvas.height = 200;
    const t = new THREE.CanvasTexture(canvas);
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  }, []);
  const last = useRef(""), mesh = useRef<THREE.Mesh>(null);
  useFrame(() => {
    if (!mesh.current) return;
    mesh.current.visible = live.s > 1.4;
    const v = Math.round(speed(live.s)), gear = v < 1 ? "N" : String(Math.min(8, 1 + Math.floor(v / 42))), lit = v < 1 ? 1 : 1 + Math.round(((v % 42) / 42) * 11), key = `${v}/${gear}/${lit}`;
    if (key === last.current) return;
    last.current = key;
    const c = (texture.image as HTMLCanvasElement).getContext("2d")!;
    c.fillStyle = "#050814"; c.fillRect(0, 0, 344, 200);
    for (let i = 0; i < 12; i++) { c.fillStyle = i < lit ? (i > 9 ? "#ff4b30" : i > 6 ? "#ffab4a" : "#7fd0ff") : "#182036"; c.fillRect(12 + i * 27, 12, 21, 20); }
    c.fillStyle = "#f3f0ec"; c.textBaseline = "middle"; c.textAlign = "center";
    c.font = '900 132px "Anybody Variable", sans-serif'; c.fillText(gear, 92, 122);
    c.font = '800 66px "Anybody Variable", sans-serif'; c.fillText(String(v), 246, 104);
    c.font = '600 26px "Instrument Sans Variable", sans-serif'; c.fillStyle = "#9aa7c4"; c.fillText("km/h", 246, 158);
    texture.needsUpdate = true;
  });
  return (
    <group position={[0.385, 0.612, 0]} rotation-z={-0.32}>
      <mesh ref={mesh} position={[-0.0188, 0.018, 0]} rotation-y={-Math.PI / 2}><planeGeometry args={[0.086, 0.05]} /><meshBasicMaterial map={texture} toneMapped={false} /></mesh>
    </group>
  );
}

export default function Car({ shadows }: { shadows: boolean }) {
  const { scene } = useGLTF(MODEL, false, true);
  const car = useRef<THREE.Group>(null);
  const spin = useRef(0), screen = useRef<THREE.Group>(null);

  const { root, parts } = useMemo(() => {
    const root = new THREE.Group(), parts: Record<string, THREE.Group> = {}, copy = scene.clone(true), carbon = weave();
    copy.updateMatrixWorld(true);
    for (const name of [...Object.keys(PARTS), "Chassis"]) {
      const node = copy.getObjectByName(name);
      if (!node) continue;
      // The compressed file moves the origins, so a wheel gets its own one back at the axle.
      const group = new THREE.Group(), pivot = new THREE.Group(), axle = AXLES[name];
      if (axle) pivot.position.set(...axle);
      pivot.updateMatrixWorld(true);
      pivot.attach(node);
      group.add(pivot);
      group.userData.pivot = pivot;
      root.add(group);
      parts[name] = group;
    }
    root.traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return;
      o.castShadow = shadows;
      o.receiveShadow = shadows;
      const m = o.material as THREE.MeshPhysicalMaterial;
      if (m.name === "CARBON") { m.map = carbon; m.color.setRGB(0.075, 0.078, 0.086); m.needsUpdate = true; }
      if (m.name === "BODY") { m.envMapIntensity = 1.15; m.roughness = 0.26; }
      if (m.name === "SCREEN") m.emissiveIntensity = 1.6;
    });
    return { root, parts };
  }, [scene, shadows]);

  useFrame((state, delta) => {
    const s = live.s, v = speed(s);
    for (const [name, { to, from }] of Object.entries(PARTS)) {
      const part = parts[name];
      if (!part) continue;
      const k = apart(s, from);
      part.position.set(to[0] * k, to[1] * k, to[2] * k);
      if (name === "SteeringWheel") screen.current?.position.copy(part.position);
    }
    // From the driver's seat the helmet would be in the way.
    if (parts.Driver) parts.Driver.visible = !(s > 4.86 && s < 6.52);
    spin.current -= ((v / 3.6) * Math.min(delta, 0.05)) / 0.36;
    for (const name of Object.keys(AXLES)) if (parts[name]) (parts[name].userData.pivot as THREE.Group).rotation.z = spin.current;
    if (!car.current) return;
    const shake = live.calm ? 0 : v / 330, t = state.clock.elapsedTime;
    car.current.position.y = lift(s) + shake * 0.006 * Math.sin(t * 47);
    car.current.rotation.z = shake * 0.0022 * Math.sin(t * 31);
    // Taken apart, it turns slowly while you scroll.
    car.current.rotation.y = 0.55 * ramp(s, 2.2, 3.6) * (1 - ramp(s, 3.6, 4.6));
  });

  return <group ref={car}><primitive object={root} /><group ref={screen}><Display /></group></group>;
}

useGLTF.preload(MODEL, false, true);
