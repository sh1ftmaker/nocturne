// The shadow at everybody's feet: one flat quad each, all of them in one draw call. Dark where the soles touch,
// and a soft shape lying away from the lamps nearby, as long as the lowest strong lamp makes it (the light of the
// park's lamps has no shadow maps, and the moon's holds only what stands still). docs/light/CHARACTERS.md.
import * as THREE from 'three';
import { put as castFor } from './cast.js';

const VERT = /* glsl */`
attribute vec4 aCast; // length of the shadow, its darkness, the darkness at the feet, half width
varying vec2 vAt;
varying vec4 vCast;
void main() {
  vCast = aCast;
  float r = aCast.w * 1.9;
  // the quad reaches behind the heels and as far as the shadow does (x across, z along it)
  vAt = vec2( position.x * 2.0 * r, mix( - r, aCast.x + r, position.z + 0.5 ) );
  vec4 eye = modelViewMatrix * instanceMatrix * vec4( vAt.x, 0.0, vAt.y, 1.0 );
  // flat, on ground that slopes and is paved: a little towards the eye along the line of sight, so it lies on top
  eye.xyz *= 1.0 - 0.16 / max( length( eye.xyz ), 1.0 );
  gl_Position = projectionMatrix * eye;
}`;
const FRAG = /* glsl */`
varying vec2 vAt;
varying vec4 vCast;
void main() {
  float w = vCast.w;
  vec2 p = vAt / w;
  float feet = exp( - dot( p, p ) * 1.15 ) * vCast.z;
  // along the shadow: legs, then shoulders, softer and paler the further they fall
  float t = clamp( vAt.y / vCast.x, 0.0, 1.0 );
  float wide = w * mix( 0.62, 1.0, smoothstep( 0.0, 0.6, t ) ) * ( 1.0 - 0.35 * smoothstep( 0.75, 1.0, t ) );
  float off = length( vec2( vAt.x, vAt.y - clamp( vAt.y, 0.0, vCast.x ) ) ) / wide;
  float blur = mix( 0.35, 0.95, t );
  float fallen = ( 1.0 - smoothstep( 1.0 - blur, 1.0 + blur * 0.6, off ) ) * ( 1.0 - 0.75 * t ) * vCast.y;
  gl_FragColor = vec4( 0.012, 0.004, 0.022, 1.0 - ( 1.0 - feet ) * ( 1.0 - fallen ) );
}`;

const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _p = new THREE.Vector3(), _one = new THREE.Vector3(1, 1, 1);
const UP = new THREE.Vector3(0, 1, 0);
const lamp = { x: 0, z: 0, share: 0, rise: 1 };

/** Shadows for up to `most` people: begin(), put(...) for each one drawn, end(). */
export function createShade(ctx, most, name) {
  const geometry = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
  const cast = new THREE.InstancedBufferAttribute(new Float32Array(most * 4), 4).setUsage(THREE.DynamicDrawUsage);
  geometry.setAttribute('aCast', cast);
  const mesh = new THREE.InstancedMesh(geometry, new THREE.ShaderMaterial({
    vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false, side: THREE.DoubleSide,
  }), most);
  mesh.name = name;
  mesh.frustumCulled = false;
  mesh.renderOrder = 1;
  mesh.count = 0;
  mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  ctx.scene.add(mesh);
  return {
    mesh,
    begin() { mesh.count = 0; },
    /** Feet at x, y, z; tall and wide (half) in metres. near: 0..1, fades the long part out in the distance. who, what: near
     *  the camera their real shadow takes the long part's place (people/cast.js). */
    put(x, y, z, tall, wide, near = 1, who = null, what = null) {
      const soft = who ? 1 - castFor(who, x, y, z, what) : 1;
      if (soft < 0.02) return; // nothing but the real one
      near *= soft;
      if (mesh.count >= most) return;
      const i = mesh.count++;
      let length = 0.05, dark = 0, yaw = 0;
      if (near > 0.02 && ctx.lights.from?.(x, y + tall * 0.6, z, lamp)) {
        yaw = Math.atan2(-lamp.x, -lamp.z);
        length = Math.min(tall * 1.15, Math.max(0.05, tall / Math.max(0.35, lamp.rise)));
        dark = Math.min(0.62, 1.15 * lamp.share ** 0.7) * near;
      }
      _m.compose(_p.set(x, y, z), _q.setFromAxisAngle(UP, yaw), _one);
      mesh.setMatrixAt(i, _m);
      cast.setXYZW(i, length, dark, 0.9 * soft, wide);
    },
    end() { mesh.instanceMatrix.needsUpdate = true; cast.needsUpdate = true; },
  };
}
