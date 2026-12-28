"use client";
import { useFrame, useThree } from "@react-three/fiber";
import { useEffect, useMemo } from "react";
import * as THREE from "three";
import { shared } from "./materials";
import { FullScreenQuad } from "three/examples/jsm/postprocessing/Pass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";

const VS = "varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}";
const DEPTH = "uniform sampler2D tDepth;uniform mat4 uInv;vec3 view(vec2 uv){float d=texture2D(tDepth,uv).r;vec4 p=uInv*vec4(vec3(uv,d)*2.-1.,1.);return p.xyz/p.w;}";
/** Sombra de contato: escurece cantos e encontros, como a luz real. */
const AO = /* glsl */ `varying vec2 vUv;uniform vec2 uPx;uniform float uScale;${DEPTH}
void main(){
  vec3 p=view(vUv);if(-p.z>90.){gl_FragColor=vec4(1.,-p.z,0.,1.);return;}
  vec3 r=view(vUv+vec2(uPx.x,0.))-p,l=p-view(vUv-vec2(uPx.x,0.)),u=view(vUv+vec2(0.,uPx.y))-p,d=p-view(vUv-vec2(0.,uPx.y));
  vec3 n=normalize(cross(abs(r.z)<abs(l.z)?r:l,abs(u.z)<abs(d.z)?u:d));
  float a=6.2832*fract(52.9829*fract(dot(floor(gl_FragCoord.xy),vec2(.06711,.00584)))),R=.42,s=0.;
  float px=clamp(R*uScale/-p.z,.004,.16);
  for(int i=0;i<14;i++){float k=(float(i)+.5)/14.,t=a+float(i)*2.4;vec2 o=vec2(cos(t),sin(t))*k*px*vec2(uPx.x/uPx.y,1.);vec3 v=view(vUv+o)-p;float q=dot(v,v);s+=max(0.,dot(v,n)-.012-.0016*-p.z)/(q+.02)*max(0.,1.-q/(R*R));}
  gl_FragColor=vec4(clamp(1.-s*.095,0.,1.),-p.z,0.,1.);
}`;
const BLUR = /* glsl */ `varying vec2 vUv;uniform sampler2D tAO;uniform vec2 uDir;void main(){vec2 c=texture2D(tAO,vUv).rg;float s=0.,w=0.;for(int i=-3;i<=3;i++){vec2 q=texture2D(tAO,vUv+uDir*float(i)).rg;float k=exp(-float(i*i)*.12)*max(0.,1.-abs(q.g-c.g)/(.03*c.g+.02));s+=q.r*k;w+=k;}gl_FragColor=vec4(s/max(w,1e-4),c.g,0.,1.);}`;
const MIX = "varying vec2 vUv;uniform sampler2D tColor,tAO;void main(){vec3 c=texture2D(tColor,vUv).rgb;float a=texture2D(tAO,vUv).r;gl_FragColor=vec4(c*mix(vec3(a),vec3(1.),.12*c/(c+1.)),1.);}";
const OUT = /* glsl */ `varying vec2 vUv;uniform sampler2D tColor;uniform float uT;uniform vec3 uWB;
void main(){gl_FragColor=texture2D(tColor,vUv);gl_FragColor.rgb*=uWB;
  #include <tonemapping_fragment>
  vec3 c=gl_FragColor.rgb;float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,1.08);gl_FragColor.rgb=max(vec3(0.),c);
  #include <colorspace_fragment>
  vec3 g=gl_FragColor.rgb;g=mix(g,g*g*(3.-2.*g),.3);vec2 q=vUv-.5;g*=1.-dot(q,q)*.22;g+=(fract(sin(dot(gl_FragCoord.xy+uT,vec2(12.9898,78.233)))*43758.5453)-.5)/200.;gl_FragColor.rgb=g;}`;

export function Post() {
  const { gl, scene, camera, size, viewport } = useThree();
  const k = useMemo(() => {
    const half = { type: THREE.HalfFloatType, depthBuffer: false }, mat = (f: string, u: Record<string, THREE.IUniform>, tm = false) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: f, uniforms: u, depthTest: false, depthWrite: false, toneMapped: tm });
    const main = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 }); main.depthTexture = new THREE.DepthTexture(1, 1, THREE.UnsignedIntType);
    const color = new THREE.WebGLRenderTarget(1, 1, half), a = new THREE.WebGLRenderTarget(1, 1, { ...half, minFilter: THREE.LinearFilter }), b = a.clone();
    const quad = new FullScreenQuad(), bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.1, 0.6, 1);
    return { main, color, a, b, quad, bloom, ao: mat(AO, { tDepth: { value: main.depthTexture }, uInv: { value: new THREE.Matrix4() }, uPx: { value: new THREE.Vector2() }, uScale: { value: 1 } }), blur: mat(BLUR, { tAO: { value: null }, uDir: { value: new THREE.Vector2() } }), mix: mat(MIX, { tColor: { value: main.texture }, tAO: { value: a.texture } }), out: mat(OUT, { tColor: { value: color.texture }, uT: { value: 0 }, uWB: shared.uWB }, true) };
  }, []);
  useEffect(() => () => { k.main.depthTexture?.dispose(); [k.main, k.color, k.a, k.b, k.quad, k.bloom, k.ao, k.blur, k.mix, k.out].forEach((x) => x.dispose()); }, [k]);
  useFrame(({ clock }) => {
    const r = gl.getPixelRatio(), w = Math.max(2, Math.floor(size.width * r)), h = Math.max(2, Math.floor(size.height * r)), hw = w >> 1, hh = h >> 1;
    if (k.main.width !== w || k.main.height !== h) { k.main.setSize(w, h); k.color.setSize(w, h); k.a.setSize(hw, hh); k.b.setSize(hw, hh); k.bloom.setSize(w, h); }
    const draw = (m: THREE.Material, to: THREE.WebGLRenderTarget | null) => { k.quad.material = m; gl.setRenderTarget(to); k.quad.render(gl); }, exposure = gl.toneMappingExposure;
    gl.setRenderTarget(k.main); gl.clear(); gl.render(scene, camera);
    k.ao.uniforms.uInv.value.copy(camera.projectionMatrixInverse); k.ao.uniforms.uPx.value.set(1 / hw, 1 / hh); k.ao.uniforms.uScale.value = 0.5 * camera.projectionMatrix.elements[5]; draw(k.ao, k.a);
    k.blur.uniforms.tAO.value = k.a.texture; k.blur.uniforms.uDir.value.set(1 / hw, 0); draw(k.blur, k.b); k.blur.uniforms.tAO.value = k.b.texture; k.blur.uniforms.uDir.value.set(0, 1 / hh); draw(k.blur, k.a);
    draw(k.mix, k.color); k.bloom.threshold = 1.5 / exposure; k.bloom.render(gl, k.color, k.color, 0, false);
    k.out.uniforms.uT.value = clock.elapsedTime % 7; draw(k.out, null);
  }, 1);
  void viewport; return null;
}
