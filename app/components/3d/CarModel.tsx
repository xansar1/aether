
"use client";

import { useGLTF } from "@react-three/drei";
import { useEffect, useMemo } from "react";
import * as THREE from "three";

const MODEL_PATH = "/models/aether-car.glb";

export default function CarModel() {
  const { scene } = useGLTF(MODEL_PATH);

  // Independent model instance
  const carScene = useMemo(() => {
    return scene.clone(true);
  }, [scene]);

  useEffect(() => {
    // Update world transforms before measuring geometry
    carScene.updateMatrixWorld(true);

    const bodyParts: {
      name: string;
      parent: string;
      position: string;
      center: string;
      size: string;
      geometryVertices: number;
    }[] = [];

    const wheelParts: string[] = [];
    const steeringParts: string[] = [];
    const doorParts: string[] = [];

    // Inspect every model node
    carScene.traverse((object) => {
      const name = object.name.toLowerCase();

      // Detect doors by name
      if (name.includes("door")) {
        doorParts.push(object.name);
      }

      // Detect wheels
      if (name.includes("wheel")) {
        wheelParts.push(object.name);
      }

      // Detect steering wheel
      if (
        name.includes("steering") ||
        name.includes("steer")
      ) {
        steeringParts.push(object.name);
      }

      // Enable mesh shadows
      if (object instanceof THREE.Mesh) {
        object.castShadow = true;
        object.receiveShadow = true;

        object.frustumCulled = true;

        // Preserve original PBR materials
        const materials = Array.isArray(object.material)
          ? object.material
          : [object.material];

        materials.forEach((material) => {
          if (
            material instanceof THREE.MeshStandardMaterial ||
            material instanceof THREE.MeshPhysicalMaterial
          ) {
            material.needsUpdate = true;
          }
        });

        // Inspect body geometry
        if (object.name.startsWith("Body")) {
          const bounds = new THREE.Box3().setFromObject(object);

          const center = new THREE.Vector3();
          const size = new THREE.Vector3();

          bounds.getCenter(center);
          bounds.getSize(size);

          const vertices =
            object.geometry.attributes.position?.count ?? 0;

          bodyParts.push({
            name: object.name,

            parent:
              object.parent?.name ?? "root",

            position:
              `X:${object.position.x.toFixed(3)} ` +
              `Y:${object.position.y.toFixed(3)} ` +
              `Z:${object.position.z.toFixed(3)}`,

            center:
              `X:${center.x.toFixed(3)} ` +
              `Y:${center.y.toFixed(3)} ` +
              `Z:${center.z.toFixed(3)}`,

            size:
              `W:${size.x.toFixed(3)} ` +
              `H:${size.y.toFixed(3)} ` +
              `D:${size.z.toFixed(3)}`,

            geometryVertices: vertices,
          });
        }
      }
    });

    // Console inspection
    console.group(
      "AETHER / WEDGE 001 — FULL MODEL INSPECTION"
    );

    console.log("Total nodes:", (() => {
      let count = 0;
      carScene.traverse(() => count++);
      return count;
    })());

    console.log("Body meshes:", bodyParts.length);

    console.table(bodyParts);

    console.log("Wheel nodes:", wheelParts);
    console.log("Steering nodes:", steeringParts);
    console.log("Door nodes:", doorParts);

    if (doorParts.length === 0) {
      console.warn(
        "No separately named door nodes detected. " +
        "Inspect Body mesh geometry to identify door panels."
      );
    }

    console.groupEnd();

  }, [carScene]);

  return (
    <primitive
      object={carScene}
      scale={1.3}
      position={[0, 0, 0]}
      rotation={[0, 0, 0]}
    />
  );
}

useGLTF.preload(MODEL_PATH);
