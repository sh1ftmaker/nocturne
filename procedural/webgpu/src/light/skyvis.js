// Shade under decks, arcades, bridges and eaves without baking anything in Blender. One picture of the park
// from straight above holds the height of the topmost solid surface at every place (0.37 m a texel). A lit
// surface that lies well below that height, measured a step out along its own normal, cannot see the sky:
// its ambient light (sky, bounce, land fill) is cut (core/lighting.js). Lamps and the water's glow are not,
// so the dark under a boardwalk is where their light shows best. Redrawn when the fixed scenery changes.
import * as THREE from 'three';
import { GRID } from '../core/lighting.js';

const SIZE = 1024;
const PARK = { x0: GRID.x0, z0: GRID.z0, w: GRID.w * GRID.cell, h: GRID.h * GRID.cell };

export function createSkyVis(ctx) {
  const rt = new THREE.WebGLRenderTarget(SIZE, SIZE, { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true });
  rt.texture.colorSpace = THREE.NoColorSpace;
  const material = new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    vertexShader: `varying float vY;
      void main() {
        vec4 p = vec4(position, 1.0);
        #ifdef USE_INSTANCING
          p = instanceMatrix * p;
        #endif
        vec4 w = modelMatrix * p;
        vY = w.y;
        gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: 'varying float vY; void main() { gl_FragColor = vec4(vY, 0.0, 0.0, 1.0); }',
  });
  let baked = false;
  function bake() {
    const { renderer, scene } = ctx;
    ctx.world?.vis?.showAll();
    const cam = new THREE.OrthographicCamera(-PARK.w / 2, PARK.w / 2, PARK.h / 2, -PARK.h / 2, 0, 260);
    cam.position.set(PARK.x0 + PARK.w / 2, 200, PARK.z0 + PARK.h / 2);
    cam.up.set(0, 0, -1);
    cam.lookAt(cam.position.x, 0, cam.position.z);
    cam.updateMatrixWorld(true);
    const undo = [];
    scene.traverse((o) => {
      if (!(o.isMesh || o.isPoints || o.isLine || o.isSprite)) return;
      // what casts the moon's shadow is what shuts out the sky (trees and street furniture excepted: too thin)
      const keep = o.isMesh && o.visible && o.castShadow && !o.name.startsWith('prop_');
      undo.push([o, o.visible]);
      if (!keep) o.visible = false;
    });
    const auto = renderer.shadowMap.needsUpdate, over = scene.overrideMaterial, bg = scene.background;
    const clear = renderer.getClearColor(new THREE.Color()), alpha = renderer.getClearAlpha();
    renderer.shadowMap.needsUpdate = false;
    scene.overrideMaterial = material;
    scene.background = null;
    renderer.setRenderTarget(rt);
    renderer.setClearColor(new THREE.Color(-0.4, 0, 0), 1); // nothing there: a floor well below everything
    renderer.clear();
    renderer.render(scene, cam);
    renderer.setRenderTarget(null);
    renderer.setClearColor(clear, alpha);
    scene.overrideMaterial = over;
    scene.background = bg;
    renderer.shadowMap.needsUpdate = auto;
    for (const [o, visible] of undo) o.visible = visible;
    baked = true;
  }
  return { texture: rt.texture, bake, get baked() { return baked; } };
}
