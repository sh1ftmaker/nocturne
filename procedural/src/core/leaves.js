// Leaves cut out of one painted picture (parkgen/leaves.py, tools/leaf_picture.py): the picture, its material and its shadow.
// Used by kit.js in the game and by the tracking site's viewer. A leaf vertex carries in aNkm what other materials use for
// contact shade, curvature, height and role: x = how deep it lies in the plant, y and w = its place in the picture. Its normal is
// the direction the plant is lit from at that point, not the card's: both sides of a card take the same light.
import * as THREE from 'three';

export const leafWind = { uniforms: {}, pars: '' };
export const leafTime = { value: 0 };                 // seconds; 0 = no wind
export const isLeaf = (name) => /^(leaves|bark)_/.test(name);       // what is cut or coloured by the picture: leaf cards and bark
let picture = null;

/** The picture with the mip levels it was painted with: in each the leaves cover as much as in the first, so they do not thin out
 *  with distance. Levels stand under each other, colour left and cover right, because a browser spoils colour under transparency. */
export function leafPicture(url) {
  return (picture ??= (async () => {
    const img = await createImageBitmap(await (await fetch(url)).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
    const size = img.width / 2, mips = [], c = document.createElement('canvas');
    for (let s = size, y = 0; y + s <= img.height; y += s, s >>= 1) {
      c.width = 2 * s; c.height = s;
      const g = c.getContext('2d', { willReadFrequently: true, colorSpace: 'srgb' });
      g.drawImage(img, 0, y, s, s, 0, 0, s, s); g.drawImage(img, size, y, s, s, s, 0, s, s);
      const a = g.getImageData(0, 0, 2 * s, s).data, data = new Uint8Array(s * s * 4);
      for (let j = 0, o = 0, i = 0; j < s; j++, i += s * 4) for (let k = 0; k < s; k++, o += 4, i += 4) { data[o] = a[i]; data[o + 1] = a[i + 1]; data[o + 2] = a[i + 2]; data[o + 3] = a[i + s * 4]; }
      mips.push({ data, width: s, height: s });
      if (s === 1) break;
    }
    img.close(); c.width = c.height = 0;
    const t = new THREE.DataTexture(mips[0].data, size, size);
    Object.assign(t, { name: 'leaves', mipmaps: mips, colorSpace: THREE.SRGBColorSpace, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false, anisotropy: 2, needsUpdate: true });
    return t;
  })());
}

const place = (shader) => {
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', '#include <common>\nattribute vec4 aNkm;\nvarying float vLeafOpen;')
    .replace('#include <uv_vertex>', 'vMapUv = aNkm.yw * 0.5 + 0.5;\nvLeafOpen = 1.0 - aNkm.x;');
};

const openness = (f) => f.replace('#include <common>', '#include <common>\nvarying float vLeafOpen;')
  .replace('#include <color_fragment>', 'diffuseColor.rgb *= 0.5 + 1.1 * vLeafOpen;');

export function leafMaterial(name, color, map) {
  const card = !/^bark_/.test(name);                  // bark fills its place in the picture: no holes, one side, no flutter
  const m = new THREE.MeshLambertMaterial(card ? { name, color, map, alphaTest: 0.5, side: THREE.DoubleSide } : { name, color, map });
  m.onBeforeCompile = function leafCompile(shader) {
    place(shader);
    if (!card) { shader.fragmentShader = openness(shader.fragmentShader); return; }
    Object.assign(shader.uniforms, leafWind.uniforms, { uLeafTime: leafTime });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nuniform float uLeafTime;\n' + leafWind.pars)
      .replace('#include <project_vertex>', `#include <project_vertex>
{
  vec4 leafP = vec4( transformed, 1.0 );
  #ifdef USE_BATCHING
    leafP = batchingMatrix * leafP;
  #endif
  leafP = modelMatrix * leafP;
  vec4 leafW = windAt( leafP.xyz );
  float leafK = dot( leafP.xyz, vec3( 1.9, 1.3, 1.6 ) );
  mvPosition.xyz += mat3( viewMatrix ) * ( vec3( sin( uLeafTime * 2.1 + leafK ), 0.7 * sin( uLeafTime * 3.3 + leafK * 1.7 ), cos( uLeafTime * 1.7 + leafK * 1.3 ) ) * ( 0.008 + 0.028 * leafW.z ) * vLeafOpen * vLeafOpen + vec3( leafW.x, - 0.3 * leafW.z, leafW.y ) * leafW.z * 0.1 * vLeafOpen * vLeafOpen );
  gl_Position = projectionMatrix * mvPosition;
}`);
    shader.fragmentShader = openness(shader.fragmentShader)
      .replace('void main() {', `void main() {
  if ( texture2D( map, vMapUv ).a < 0.5 ) discard;    // before any light is worked out
  vec3 leafPlane = cross( dFdx( vViewPosition ), dFdy( vViewPosition ) );
  float leafEdge = abs( dot( leafPlane, vViewPosition ) ) / max( 1e-9, length( leafPlane ) * length( vViewPosition ) );
  if ( leafEdge < 0.32 ) discard;                     // a card seen along its plane would be a streak`)
      .replace('#include <normal_fragment_begin>', 'float faceDirection = 1.0;\nvec3 normal = normalize( vNormal );\nvec3 nonPerturbedNormal = normal;');
  };
  return m;
}

/** What leaves look like to the moon: the same holes. */
export function leafShadow() {
  const m = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
  m.onBeforeCompile = place;
  return m;
}
