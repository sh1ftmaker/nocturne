// Water the lands modelled themselves: meshes with the material `water` that no WATER mark covers (bowls,
// troughs) and everything with the material `waterfall` (curtains, cascades). They keep their geometry and
// their MeshStandardMaterial (so the far scenery, the routes and the wet mask go on working) and get the new
// surface: the shared waves and caustic web for still water, world-space falling streaks for falls.
// modules/surfaces.js calls these when it makes the two materials.
import { shared, WAVES, NOISE_PARS } from './shared.js';

// An edit is made once per shader, whoever runs it again (a chained onBeforeCompile, a LOD variant, a second
// upgrade of the same material): the varying is the marker.
const done = (shader) => typeof shader.fragmentShader !== 'string' || shader.fragmentShader.includes('varying vec3 vWw');

function varyings(shader) {
  if (shader.vertexShader.includes('varying vec3 vWw')) return;
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', '#include <common>\nvarying vec3 vWw;\nvarying vec3 vWn;')
    .replace('#include <fog_vertex>', `#include <fog_vertex>
      vec4 nkWw = vec4(transformed, 1.0);
      vec3 nkWn = objectNormal;
      #ifdef USE_INSTANCING
        nkWw = instanceMatrix * nkWw;
        nkWn = mat3(instanceMatrix) * nkWn;
      #endif
      vWw = (modelMatrix * nkWw).xyz;
      vWn = normalize(mat3(modelMatrix) * nkWn);`);
}

export function upgradeWater(mat) {
  if (mat.userData.nkWaterUpgrade) return;
  mat.userData.nkWaterUpgrade = 'water';
  mat.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { tWNoise: shared.tWNoise, uWTime: shared.uWTime, tWRipple: shared.tWRipple, uWRipple: shared.uWRipple });
    if (done(shader)) return;
    varyings(shader);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vWw; varying vec3 vWn;\n${WAVES}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        float nkWd = length(vWw - cameraPosition);
        vec2 nkWs = nkWaveSlope(vWw.xz, 0.3, nkWd) + nkRipple(vWw.xz).rg;
        if (abs(vWn.y) > 0.6) normal = normalize((viewMatrix * vec4(-nkWs.x, 1.0, -nkWs.y, 0.0)).xyz);`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        vec2 nkCq = vWw.xz + nkWs * 2.0;
        float nkC1 = texture2D(tWNoise, nkCq * 0.23 + vec2(uWTime * 0.017, uWTime * 0.011)).b;
        float nkC2 = texture2D(tWNoise, nkCq.yx * 0.19 + vec2(-uWTime * 0.013, uWTime * 0.019) + 0.37).b;
        float nkDrift = texture2D(tWNoise, vWw.xz * 0.02 + uWTime * 0.004).a;
        totalEmissiveRadiance *= 0.55 + 0.6 * nkDrift;
        totalEmissiveRadiance += vec3(0.16, 0.75, 0.8) * (min(nkC1, nkC2) * 0.9 + nkC1 * nkC2 * 0.5) / (1.0 + nkWd * 0.03);`);
  };
  mat.customProgramCacheKey = () => 'nk-water-2';
}

export function upgradeWaterfall(mat) {
  if (mat.userData.nkWaterUpgrade) return;
  mat.userData.nkWaterUpgrade = 'waterfall';
  mat.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { tWNoise: shared.tWNoise, uWTime: shared.uWTime });
    if (done(shader)) return;
    varyings(shader);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vWw; varying vec3 vWn;\n${NOISE_PARS}`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        vec3 nkFn = normalize(vWn);
        vec2 nkFh = normalize(nkFn.xz + vec2(1e-4, 0.0));
        float nkFu = dot(vWw.xz, vec2(-nkFh.y, nkFh.x));
        // down a wall the water runs along y; over a lip or a step it runs the way the surface tips
        float nkFv = mix(-dot(vWw.xz, nkFh), vWw.y, smoothstep(0.15, 0.5, 1.0 - abs(nkFn.y)));
        float nkFt = uWTime;
        float nkF1 = texture2D(tWNoise, vec2(nkFu * 0.21, nkFv * 0.07 + nkFt * 0.21)).a;
        float nkF2 = texture2D(tWNoise, vec2(nkFu * 0.57 + 0.5, nkFv * 0.13 + nkFt * 0.33)).a;
        float nkFs = nkF1 * 0.55 + nkF2 * 0.45;
        float nkFw = smoothstep(0.38, 0.78, nkFs);
        // tongues and gaps that stay where they are, as the falls drawn from marks have (waterfall.js)
        float nkFg = texture2D(tWNoise, vec2(nkFu * 0.11, 0.31)).a * 0.6 + texture2D(tWNoise, vec2(nkFu * 0.37, nkFv * 0.02 + nkFt * 0.05)).a * 0.4;
        float nkFo = smoothstep(0.28, 0.46, nkFg);
        totalEmissiveRadiance = totalEmissiveRadiance * (0.12 + 0.2 * nkFs) + vec3(0.85, 0.95, 1.0) * nkFw * (0.14 + 0.3 * nkFs * nkFs);
        diffuseColor.rgb *= 0.55;
        diffuseColor.a = mix(0.3, 0.9, nkFw) * (0.7 + 0.3 * smoothstep(0.2, 0.6, nkF2)) * mix(0.25, 1.0, nkFo);`);
  };
  mat.customProgramCacheKey = () => 'nk-waterfall-3';
}
