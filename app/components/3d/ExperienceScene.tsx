
"use client";

import { useEffect, useRef } from "react";
import { Canvas } from "@react-three/fiber";
import {
  ContactShadows,
  Environment,
  Float,
} from "@react-three/drei";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import * as THREE from "three";
import CarModel from "./CarModel";

function AnimatedCar() {
  const carRef = useRef<THREE.Group>(null);

  useEffect(() => {
    gsap.registerPlugin(ScrollTrigger);

    const car = carRef.current;
    if (!car) return;

    const timeline = gsap.timeline({
      scrollTrigger: {
        trigger: ".story-track",
        start: "top top",
        end: "bottom bottom",
        scrub: 1.2,
        invalidateOnRefresh: true,
      },
    });

    // Chapter 01: Front three-quarter view
    timeline.to(car.rotation, {
      y: 0,
      duration: 1,
      ease: "none",
    });

    // Chapter 02: Side profile
    timeline.to(car.rotation, {
      y: Math.PI / 2,
      duration: 1,
      ease: "none",
    });

    timeline.to(car.position, {
      x: -0.7,
      duration: 1,
      ease: "none",
    }, "<");

    // Chapter 03: Rear reveal
    timeline.to(car.rotation, {
      y: Math.PI,
      duration: 1,
      ease: "none",
    });

    timeline.to(car.position, {
      x: 0.65,
      duration: 1,
      ease: "none",
    }, "<");

    // Chapter 04: Full cinematic rotation
    timeline.to(car.rotation, {
      y: Math.PI * 2,
      duration: 1,
      ease: "none",
    });

    timeline.to(car.position, {
      x: 0,
      y: 0,
      duration: 1,
      ease: "none",
    }, "<");

    return () => {
      timeline.scrollTrigger?.kill();
      timeline.kill();
    };
  }, []);

  return (
    <group ref={carRef} position={[0.8, 0, 0]}>
      <Float
        speed={0.8}
        rotationIntensity={0}
        floatIntensity={0.025}
      >
        <CarModel />
      </Float>
    </group>
  );
}


function Scene() {
  const keyLight = useRef<THREE.SpotLight>(null);
  const redLight = useRef<THREE.PointLight>(null);

  useEffect(() => {
    gsap.registerPlugin(ScrollTrigger);

    if (!keyLight.current || !redLight.current) return;

    const timeline = gsap.timeline({
      scrollTrigger: {
        trigger: ".story-track",
        start: "top top",
        end: "bottom bottom",
        scrub: 1.5,
      },
    });

    // Front reveal
    timeline.to(keyLight.current, {
      intensity: 110,
      duration: 1,
    });

    timeline.to(
      keyLight.current.position,
      {
        x: -2,
        y: 5,
        z: 5,
        duration: 1,
      },
      "<"
    );

    // Side highlight
    timeline.to(keyLight.current, {
      intensity: 150,
      duration: 1,
    });

    timeline.to(
      keyLight.current.position,
      {
        x: 5,
        y: 3,
        z: 0,
        duration: 1,
      },
      "<"
    );

    // Red rear highlight
    timeline.to(redLight.current, {
      intensity: 45,
      duration: 1,
    });

    timeline.to(
      redLight.current.position,
      {
        x: 0,
        y: 3,
        z: -4,
        duration: 1,
      },
      "<"
    );

    // Final full-body lighting
    timeline.to(keyLight.current, {
      intensity: 125,
      duration: 1,
    });

    timeline.to(redLight.current, {
      intensity: 18,
      duration: 1,
    }, "<");

    return () => {
      timeline.scrollTrigger?.kill();
      timeline.kill();
    };
  }, []);

  return (
    <>
      <color attach="background" args={["#08090b"]} />

      <ambientLight intensity={0.7} />

      <directionalLight
        position={[5, 8, 6]}
        intensity={1.8}
        castShadow
      />

      <spotLight
        ref={keyLight}
        position={[-5, 5, 4]}
        intensity={45}
        angle={0.65}
        penumbra={1}
        color="#ffffff"
      />

      <pointLight
        ref={redLight}
        position={[-4, 2, -3]}
        color="#e31335"
        intensity={12}
      />

      <pointLight
        position={[4, 2, 3]}
        color="#a9c5ff"
        intensity={18}
      />

      <Environment preset="city" />

      <AnimatedCar />

      <ContactShadows
        position={[0, 0.015, 0]}
        opacity={0.65}
        scale={11}
        blur={2.5}
        far={5}
      />
    </>
  );
}


export default function ExperienceScene() {
  return (
    <div className="experience-canvas">
      <Canvas
        camera={{
          position: [5.5, 3.1, 8],
          fov: 38,
          near: 0.1,
          far: 100,
        }}
        dpr={[1, 1.5]}
        shadows
        gl={{
          antialias: true,
          alpha: true,
          powerPreference: "high-performance",
        }}
      >
        <Scene />
      </Canvas>
    </div>
  );
}
