// NOCTURNE lighting engine.
//
// 1. Light grid. Every lantern, window, sign and LIGHT mark is a real point light. They are sorted into a flat
//    world-space grid (the park is flat, so one layer of 4 m cells is enough) that lives in two float textures:
//    a cell table (offset, count) and a per-cell list of lights, brightest first. Each lit fragment reads its
//    cell and shades only the lights listed there with the material's own BRDF (so wet stone gets real
//    highlights from every lamp). Hundreds of lights cost the same as the dozen nearest.
// 2. Bounce map. A blurred copy of the same lights, one texel per cell, adds soft coloured fill near lit
//    places and tints the fog in post.js.
// 3. Moon. One directional light whose shadow map covers the whole park and is drawn only when the static
//    scenery changes, so shadows cost one texture lookup per fragment and no extra geometry per frame.
// 4. Characters. Materials with defines.NK_CHARACTER get wrapped (plush) diffuse, a soft fill from the
//    viewer's side and a fuzzy edge, all in the light of the place (docs/light/CHARACTERS.md).
//
// The shader code is added to every built-in lit material when it is compiled (see installHook), after the
// material's own onBeforeCompile, so modules do not need to know about it.
import * as THREE from 'three';
import { each } from './slices.js';
import { isTouch } from './touch.js';
import { bakedLight, bakedUniforms, BAKED_PARS } from '../light/baked.js';
import { capsuleUniforms, CAPSULE_PARS, CAPSULE_BODY, createCapsuleShadows } from '../light/capsuleShadows.js';
import { buildGrid } from '../light/lampgrid.js';
import { pool } from './pool.js';

export const MOON_DIR = new THREE.Vector3(0.34, 0.46, -0.82).normalize();

// three space: x east, z south. Covers the park wall, the castle hill and a margin.
export const GRID = { x0: -272, z0: -292, cell: 4, w: 137, h: 137 };
const PER_CELL = 24;
const LIST_W = 512;
const DYNAMIC = 4;
// intensity 1 (a street lantern) in the units the shaders use
const UNIT = 62;
// the brightest lights of a cell get the full BRDF (highlights); the rest are diffuse only
const SPECULAR = 4;
// What a phone leaves out; a sum of: 1 = highlights of all but the brightest lamp of a cell, 2 = three of the four looks
// for a roof overhead. The rest is for measuring (core/bench.js): 4 = the distance dissolve (core/lod.js), 8 = reflections
// of the sky, 16 = the moon's shadow, 32 = the lamps. 64 = the moon's shadow from 4 looks at its map instead of 16 (an edge
// one texel wide). A material's define NK_CUT goes before it.
export const CUT = isTouch() ? 67 : 0;
const SOFT = /uv -= f \* texelSize;\s*shadow = \([\s\S]*?\) \* \( 1\.0 \/ 9\.0 \);/;
const FOUR = `uv -= f * texelSize;
			shadow = mix( mix( texture2DCompare( shadowMap, uv, shadowCoord.z ), texture2DCompare( shadowMap, uv + vec2( dx, 0.0 ), shadowCoord.z ), f.x ),
				mix( texture2DCompare( shadowMap, uv + vec2( 0.0, dy ), shadowCoord.z ), texture2DCompare( shadowMap, uv + texelSize, shadowCoord.z ), f.x ), f.y );`;

const uniforms = {
  ...bakedUniforms,
  ...capsuleUniforms,
  uNkCells: { value: null },
  uNkList: { value: null },
  uNkAmb: { value: null },
  // x0, z0, 1 / cell, most lights shaded per fragment
  uNkGrid: { value: new THREE.Vector4(GRID.x0, GRID.z0, 1 / GRID.cell, 12) },
  // rgb fill for characters (where the park is bright; it falls with the light), w strength of the fuzzy edge
  uNkChar: { value: new THREE.Vector4(1.15, 1.06, 1.02, 1) },
  // x bounce strength, y time, z strength of the lands' top fill and haze (rises a little with the camera)
  uNkParams: { value: new THREE.Vector4(1, 0, 1, 0) },
  uNkDynPos: { value: Array.from({ length: DYNAMIC }, () => new THREE.Vector4(0, -100, 0, 1)) },
  uNkDynCol: { value: Array.from({ length: DYNAMIC }, () => new THREE.Vector3()) },
  // light/atmosphere.js: per-land ambient (rgb, one texel per grid cell; a = how much of it comes from below)
  uNkLand: { value: null },
  // light/skyvis.js: height of the topmost solid surface, seen from above (uNkTone.w = how much shade it gives)
  uNkTop: { value: null },
  // light/index.js: rgb sky tint of the top fill on up-facing surfaces, w its strength (rises with the camera)
  uNkFill: { value: new THREE.Vector4(0, 0, 0, 0) },
  // x knee, y ceiling of light REFLECTED by a surface (emissive is left alone, so only emitters bloom);
  // z strength of the land ambient, w unused
  uNkTone: { value: new THREE.Vector4(1000, 2000, 0, 0) },
  // the afterglow low in the south-west (rgb x intensity): a directional fill that stops under roofs and decks
  uNkDusk: { value: new THREE.Vector3(0, 0, 0) },
  // light/index.js: floodlights on the skyline pieces north of the park wall (the castle and its crag).
  // uNkFlood rgb colour, w strength (0 = off); uNkFloodP x = z of the wall, y = height of the castle's foot,
  // z = its height, w = share that reaches the crag below
  uNkFlood: { value: new THREE.Vector4(1, 0.76, 0.48, 0) },
  uNkFloodP: { value: new THREE.Vector4(-174, 44, 50, 0.3) },
};

const PARS = /* glsl */`
#ifndef NK_CUT
#define NK_CUT ${CUT}
#endif
uniform sampler2D uNkCells;
uniform sampler2D uNkList;
uniform sampler2D uNkAmb;
uniform vec4 uNkGrid;
uniform vec4 uNkChar;
uniform vec4 uNkParams;
uniform sampler2D uNkLand;
uniform sampler2D uNkTop;
uniform vec4 uNkFill;
uniform vec4 uNkTone;
uniform vec3 uNkDusk;
uniform vec4 uNkFlood;
uniform vec4 uNkFloodP;
uniform vec4 uNkDynPos[ ${DYNAMIC} ];
uniform vec3 uNkDynCol[ ${DYNAMIC} ];
${BAKED_PARS}${CAPSULE_PARS}// windowed inverse square: physical near the lamp, exactly zero at its radius
float nkFalloff( float d2, float r2 ) {
  float w = d2 / r2;
  w = saturate( 1.0 - w * w );
  return w * w / ( d2 + 2.0 );
}
`;

const BODY = /* glsl */`
float nkSpecK = 1.0; vec3 nkSpecAdd = vec3( 0.0 );
#ifdef NK_CHARACTER
  // how bright it is where she stands, for what her metal and gems reflect (people/cloth.js)
  vec3 nkPlace = vec3( 1.0 );
  #ifndef NK_CLOTH
    // something she holds (holds/props.js): her light, without the plush
    const float nkClo = 0.0, nkMetal = 0.0, nkPileH = 0.5;
    const vec4 uNkClo = vec4( 0.0 );
    const vec4 uNkPile = vec4( 1.0 );
  #endif
#endif
#if defined( RE_Direct )
{
  mat3 nkR = transpose( mat3( viewMatrix ) );
  vec3 nkP = nkR * ( geometryPosition - viewMatrix[ 3 ].xyz );
  vec3 nkN = nkR * geometryNormal;
  vec3 nkV = nkR * geometryViewDir;
  vec3 nkCN = nkR * geometryClearcoatNormal;
  vec2 nkG = ( nkP.xz - uNkGrid.xy ) * uNkGrid.z;
  ivec2 nkC = ivec2( floor( nkG ) );
  IncidentLight nkL;
  nkL.visible = true;
  // light/atmosphere.js, three pictures side by side: the land's ambient (a = share from below), its top fill
  // (a = how much lamp light its floors lose), its haze on up-facing surfaces (albedo-free)
  vec2 nkLU = nkG / vec2( ${GRID.w}.0, ${GRID.h}.0 );
  nkLU.x = clamp( nkLU.x, 0.006, 0.994 ) / 3.0;
  vec4 nkLand = texture2D( uNkLand, nkLU );
  vec4 nkLTop = texture2D( uNkLand, nkLU + vec2( 1.0 / 3.0, 0.0 ) );
  float nkUp = smoothstep( 0.25, 0.9, nkN.y );
  // pale paving under a row of lamps must not saturate into a cream sheet: floors take less of each lamp
  float nkFloorK = 1.0 - nkLTop.a * smoothstep( 0.55, 0.95, nkN.y );
  // no sky under a deck, an arcade or an eave: a step out along the normal, is there a roof well above? (0..4)
  float nkOc = 0.0, nkRoof = -1000.0, nkBaked = 0.0, nkSky = 1.0; vec3 nkGI = vec3( 0.0 ), nkGDir = vec3( 0.0 );
  vec3 nkOwn = diffuseColor.rgb / ( max( diffuseColor.r, max( diffuseColor.g, diffuseColor.b ) ) + 0.001 ); float nkGreen = smoothstep( 0.1, 0.4, nkOwn.g - nkOwn.r );
  vec3 nkVP = ( nkP + nkN * uNkVol1.w * 1.3 - uNkVol0.xyz ) * uNkVol1.xyz;
  if ( uNkVol0.w > 0.5 && all( greaterThan( nkVP, vec3( 0.0 ) ) ) && all( lessThan( nkVP, vec3( 1.0 ) ) ) ) {
    // the baked volume knows what the height map below only guesses: the light off the walls, and the sky's share
    vec4 nkVa = nkVolA( nkVP ); nkGDir = nkVolB( nkVP ).xyz * 4.0157 - 2.0157;
    vec3 nkVE = min( nkVP, 1.0 - nkVP ) / ( uNkVol1.xyz * 4.0 ); nkBaked = smoothstep( 0.0, 1.0, min( nkVE.x, min( nkVE.y, nkVE.z ) ) ); // fades out over the last 4 m
    nkGI = nkUnlog( nkVa.rgb ) * uNkBake.y; nkSky = mix( 1.0, nkVa.a, nkBaked );
    nkOc = 4.0 * ( 1.0 - smoothstep( 0.05, 0.85, nkSky ) ) * uNkBake.w;
  } else if ( uNkTone.w > 0.0 ) {
    vec2 nkTU = ( nkP.xz + nkN.xz * 0.75 - uNkGrid.xy ) / vec2( ${GRID.w * GRID.cell}.0, ${GRID.h * GRID.cell}.0 );
    nkTU.y = 1.0 - nkTU.y;
    const vec2 nkTS = vec2( 0.55 / ${GRID.w * GRID.cell}.0, 0.55 / ${GRID.h * GRID.cell}.0 );
    nkRoof = texture2D( uNkTop, nkTU ).r;
    #if ( NK_CUT & 2 ) != 0
    nkOc = 4.0 * smoothstep( 0.7, 2.8, nkRoof - nkP.y );
    #else
    nkOc = smoothstep( 0.7, 2.8, texture2D( uNkTop, nkTU + nkTS ).r - nkP.y ) + smoothstep( 0.7, 2.8, texture2D( uNkTop, nkTU - nkTS ).r - nkP.y )
      + smoothstep( 0.7, 2.8, texture2D( uNkTop, nkTU + vec2( nkTS.x, - nkTS.y ) ).r - nkP.y ) + smoothstep( 0.7, 2.8, texture2D( uNkTop, nkTU + vec2( - nkTS.x, nkTS.y ) ).r - nkP.y );
    #endif
  }
  // lamps have no shadows, but a lamp that stands ABOVE the deck or roof a surface lies under does not reach it
  // (a ride's lights on its platform must not paint the rock beneath it)
  float nkUnder = nkBaked > 0.0 ? 1.0 : 1.0 - nkOc * 0.25 * 0.9, nkShade4 = nkBaked > 0.0 ? 1.0 : uNkTone.w;
  #define NK_SHADE( POS, COL ) { \\
    vec3 nkD = POS.xyz - nkP; \\
    float nkD2 = dot( nkD, nkD ); \\
    float nkR2 = POS.w * POS.w; \\
    if ( nkD2 < nkR2 ) { \\
      nkL.direction = nkD * inversesqrt( nkD2 ); \\
      nkL.color = COL * nkFalloff( nkD2, nkR2 ); \\
      NK_APPLY \\
    } }
  #ifdef NK_CHARACTER
    // plush: light wraps round the form, no hard terminator, no sparkle. Metal keeps some colour of its own,
    // since it has only a small room to reflect.
    material.diffuseColor = diffuseColor.rgb * ( 1.0 - 0.5 * nkMetal );
    vec3 nkAlbedo = material.diffuseColor * RECIPROCAL_PI;
    // all the light that comes by, and the part of it that comes through the pile towards the eye
    vec3 nkCame = vec3( 0.0 ), nkThrough = vec3( 0.0 );
    nkFloorK = 1.0 - nkLTop.a * 0.6; // (like the floor she stands on)
    #define NK_DIFFUSE { \
      reflectedLight.directDiffuse += saturate( ( dot( nkN, nkL.direction ) + 0.45 ) / 1.45 ) * nkL.color * nkAlbedo; \
      nkCame += nkL.color; \
      nkThrough += nkL.color * saturate( 0.4 - 0.6 * dot( nkV, nkL.direction ) ); }
    #if defined( NK_CLOTH ) && defined( USE_METALNESSMAP )
      #define NK_APPLY { NK_DIFFUSE \
        if ( nkClo < 0.9 ) reflectedLight.directSpecular += saturate( dot( nkN, nkL.direction ) ) * nkL.color * BRDF_GGX( nkL.direction, nkV, nkN, material ); }
    #else
      #define NK_APPLY NK_DIFFUSE
    #endif
  #else
    #define NK_DIFFUSE reflectedLight.directDiffuse += saturate( dot( nkN, nkL.direction ) ) * nkL.color * BRDF_Lambert( material.diffuseColor );
    #define NK_APPLY RE_Direct( nkL, nkP, nkN, nkV, nkCN, material, reflectedLight );
  #endif
  #ifdef STANDARD
    // a mirror-smooth puddle under a point light is a single white-hot pixel: keep highlights finite
    float nkRough = material.roughness;
    material.roughness = max( material.roughness, 0.16 );
  #endif
  #ifndef NK_CHARACTER
    vec3 nkDomVec = vec3( 0.0 );
  #endif
  #if ( NK_CUT & 32 ) == 0
  if ( nkC.x >= 0 && nkC.y >= 0 && nkC.x < ${GRID.w} && nkC.y < ${GRID.h} ) {
    vec4 nkCell = texelFetch( uNkCells, nkC, 0 );
    int nkFirst = int( nkCell.r );
    int nkCount = min( int( nkCell.g ), int( uNkGrid.w ) );
    for ( int i = 0; i < nkCount; i ++ ) {
      int e = ( nkFirst + i ) * 2;
      vec4 nkA = texelFetch( uNkList, ivec2( e & ${LIST_W - 1}, e >> ${Math.log2(LIST_W)} ), 0 );
      vec3 nkD = nkA.xyz - nkP;
      float nkD2 = dot( nkD, nkD );
      float nkR2 = nkA.w * nkA.w;
      #ifdef NK_CHARACTER
      if ( nkD2 < nkR2 ) {
      #else
      if ( nkD2 < nkR2 && dot( nkD, nkN ) > 0.0 ) { // turned away from it: no shadow to look up, nothing to add
      #endif
        vec4 nkB = texelFetch( uNkList, ivec2( ( e + 1 ) & ${LIST_W - 1}, e >> ${Math.log2(LIST_W)} ), 0 );
        nkL.direction = nkD * inversesqrt( nkD2 );
        nkL.color = nkB.rgb * ( nkFalloff( nkD2, nkR2 ) * nkFloorK * ( nkB.w > 0.5 ? nkLampSeen( nkA, nkB.w, nkP, nkN ) : nkA.y > nkRoof - 0.4 ? nkUnder : 1.0 ) );
        #ifndef NK_CHARACTER
          nkDomVec += nkL.direction * ( dot( nkL.color, vec3( 0.2126, 0.7152, 0.0722 ) ) * smoothstep( 0.05, 0.35, nkL.direction.y ) );
        #endif
        if ( i < ( ( NK_CUT & 1 ) != 0 ? ( nkBaked > 0.0 ? 4 : 1 ) : ${SPECULAR} ) ) { NK_APPLY } else { NK_DIFFUSE }
      }
    }
  }
  #endif
  for ( int i = 0; i < ${DYNAMIC}; i ++ ) {
    NK_SHADE( uNkDynPos[ i ], uNkDynCol[ i ] )
  }
  #ifdef STANDARD
    material.roughness = nkRough;
  #endif
  // the afterglow: shapes forms from the south-west, but not under a platform or inside an arcade
  nkL.direction = vec3( -0.6917, 0.3459, 0.6341 );
  nkL.color = uNkDusk * ( 1.0 - nkOc * 0.25 * step( 0.001, nkShade4 ) );
  NK_DIFFUSE
  // floodlights on the castle: two banks at its foot, south-east and south-west, aimed up the walls; warm on
  // the fronts, nothing on the sides and backs (those keep the moon), less on the crag under it
  if ( uNkFlood.w > 0.0 && nkP.z < uNkFloodP.x + 1.0 ) {
    float nkFy = nkP.y - uNkFloodP.y;
    float nkFk = uNkFlood.w * smoothstep( uNkFloodP.x + 1.0, uNkFloodP.x - 1.0, nkP.z )
      * mix( uNkFloodP.w * ( 0.35 + 0.65 * smoothstep( -40.0, 0.0, nkFy ) ), 1.0, smoothstep( -5.0, 1.5, nkFy ) )
      * mix( 1.0, 0.62, saturate( nkFy / uNkFloodP.z ) );
    nkL.color = uNkFlood.rgb * nkFk * 0.5;
    nkL.direction = vec3( 0.3511, -0.2107, 0.9123 );
    NK_APPLY
    nkL.direction = vec3( -0.3511, -0.2107, 0.9123 );
    NK_APPLY
  }
  #if defined( STANDARD ) && ! defined( NK_CHARACTER ) && ( NK_CUT & 1 ) == 0
  // the lamps whose light lies in the volume still glint: all of them together as one broad lamp from where most of it comes
  if ( nkBaked > 0.0 ) {
    float nkGL = length( nkGDir );
    if ( nkGL > 0.05 ) {
      nkRough = material.roughness; material.roughness = max( material.roughness, 0.3 );
      nkL.direction = nkGDir / nkGL;
      reflectedLight.directSpecular += saturate( dot( nkN, nkL.direction ) ) * nkGI * nkGL * nkBaked * mix( uNkBake.z, 1.0, smoothstep( 0.2, 1.0, nkRough ) ) * ( 1.0 - 0.8 * nkGreen ) * BRDF_GGX( nkL.direction, nkV, nkN, material );
      material.roughness = nkRough;
    }
  }
  #endif
  ${CAPSULE_BODY}
  #if defined( RE_IndirectDiffuse )
    // light bounced off the lit ground and walls nearby
    vec3 nkBounce = texture2D( uNkAmb, nkG / vec2( ${GRID.w}.0, ${GRID.h}.0 ) ).rgb * uNkParams.x;
    vec3 nkLHaze = texture2D( uNkLand, nkLU + vec2( 2.0 / 3.0, 0.0 ) ).rgb;
    nkBounce *= ( 0.75 - 0.25 * nkN.y ) * exp( - max( nkP.y, 0.0 ) * 0.07 ) * nkUnder;
    if ( nkBaked > 0.0 ) {
      nkBounce = mix( nkBounce, nkGI * mix( vec3( 1.0 ), nkOwn * 0.7, nkGreen ) * max( 1.0 + dot( nkGDir, nkN ), 0.0 ) * mix( 1.0, nkFloorK, 0.7 ), nkBaked );
      irradiance += nkBounce;
      #if defined( RE_IndirectSpecular ) && defined( STANDARD )
        // reflections: the one environment picture of the park counts as far as a place is open and lit; the rest of
        // what a surface mirrors is the light that stands in the air round it
        nkSpecK = clamp( 0.12 + 0.6 * smoothstep( 0.0, 0.5, nkSky ) + 0.3 * dot( nkGI, vec3( 0.3 ) ), 0.0, 1.1 );
        nkSpecAdd = nkGI * max( 1.0 + dot( nkGDir, reflect( - nkV, nkN ) ), 0.0 ) * 0.3183 * mix( uNkBake.z, 1.0, smoothstep( 0.2, 1.0, material.roughness ) ) * ( 1.0 - 0.8 * nkGreen ) * smoothstep( 0.05, 0.4, material.roughness );
      #endif
    } else irradiance += nkBounce;
    // the land's own ambient (light/atmosphere.js): gold in the hub, turquoise from below in the lagoon...
    irradiance = max( irradiance + nkLand.rgb * uNkTone.z * mix( 1.0, 1.0 - nkN.y, nkLand.a ), vec3( 0.0 ) );
    // top fill: roofs and floors between lamps must not go black from the air
    vec3 nkTopFill = ( uNkFill.rgb * 0.45 + max( nkLand.rgb, vec3( 0.0 ) ) * 1.1 ) * uNkFill.w * ( 0.3 + 0.7 * nkUp );
    // each land's own top fill (LANDS[...].top): what its roofs, decks and floors get from the sky, in its colour
    nkTopFill += nkLTop.rgb * nkUp * uNkParams.z;
    irradiance += nkTopFill;
    // ... whatever their colour: a tar roof has no albedo to light, so part of the fill is haze lying on it
    float nkOpen = 1.0 - nkOc * 0.25 * step( 0.001, nkShade4 );
    reflectedLight.indirectDiffuse += ( nkTopFill * 0.12 + nkLHaze * nkUp * uNkParams.z ) * nkOpen;
    // night floor: no face may fall to pure black. A small radiance in the colour of the land (its top fill and its
    // ambient), laid on whatever the albedo (a near-black wall or wet tar has none to light); each land sets its gain
    // (haze alpha). A little less on faces that look down and under roofs, never none
    vec3 nkNight = ( vec3( 0.008 ) + nkLTop.rgb * 0.2 + max( nkLand.rgb, vec3( 0.0 ) ) * 0.12 ) * texture2D( uNkLand, nkLU + vec2( 2.0 / 3.0, 0.0 ) ).a;
    reflectedLight.indirectDiffuse += nkNight * ( 0.8 + 0.2 * nkUp ) * ( 1.0 - nkOc * ( nkBaked > 0.0 ? 0.14 : 0.2 ) * step( 0.001, nkShade4 ) * ( 1.0 + nkBaked * 0.4 ) ) * uNkParams.z;
    irradiance = nkBaked > 0.0 ? nkBounce + ( irradiance - nkBounce ) * mix( 0.78, 1.0, nkGreen ) * ( 1.0 - nkOc * 0.25 * 0.92 ) : irradiance * ( 1.0 - nkOc * 0.25 * uNkTone.w );
    #ifndef NK_CHARACTER
      irradiance *= nkCapAO;
      reflectedLight.indirectDiffuse *= mix( 1.0, nkCapAO, 0.7 );
    #endif
    #ifdef NK_ROCK
    {
      // rock (light/emissive.js flags every rock_* material): the air at a cliff's foot, measured from the ground
      // 4 m out from the face, takes the colour of the place and of the lamps there; lips catch a warm rim
      vec2 nkRU = ( nkP.xz + normalize( nkN.xz + vec2( 1e-4 ) ) * 4.0 - uNkGrid.xy ) / vec2( ${GRID.w * GRID.cell}.0, ${GRID.h * GRID.cell}.0 );
      nkRU.y = 1.0 - nkRU.y;
      float nkGround = texture2D( uNkTop, nkRU ).r;
      float nkFoot = uNkTone.w > 0.0 ? exp( - max( nkP.y - nkGround, 0.0 ) / 3.5 ) * step( nkGround, nkP.y + 1.5 ) : 0.0;
      nkBounce = min( nkBounce * mix( 1.0, 0.22, nkBaked ), vec3( 0.4 ) ); // (measured for the old, faint bounce)
      vec3 nkAir = vec3( 0.07, 0.06, 0.12 ) + max( nkLand.rgb, vec3( 0.0 ) ) * 0.5 + nkBounce * 1.6;
      reflectedLight.indirectDiffuse += nkAir * ( 0.045 + 0.2 * nkFoot ) * uNkTone.z * nkUnder;
      float nkRim = pow( 1.0 - saturate( dot( nkN, nkV ) ), 3.0 ) * smoothstep( 0.05, 0.6, nkN.y );
      reflectedLight.indirectDiffuse += ( vec3( 0.30, 0.19, 0.10 ) + nkBounce ) * nkRim * 0.3 * uNkTone.z * nkUnder;
    }
    #endif
    #ifdef NK_CHARACTER
      // docs/light/CHARACTERS.md. Nothing here is a light of her own: each part scales with what reaches this spot, so
      // she is dark where the park is dark and takes its colour
      const vec3 nkLw = vec3( 0.2126, 0.7152, 0.0722 );
      float nkNV = saturate( dot( nkN, nkV ) );
      vec3 nkNear = nkBounce * 2.0 + nkCame * 0.07 + irradiance * 0.5;
      float nkNearL = dot( nkNear, nkLw ) + 1e-4;
      // less from below, less near the ground, less down between the tufts
      float nkShade = 0.58 + 0.42 * smoothstep( -0.9, 0.4, nkN.y );
      #ifdef NK_CLOTH
        nkShade *= mix( 1.0, 0.6 + 0.4 * smoothstep( 0.0, 0.55, vNkB.y * uNkUnit.x ), uNkUnit.y );
        nkShade = mix( nkShade, 1.0, 0.55 * uNkClo.w ) * ( 0.8 + 0.4 * nkPileH );
      #endif
      // coloured lamps keep a little off her own colours, and more off a face: green light, not a green witch
      vec3 nkGrey = nkAlbedo * ( dot( reflectedLight.directDiffuse, nkLw ) / max( dot( nkAlbedo, nkLw ), 1e-4 ) );
      reflectedLight.directDiffuse = mix( reflectedLight.directDiffuse, nkGrey, 0.12 + 0.26 * uNkClo.w );
      // ... and the light of lamps at arm's length rolls off, so that white cloth stays cloth
      reflectedLight.directDiffuse *= ( 0.55 + 0.45 * nkShade ) / ( 1.0 + 0.07 * dot( nkCame, nkLw ) );
      // the light that comes back off the one who looks at her, in the colour of the place; a face never goes without
      vec3 nkHue = mix( vec3( 1.0 ), nkNear / nkNearL, 0.4 );
      vec3 nkFill = uNkChar.rgb * nkHue * ( ( 0.07 + 0.5 * ( 1.0 - exp( - 1.6 * nkNearL ) ) ) * ( 0.3 + 0.7 * nkNV ) + 0.34 * uNkClo.w * ( 0.35 + 0.65 * ( 1.0 - exp( - 2.5 * nkNearL ) ) ) );
      irradiance = ( irradiance + nkFill ) * nkShade;
      // the pile catches what comes from behind and beside her: a soft edge in the colours of those lamps
      float nkEdge = pow( 1.0 - nkNV, 2.6 ) * uNkChar.w * uNkPile.z * mix( 0.25, uNkClo.z, nkClo ) * ( 0.35 + 1.3 * nkPileH );
      vec3 nkFur = mix( vec3( dot( nkAlbedo, nkLw ) ), nkAlbedo, 0.7 ) * 0.9 + 0.014;
      reflectedLight.directDiffuse += ( nkThrough * 0.5 + nkBounce * 1.5 + irradiance * 0.6 ) * nkEdge * nkFur * nkShade;
      nkPlace = min( nkCame * 0.10 + irradiance * 0.5, vec3( 1.4 ) );
    #endif
  #endif
  #undef NK_APPLY
  #undef NK_DIFFUSE
  #undef NK_SHADE
}
#endif
`;

// Shader code another system adds to every lit material along with the grid (web/src/water/glow.js: the glow
// of the water on the land). pars goes after the declarations, body after the grid code, uniforms are merged.
// Fill it in before the first frame is drawn.
export const extras = { pars: '', body: '', uniforms: {} };

// ------------------------------------------------------------------ shader hook
// Material.onBeforeCompile becomes an accessor: whatever a module assigns is kept and run first, then the
// grid code is added to anything that includes the lighting chunk.
let hooked = false;
function installHook() {
  if (hooked) return;
  hooked = true;
  const proto = THREE.Material.prototype;
  const USER = Symbol('nkUserCompile');
  const WRAP = Symbol('nkCompile');
  // one wrapper per material, bound to it, so code that chains `other.onBeforeCompile` keeps working
  const makeWrapper = (material) => function nkCompile(shader, renderer) {
    const user = material[USER];
    if (user) user.call(material, shader, renderer);
    const fs = shader.fragmentShader;
    if (typeof fs !== 'string' || !fs.includes('#include <lights_fragment_begin>') || fs.includes('uNkCells')) return;
    const cut = material.defines?.NK_CUT ?? CUT; // (measuring: three's own parts go out of the text)
    let lit = fs;
    if (renderer && renderer.capabilities.maxTextures <= 16) {
      const ownMaps = (material.map ? 1 : 0) + (material.normalMap ? 1 : 0) + (material.roughnessMap ? 1 : 0)
        + (material.metalnessMap ? 1 : 0) + (material.aoMap ? 1 : 0) + (material.emissiveMap ? 1 : 0);
      if ((material.isKitVariant || material.defines?.NK_CHARACTER || ownMaps >= 3) && !lit.includes('NK_NO_WATER_GLOW')) {
        lit = '#define NK_NO_WATER_GLOW\n' + lit;
      }
    }
    if (cut & 8) lit = lit.replace('#include <lights_fragment_maps>', '');
    if (cut & 16) lit = lit.replace('#include <lights_fragment_begin>', '#undef USE_SHADOWMAP\n#include <lights_fragment_begin>');
    if (cut & 64) lit = lit.replace('#include <shadowmap_pars_fragment>', () => THREE.ShaderChunk.shadowmap_pars_fragment.replace(SOFT, FOUR));
    shader.fragmentShader = lit
      .replace('#include <common>', `#include <common>\n${PARS}${extras.pars}`)
      .replace('#include <lights_fragment_begin>', `#include <lights_fragment_begin>\n${BODY}${extras.body}`)
      .replace('#include <lights_fragment_end>', `#if defined( RE_IndirectSpecular )\n\tradiance = radiance * nkSpecK + nkSpecAdd;\n#endif\n#include <lights_fragment_end>`)
      // nothing leaves a material brighter than the half-float target and the bloom can carry
      // Reflected light rolls off above a knee and never passes a ceiling; what a material EMITS is left as it
      // is. So marble under a lamp cannot blow out or bloom, and bulbs, windows and neon keep their HDR range.
      .replace('#include <opaque_fragment>', `#include <opaque_fragment>
	{
		vec3 nkE = min( totalEmissiveRadiance, gl_FragColor.rgb );
		vec3 nkS = max( gl_FragColor.rgb - nkE, vec3( 0.0 ) );
		float nkM = max( nkS.r, max( nkS.g, nkS.b ) );
		if ( nkM > uNkTone.x ) {
			float nkO = nkM - uNkTone.x, nkW = uNkTone.y - uNkTone.x;
			nkS *= ( uNkTone.x + nkO / ( 1.0 + nkO / nkW ) ) / nkM;
		}
		// what a material emits keeps its hue: above 1.4 it rolls off to 3.6 at most (a pumpkin, a lantern pane
		// or a window stays amber under the bloom instead of clipping to a white disc)
		float nkEM = max( nkE.r, max( nkE.g, nkE.b ) );
		if ( uNkTone.x < 100.0 && nkEM > 1.4 ) nkE *= ( 1.4 + ( nkEM - 1.4 ) / ( 1.0 + ( nkEM - 1.4 ) / 2.2 ) ) / nkEM;
		gl_FragColor.rgb = min( nkS + nkE, vec3( 48.0 ) );
	}`);
    Object.assign(shader.uniforms, uniforms, extras.uniforms);
  };
  Object.defineProperty(proto, 'onBeforeCompile', {
    configurable: true,
    get() { return this[WRAP] || (this[WRAP] = makeWrapper(this)); },
    set(fn) { this[USER] = typeof fn === 'function' ? fn : null; },
  });
  // the default key is the source of onBeforeCompile, which is now the same wrapper for everyone
  proto.customProgramCacheKey = function customProgramCacheKey() {
    const user = this[USER];
    return user ? user.toString() : '';
  };
}
installHook();

/**
 * Add a shader edit to a material that may already have an onBeforeCompile (modules/buildings.js, surfaces.js):
 * the edit runs after the existing one and before the light grid's. `key` must name the edit.
 */
export function chainCompile(material, key, edit) {
  const prev = Object.getOwnPropertySymbols(material).map((s) => (s.description === 'nkUserCompile' ? material[s] : null)).find(Boolean);
  const prevKey = Object.prototype.hasOwnProperty.call(material, 'customProgramCacheKey') ? material.customProgramCacheKey : null;
  material.onBeforeCompile = function nkChained(shader, renderer) {
    if (prev) prev.call(material, shader, renderer);
    edit(shader, renderer);
  };
  material.customProgramCacheKey = function nkChainedKey() { return `${prevKey ? prevKey.call(material) : (prev ? prev.toString() : '')}|${key}`; };
  material.needsUpdate = true;
  return material;
}


// ------------------------------------------------------------------ the system
const luma = (c) => c.r * 0.2126 + c.g * 0.7152 + c.b * 0.0722;

export function createLighting({ renderer, scene }) {
  const lights = [];
  let dirty = true;
  let listHeight = 0;
  let listData = null;
  const cellData = new Float32Array(GRID.w * GRID.h * 4);
  const cellTex = new THREE.DataTexture(cellData, GRID.w, GRID.h, THREE.RGBAFormat, THREE.FloatType);
  cellTex.minFilter = cellTex.magFilter = THREE.NearestFilter;
  uniforms.uNkCells.value = cellTex;
  const ambData = new Uint16Array(GRID.w * GRID.h * 4);
  const ambTex = new THREE.DataTexture(ambData, GRID.w, GRID.h, THREE.RGBAFormat, THREE.HalfFloatType);
  ambTex.minFilter = ambTex.magFilter = THREE.LinearFilter;
  ambTex.needsUpdate = true;
  uniforms.uNkAmb.value = ambTex;
  if (!uniforms.uNkLand.value) {
    const none = new THREE.DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1);
    none.needsUpdate = true;
    uniforms.uNkLand.value = none;
    uniforms.uNkTop.value = none;
  }

  // Sorting the lamps into cells is done by light/bake.worker.js (the same code on the page where there is none): the
  // park keeps drawing with the grid it has until the new one is back.
  const jobs = pool(new URL('../light/bake.worker.js', import.meta.url), { size: 1, fallback: (m) => { if (m.do !== 'grid') throw new Error('no worker'); return buildGrid(m.lamps, m.grid, m.per); } });
  const baked = bakedLight(renderer, jobs);
  for (const p of [baked.lamps, baked.volume]) p?.then((ok) => { if (ok) dirty = true; }); // sort again, now knowing what each lamp can reach
  let busy = false;
  async function rebuild() {
    dirty = false;
    if (busy || !lights.length) return;
    busy = true;
    const lamps = new Float32Array(lights.length * 8);
    lights.forEach((l, i) => lamps.set([l.x, l.y, l.z, l.radius, l.color.r * l.power, l.color.g * l.power, l.color.b * l.power, luma(l.color) * l.power], i * 8));
    try { take(await jobs.run({ do: 'grid', lamps, grid: GRID, per: PER_CELL, soft: baked.soft }, [lamps.buffer])); } catch (e) { console.warn('[lighting] grid', e); }
    busy = false;
  }
  function take(o) {
    cellData.set(o.cells); cellTex.needsUpdate = true;
    listData = o.list;
    if (o.listH > listHeight) {
      listHeight = Math.ceil(o.listH * 1.25);
      uniforms.uNkList.value?.dispose();
      const t = new THREE.DataTexture(new Float32Array(LIST_W * listHeight * 4), LIST_W, listHeight, THREE.RGBAFormat, THREE.FloatType);
      t.minFilter = t.magFilter = THREE.NearestFilter;
      uniforms.uNkList.value = t;
    }
    const t = uniforms.uNkList.value; t.image.data.set(o.list); t.needsUpdate = true;
    for (let k = 0; k < GRID.w * GRID.h; k++) {
      // soft ceiling so a cluster of lamps does not wash a wall out
      for (let c = 0; c < 3; c++) { const v = o.amb[k * 3 + c] * 0.032; ambData[k * 4 + c] = THREE.DataUtils.toHalfFloat(v / (1 + v * 0.9)); }
      ambData[k * 4 + 3] = THREE.DataUtils.toHalfFloat(1);
    }
    ambTex.needsUpdate = true;
    api.stats = o.stats;
  }

  // ---------------------------------------------------------------- sky and moon
  const hemi = new THREE.HemisphereLight(0x8d88e0, 0x4a2c50, 0.46);
  const moon = new THREE.DirectionalLight(0xb6b4ec, 1.0);
  moon.position.copy(MOON_DIR).multiplyScalar(320);
  moon.target.position.set(0, 0, 0);
  moon.castShadow = true;
  const sc = moon.shadow.camera;
  sc.left = -252; sc.right = 252; sc.top = 184; sc.bottom = -174; sc.near = 20; sc.far = 640;
  moon.shadow.mapSize.set(4096, 4096);
  moon.shadow.bias = -0.0004;
  moon.shadow.normalBias = 0.12;
  moon.shadow.radius = 1.6;
  moon.shadow.autoUpdate = false;
  // the last of the afterglow, low in the west: no shadow, it only shapes forms
  const dusk = new THREE.DirectionalLight(0xff8a78, 0.35);
  dusk.position.set(-60, 30, 55);
  // (drawn by the grid shader from uNkDusk, so that it can stop under roofs: not added to the scene)
  scene.add(hemi, moon, moon.target);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;

  // ---------------------------------------------------------------- static scenery scan
  const STATIC_ROOT = /^(zone_|buildings$|props$)/;
  const listeners = new Set();
  let scanTimer = 0, staticCount = -1, settle = 0, shadowsOn = true, scanning = null;
  function* scan() { // (over some frames: every object in the park)
    let count = 0;
    const visit = (o, isStatic) => {
      if (STATIC_ROOT.test(o.name)) isStatic = true;
      else if (o.name.startsWith('DYN__')) isStatic = false;
      if (o.isMesh) {
        const m = Array.isArray(o.material) ? o.material[0] : o.material;
        const solid = m && !m.isShaderMaterial && m.depthWrite !== false && (!m.transparent || m.alphaTest > 0)
          && m.blending === THREE.NormalBlending;
        const cast = isStatic && solid && !o.isSkinnedMesh && o.userData.nkCast !== false;
        o.castShadow = cast;
        o.receiveShadow = true;
        if (cast) count += 1 + (o.count || 0);
      }
      return isStatic;
    };
    yield* each(scene, false, visit, 600);
    if (count !== staticCount) { staticCount = count; settle = 0.6; }
  }

  const dyn = [];
  const capsuleShadows = createCapsuleShadows();
  const api = {
    uniforms, moon, hemi, dusk, GRID, stats: null,
    /** baked light (light/baked.js): promises that say whether it came */
    baked,
    /** 0-texture-unit analytic character capsule shadows (light/capsuleShadows.js) */
    capsuleShadows,
    /** Add a fixed light. pos in three space; intensity ~1 is a street lantern. Returns a handle. */
    add({ pos, color = '#ffc477', intensity = 1, radius = 14 }) {
      const l = {
        x: pos.x ?? pos[0], y: pos.y ?? pos[1], z: pos.z ?? pos[2],
        color: color.isColor ? color.clone() : new THREE.Color(color), power: intensity * UNIT, radius,
      };
      lights.push(l);
      dirty = true;
      return {
        light: l,
        set({ intensity, ...next }) { Object.assign(l, next); if (intensity !== undefined) l.power = intensity * UNIT; dirty = true; },
        remove() { const i = lights.indexOf(l); if (i >= 0) lights.splice(i, 1); dirty = true; },
      };
    },
    /** One of a few lights that may move or change every frame (no grid rebuild). */
    dynamic({ color = '#ffffff', intensity = 0, radius = 12 } = {}) {
      if (dyn.length >= DYNAMIC) return null;
      const i = dyn.length;
      const d = { position: new THREE.Vector3(0, -100, 0), color: new THREE.Color(color), intensity, radius };
      dyn.push(d);
      d.index = i;
      return d;
    },
    /** Where most lamp light at a point comes from, for a shadow on the ground: out.x, out.z the way to it, share 0..1
     *  how one-sided it is (0: all round, or none worth a shadow), rise its height over its distance. The lamps are
     *  the cell's brightest, as the shader has them. */
    from(x, y, z, out) {
      const i = Math.floor((x - GRID.x0) / GRID.cell), j = Math.floor((z - GRID.z0) / GRID.cell);
      if (i < 0 || j < 0 || i >= GRID.w || j >= GRID.h || !listData) return false;
      const k = (j * GRID.w + i) * 4, first = cellData[k], n = Math.min(8, cellData[k + 1]);
      let sx = 0, sy = 0, sz = 0, all = 0;
      for (let e = first; e < first + n; e++) {
        const o = e * 8, dx = listData[o] - x, dy = listData[o + 1] - y, dz = listData[o + 2] - z;
        const d2 = dx * dx + dy * dy + dz * dz, r2 = listData[o + 3] ** 2;
        if (d2 >= r2) continue;
        const win = 1 - (d2 / r2) ** 2;
        const v = (listData[o + 4] * 0.2126 + listData[o + 5] * 0.7152 + listData[o + 6] * 0.0722) * win * win / (d2 + 2), d = Math.sqrt(d2) + 1e-3;
        all += v; sx += (dx / d) * v; sy += (Math.max(0, dy) / d) * v; sz += (dz / d) * v;
      }
      const flat = Math.hypot(sx, sz);
      if (flat < 1e-4) return false;
      out.x = sx / flat; out.z = sz / flat;
      out.rise = sy / flat;
      // (against what comes from the sky and the walls)
      out.share = flat / (all + 0.7);
      return true;
    },
    /** The one lamp that throws somebody's shadow at a point on the ground: out.x, y, z its place, dark 0..1 how much light
     *  it takes away. Between two lamps of like strength it is a place between them, so a shadow swings and never jumps. */
    lampAt(x, y, z, out) {
      const i = Math.floor((x - GRID.x0) / GRID.cell), j = Math.floor((z - GRID.z0) / GRID.cell);
      if (i < 0 || j < 0 || i >= GRID.w || j >= GRID.h || !listData) return false;
      const k = (j * GRID.w + i) * 4, first = cellData[k], n = Math.min(8, cellData[k + 1]);
      let sx = 0, sy = 0, sz = 0, sw = 0, sv = 0, all = 0;
      for (let e = first; e < first + n; e++) {
        const o = e * 8, dx = listData[o] - x, dy = listData[o + 1] - y - 1, dz = listData[o + 2] - z;
        const d2 = dx * dx + dy * dy + dz * dz, r2 = listData[o + 3] ** 2;
        if (d2 >= r2) continue;
        const win = 1 - (d2 / r2) ** 2, high = Math.min(1, Math.max(0, (dy - 0.2) / 1.2)); // (one at chest height throws no shadow on the ground)
        const v = (listData[o + 4] * 0.2126 + listData[o + 5] * 0.7152 + listData[o + 6] * 0.0722) * win * win / (d2 + 2);
        all += v;
        const w = (v * high) ** 3;
        sx += listData[o] * w; sy += listData[o + 1] * w; sz += listData[o + 2] * w; sv += v * high * w; sw += w;
      }
      if (sw < 1e-9) return false;
      out.x = sx / sw; out.y = sy / sw; out.z = sz / sw;
      out.dark = Math.min(0.72, 1.25 * (sv / sw / (all + 0.5)) ** 0.7);
      return true;
    },
    get count() { return lights.length; },
    /** every fixed light: { x, y, z, color, power (intensity * unit), radius } (read only) */
    get all() { return lights; },
    unit: UNIT,
    /** Called when the fixed scenery has changed (models finished loading). */
    onStatic(fn) { listeners.add(fn); },
    refreshShadows() { moon.shadow.needsUpdate = true; renderer.shadowMap.needsUpdate = true; },
    setQuality({ perPixel = 12, shadowSize = 4096, shadows = true } = {}) {
      uniforms.uNkGrid.value.w = Math.min(PER_CELL, perPixel);
      shadowsOn = shadows;
      // The moon's shadow map is of the fixed scenery and is drawn with every land shown in full (some millions
      // of triangles in one frame, core/world.js vis.update): only when it is really another map. This is
      // called on every change of the render size too (modules/post.js build(), which the adaptive resolution
      // runs whenever a view gets heavier or lighter, so right after a teleport or a change of land).
      if (moon.shadow.mapSize.x !== shadowSize || !moon.shadow.map) {
        if (moon.shadow.mapSize.x !== shadowSize) {
          moon.shadow.mapSize.set(shadowSize, shadowSize);
          moon.shadow.map?.dispose();
          moon.shadow.map = null;
        }
        api.refreshShadows();
      }
    },
    setCount() {}, // the old pool's API; kept so stale callers do not throw
    update(dt, camera, t = 0) {
      uniforms.uNkParams.value.y = t;
      uniforms.uNkDusk.value.set(dusk.color.r, dusk.color.g, dusk.color.b).multiplyScalar(dusk.visible ? dusk.intensity : 0);
      if ((scanTimer -= dt) <= 0) { scanTimer = 0.5; scanning ||= scan(); }
      if (scanning?.next().done) scanning = null;
      if (settle > 0 && (settle -= dt) <= 0) {
        api.refreshShadows();
        listeners.forEach((fn) => { try { fn(); } catch (e) { console.warn('[lighting] listener failed', e); } });
      }
      if (dirty && !busy) rebuild();
      for (const d of dyn) {
        uniforms.uNkDynPos.value[d.index].set(d.position.x, d.position.y, d.position.z, d.radius);
        uniforms.uNkDynCol.value[d.index].set(d.color.r, d.color.g, d.color.b).multiplyScalar(d.intensity * UNIT);
      }
      capsuleShadows.update(typeof window !== 'undefined' ? window.__nk : null);
      void camera; void shadowsOn;
    },
  };
  return api;
}
