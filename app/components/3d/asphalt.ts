import * as THREE from "three";
import { FullScreenQuad } from "three/examples/jsm/postprocessing/Pass.js";

/**
 * A tile of asphalt, 1.6 m wide: stones of a few millimetres in black tar.
 * Red is how light the stone is, green and blue are the slope of the surface, alpha is how rough it is.
 * The graphics card draws it once, so there is no picture to download.
 */
export function asphalt(gl: THREE.WebGLRenderer) {
  const target = new THREE.WebGLRenderTarget(1024, 1024, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: Math.min(8, gl.capabilities.getMaxAnisotropy()), depthBuffer: false });
  const material = new THREE.ShaderMaterial({
    vertexShader: "varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}",
    fragmentShader: `varying vec2 u;
      vec3 hash(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yxz+33.33);return fract((q.xxy+q.yzz)*q.zyx);}
      // x: height, y: tone of the nearest stone
      vec2 stones(vec2 p,float n){
        p*=n;vec2 c=floor(p),f=p-c;float a=9.,b=9.;float tone=0.;
        for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){
          vec2 g=vec2(i,j);vec3 h=hash(mod(c+g,n));float d=length(g+h.xy*.86+.07-f)*(.78+.5*h.z);
          if(d<a){b=a;a=d;tone=fract(h.z*7.31+h.x);}else if(d<b)b=d;}
        return vec2(smoothstep(.02,.42,b-a),tone);
      }
      vec2 surface(vec2 p){
        vec2 big=stones(p,120.),small=stones(p+.37,250.);
        float keep=step(.30,fract(big.y*5.7));
        return vec2(mix(small.x*.55,big.x,keep),mix(small.y,big.y,keep));
      }
      void main(){
        float e=1./1024.;vec2 s=surface(u);
        float dx=surface(u+vec2(e,0.)).x-surface(u-vec2(e,0.)).x,dy=surface(u+vec2(0.,e)).x-surface(u-vec2(0.,e)).x;
        float light=mix(.16,.42+.58*s.y*s.y,s.x);
        gl_FragColor=vec4(light,.5-dx*.36,.5-dy*.36,mix(.95,.55+.3*s.y,s.x));
      }`,
  });
  const quad = new FullScreenQuad(material), before = gl.getRenderTarget(), tone = gl.toneMapping;
  gl.toneMapping = THREE.NoToneMapping;
  gl.setRenderTarget(target);
  quad.render(gl);
  gl.setRenderTarget(before);
  gl.toneMapping = tone;
  quad.dispose();
  material.dispose();
  return target.texture;
}
