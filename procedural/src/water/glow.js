// The water lights the land from below. One small picture of the park from above holds, for every place, the
// colour and strength of the glowing water near it and how high that water stands; every lit material reads
// it (core/lighting.js `extras`) and adds the glow, falling off with height over the surface, strongest on
// walls and undersides, with a web of light dancing just above the waterline.
import * as THREE from 'three';
import { extras } from '../core/lighting.js';
import { shared, PARK, NOISE_PARS } from './shared.js';
import { fullscreen, drawQuad } from './sheet.js';

const SIZE = 512;
const HEIGHT_BIAS = 64;

// Added once, however often this module is evaluated (a second copy under another URL, a hot reload): the
// marker lives in the shared `extras`, and the declarations are guarded in the shader as well.
const once = !extras.pars.includes('NK_W_GLOW');
if (once) extras.pars += /* glsl */`
${NOISE_PARS}
#ifndef NK_W_GLOW
#define NK_W_GLOW
uniform sampler2D tWGlow; uniform vec4 uWGlow; uniform vec4 uWPark;
#endif
`;
if (once) extras.body += /* glsl */`
#if defined( RE_IndirectDiffuse ) && !defined( NK_NO_WATER_GLOW )
if ( uWGlow.x > 0.0 ) {
  mat3 nkWR = transpose( mat3( viewMatrix ) );
  vec3 nkWP = nkWR * ( geometryPosition - viewMatrix[ 3 ].xyz );
  vec2 nkWU = ( nkWP.xz - uWPark.xy ) * uWPark.zw;
  vec4 nkWG = texture2D( tWGlow, vec2( nkWU.x, 1.0 - nkWU.y ) );
  float nkWS = max( nkWG.r, max( nkWG.g, nkWG.b ) );
  if ( nkWS > 0.003 ) {
    vec3 nkWN = nkWR * geometryNormal;
    float nkDy = nkWP.y - nkWG.a;
    float nkFall = exp( - max( nkDy, 0.0 ) * 0.3 ) * smoothstep( -0.8, 0.0, nkDy );
    float nkFace = 0.56 - 0.44 * nkWN.y;
    float nkLod = clamp( log2( length( geometryPosition ) * 0.05 ), 0.0, 6.0 );
    vec2 nkCq = vec2( nkWP.x + nkWP.z * 0.8, nkWP.y * 1.5 + nkWP.z * 0.3 );
    float nkC1 = textureLod( tWNoise, nkCq * 0.19 + vec2( uWTime * 0.016, uWTime * 0.03 ), nkLod ).b;
    float nkC2 = textureLod( tWNoise, nkCq.yx * 0.15 - vec2( uWTime * 0.022, - uWTime * 0.014 ), nkLod ).b;
    float nkCa = ( min( nkC1, nkC2 ) * 4.0 + nkC1 * nkC2 * 2.0 ) * exp( - max( nkDy, 0.0 ) * 0.55 ) * uWGlow.y * ( 1.0 - smoothstep( 0.25, 0.7, nkWN.y ) );
    irradiance += nkWG.rgb * ( uWGlow.x * 3.2 * nkFall * nkFace * ( 1.0 + nkCa ) );
  }
}
#endif
`;
Object.assign(extras.uniforms, {
  tWGlow: shared.tWGlow, tWNoise: shared.tWNoise, uWGlow: shared.uWGlow, uWPark: shared.uWPark, uWTime: shared.uWTime,
});

const STAMP_VERT = /* glsl */`
varying vec3 vW;
void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`;
const STAMP_FRAG = /* glsl */`
precision highp float;
varying vec3 vW;
uniform vec4 uBox; uniform sampler2D tBed; uniform vec3 uColor; uniform float uHasBed; uniform float uMode;
void main() {
  vec2 q = (vW.xz - uBox.xy) * uBox.zw;
  float m = uHasBed > 0.5 ? smoothstep(0.0, 0.25, texture2D(tBed, vec2(q.x, 1.0 - q.y)).a) : 1.0;
  gl_FragColor = uMode < 0.5 ? vec4(uColor * m, m) : vec4((vW.y + ${HEIGHT_BIAS}.0) * m, 0.0, 0.0, m);
}`;
const BLUR = /* glsl */`
uniform sampler2D tMap; uniform vec2 uStep; varying vec2 vUv;
void main() {
  vec4 s = texture2D(tMap, vUv) * 0.2270 + (texture2D(tMap, vUv + uStep) + texture2D(tMap, vUv - uStep)) * 0.1945
    + (texture2D(tMap, vUv + uStep * 2.0) + texture2D(tMap, vUv - uStep * 2.0)) * 0.1216
    + (texture2D(tMap, vUv + uStep * 3.0) + texture2D(tMap, vUv - uStep * 3.0)) * 0.0541
    + (texture2D(tMap, vUv + uStep * 4.0) + texture2D(tMap, vUv - uStep * 4.0)) * 0.0162;
  gl_FragColor = s;
}`;
const JOIN = /* glsl */`
uniform sampler2D tColor; uniform sampler2D tHeight; varying vec2 vUv;
void main() {
  vec4 c = texture2D(tColor, vUv), h = texture2D(tHeight, vUv);
  gl_FragColor = vec4(c.rgb, h.a > 1e-4 ? h.r / h.a - ${HEIGHT_BIAS}.0 : -1000.0);
}`;

export function createGlow(ctx) {
  const scene = new THREE.Scene();
  const mode = { value: 0 };
  const cam = new THREE.OrthographicCamera(-PARK.w / 2, PARK.w / 2, PARK.h / 2, -PARK.h / 2, 0, 400);
  cam.position.set(PARK.x0 + PARK.w / 2, 200, PARK.z0 + PARK.h / 2);
  cam.up.set(0, 0, -1);
  cam.lookAt(cam.position.x, 0, cam.position.z);
  cam.updateMatrixWorld(true);
  const rt = () => {
    const t = new THREE.WebGLRenderTarget(SIZE, SIZE, { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false });
    t.texture.colorSpace = THREE.NoColorSpace;
    return t;
  };
  let targets = null;
  const blur = fullscreen(BLUR, { tMap: { value: null }, uStep: { value: new THREE.Vector2() } });
  const join = fullscreen(JOIN, { tColor: { value: null }, tHeight: { value: null } });
  const stamps = new Map();

  return {
    /** A sheet that glows: strength = how much of its accent reaches the land. */
    add(sheet, strength = 1) {
      const material = new THREE.ShaderMaterial({
        vertexShader: STAMP_VERT, fragmentShader: STAMP_FRAG, depthTest: false, depthWrite: false, side: THREE.DoubleSide,
        uniforms: {
          uBox: sheet.uniforms.uBox, tBed: sheet.uniforms.tBed, uMode: mode,
          uColor: { value: sheet.style.accent.clone().multiplyScalar(sheet.style.glow * strength) }, uHasBed: { value: 0 },
        },
      });
      const mesh = new THREE.Mesh(sheet.mesh.geometry, material);
      mesh.frustumCulled = false;
      scene.add(mesh);
      stamps.set(sheet, mesh);
    },
    remove(sheet) { stamps.get(sheet)?.removeFromParent(); stamps.delete(sheet); },
    /** Redraw the map (after the beds were baked, or a sheet came or went). */
    bake() {
      const { renderer } = ctx;
      if (!targets) targets = { a: rt(), b: rt(), h: rt(), out: rt() };
      const { a, b, h, out } = targets;
      for (const [sheet, mesh] of stamps) mesh.material.uniforms.uHasBed.value = sheet.uniforms.uP.value.w;
      const target = renderer.getRenderTarget();
      const clear = renderer.getClearColor(new THREE.Color()), alpha = renderer.getClearAlpha();
      renderer.setClearColor(0x000000, 0);
      const soften = (src) => {
        // about five metres of reach
        for (const step of [1.6, 2.6]) {
          blur.material.uniforms.tMap.value = src.texture;
          blur.material.uniforms.uStep.value.set(step / SIZE, 0);
          drawQuad(renderer, blur, b);
          blur.material.uniforms.tMap.value = b.texture;
          blur.material.uniforms.uStep.value.set(0, step / SIZE);
          drawQuad(renderer, blur, src);
        }
      };
      mode.value = 0;
      renderer.setRenderTarget(a); renderer.clear(); renderer.render(scene, cam);
      soften(a);
      mode.value = 1;
      renderer.setRenderTarget(h); renderer.clear(); renderer.render(scene, cam);
      soften(h);
      join.material.uniforms.tColor.value = a.texture;
      join.material.uniforms.tHeight.value = h.texture;
      drawQuad(renderer, join, out);
      renderer.setRenderTarget(target);
      renderer.setClearColor(clear, alpha);
      shared.tWGlow.value = out.texture;
    },
  };
}
