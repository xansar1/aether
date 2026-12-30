"use client";

import { Environment, Lightformer, PerformanceMonitor, useProgress } from "@react-three/drei";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { Suspense, useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";

import Air from "./Air";
import Car from "./Car";
import { apart, camera, lens, lift, live, night, PARTS, ramp, speed } from "./story";
import Render from "./Render";
import Track from "./Track";

/** Names on the open car. The place is measured on the finished car, the part's own way is added. */
const LABELS: [string, string, [number, number, number]][] = [
  ["Front wing", "FrontWing", [2.5, 0.3, 0.8]], ["Halo", "Halo", [0.45, 0.92, 0]], ["Engine cover", "EngineCover", [-0.9, 0.9, 0]], ["Power unit", "PowerUnit", [-0.95, 0.6, 0.1]],
  ["Floor", "Floor", [0.2, 0.06, 0.8]], ["Rear wing", "RearWing", [-2.3, 0.98, 0]], ["Side pod", "SidepodR", [0.0, 0.55, 0.7]], ["Rear tyre", "WheelRR", [-1.72, 0.72, 0.8]], ["Driver", "Driver", [0.0, 0.92, 0]],
];

function Rig({ labels }: { labels: React.RefObject<HTMLDivElement | null> }) {
  const { camera: cam, size, scene } = useThree();
  const look = useMemo(() => new THREE.Vector3(), []), point = useMemo(() => new THREE.Vector3(), []), up = useMemo(() => new THREE.Vector3(0, 1, 0), []);

  useFrame((state, delta) => {
    // The film runs a little behind the finger, which hides the steps of a mouse wheel.
    live.s = live.calm ? live.target : THREE.MathUtils.damp(live.s, live.target, 5.5, Math.min(delta, 0.1));
    if (Math.abs(live.s - live.target) < 0.0004) live.s = live.target;
    const s = live.s, tall = size.width / size.height < 0.85, k = camera(s, tall), c = cam as THREE.PerspectiveCamera, v = speed(s) / 330, t = state.clock.elapsedTime;
    const shake = live.calm ? 0 : v * 0.012;
    c.position.set(k.pos[0], k.pos[1] + Math.sin(t * 38) * shake, k.pos[2] + Math.sin(t * 29) * shake);
    c.fov = lens(k.fov + v * 7, tall ? size.width / size.height : 1, s);
    look.set(k.look[0], k.look[1], k.look[2]);
    c.lookAt(look);
    c.setViewOffset(size.width, size.height, -k.x * size.width, k.y * size.height, size.width, size.height);
    scene.environmentIntensity = 1 - 0.62 * night(s);
    if (scene.fog) (scene.fog as THREE.FogExp2).density = 0.0052 * night(s);

    const root = document.documentElement, dark = night(s);
    root.style.setProperty("--night", dark.toFixed(3));
    root.dataset.night = dark > 0.5 ? "1" : "0";

    if (!labels.current) return;
    const show = ramp(s, 2.72, 2.95) * (1 - ramp(s, 3.2, 3.4)), turn = 0.55 * ramp(s, 2.2, 3.6);
    labels.current.style.opacity = String(show);
    if (show < 0.01) return;
    [...labels.current.children].forEach((node, i) => {
      const [, part, at] = LABELS[i], out = apart(s, PARTS[part].from), to = PARTS[part].to;
      point.set(at[0] + to[0] * out, at[1] + to[1] * out, at[2] + to[2] * out).applyAxisAngle(up, turn);
      point.y += lift(s);
      point.project(c);
      (node as HTMLElement).style.transform = `translate(${(((point.x + 1) / 2) * size.width).toFixed(1)}px, ${(((1 - point.y) / 2) * size.height).toFixed(1)}px)`;
    });
  });
  return null;
}

function Lights({ shadows }: { shadows: boolean }) {
  const key = useRef<THREE.DirectionalLight>(null), sky = useRef<THREE.HemisphereLight>(null), rim = useRef<THREE.DirectionalLight>(null), floor = useRef<THREE.ShadowMaterial>(null), blob = useRef<THREE.MeshBasicMaterial>(null);
  const soft = useMemo(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 256; canvas.height = 128;
    const c = canvas.getContext("2d")!, g = c.createRadialGradient(64, 64, 8, 64, 64, 62);
    g.addColorStop(0, "rgba(14,20,36,.62)"); g.addColorStop(0.55, "rgba(14,20,36,.34)"); g.addColorStop(1, "rgba(14,20,36,0)");
    c.setTransform(2, 0, 0, 1, 0, 0); c.fillStyle = g; c.fillRect(0, 0, 128, 128);
    return new THREE.CanvasTexture(canvas);
  }, []);
  useFrame(() => {
    const dark = night(live.s), up = lift(live.s) / 0.86;
    if (key.current) key.current.intensity = 2.3 * (1 - dark) + 1.9 * dark;
    if (sky.current) sky.current.intensity = 0.75 * (1 - dark) + 0.5 * dark;
    if (sky.current) sky.current.color.set("#ffffff").lerp(DUSK, dark);
    if (rim.current) rim.current.intensity = 2.4 * dark;
    if (floor.current) floor.current.opacity = 0.2 * (1 - dark);
    if (blob.current) blob.current.opacity = (1 - 0.7 * up) * (1 - dark);
  });
  // The circuit is on a layer of its own, and the lights have to reach it too.
  const all = (o: THREE.Object3D | null) => { o?.layers.enableAll(); };
  useEffect(() => { [key.current, sky.current, rim.current].forEach(all); }, []);
  return (
    <>
      <hemisphereLight ref={sky} args={["#ffffff", "#aeb6c4", 0.75]} />
      <directionalLight ref={key} position={[3.5, 7, 4]} intensity={2.3} castShadow={shadows} shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={0.02}>
        <orthographicCamera attach="shadow-camera" args={[-5, 5, 5, -5, 0.5, 20]} />
      </directionalLight>
      {/* The last light of the day, low at the end of the straight */}
      <directionalLight ref={rim} position={[12, 1.5, -1.6]} color="#ff9a5c" intensity={0} />
      <mesh rotation-x={-Math.PI / 2} position-y={0.001} receiveShadow><planeGeometry args={[40, 40]} /><shadowMaterial ref={floor} color="#0e1424" transparent opacity={0.2} depthWrite={false} /></mesh>
      <mesh rotation-x={-Math.PI / 2} position-y={0.004}><planeGeometry args={[7, 3.1]} /><meshBasicMaterial ref={blob} map={soft} transparent depthWrite={false} toneMapped={false} /></mesh>
    </>
  );
}

const DUSK = new THREE.Color("#a9b4d6");

/** Tells the page when the car is there. */
function Ready({ onReady }: { onReady: () => void }) {
  const { gl, scene, camera: cam } = useThree();
  useEffect(() => { gl.compileAsync(scene, cam).catch(() => null).then(onReady); }, [gl, scene, cam, onReady]);
  return null;
}

export default function Scene({ onReady, onProgress }: { onReady: () => void; onProgress: (percent: number) => void }) {
  const labels = useRef<HTMLDivElement>(null), progress = useProgress((p) => p.progress);
  const [small] = useState(() => window.matchMedia("(max-width: 820px), (pointer: coarse)").matches);
  const [dpr, setDpr] = useState(() => Math.min(window.devicePixelRatio, small ? 1.5 : 1.75));
  useEffect(() => onProgress(progress), [progress, onProgress]);
  return (
    <div className="stage" aria-hidden="true">
      <Canvas dpr={dpr} shadows={small ? false : "percentage"} camera={{ position: [5.6, 1.25, 4.4], fov: 29, near: 0.03, far: 700 }} gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}
        onCreated={({ gl }) => { gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.05; }}>
        <PerformanceMonitor onDecline={() => setDpr((d) => Math.max(0.9, d - 0.35))} flipflops={3} />
        <Rig labels={labels} />
        <Lights shadows={!small} />
        <Environment frames={1} resolution={256}>
          <color attach="background" args={["#b9c0cb"]} />
          <Lightformer form="rect" intensity={5} position={[0, 6, 0]} rotation-x={Math.PI / 2} scale={[14, 2.2, 1]} />
          <Lightformer form="rect" intensity={3.2} position={[0, 3, 7]} scale={[16, 1.1, 1]} />
          <Lightformer form="rect" intensity={3.2} position={[0, 3, -7]} rotation-y={Math.PI} scale={[16, 1.1, 1]} />
          <Lightformer form="rect" intensity={2} position={[9, 2, 0]} rotation-y={-Math.PI / 2} scale={[5, 2, 1]} />
          <Lightformer form="rect" intensity={0.25} color="#2a3142" position={[0, -3, 0]} rotation-x={-Math.PI / 2} scale={[30, 30, 1]} />
        </Environment>
        <Suspense fallback={null}><Car shadows={!small} /><Ready onReady={onReady} /></Suspense>
        <Air />
        <fogExp2 attach="fog" args={["#3a2a36", 0]} />
        <Suspense fallback={null}><Track /></Suspense>
        <Render small={small} />
      </Canvas>
      <div ref={labels} className="labels">{LABELS.map(([name]) => <span key={name}><i>{name}</i></span>)}</div>
    </div>
  );
}
