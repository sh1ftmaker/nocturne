// The one shader edit behind every library material (see docs/materials/RESEARCH.md for the reasons).
//
// A family is a compile-time define (NKM_FAMILY); everything else is uniforms, so all materials of a family
// share one program. Patterns are functions of WORLD position in real metres, projected on the plane of the
// face itself (from screen-space derivatives of the position), so nothing needs UVs and nothing can stretch:
//   floors and flat roofs        -> world xz
//   walls, slopes, pitched roofs -> u along the horizontal of the face, v up the face (courses stay level)
// Relief is bump mapping from the pattern's own height (no normal map), faded with the pixel footprint so
// distant paving converges to its mean colour instead of shimmering.
// Vertex attribute aNkm (signed bytes, so a mesh WITHOUT it reads as neutral):
//   x = 1 - ambient occlusion, y = curvature (-1 concave .. +1 convex edge), z = height in the object
//   (-1 foot .. +1 top), w = 1 - role / 4 (rock: 0 face, 1 top, 2 wet base, 3 moss).

export const FAMILY = {
  plain: 0, ashlar: 1, rubble: 2, brick: 3, plaster: 4, planks: 5, halftimber: 6, shingles: 7, rooftile: 8,
  slate: 9, metalroof: 10, cobble: 11, flagstone: 12, marble: 13, boardwalk: 14, velvet: 15, gilt: 16, iron: 17,
  paintmetal: 18, canvas: 19, rock: 20, foliage: 21, sand: 22, asphalt: 23, glass: 24,
};

const VERT_PARS = /* glsl */`
attribute vec4 aNkm;
varying vec4 vNkmC;
varying vec3 vNkmP;
varying vec3 vNkmN;
`;

const VERT = /* glsl */`
{
  vec4 nkmW = vec4( transformed, 1.0 );
  vec3 nkmN = objectNormal;
  #ifdef USE_INSTANCING
    nkmW = instanceMatrix * nkmW;
    nkmN = mat3( instanceMatrix ) * nkmN;
  #endif
  #ifdef NKM_LOCAL
    vNkmP = nkmW.xyz;
    vNkmN = normalize( nkmN );
  #else
    vNkmP = ( modelMatrix * nkmW ).xyz;
    vNkmN = normalize( mat3( modelMatrix ) * nkmN );
  #endif
  vNkmC = aNkm;
}
`;

const FRAG_PARS = /* glsl */`
varying vec4 vNkmC;
varying vec3 vNkmP;
varying vec3 vNkmN;
uniform sampler2D uNkmNoise;
#ifdef NKM_LAND
uniform mediump sampler2DArray uNkmLand;
#endif
uniform vec4 uNkmRect;   // park rect of the land map: x0, z0, 1 / w, 1 / h
uniform vec3 uNkmA;      // main colour (linear), or a multiplier of the land map's colour when uNkmQ.x >= 0
uniform vec3 uNkmB;      // second colour, as a ratio of the main one
uniform vec3 uNkmC2;     // joints / third colour, ratio
uniform vec3 uNkmD;      // moss / accent, ratio
uniform vec4 uNkmP;      // scale (m), wear, moss, wet
uniform vec4 uNkmQ;      // land map layer (-1 = none), self-lit share, roughness, metalness
uniform vec4 uNkmO;      // pattern centre x, z; pattern id; relief gain
uniform float uNkmBake;  // gain on the baked vertex data (AO, curvature, height): 0 = as if nothing was baked
uniform vec4 uNkmDbg;    // x: 1 = flat colour (cost A/B), y: relief gain, z: macro variation gain, w: 1 / mean of the brush overlay
uniform vec4 uNkmV;      // x: how much broad variation this family takes
uniform vec3 uNkmR1;     // colour of role 1, 2, 3 as multiples of the main colour (role = per-vertex, see aNkm.w)
uniform vec3 uNkmR2;
uniform vec3 uNkmR3;
#ifdef NKM_TEX
uniform sampler2D uNkmTexA;
uniform vec4 uNkmTex;    // 1 / tile_m, 1 / mean luminance, relief (m), strength
#endif
#ifdef NKM_PAINT
uniform sampler2D uNkmPaint;
#endif

float nkmH1( vec2 p ) {
  vec3 p3 = fract( vec3( p.xyx ) * 0.1031 );
  p3 += dot( p3, p3.yzx + 33.33 );
  return fract( ( p3.x + p3.y ) * p3.z );
}
vec2 nkmH2( vec2 p ) {
  vec3 p3 = fract( vec3( p.xyx ) * vec3( 0.1031, 0.1030, 0.0973 ) );
  p3 += dot( p3, p3.yzx + 33.33 );
  return fract( ( p3.xx + p3.yz ) * p3.zy );
}
// staggered courses. x: 0 in the joint .. 1 on the face, y: the block's own random, z: 0 at the arris .. 1 inside,
// w: position up the course (0 bottom .. 1 top). vary = how much the block length changes course to course.
vec4 nkmBlocks( vec2 uv, vec2 size, float jw, float px, float vary ) {
  vec2 q = uv / size;
  float row = floor( q.y );
  float r = nkmH1( vec2( row, 7.0 ) );
  float len = 1.0 + vary * ( r - 0.5 );
  q.x = q.x / len + r * 7.3 * step( 0.001, vary ) + 0.5 * mod( row, 2.0 );
  vec2 f = fract( q );
  vec2 d = min( f, 1.0 - f ) * size * vec2( len, 1.0 );
  float e = min( d.x, d.y );
  float aw = max( px, 0.0012 );
  return vec4( smoothstep( jw * 0.5 - aw, jw * 0.5 + aw, e ), nkmH1( vec2( floor( q.x ), row ) + 0.5 ),
    smoothstep( jw * 0.5, jw * 0.5 + 0.03 + aw, e ), f.y );
}
// jittered cells. x: distance to the nearest joint (cell units), y: the stone's own random, z: distance to its centre
vec3 nkmVoro( vec2 p, float jit ) {
  vec2 ip = floor( p ), fp = fract( p );
  float f1 = 9.0, f2 = 9.0;
  vec2 id = vec2( 0.0 );
  for ( int j = -1; j <= 1; j ++ ) {
    for ( int i = -1; i <= 1; i ++ ) {
      vec2 g = vec2( float( i ), float( j ) );
      vec2 o = 0.5 + jit * ( nkmH2( ip + g ) - 0.5 );
      float d = length( g + o - fp );
      if ( d < f1 ) { f2 = f1; f1 = d; id = ip + g; } else if ( d < f2 ) f2 = d;
    }
  }
  return vec3( f2 - f1, nkmH1( id + 3.7 ), f1 );
}
// boards across u. x: 0 in a gap .. 1 on the board, y: the board's own random, z: grain, w: 0 edge .. 0.5 middle
vec4 nkmBoards( vec2 uv, float w, float gap, float px ) {
  float q = uv.x / w;
  float id = floor( q ), f = fract( q );
  float r = nkmH1( vec2( id, 3.0 ) );
  float L = 2.2 + 2.2 * r;
  float qv = uv.y / L + r * 5.0;
  float fv = fract( qv );
  float e = min( min( f, 1.0 - f ) * w, min( fv, 1.0 - fv ) * L );
  float r2 = nkmH1( vec2( id, floor( qv ) ) );
  float aw = max( px, 0.0012 );
  float grain = texture2D( uNkmNoise, vec2( uv.x * ( 0.3 / w ) + r2 * 3.1, uv.y * 0.09 + r * 0.7 ) ).r;
  return vec4( smoothstep( gap * 0.5 - aw, gap * 0.5 + aw, e ), r2, grain, min( f, 1.0 - f ) );
}
`;

// One block per family. In: uv (m), px (pixel footprint, m), fade (0 near .. 1 far), A B C D colours, S W M,
// n1 (macro noise), n2 (meso noise), N (vertex normal), up (face normal y). Out: col, ht (relief, m), rough, metal, self.
const FAMILIES = /* glsl */`
#if NKM_FAMILY == 1 // ashlar
  float smoothA = step( 3.5, uNkmO.z );                    // "smooth": dressed stone, joints a hairline, no chips
  vec4 bl = nkmBlocks( uv, vec2( S, S * 0.5 ), 0.008 + W * 0.006 * ( 1.0 - smoothA ), px, 0.7 );
  bl.xyz = mix( bl.xyz, vec3( 0.93, 0.5, 0.9 ), fade );
  A = mix( vec3( dot( A, vec3( 0.3, 0.55, 0.15 ) ) ), A, 0.72 ); // stone, not brick: lamps add the warmth
  vec3 stone = A * ( 0.9 + 0.18 * bl.y * ( 1.0 - 0.6 * smoothA ) );
  stone = mix( stone, stone * B, step( 0.74, bl.y ) * 0.5 * ( 1.0 - smoothA ) );
  stone *= ( 0.95 + 0.1 * n2.r ) * ( 1.0 - 0.06 * ( 1.0 - bl.z ) * ( 1.0 - smoothA ) );
  col = mix( stone * mix( mix( vec3( 1.0 ), Cj, 0.5 ), vec3( 0.9 ), smoothA ), stone, bl.x );
  ht = ( bl.z * 0.8 + bl.x * 0.2 ) * ( 0.55 + 0.45 * bl.y ) * mix( 0.01, 0.003, smoothA );
  rough = mix( 0.95, rough + 0.12 * bl.y, bl.x );
#elif NKM_FAMILY == 2 && defined( NKM_TEXS ) // rubble, painted
  vec3 tx = texture2D( uNkmTexA, uv * uNkmTex.x * ( 0.32 / S ) ).rgb;
  float lum = mix( dot( tx, vec3( 0.3333 ) ) * uNkmTex.y, 1.0, fade );
  col = A * mix( vec3( 1.0 ), tx * uNkmTex.y, 1.0 - fade ) * ( 0.9 + 0.2 * n2.r );
  ht = lum * uNkmTex.z;
  rough = mix( 0.98, rough, smoothstep( 0.3, 0.8, lum ) );
#elif NKM_FAMILY == 2 // rubble
  vec3 v = nkmVoro( uv / S * vec2( 1.0, 1.3 ), 0.85 );
  float aw = px / S;
  float face = mix( smoothstep( 0.03 - aw, 0.15 + aw, v.x ), 0.8, fade );
  v.y = mix( v.y, 0.5, fade );
  vec3 stone = A * ( 0.7 + 0.55 * v.y ) * ( 0.9 + 0.2 * n2.r );
  stone = mix( stone, stone * B, step( 0.7, v.y ) );
  col = mix( A * Cj, stone, face );
  ht = face * ( 0.5 + 0.5 * v.y ) * ( 1.0 - 0.6 * v.z ) * 0.045;
  rough = mix( 0.98, rough, face );
#elif NKM_FAMILY == 3 // brick
  vec4 bl = nkmBlocks( uv, vec2( S, S * 0.34 ), 0.012, px, 0.0 );
  bl.xyz = mix( bl.xyz, vec3( 0.84, 0.5, 0.8 ), fade );
  vec3 brick = A * ( 0.72 + 0.5 * bl.y );
  brick = mix( brick, brick * B, step( 0.84, bl.y ) );
  brick *= 0.9 + 0.2 * n2.r;
  float soot = texture2D( uNkmNoise, vec2( uv.x * 0.31, uv.y * 0.045 ) ).g;
  brick *= 1.0 - ( 0.12 + 0.3 * W ) * smoothstep( 0.5, 0.8, soot );
  col = mix( brick * mix( vec3( 1.0 ), Cj, 0.55 ), brick, bl.x );
  ht = bl.z * ( 0.6 + 0.4 * bl.y ) * 0.005;
  rough = mix( 0.98, rough, bl.x );
#elif NKM_FAMILY == 4 // plaster
  float mott = n2.r * 0.6 + n2.g * 0.4;
  col = A * ( 0.9 + 0.18 * mott );
  float streak = texture2D( uNkmNoise, vec2( uv.x * 0.83, uv.y * 0.055 ) ).b;
  col *= 1.0 - ( 0.06 + 0.2 * W ) * smoothstep( 0.5, 0.85, streak );
  float crack = 1.0 - smoothstep( 0.0, 0.012 + px * 0.4, abs( texture2D( uNkmNoise, uv / 2.7 ).b - 0.5 ) );
  col *= 1.0 - 0.35 * crack * W * ( 1.0 - fade );
  ht = mott * 0.004 - crack * W * 0.004;
  float ph = clamp( vNkmC.b * uNkmBake, - 1.0, 1.0 );
  float fallen = smoothstep( 0.84, 0.86, n1.b * 0.4 + n2.a * 0.6 + W * 0.2 ) * step( 0.01, W ) * ( 1.0 - fade )
    * step( 0.004, abs( ph ) ) * ( 1.0 - smoothstep( - 0.85, - 0.6, ph ) );  // damp rises from the ground: nowhere else
  if ( fallen > 0.0 ) {
    vec4 bl = nkmBlocks( uv, vec2( 0.22, 0.075 ), 0.012, px, 0.0 );
    col = mix( col, mix( A * Cj, A * B * ( 0.75 + 0.5 * bl.y ), bl.x ), fallen );
    ht = mix( ht, bl.z * 0.008 - 0.012, fallen );
  }
#elif NKM_FAMILY == 5 || NKM_FAMILY == 14 // planks (wall boards), boardwalk (deck)
  #if NKM_FAMILY == 14
    vec4 bd = nkmBoards( uv, S, 0.014, px );
  #else
    vec4 bd = nkmBoards( uNkmO.z > 0.5 ? uv.yx : uv, S, 0.006, px );
  #endif
  bd.xyz = mix( bd.xyz, vec3( 0.93, 0.5, 0.5 ), fade );
  col = A * ( 0.72 + 0.46 * bd.y ) * ( 0.76 + 0.48 * bd.z );
  col = mix( col, col * B, step( 0.8, bd.y ) );
  #if NKM_FAMILY == 14
    col *= 1.0 + ( 0.1 + 0.3 * W ) * ( bd.w * 2.0 - 0.5 ); // worn pale down the middle of each plank
  #endif
  col = mix( A * Cj, col, bd.x );
  ht = bd.x * 0.012 + bd.z * 0.003;
  rough = mix( 1.0, rough + 0.15 * bd.z, bd.x );
#elif NKM_FAMILY == 6 // half-timber: plaster panels in a dark frame
  vec2 bay = vec2( S, S * 1.3 );
  vec2 q = uv / bay;
  vec2 id = floor( q ), f = fract( q );
  float r = nkmH1( id + 1.3 );
  float dg = r < 0.28 ? abs( f.x - f.y ) : ( r < 0.56 ? abs( f.x + f.y - 1.0 ) : 1.0 );
  float e = min( min( min( f.x, 1.0 - f.x ) * bay.x, min( f.y, 1.0 - f.y ) * bay.y ), dg * 0.7071 * bay.x );
  float aw = max( px, 0.0012 );
  float beam = 1.0 - smoothstep( 0.07 - aw, 0.07 + aw, e );
  float mott = n2.r * 0.6 + n2.g * 0.4;
  vec3 panel = A * ( 0.84 + 0.3 * mott );
  float streak = texture2D( uNkmNoise, vec2( uv.x * 0.83, uv.y * 0.055 ) ).b;
  panel *= 1.0 - ( 0.1 + 0.25 * W ) * smoothstep( 0.5, 0.85, streak );
  panel *= 0.82 + 0.18 * smoothstep( 0.07, 0.16, e ); // grime where the panel meets the frame
  float grain = texture2D( uNkmNoise, vec2( uv.x * 1.6 + r, uv.y * 0.2 ) ).r;
  vec3 timber = A * B * ( 0.7 + 0.6 * grain );
  col = mix( panel, timber, beam );
  ht = beam * 0.02 + mott * 0.003 * ( 1.0 - beam );
  rough = mix( rough, 0.8, beam );
#elif NKM_FAMILY == 7 || NKM_FAMILY == 9 // shingles (scalloped), slate (square)
  #if NKM_FAMILY == 7
    vec2 sz = vec2( S * 0.85, S );
  #else
    vec2 sz = vec2( S, S * 0.7 );
  #endif
  vec2 q = uv / sz;
  float row = floor( q.y );
  q.x += 0.5 * mod( row, 2.0 ) + nkmH1( vec2( row, 2.0 ) ) * 0.2;
  float fx = fract( q.x ) - 0.5, fy = fract( q.y );
  #if NKM_FAMILY == 7
    float lip = 0.34 * ( 1.0 - sqrt( max( 0.0, 1.0 - 4.0 * fx * fx ) ) );
    if ( fy < lip ) { row -= 1.0; fy += 1.0; q.x += 0.5; fx = fract( q.x ) - 0.5; }
    float gap = 1.0;
  #else
    float gap = smoothstep( 0.0, 0.012 + px, ( 0.5 - abs( fx ) ) * sz.x );
  #endif
  float id = mix( nkmH1( vec2( floor( q.x ), row ) ), 0.5, fade );
  // each course is brightest at its lower lip and falls into the shadow of the course above
  float shade = mix( ( 0.62 + 0.46 * smoothstep( 0.0, 1.1, 1.15 - fy ) ) * gap, 0.9, fade );
  vec3 base = A;
  if ( uNkmO.z > 0.5 ) base = mix( A, A * B, smoothstep( 0.5 - px, 0.5 + px, abs( fract( uv.x / ( S * 6.4 ) ) - 0.5 ) * 2.0 ) ); // stripes down the slope
  else base = mix( base, base * B, step( 0.8, id ) );
  col = base * shade * ( 0.8 + 0.4 * id ) * ( 0.92 + 0.16 * n2.r );
  ht = ( 1.0 - fy * 0.8 ) * 0.02 * gap;
  rough = rough + 0.15 * id;
#elif NKM_FAMILY == 8 // clay pan tiles
  vec2 sz = vec2( S, S * 1.35 );
  vec2 q = uv / sz;
  float cx = floor( q.x ), fx = fract( q.x );
  q.y += nkmH1( vec2( cx, 5.0 ) ) * 0.12;
  float row = floor( q.y ), fy = fract( q.y );
  float id = mix( nkmH1( vec2( cx, row ) ), 0.5, fade );
  float barrel = mix( sin( fx * 3.14159 ), 0.75, fade );
  float under = mix( 1.0 - 0.4 * smoothstep( 0.78, 1.0, fy ), 0.93, fade );
  vec3 tile = A * ( 0.86 + 0.24 * id );
  tile = mix( tile, tile * B, step( 0.9, id ) * 0.7 );  // sun-bleached odd tiles
  tile *= 1.0 - 0.22 * step( id, 0.07 );                // and a few burnt ones
  col = tile * ( 0.55 + 0.5 * barrel ) * under * ( 0.92 + 0.16 * n2.r );
  ht = barrel * 0.04 + ( 1.0 - fy ) * 0.012;
  rough = rough + 0.1 * id;
#elif NKM_FAMILY == 10 // seamed metal roof
  float q = uv.x / S;
  float f = fract( q );
  float aw = max( px, 0.0012 );
  float rib = uNkmO.z > 0.5 ? 0.05 : 0.018; // pattern 1 = broad gilt ribs
  float seam = ( 1.0 - smoothstep( rib - aw, rib + 0.012 + aw, min( f, 1.0 - f ) * S ) ) * ( 1.0 - fade * 0.6 );
  float streak = texture2D( uNkmNoise, vec2( uv.x * 0.77, uv.y * 0.05 ) ).g;
  float pan = nkmH1( vec2( floor( q ), 9.0 ) );
  col = A * ( 0.84 + 0.2 * streak + 0.1 * pan );
  col = mix( col, A * D, W * smoothstep( 0.55, 0.8, n2.b * 0.6 + streak * 0.4 ) ); // patina
  col = mix( col, A * B, seam );
  ht = seam * 0.03;
  rough = rough + 0.25 * streak;
#elif NKM_FAMILY == 11 || NKM_FAMILY == 12 || NKM_FAMILY == 23 // cobble, flagstone, asphalt
  if ( abs( up ) < 0.5 ) {
    // a steep face in a paving material is a kerb, a riser or a retaining wall: coursed stone in the same colour
    vec4 bl = nkmBlocks( uv, vec2( 0.52, 0.24 ), 0.014, px, 0.7 );
    bl.xyz = mix( bl.xyz, vec3( 0.9, 0.5, 0.9 ), fade );
    col = mix( A * Cj, A * ( 0.74 + 0.3 * bl.y ) * ( 0.9 + 0.2 * n2.r ), bl.x );
    ht = bl.z * ( 0.55 + 0.45 * bl.y ) * 0.016;
    rough = mix( 0.95, 0.8, bl.x );
  } else {
  #if NKM_FAMILY == 11 && defined( NKM_TEXS )
    vec3 tx = texture2D( uNkmTexA, uv * uNkmTex.x * ( 0.11 / S ) ).rgb;
    float lum = mix( dot( tx, vec3( 0.3333 ) ) * uNkmTex.y, 1.0, fade );
    float sid = nkmH1( floor( uv / ( S * 3.0 ) ) );
    col = A * mix( vec3( 1.0 ), tx * uNkmTex.y, 1.0 - fade ) * ( 0.9 + 0.2 * n2.r );
    col = mix( col, col * B, smoothstep( 0.55, 0.75, n2.b ) * 0.6 );
    ht = lum * uNkmTex.z;
    rough = 0.3 + smoothstep( 0.35, 0.9, lum ) * ( 0.3 + 0.3 * n2.g );
  #elif NKM_FAMILY == 11
    float Sc = min( S, 0.14 );                            // a sett is a hand wide, whatever the name asks for
    vec2 cuv = uv + vec2( 0.0, 0.012 * sin( uv.x * 0.9 ) ); // courses wander a little, as laid by hand
    vec4 bl = nkmBlocks( cuv, vec2( Sc * 1.45, Sc ), 0.016, px, 0.8 );
    float cfade = smoothstep( 0.4, 1.4, px / Sc );
    bl.xyz = mix( bl.xyz, vec3( 0.8, 0.5, 0.8 ), cfade );
    float clump = nkmH1( floor( uv / 1.1 + n2.rg * 2.0 ) );  // patches relaid in other stone: what is left at 30 m
    vec3 stone = A * ( 0.74 + 0.5 * bl.y ) * ( 0.84 + 0.2 * n2.r + 0.16 * clump );
    stone = mix( stone, stone * B, step( 0.72, bl.y ) );
    col = mix( A * Cj, stone, bl.x );
    ht = bl.z * ( 0.7 + 0.6 * bl.y ) * 0.009;
    rough = 0.34 + bl.x * ( 0.3 + 0.3 * n2.g ); // damp stone, not a mirror: mirrors come from puddles and WETGROUND
  #elif NKM_FAMILY == 12
    vec4 bl = nkmBlocks( uv, vec2( S * 1.35, S ), 0.01, px, 0.9 );
    float flagId = bl.y;
    bl.xyz = mix( bl.xyz, vec3( 0.96, 0.5, 0.95 ), fade );
    bl.y = mix( flagId, 0.5, smoothstep( 0.5, 1.6, px / S ) );  // joints go first; the flags keep their tones until a flag is a pixel
    float bay = nkmH1( floor( uv / ( S * 4.0 ) ) );             // and bays of flags differ, which reads from the air
    vec3 stone = A * ( 0.84 + 0.3 * bl.y ) * ( 0.9 + 0.2 * n2.r ) * ( 0.93 + 0.14 * bay );
    stone = mix( stone, stone * B, step( 0.76, bl.y ) );
    stone *= 1.0 - ( 0.08 + 0.2 * W ) * ( 1.0 - bl.z );
    col = mix( A * Cj, stone, bl.x );
    ht = bl.z * ( 0.6 + 0.4 * bl.y ) * 0.008 + n2.g * 0.002;
    rough = mix( 0.9, rough + 0.2 * n2.g, bl.x );
  #else
    vec4 g = texture2D( uNkmNoise, uv * 1.9 );
    float agg = mix( g.r, 0.5, fade );
    col = A * ( 0.8 + 0.34 * agg );
    col = mix( col, col * B, smoothstep( 0.6, 0.63, n1.b * 0.5 + n2.r * 0.5 ) * 0.6 );       // patches of newer tar
    float crack = 1.0 - smoothstep( 0.0, 0.01 + px * 0.4, abs( n2.b - 0.5 ) );
    col *= 1.0 - 0.45 * crack * ( 0.3 + W ) * ( 1.0 - fade );
    col = mix( col, A * 1.9, step( 0.93, g.b ) * 0.35 * ( 1.0 - fade ) );                 // pale grit
    ht = agg * 0.003 - crack * 0.004;
    rough = rough + 0.3 * g.g;
  #endif
  }
#elif NKM_FAMILY == 13 // marble slabs
  vec2 q = uv / S;
  vec2 id = floor( q ), f = fract( q );
  float e = min( min( f.x, 1.0 - f.x ), min( f.y, 1.0 - f.y ) ) * S;
  float alt = 0.0;
  if ( uNkmO.z > 2.5 ) {
    // border: a band one slab wide round every bay of five
    vec2 m5 = mod( id, 5.0 );
    alt = step( min( m5.x, m5.y ), 0.5 );
  } else if ( uNkmO.z > 1.5 ) {
    // radial: rings of wedges round the pattern centre
    vec2 d = vNkmP.xz - uNkmO.xy;
    float rr = length( d ) / ( S * 1.6 );
    float ring = floor( rr );
    float segs = max( 6.0, floor( ( ring + 0.5 ) * 6.2832 / 1.1 ) );
    float an = ( atan( d.y, d.x ) / 6.2832 + 0.5 ) * segs + ring * 0.5;
    alt = mod( ring + floor( an ), 2.0 );
    id = vec2( floor( an ), ring );
    float fr = fract( rr ), fa = fract( an );
    e = min( min( fr, 1.0 - fr ) * S * 1.6, min( fa, 1.0 - fa ) * ( ring + 0.5 ) * S * 1.6 * 6.2832 / segs );
  } else if ( uNkmO.z > 0.5 ) alt = mod( id.x + id.y, 2.0 );
  float aw = max( px, 0.001 );
  float joint = ( 1.0 - smoothstep( 0.003 - aw, 0.003 + aw, e ) ) * ( 1.0 - fade );
  float r = nkmH1( id + 0.7 );
  vec2 vp = uv * 0.8 + r * 17.0; // each slab is cut from its own block: the veins break at the joints
  vec4 mn = texture2D( uNkmNoise, vp / 2.3 );
  // open veins: lines along one direction per slab, bent a little, a few of them, fading in and out along
  // their length. (A contour of the noise closes into loops: crazed plaster.)
  float va = r * 6.2832;
  vec2 vd = vec2( cos( va ), sin( va ) );
  float along = dot( vp, vec2( - vd.y, vd.x ) );
  float across = dot( vp, vd ) * 0.55 + ( mn.r - 0.5 ) * 0.5;
  float vdist = abs( fract( across ) - 0.5 );
  float vw = 0.012 + px * 0.5;
  float vein = ( 1.0 - smoothstep( 0.0, vw, vdist ) ) * smoothstep( 0.5, 0.75, texture2D( uNkmNoise, vec2( along * 0.11, floor( across ) * 0.37 ) ).g )
    * ( 1.0 - fade * 0.7 ) * ( abs( up ) < 0.5 ? 0.45 : 0.8 ) * ( 1.0 - step( 3.5, uNkmO.z ) );
  joint *= 1.0 - step( 3.5, uNkmO.z );
  vec3 base = A * ( 0.9 + 0.14 * mn.b ) * ( 0.95 + 0.1 * r );
  base = mix( base, base * B, alt );
  col = mix( base, base * Cj, min( 1.0, vein ) ) * ( 1.0 - 0.45 * joint );
  ht = - joint * 0.002;
  rough = rough + 0.18 * vein + 0.5 * joint;
#elif NKM_FAMILY == 15 // velvet, carpet, plush
  col = A * ( 0.9 + 0.2 * n2.r ) * ( 0.96 + 0.08 * n2.g );
#elif NKM_FAMILY == 16 // gilt
  col = A * ( 0.92 + 0.14 * n2.r );
  col = mix( col, col * B, smoothstep( 0.6, 0.85, n2.b ) * ( 0.2 + 0.6 * W ) ); // tarnish in patches
  rough = rough + 0.12 * n2.g;
#elif NKM_FAMILY == 17 // wrought iron
  vec4 g = texture2D( uNkmNoise, uv * 2.3 );
  col = A * ( 0.8 + 0.4 * g.r );
  col = mix( col, A * B, W * smoothstep( 0.55, 0.8, n2.b * 0.6 + g.b * 0.4 ) ); // rust
  rough = rough + 0.3 * g.g;
  ht = g.a * 0.0025; // hammered
#elif NKM_FAMILY == 18 // painted metal
  float streak = texture2D( uNkmNoise, vec2( uv.x * 1.3, uv.y * 0.07 ) ).g;
  col = A * ( 0.9 + 0.2 * n2.r ) * ( 1.0 - ( 0.06 + 0.2 * W ) * smoothstep( 0.5, 0.85, streak ) );
  float chip = smoothstep( 0.84, 0.87, texture2D( uNkmNoise, uv * 7.3 ).b * 0.75 + max( ( vNkmC.g * uNkmBake ), 0.0 ) * 0.6 + W * 0.5 ) * step( 0.01, W ) * ( 1.0 - fade );
  col = mix( col, A * Cj, chip );
  rough = mix( rough + 0.2 * streak, 0.7, chip );
  ht = - chip * 0.001;
#elif NKM_FAMILY == 19 // canvas: stripes run down the slope
  float aw = max( px / S, 0.002 );
  float st = uNkmO.z > 0.5 ? 0.0 : smoothstep( 0.25 - aw, 0.25 + aw, abs( fract( uv.x / ( S * 2.0 ) ) - 0.5 ) );
  float weave = texture2D( uNkmNoise, uv * 5.0 ).r;
  col = mix( A * B, A, st ) * ( 0.88 + 0.2 * mix( weave, 0.5, fade ) ) * ( 0.94 + 0.12 * n2.g );

#elif NKM_FAMILY == 20 // rock
  float role = nkmRole;
  float rh = clamp( vNkmC.b * uNkmBake, - 1.0, 1.0 );      // baked height in the object: -1 foot .. 1 top, 0 = none
  float warp = ( n1.r - 0.5 ) * 2.6 + ( n2.g - 0.5 ) * 0.4;
  float ys = ( vNkmP.y + warp + dot( vNkmP.xz, vec2( 0.06, - 0.04 ) ) ) / S;
  // beds of S and of 2 S (0.75 and 1.5 m): pairs of courses are one massive bed half the time
  float pair = floor( ys * 0.5 );
  float merged = step( 0.5, nkmH1( vec2( pair, 5.0 ) ) );
  float band = mix( floor( ys ), pair * 2.0 + 0.5, merged );
  float fy = mix( fract( ys ), fract( ys * 0.5 ), merged );
  float bedH = S * ( 1.0 + merged );
  float br = nkmH1( vec2( band, 11.0 ) );
  // two filters. fine: cracks, chisel marks, the lip and the shadow line, gone when they are under 2 pixels.
  // broad: the tone of each bed, kept until a bed is a pixel, then a 3-bed tone (so a far cliff is banded, not noise).
  float fFine = smoothstep( 0.12, 0.45, px / bedH );
  float fBed = smoothstep( 0.45, 1.3, px / bedH );
  float undercut = mix( smoothstep( 0.0, 0.2, fy ), 0.8, fFine );
  float lipL = smoothstep( 0.72, 0.98, fy ) * ( 1.0 - fFine );
  float cx = uv.x / ( S * ( 1.4 + 2.2 * br ) ) + br * 9.0;
  float cf = fract( cx );
  float crack = mix( smoothstep( 0.0, 0.05, min( cf, 1.0 - cf ) ), 0.9, fFine );
  float blk = mix( nkmH1( vec2( floor( cx ), band ) ), 0.5, fFine );
  vec3 fc = nkmVoro( uv / ( S * 2.2 ) + n1.rg * 1.5, 0.9 );  // broken planes: each catches the light its own way
  float facet = mix( fc.y, 0.5, smoothstep( 0.2, 0.8, px / ( S * 2.2 ) ) );
  float chisel = mix( smoothstep( 0.0, 0.07, fc.x ), 0.9, fFine );
  float steep = 1.0 - smoothstep( 0.5, 0.85, N.y );
  float far3 = nkmH1( vec2( floor( ys / 3.0 ), 2.0 ) );
  float bedTone = mix( 0.62 + 0.42 * br, 0.72 + 0.28 * far3, fBed );
  float tone = ( bedTone + 0.2 * ( blk - 0.5 ) ) * ( 0.42 + 0.58 * undercut ) * ( 1.0 + 0.5 * lipL ) * ( 0.7 + 0.3 * crack );
  tone = mix( 1.0, tone, steep ) * ( 0.74 + 0.5 * facet ) * ( 0.82 + 0.18 * chisel );
  col = A * tone;
  col = mix( col, col * vec3( 1.16, 0.98, 0.84 ), step( 0.6, br ) * 0.7 * ( 1.0 - fBed ) ); // some beds are warmer
  col = mix( col, col * vec3( 0.86, 0.96, 1.14 ), step( br, 0.22 ) * 0.7 * ( 1.0 - fBed ) ); // and some cooler
  float topAmt = max( smoothstep( 0.55, 0.85, N.y ), step( 0.5, role ) * step( role, 1.5 ) );
  col = mix( col, A * B * ( 0.78 + 0.4 * n2.r ) * ( 0.8 + 0.4 * facet ) * ( 0.85 + 0.15 * chisel ), topAmt );
  float tide = ( 1.0 - smoothstep( - 0.96, - 0.62, rh + ( n2.b - 0.5 ) * 0.16 ) ) * step( 0.004, abs( rh ) );
  float wetBase = max( step( 1.5, role ) * step( role, 2.5 ), tide );
  col = mix( col, A * Cj * tone, wetBase );
  col *= 1.0 + 0.25 * smoothstep( 0.0, 1.0, rh ) * step( 0.004, abs( rh ) ); // lighter toward the crest
  float ledge = lipL * steep + topAmt;
  float mossAmt = max( step( 2.5, role ), M * smoothstep( 0.46, 0.66, n2.b * 0.6 + n1.g * 0.4 + N.y * 0.3 - 0.12 ) * ( 0.15 + 0.85 * min( 1.0, ledge ) ) );
  mossAmt = min( 1.0, mossAmt ) * ( 1.0 - tide );
  col = mix( col, A * D * ( 0.75 + 0.5 * n2.a ), mossAmt );
  ht = ( ( undercut * 0.6 + fy * 0.25 + crack * 0.15 ) * 0.1 * steep * ( 1.0 - wetBase * 0.5 ) + facet * 0.06 + chisel * 0.01 ) * ( 1.0 - fFine );
  rough = max( rough, mix( 0.88, 0.62, wetBase ) );       // rock never glitters; wet rock has a sheen, not sparks
  fade = max( fade, fFine );
#elif NKM_FAMILY == 21 // foliage
  float t = mix( texture2D( uNkmNoise, uv / ( S * 2.0 ) ).g * 0.6 + n2.r * 0.4, 0.5, fade );
  col = mix( A * 0.55, mix( A, A * B, smoothstep( 0.56, 0.8, t ) * 0.7 ), smoothstep( 0.28, 0.5, t ) );
  ht = t * 0.02;
#elif NKM_FAMILY == 22 // sand, gravel
  vec4 g = texture2D( uNkmNoise, uv * 2.6 );
  float ripple = sin( uv.y * 16.0 + n2.r * 7.0 + n1.g * 9.0 ) * 0.5 + 0.5;
  col = A * ( 0.86 + 0.12 * ripple + 0.1 * g.r );
  col = mix( col, A * Cj, step( 0.9, g.b ) * ( 1.0 - fade ) ); // pebbles
  ht = ripple * 0.006 + g.r * 0.002;
#elif NKM_FAMILY == 24 // dark glazing
  vec2 q = uv / S;
  vec2 f = fract( q );
  float e = min( min( f.x, 1.0 - f.x ), min( f.y, 1.0 - f.y ) ) * S;
  float mull = 1.0 - smoothstep( 0.012, 0.02 + px, e );
  col = mix( A * ( 0.85 + 0.3 * nkmH1( floor( q ) ) ), A * Cj, mull );
  rough = mix( rough, 0.6, mull );
  ht = mull * 0.004;
#else // plain
  col = A * ( 0.9 + 0.2 * n2.r );
#endif
`;

const FRAG_COLOR = /* glsl */`
// ---- nkm: the surface
vec3 N = normalize( vNkmN );
float nkmAO = 1.0 - clamp( ( vNkmC.r * uNkmBake ), 0.0, 1.0 );
// Per-vertex occlusion on big faces is a ramp over the whole wall (foot 0.7, eaves 0): linear, it only dims
// everything a little and nobody sees it. Cubed, the dark gathers in the last quarter next to the contact.
float nkmUpN = 0.0;
float nkmOccL = 1.0 - nkmAO; // nkbake.AO_RANGE = (0, 1): 1 = open, 0 = wall foot
float nkmOcc = nkmOccL * nkmOccL * ( 0.35 + 0.65 * nkmOccL );
vec3 nkmCol = uNkmA;
float nkmRough = uNkmQ.z, nkmMetal = uNkmQ.w, nkmHt = 0.0, nkmPool = 0.0, nkmFade = 0.0;
{
  vec3 A = uNkmA;
  #if !defined(NKM_LOCAL) && defined(NKM_LAND)
  if ( uNkmQ.x >= 0.0 ) A *= texture( uNkmLand, vec3( ( vNkmP.xz - uNkmRect.xy ) * uNkmRect.zw, uNkmQ.x ) ).rgb;
  #endif
  float nkmRole = floor( ( 1.0 - clamp( vNkmC.a, 0.0, 1.0 ) ) * 4.0 + 0.5 );
  #if NKM_FAMILY != 20
  if ( nkmRole > 0.5 ) A *= nkmRole < 1.5 ? uNkmR1 : ( nkmRole < 2.5 ? uNkmR2 : uNkmR3 );
  #endif
  vec3 col = A;
  float rough = uNkmQ.z, metal = uNkmQ.w, ht = 0.0;
  if ( uNkmDbg.x < 0.5 ) {
    vec3 B = uNkmB, Cj = uNkmC2, D = uNkmD;
    float S = uNkmP.x, W = uNkmP.y, M = uNkmP.z;
    // the plane of the face itself
    // taken from the VIEW position: its numbers are small near the camera, so the derivatives are exact. From the
    // world position, 150 m from the origin, they carried 1 % noise, which turned u by a metre per pixel (speckle
    // on drums and on every wall not square to the axes).
    vec3 nkmC3 = cross( dFdx( vViewPosition ), dFdy( vViewPosition ) );
    float nkmL = dot( nkmC3, nkmC3 );
    vec3 Ng = nkmL > 1e-24 ? inverseTransformDirection( nkmC3 * inversesqrt( nkmL ), viewMatrix ) : N;
    if ( dot( Ng, N ) < 0.0 ) Ng = - Ng;
    float up = Ng.y;
    nkmUpN = up;
    vec2 uv = vNkmP.xz;
    vec3 Tw = vec3( 1.0, 0.0, 0.0 ), Bw = vec3( 0.0, 0.0, 1.0 );
    if ( abs( up ) < 0.82 ) {
      vec2 t = normalize( vec2( - Ng.z, Ng.x ) );
      // no canonical sign here: any rule for one flips per pixel on the faces that sit on its boundary (speckled drums)
      Tw = vec3( t.x, 0.0, t.y );
      Bw = cross( Ng, Tw );
      if ( Bw.y < 0.0 ) Bw = - Bw;
      uv = vec2( dot( vNkmP.xz, t ), dot( vNkmP, Bw ) );
    }
    float px = max( length( dFdx( uv ) ), length( dFdy( uv ) ) );
    px = min( px, 4.0 );
    float fade = smoothstep( 0.4, 1.4, px / ( S * NKM_CELL ) );
    vec4 n1 = texture2D( uNkmNoise, vNkmP.xz / 29.0 + vNkmP.y * vec2( 0.021, 0.013 ) );
    vec4 n2 = texture2D( uNkmNoise, uv / 4.3 + 0.31 );
    ${'__FAMILIES__'}
    #if defined( NKM_TEX ) && ! defined( NKM_TEXS )
    {
      // a painted tile over the pattern: values only, the palette keeps the colour
      vec3 tx = texture2D( uNkmTexA, uv * uNkmTex.x ).rgb * uNkmTex.y;
      #if NKM_FAMILY == 20
        // a 4 m tile on a 30 m cliff: a second copy at another size and offset, traded by broad noise, hides the repeat
        vec3 tx2 = texture2D( uNkmTexA, uv * uNkmTex.x * 0.37 + vec2( 0.43, 0.17 ) ).rgb * uNkmTex.y;
        tx = mix( tx, tx2, smoothstep( 0.35, 0.65, n1.b ) );
      #endif
      col *= mix( vec3( 1.0 ), tx, uNkmTex.w * ( 1.0 - fade ) );
      // The tile is an 8-bit texture magnified by the sampler: its heights climb in steps of one level, and the bump
      // takes the slope per pixel, so within a metre of a wall every step became a speck (the "grain" of qa zfight).
      // One level of height over the pixel's footprint is a slope: full relief below 0.01, none above 0.06.
      float nkmQ = uNkmTex.z * uNkmTex.y * 0.004;
      float nkmTexRelief = smoothstep( nkmQ / 0.06, nkmQ / 0.01, px );
      ht += dot( tx, vec3( 0.3333 ) ) * uNkmTex.z * uNkmTex.w * ( 1.0 - fade ) * nkmTexRelief;
    }
    #endif
    // what no two stones, houses or metres share: broad brush variation and a warm / cool drift, in world space
    float nkmMacro = uNkmDbg.z * uNkmV.x;
    #ifdef NKM_PAINT
      vec3 pt = texture2D( uNkmPaint, uv / 6.0 ).rgb * uNkmDbg.w;
      col *= mix( vec3( 1.0 ), pt, 0.2 * nkmMacro );
    #endif
    col *= 1.0 + ( n1.g - 0.5 ) * 0.16 * nkmMacro;
    col *= mix( vec3( 1.0 ), mix( vec3( 1.07, 1.0, 0.92 ), vec3( 0.94, 1.0, 1.08 ), n1.a ), nkmMacro );
    // baked vertex data when the mesh has it (neutral when it has not)
    float curv = clamp( ( vNkmC.g * uNkmBake ), - 1.0, 1.0 ), hgt = clamp( ( vNkmC.b * uNkmBake ), - 1.0, 1.0 );
    float edge = max( curv, 0.0 ), crev = max( - curv, 0.0 );
    col = mix( col, col * 1.3 + 0.02, edge * ( 0.25 + 0.6 * W ) );
    col *= ( 1.0 - 0.3 * crev ) * ( 1.0 + 0.2 * hgt );
    #if NKM_FAMILY >= 1 && NKM_FAMILY <= 6
    {
      // walls: grime and damp in the lowest part of the object, ragged along its top edge (only where a bake gave a height)
      float foot = ( 1.0 - smoothstep( - 0.98, - 0.5, hgt + ( n2.b - 0.5 ) * 0.3 ) ) * step( 0.004, abs( hgt ) );
      col *= mix( vec3( 1.0 ), vec3( 0.5, 0.45, 0.6 ), foot * 0.75 );
      rough = mix( rough, 0.95, foot * 0.5 );
    }
    #endif
    #if NKM_FAMILY != 20 && NKM_FAMILY != 21
    if ( M > 0.0 ) {
      float mossAmt = M * smoothstep( 0.55, 0.74, n2.b * 0.6 + n1.r * 0.4 + max( N.y, 0.0 ) * 0.25 + crev * 0.5 - hgt * 0.12 + M * 0.2 );
      col = mix( col, vec3( 0.045, 0.085, 0.03 ) * ( 0.7 + 0.6 * n2.a ), mossAmt );
      rough = mix( rough, 0.95, mossAmt );
    }
    #endif
    // puddles and damp (the same noise and thresholds modules/post.js mirrors with)
    if ( uNkmP.w > 0.0 ) {
      float nkUp = smoothstep( 0.7, 0.95, N.y );
      float pa = texture2D( uNkmNoise, vNkmP.xz / 37.0 ).r;
      float pb = texture2D( uNkmNoise, vNkmP.xz / 9.0 + 0.37 ).g;
      nkmPool = smoothstep( 0.52, 0.64, pa * 0.65 + pb * 0.35 ) * nkUp * uNkmP.w;
      rough = mix( rough, 0.035, nkmPool );
      col *= mix( 1.0, 0.55, nkmPool );
    }
    nkmFade = fade;
  }
  #if NKM_FAMILY >= 7 && NKM_FAMILY <= 10
    col = mix( vec3( dot( col, vec3( 0.3, 0.55, 0.15 ) ) ), col, 0.66 ) * 0.8;
  #endif
  // contact shade from the bake: deep at wall feet, under eaves and decks and inside arcades, and toward the
  // night's shadow colour, not grey. The curve makes a half-occluded vertex already read.
  col *= mix( vec3( 1.0 ), vec3( 0.13, 0.11, 0.26 ), nkmOcc * 0.92 );
  nkmCol = col; nkmRough = clamp( rough, 0.03, 1.0 ); nkmMetal = metal; nkmHt = ht;
}
diffuseColor.rgb = nkmCol;
`;

const FRAG_NORMAL = /* glsl */`
// ---- nkm: relief from the pattern's own height
{
  float nkmGain = uNkmO.w * uNkmDbg.y * ( 1.0 - nkmFade ) * ( 1.0 - 0.92 * nkmPool ) * smoothstep( 0.08, 0.4, abs( dot( normal, normalize( vViewPosition ) ) ) );
  if ( nkmGain > 0.0 ) {
    vec3 nkmSx = dFdx( - vViewPosition ), nkmSy = dFdy( - vViewPosition );
    vec2 nkmDH = vec2( dFdx( nkmHt ), dFdy( nkmHt ) ) * nkmGain;
    vec3 nkmR1 = cross( nkmSy, normal ), nkmR2 = cross( normal, nkmSx );
    float nkmDet = dot( nkmSx, nkmR1 );
    vec3 nkmG = sign( nkmDet ) * ( nkmDH.x * nkmR1 + nkmDH.y * nkmR2 );
    vec3 nkmNn = abs( nkmDet ) * normal - nkmG;
    float nkmLn = dot( nkmNn, nkmNn );
    if ( nkmLn > 1e-24 ) {
      // Seen from a hand's breadth the height steps of the tile and the chips have slopes of several hundred per cent
      // from pixel to pixel: single pixels of a wholly different normal (the grain). A tilt past 20 degrees is such a
      // step, not stone: the further past, the more of the unperturbed face is kept.
      vec3 nkmNu = nkmNn * inversesqrt( nkmLn );
      normal = normalize( mix( normal, nkmNu, smoothstep( 0.93, 0.985, dot( nkmNu, normal ) ) ) );
    }
  }
}
#if NKM_FAMILY == 15
  // velvet: the nap catches light at grazing angles
  diffuseColor.rgb *= 1.0 + 0.9 * pow( 1.0 - abs( dot( normal, normalize( vViewPosition ) ) ), 2.0 );
#endif
`;

const FRAG_EMISSIVE = /* glsl */`
// ---- nkm: a share of its own colour, so hue survives where no lamp reaches (roofs from the air)
totalEmissiveRadiance += diffuseColor.rgb * uNkmQ.y * ( 0.55 + 0.45 * smoothstep( - 0.2, 0.7, vNkmN.y ) );
#if NKM_FAMILY == 16
{
  // gold needs something to reflect, and the night has no environment map worth the name: a made-up one. Lamp
  // glow from the horizon and below, violet sky above, and a hot band where the two meet. Fresnel-weighted.
  vec3 nkmV = normalize( vViewPosition );
  vec3 nkmRf = inverseTransformDirection( reflect( - nkmV, normal ), viewMatrix );
  float nkmNV = clamp( dot( normal, nkmV ), 0.0, 1.0 );
  vec3 nkmEnv = mix( vec3( 1.0, 0.62, 0.26 ), vec3( 0.3, 0.26, 0.6 ), smoothstep( - 0.15, 0.55, nkmRf.y ) );
  nkmEnv += vec3( 1.0, 0.86, 0.6 ) * exp( - 26.0 * ( nkmRf.y - 0.06 ) * ( nkmRf.y - 0.06 ) ) * 1.4;
  nkmEnv *= 0.55 + 0.45 * sin( nkmRf.x * 5.0 + nkmRf.z * 3.0 ) * sin( nkmRf.z * 4.0 - nkmRf.x * 2.0 ); // lamps here and there, not a sheet
  vec3 nkmF = uNkmA + ( vec3( 1.0 ) - uNkmA ) * pow( 1.0 - nkmNV, 5.0 );
  totalEmissiveRadiance += nkmF * nkmEnv * 0.34 * ( 1.0 - 0.6 * nkmOcc );
}
#endif
#if NKM_FAMILY == 24
  totalEmissiveRadiance += uNkmA * uNkmD * 0.35 * pow( 1.0 - abs( dot( normal, normalize( vViewPosition ) ) ), 3.0 );
#endif
`;

// smallest repeating feature of each family as a multiple of its scale: beyond it the pattern fades to its mean
const CELL = { 0: 4, 1: 0.5, 2: 1, 3: 0.34, 4: 2, 5: 1, 6: 0.2, 7: 0.85, 8: 1, 9: 0.7, 10: 0.3, 11: 1, 12: 1, 13: 2, 14: 1, 15: 3, 16: 4, 17: 3, 18: 3, 19: 1, 20: 0.6, 21: 2, 22: 0.6, 23: 2, 24: 0.3 };

/** Adds the library's code to a MeshStandardMaterial shader. `uniforms` are the material's own plus the shared ones. */
export function inject(shader, uniforms, family, flags = {}) {
  const defs = `#define NKM_FAMILY ${family}\n${flags.local ? '#define NKM_LOCAL\n' : ''}${flags.tex ? '#define NKM_TEX\n' : ''}${flags.texs ? '#define NKM_TEXS\n' : ''}${flags.paint ? '#define NKM_PAINT\n' : ''}${flags.broken ? 'this is ?mat=break: a deliberate compile error\n' : ''}`;
  Object.assign(shader.uniforms, uniforms);
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', `#include <common>\n${defs}${VERT_PARS}`)
    .replace('#include <fog_vertex>', `#include <fog_vertex>\n${VERT}`);
  shader.fragmentShader = shader.fragmentShader
    .replace('#include <common>', `#include <common>\n${defs}#define NKM_CELL ${CELL[family].toFixed(2)}\n${FRAG_PARS}`)
    .replace('#include <color_fragment>', FRAG_COLOR.replace('__FAMILIES__', FAMILIES))
    .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = nkmRough;')
    .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = nkmMetal;')
    .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${FRAG_NORMAL}`)
    .replace('#include <aomap_fragment>', '#include <aomap_fragment>\n\treflectedLight.indirectDiffuse *= 1.0 - 0.6 * nkmOcc * ( 1.0 - 0.7 * max( nkmUpN, 0.0 ) );\n\treflectedLight.indirectSpecular *= 1.0 - 0.8 * nkmOcc;')
    .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n${FRAG_EMISSIVE}`);
}
