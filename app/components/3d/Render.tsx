"use client";

import { useFrame, useThree } from "@react-three/fiber";
import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { FullScreenQuad } from "three/examples/jsm/postprocessing/Pass.js";

import { live, night, speed } from "./story";
import { CIRCUIT } from "./Track";

/** How long the shutter is open, in seconds. A film camera at 60 pictures a second is open for about this long. */
const SHUTTER = 1 / 95;

/**
 * Draws the picture. While the car is on the circuit this takes two steps: first the circuit, smeared along
 * the way it moves, then the sharp car on top. That is what a camera car next to a racing car sees.
 */
export default function Render({ small }: { small: boolean }) {
  const { gl, scene, camera: cam, size } = useThree(), warmed = useRef(false);
  const target = useMemo(() => {
    const t = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 });
    t.depthTexture = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType);
    return t;
  }, []);
  const quad = useMemo(() => new FullScreenQuad(new THREE.ShaderMaterial({
    depthTest: false, depthWrite: false,
    uniforms: { picture: { value: target.texture }, depth: { value: target.depthTexture }, back: { value: new THREE.Matrix4() }, forth: { value: new THREE.Matrix4() }, move: { value: 0 } },
    vertexShader: "varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}",
    fragmentShader: `varying vec2 u;uniform sampler2D picture;uniform sampler2D depth;uniform mat4 back;uniform mat4 forth;uniform float move;
      const int N=${small ? 9 : 17};
      vec2 way(vec2 at,float z){
        if(z>.999999)return vec2(0.);
        vec4 w=back*vec4(vec3(at,z)*2.-1.,1.);w/=w.w;
        vec4 a=forth*vec4(w.xyz+vec3(move*.5,0.,0.),1.),b=forth*vec4(w.xyz-vec3(move*.5,0.,0.),1.);
        if(a.w<.05||b.w<.05)return vec2(0.);
        vec2 v=(a.xy/a.w-b.xy/b.w)*.5;return v*min(1.,.22/max(length(v),1e-5));
      }
      void main(){
        vec4 c=texture2D(picture,u);
        if(move>.001){
          vec2 v=way(u,texture2D(depth,u).x);
          float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))-.5;
          vec4 sum=vec4(0.);
          for(int i=0;i<N;i++){float t=(float(i)+.5+j)/float(N)-.5;sum+=min(texture2D(picture,clamp(u+v*t,vec2(.001),vec2(.999))),vec4(6.));}
          c=sum/float(N);
        }
        gl_FragColor=vec4(c.rgb,c.a);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  })), [target, small]);
  useEffect(() => () => { target.dispose(); quad.material.dispose(); quad.dispose(); }, [target, quad]);

  useFrame(() => {
    const c = cam as THREE.PerspectiveCamera, dark = night(live.s), ratio = gl.getPixelRatio(), w = Math.round(size.width * ratio), h = Math.round(size.height * ratio);
    gl.autoClear = true;
    if (dark < 1 && !live.warm) {
      c.layers.enableAll();
      gl.setRenderTarget(null);
      gl.render(scene, c);
      return;
    }
    if (target.width !== w || target.height !== h) target.setSize(w, h);
    c.layers.set(CIRCUIT);
    // The shadow of the car comes from the last picture of the car; the circuit throws none of its own.
    gl.shadowMap.autoUpdate = false;
    gl.setRenderTarget(target);
    gl.clear();
    gl.render(scene, c);
    gl.setRenderTarget(null);
    gl.shadowMap.autoUpdate = true;
    if (live.warm) {
      // Done once while the page loads, so that the first corner does not stutter.
      quad.render(gl);
      c.layers.enableAll();
      gl.render(scene, c);
      if (warmed.current) live.warm = false;
      warmed.current = true;
      return;
    }
    const u = (quad.material as THREE.ShaderMaterial).uniforms;
    u.forth.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse);
    u.back.value.copy(u.forth.value).invert();
    u.move.value = live.calm ? 0 : (speed(live.s) / 3.6) * SHUTTER;
    quad.render(gl);
    gl.autoClear = false;
    gl.clearDepth();
    c.layers.set(0);
    gl.render(scene, c);
    gl.autoClear = true;
    c.layers.enableAll();
  }, 1);
  return null;
}
