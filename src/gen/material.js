// One material for every generated thing: what a pixel is made of comes from the vertex's surface id (gen/geo.js M).
// So a house of plaster, oak, slate, glass, iron and flowers is ONE draw call, and the downloaded texture sets of the
// models it replaces are not needed. Patterns are in metres on the surface's own uv. Windows are rooms: the view ray
// is followed into a box behind the glass (interior mapping), lit by its own lamp, with curtains in front.
import * as THREE from 'three';
import { lod } from '../core/lod.js';

export const MAX_HOUSES = 24;
/** where each house stands (its middle), for the change of detail: shared by both levels */
export const houseUniforms = { uGenHouse: { value: Array.from({ length: MAX_HOUSES }, () => new THREE.Vector4(0, -999, 0, 0)) }, uGenTime: { value: 0 } };

const VERT_PARS = /* glsl */`
attribute vec4 aMat; attribute vec2 aUv; attribute vec4 aCol;
uniform vec4 uGenHouse[ ${MAX_HOUSES} ]; uniform vec4 uNkLod;
varying vec2 vGuv; varying vec4 vGcol; varying vec4 vGmat; varying vec3 vGpos; varying vec3 vGnrm; varying float vGlod;
`;
const FRAG_PARS = /* glsl */`
varying vec2 vGuv; varying vec4 vGcol; varying vec4 vGmat; varying vec3 vGpos; varying vec3 vGnrm; varying float vGlod;
uniform sampler2D uNkmNoise; uniform vec4 uNkLod;
float gH1( vec2 p ) { vec3 q = fract( vec3( p.xyx ) * 0.1031 ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.x + q.y ) * q.z ); }
vec2 gH2( vec2 p ) { vec3 q = fract( vec3( p.xyx ) * vec3( 0.1031, 0.1030, 0.0973 ) ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.xx + q.yz ) * q.zy ); }
// staggered courses: x face (0 joint), y the stone's random, z rounded face
vec3 gBlocks( vec2 uv, vec2 size, float jw, float px, float vary ) {
  vec2 q = uv / size; float row = floor( q.y ), r = gH1( vec2( row, 7.0 ) ), ln = 1.0 + vary * ( r - 0.5 );
  q.x = q.x / ln + r * 7.3 * step( 0.001, vary ) + 0.5 * mod( row, 2.0 );
  vec2 f = fract( q ), d = min( f, 1.0 - f ) * size * vec2( ln, 1.0 ); float e = min( d.x, d.y ), aw = max( px, 0.0012 );
  return vec3( smoothstep( jw * 0.5 - aw, jw * 0.5 + aw, e ), gH1( vec2( floor( q.x ), row ) + 0.5 ), smoothstep( jw * 0.5, jw * 0.5 + 0.02 + aw, e ) );
}
vec3 gVoro( vec2 p ) {
  vec2 ip = floor( p ), fp = fract( p ), id = vec2( 0.0 ); float f1 = 9.0, f2 = 9.0;
  for ( int j = -1; j <= 1; j ++ ) for ( int i = -1; i <= 1; i ++ ) { vec2 g = vec2( float( i ), float( j ) ), o = 0.5 + 0.82 * ( gH2( ip + g ) - 0.5 ); float d = length( g + o - fp ); if ( d < f1 ) { f2 = f1; f1 = d; id = ip + g; } else if ( d < f2 ) f2 = d; }
  return vec3( f2 - f1, gH1( id + 3.7 ), f1 );
}
// the room behind a pane. p: point on the glass from its middle (m), d: view ray (x right, y up, z into the room)
vec3 gRoom( vec2 p, vec3 d, vec2 hs, float seed, float style, float px ) {
  bool shop = mod( floor( style / 16.0 ), 2.0 ) > 0.5, dark = mod( floor( style / 2.0 ), 2.0 ) > 0.5, red = mod( floor( style / 8.0 ), 2.0 ) > 0.5;
  float s1 = fract( seed * 7.31 ), s2 = fract( seed * 13.7 ), s3 = fract( seed * 29.3 );
  d.z = max( d.z, 0.06 ); d.xy += 1e-5;
  float depth = shop ? 2.0 : 2.6 + s1 * 1.6, lo = shop ? - hs.y - 0.1 : - hs.y - 0.8, hi = hs.y + ( shop ? 0.25 : 0.5 ), hw = shop ? hs.x + 0.15 : max( hs.x + 0.5, 1.5 ), cx = shop ? 0.0 : ( s2 - 0.5 ) * 1.2;
  vec3 a = ( vec3( cx - hw, lo, 0.0 ) - vec3( p, 0.0 ) ) / d, b = ( vec3( cx + hw, hi, depth ) - vec3( p, 0.0 ) ) / d;
  vec3 m = max( a, b ); float t = min( m.x, min( m.y, b.z ) ); vec3 h = vec3( p, 0.0 ) + d * t, n, col;
  vec3 paper = mix( mix( vec3( 0.62, 0.34, 0.16 ), vec3( 0.42, 0.44, 0.24 ), step( 0.5, s3 ) ), vec3( 0.5, 0.2, 0.16 ), step( 0.8, s3 ) );
  if ( t == b.z ) { n = vec3( 0.0, 0.0, -1.0 );
    if ( shop ) { // shelves of wares
      vec2 q = h.xy / vec2( 0.2, 0.42 ); vec2 id = floor( q ), f = fract( q ); float r = gH1( id + seed * 91.0 ), tall = 0.35 + 0.45 * fract( r * 7.0 ), wd = 0.26 + 0.2 * fract( r * 3.0 );
      vec3 ware = 0.25 + 0.6 * vec3( fract( r * 5.1 ), fract( r * 8.7 ), fract( r * 12.9 ) ); ware *= ware * 1.5; ware = mix( ware, ware * vec3( 1.0, 0.7, 0.4 ), 0.5 );
      float on = step( abs( f.x - 0.5 ), wd * ( f.y > tall - 0.12 ? 0.5 : 1.0 ) ) * step( 0.09, f.y ) * step( f.y, tall ) * step( 0.12, r ); float round_ = 1.0 - 0.7 * pow( abs( f.x - 0.5 ) / wd, 2.0 );
      col = mix( vec3( 0.3, 0.17, 0.09 ) * ( 0.55 + 0.45 * smoothstep( 0.0, 0.5, 1.0 - f.y ) ), ware * max( round_, 0.2 ), on ); col = mix( col, vec3( 0.42, 0.25, 0.13 ), step( f.y, 0.09 ) ); col = mix( col, vec3( 0.3, 0.19, 0.11 ), smoothstep( 0.06, 0.16, px ) );
    } else {
      col = paper * ( 0.86 + 0.14 * step( 0.5, fract( h.x * 4.0 ) ) ) * ( h.y < lo + 0.95 ? 0.55 : 1.0 );
      vec2 fr = abs( h.xy - vec2( cx + ( s1 - 0.5 ) * 1.3, 0.15 ) ) - vec2( 0.34, 0.26 ); float e = max( fr.x, fr.y ); if ( e < 0.05 ) col = e < 0.0 ? mix( vec3( 0.1, 0.16, 0.2 ), vec3( 0.4, 0.3, 0.2 ), gH1( floor( h.xy * 9.0 ) + seed ) ) : vec3( 0.7, 0.45, 0.16 );
      vec2 bk = abs( h.xy - vec2( cx - ( s1 - 0.5 ) * 1.6 + 0.9, lo + 1.05 ) ) - vec2( 0.45, 1.05 ); if ( max( bk.x, bk.y ) < 0.0 && s2 > 0.35 ) { vec2 q = h.xy / vec2( 0.05, 0.3 ); float r = gH1( floor( q ) + seed * 7.0 ); col = fract( q.y ) < 0.1 || fract( q.y ) > 0.7 + r * 0.25 ? vec3( 0.12, 0.06, 0.03 ) : 0.12 + 0.4 * vec3( fract( r * 3.0 ), fract( r * 5.0 ) * 0.6, fract( r * 7.0 ) * 0.4 ); }
    }
  } else if ( t == m.y ) { if ( d.y > 0.0 ) { n = vec3( 0.0, -1.0, 0.0 ); col = vec3( 0.62, 0.52, 0.38 ) * ( fract( h.z * 1.7 + 0.2 ) < 0.2 ? 0.35 : 1.0 ); } else { n = vec3( 0.0, 1.0, 0.0 ); col = vec3( 0.34, 0.19, 0.1 ) * ( 0.8 + 0.2 * step( 0.5, fract( h.x * 3.3 ) ) ); } }
  else { n = vec3( - sign( d.x ), 0.0, 0.0 ); col = paper * 0.9; }
  vec3 L = vec3( cx + ( s2 - 0.5 ) * 0.9, shop ? hi - 0.12 : hi - 0.62, depth * ( shop ? 0.45 : 0.55 ) ), v = L - h; float d2 = dot( v, v );
  vec3 lamp = mix( vec3( 1.0, 0.56, 0.2 ), vec3( 1.0, 0.7, 0.36 ), s1 ) * ( shop ? 2.6 : 1.7 );
  vec3 outc = col * lamp * ( ( 0.3 + 0.7 * max( dot( n, v ) * inversesqrt( d2 ), 0.0 ) ) * 2.1 / ( 0.55 + d2 ) + 0.16 );
  float tl = dot( L - vec3( p, 0.0 ), d ) / dot( d, d ); vec3 nb = vec3( p, 0.0 ) + d * tl - L; float nd = dot( nb, nb );
  outc += lamp * ( exp( - nd * 90.0 ) * 1.3 + exp( - nd * 7.0 ) * 0.16 );
  if ( shop ) { // the display just behind the glass
    vec3 w = vec3( p, 0.0 ) + d * ( 0.34 / d.z ); float top = - hs.y + 0.1; vec2 q = vec2( w.x / 0.3 + seed * 17.0, w.y - top ); float id = floor( q.x ), r = gH1( vec2( id, seed * 50.0 ) ), f = abs( fract( q.x ) - 0.5 ) * 0.3, ht = 0.16 + 0.34 * r, wd = 0.06 + 0.07 * fract( r * 9.0 );
    float body = wd * ( q.y > ht * 0.62 ? 0.42 : sqrt( max( 0.0, 1.0 - pow( abs( q.y / ht - 0.3 ) * 1.5, 2.0 ) ) ) );
    if ( w.y < top ) outc = vec3( 0.34, 0.12, 0.14 ) * lamp * 0.35; else if ( f < body && q.y < ht ) { vec3 c = 0.2 + 0.7 * vec3( fract( r * 4.3 ), fract( r * 9.1 ) * 0.8, fract( r * 6.7 ) * 0.7 ); outc = c * lamp * ( 0.25 + 0.5 * ( 1.0 - f / body ) ) ; }
  } else {
    vec3 w = vec3( p, 0.0 ) + d * ( 0.1 / d.z ); float open = s3 < 0.22 ? 0.0 : 0.42 + 0.4 * s1, e = abs( w.x ) / hs.x; float fold = 0.5 + 0.5 * sin( w.x * 46.0 + sin( w.y * 2.0 + seed * 20.0 ) * 1.4 );
    float k = smoothstep( open - 0.02 - px, open + 0.02 + px, e + 0.1 * ( w.y / hs.y ) * ( open > 0.0 ? 1.0 : 0.0 ) );
    vec3 cloth = red ? vec3( 0.62, 0.06, 0.04 ) : mix( vec3( 0.85, 0.55, 0.26 ), vec3( 0.75, 0.36, 0.2 ), s2 ); float back = 0.5 + 0.45 * exp( - dot( w.xy - L.xy, w.xy - L.xy ) * 0.5 );
    outc = mix( outc, cloth * lamp * ( 0.34 + 0.3 * mix( fold, 0.5, smoothstep( 0.02, 0.07, px ) ) ) * back, k * ( red ? 0.95 : 0.85 ) );
  }
  return dark ? outc * vec3( 0.012, 0.014, 0.022 ) : outc * 0.62;
}
`;

const FRAG_COLOR = /* glsl */`
int gM = int( vGmat.x * 255.0 + 0.5 ); float gAO = vGmat.y, gSeed = vGmat.z, gWear = vGcol.a;
vec3 gCol = pow( vGcol.rgb, vec3( 2.2 ) ), gEm = vec3( 0.0 ); float gRough = 0.8, gMetal = 0.0, gHt = 0.0, gGain = 1.0;
vec2 guv = vGuv; float gpx = min( max( length( dFdx( guv ) ), length( dFdy( guv ) ) ), 4.0 );
vec3 gN = normalize( vGnrm );
{
  vec4 n1 = texture2D( uNkmNoise, vGpos.xz / 29.0 + vGpos.y * vec2( 0.021, 0.013 ) ), n2 = texture2D( uNkmNoise, guv / 4.3 + gSeed * 3.1 );
  vec3 A = gCol;
  if ( gM == 1 ) { // lime plaster: trowel marks, rain streaks, hair cracks
    vec4 n3 = texture2D( uNkmNoise, guv / 0.9 + 0.2 ); float mott = n2.r * 0.55 + n3.g * 0.45, streak = texture2D( uNkmNoise, vec2( guv.x * 0.83, guv.y * 0.055 ) ).b;
    gCol = A * ( 0.84 + 0.28 * mott ); gCol *= 1.0 - 0.1 * smoothstep( 0.35, 1.0, streak ) * n3.r * 1.6; gCol = mix( gCol, gCol * vec3( 1.12, 1.0, 0.84 ), smoothstep( 0.4, 0.9, n2.g ) * 0.5 );
    float crack = ( 1.0 - smoothstep( 0.0, 0.01 + gpx * 0.4, abs( n2.b - 0.5 ) ) ) * ( 1.0 - smoothstep( 0.004, 0.02, gpx ) ); crack *= smoothstep( 0.52, 0.7, n3.a ) * smoothstep( 0.45, 0.65, n2.a ); gCol *= 1.0 - 0.22 * crack; gHt = mott * 0.005 + n3.b * 0.002 - crack * 0.002; gRough = 0.86;
  } else if ( gM == 2 ) {
    float fade = smoothstep( 0.03, 0.11, gpx ); vec3 b = mix( gBlocks( guv, vec2( 0.23, 0.077 ), 0.012, gpx, 0.0 ), vec3( 0.84, 0.5, 0.8 ), fade );
    vec3 br = A * ( 0.66 + 0.6 * b.y ); br = mix( br, br * vec3( 0.55, 0.5, 0.56 ), step( 0.86, b.y ) ); br = mix( br, br * vec3( 1.25, 1.0, 0.8 ), step( b.y, 0.15 ) ); br *= 0.88 + 0.24 * n2.r;
    gCol = mix( mix( vec3( 0.36, 0.32, 0.27 ), A, 0.35 ), br, b.x ); gHt = b.z * ( 0.6 + 0.4 * b.y ) * 0.007 * ( 1.0 - fade ); gRough = mix( 0.96, 0.82, b.x );
  } else if ( gM == 3 ) {
    float fade = smoothstep( 0.1, 0.4, gpx ); vec3 v = gVoro( guv / vec2( 0.34, 0.25 ) ); float f = mix( smoothstep( 0.03, 0.17 + gpx, v.x ), 0.8, fade ); v.y = mix( v.y, 0.5, fade );
    vec3 s = A * ( 0.62 + 0.75 * v.y ); s = mix( s, s * mix( vec3( 1.25, 1.02, 0.74 ), vec3( 0.8, 0.93, 1.12 ), fract( v.y * 7.0 ) ), 0.75 ); s *= 0.82 + 0.36 * n2.r; gCol = mix( mix( vec3( 0.25, 0.22, 0.18 ), A, 0.25 ), s, f ); gHt = f * ( 0.6 + 0.4 * v.y ) * ( 1.0 - 0.7 * v.z ) * 0.05 * ( 1.0 - fade ); gRough = 0.88;
  } else if ( gM == 4 || gM == 18 ) { // dressed stone; 18 = trim, one block per piece
    float fade = smoothstep( 0.1, 0.4, gpx ); vec3 b = gM == 4 ? mix( gBlocks( guv, vec2( 0.62, 0.31 ), 0.011, gpx, 0.6 ), vec3( 0.93, 0.5, 0.9 ), fade ) : vec3( 1.0, gSeed, 1.0 ); vec4 n3 = texture2D( uNkmNoise, guv / 0.55 + gSeed );
    vec3 s = A * ( 0.82 + 0.3 * b.y ) * ( 0.84 + 0.2 * n2.r + 0.14 * n3.g ); s = mix( s, s * vec3( 1.08, 0.98, 0.84 ), n2.b ); float lich = smoothstep( 0.74, 0.86, n2.a * 0.6 + n3.r * 0.4 ) * 0.35; s = mix( s, vec3( 0.12, 0.13, 0.08 ), lich ); gCol = mix( A * 0.42, s, b.x ); gHt = ( b.z * 0.01 * ( 0.6 + 0.4 * b.y ) + n3.b * 0.003 ) * ( 1.0 - fade ); gRough = 0.8;
  } else if ( gM == 5 || gM == 6 ) { // oak beam (grain along u); boards (grain along v, 0.14 m)
    vec2 q = gM == 5 ? guv.yx : guv; float w = gM == 5 ? 9.0 : 0.14, id = floor( q.x / w + 0.5 * float( gM == 5 ) ), fx = fract( q.x / w ), r = gH1( vec2( id, gSeed * 40.0 ) ); vec4 gr = texture2D( uNkmNoise, vec2( q.x * 2.3 + r * 3.0 + gSeed * 5.0, q.y * 0.11 + gSeed * 9.0 ) ), fi = texture2D( uNkmNoise, vec2( q.x * 8.0 + gSeed, q.y * 0.3 ) );
    float fade = smoothstep( 0.006, 0.03, gpx ); float g = mix( gr.r * 0.65 + fi.g * 0.35, 0.5, fade ), check = smoothstep( 0.7, 0.8, gr.b ) * ( 1.0 - fade ); gCol = A * ( 0.6 + 0.75 * g ) * ( 1.0 - 0.6 * check ); if ( gM == 6 ) { float gap = smoothstep( 0.004, 0.008 + gpx, min( fx, 1.0 - fx ) * w ); gCol *= ( 0.8 + 0.36 * r ) * mix( 0.3, 1.0, mix( gap, 0.94, fade ) ); gHt = gap * 0.006; gRough = 0.62; } else gRough = 0.72; gHt += g * 0.004 - check * 0.005;
  } else if ( gM == 7 ) { // pantiles
    float fade = smoothstep( 0.05, 0.2, gpx ); vec2 q = guv / vec2( 0.24, 0.36 ); float cx = floor( q.x ), fx = fract( q.x ), id = mix( gH1( vec2( cx, floor( q.y + 0.01 ) ) ), 0.5, fade ), bar = mix( 0.5 + 0.5 * sin( ( fx - 0.1 ) * 6.2832 ), 0.6, fade ); gCol = A * ( 0.72 + 0.5 * id ) * ( 0.5 + 0.62 * bar ) * ( 0.85 + 0.3 * n2.r ); gCol = mix( gCol, vec3( 0.07, 0.08, 0.035 ), smoothstep( 0.62, 0.8, n2.b * 0.6 + n1.r * 0.4 ) * 0.6 ); gHt = bar * 0.045 * ( 1.0 - fade ); gRough = 0.74;
  } else if ( gM == 8 || gM == 9 ) { // plain clay tiles; slates
    float fade = smoothstep( 0.05, 0.2, gpx ); vec2 sz = gM == 8 ? vec2( 0.17, 0.27 ) : vec2( 0.26, 0.27 ), q = guv / sz; float row = floor( q.y + 0.01 ); q.x += 0.5 * mod( row, 2.0 ) + gH1( vec2( row, 2.0 ) ) * 0.25; float fx = fract( q.x ), id = mix( gH1( vec2( floor( q.x ), row ) ), 0.5, fade ), gap = mix( smoothstep( 0.0, 0.006 + gpx, min( fx, 1.0 - fx ) * sz.x ), 0.95, fade ), fy = fract( q.y + 0.01 );
    vec3 t = A * ( gM == 8 ? 0.66 + 0.62 * id : 0.74 + 0.46 * id ); t = mix( t, gM == 8 ? t * vec3( 1.2, 1.0, 0.76 ) : t * vec3( 0.86, 0.98, 1.14 ), step( 0.6, fract( id * 7.0 ) ) ); gCol = t * mix( 0.35, 1.0, gap ) * ( 0.84 + 0.3 * n2.r ); gCol = mix( gCol, vec3( 0.075, 0.085, 0.04 ), smoothstep( 0.6, 0.8, n2.b * 0.6 + n1.r * 0.4 ) * 0.65 ); gHt = ( gap * 0.008 + id * 0.006 * ( 1.0 - fy ) ) * ( 1.0 - fade ); gRough = gM == 8 ? 0.8 : 0.5 + 0.25 * id;
  } else if ( gM == 10 || gM == 17 ) { // glass
    vec2 hs = vGcol.rg * 255.0 / 100.0; float style = floor( vGcol.b * 255.0 + 0.5 ); vec3 V = normalize( vGpos - cameraPosition ), T = normalize( cross( vec3( 0.0, 1.0, 0.0 ), gN ) ); vec3 d = vec3( dot( V, T ), V.y, - dot( V, gN ) );
    vec3 room = gRoom( guv, d, hs, gSeed + 0.013, style, gpx ); float fr = 0.04 + 0.96 * pow( 1.0 - clamp( d.z, 0.0, 1.0 ), 5.0 ); float lead = 0.0;
    if ( mod( style, 2.0 ) > 0.5 ) { vec2 q = vec2( guv.x * 1.35 + guv.y, guv.x * 1.35 - guv.y ) / 0.17; vec2 f = abs( fract( q ) - 0.5 ) * 0.17; float e = 0.085 - max( f.x, f.y ); lead = mix( 1.0 - smoothstep( 0.005, 0.009 + gpx, e ), 0.16, smoothstep( 0.02, 0.09, gpx ) ); vec2 c = floor( q ); room *= 0.82 + 0.3 * gH1( c + gSeed * 9.0 ); gHt = 0.012 * ( gH1( c ) * fract( q.x ) + gH1( c + 5.0 ) * fract( q.y ) ) * ( 1.0 - smoothstep( 0.004, 0.02, gpx ) ); gGain = 0.35; }
    if ( mod( floor( style / 4.0 ), 2.0 ) > 0.5 ) { vec2 nb = max( vec2( 2.0 ), floor( hs * 2.0 / vec2( 0.36, 0.46 ) + 0.5 ) ), q = ( guv / hs * 0.5 + 0.5 ) * nb, f = ( 0.5 - abs( fract( q ) - 0.5 ) ) * hs * 2.0 / nb; lead = max( lead, mix( 1.0 - smoothstep( 0.011, 0.014 + gpx, min( f.x, f.y ) ), 0.12, smoothstep( 0.04, 0.2, gpx ) ) ); }
    gCol = mix( vec3( 0.012, 0.013, 0.018 ), vec3( 0.05, 0.045, 0.045 ), lead ); gEm = room * ( 1.0 - fr ) * ( 1.0 - lead ); gRough = mix( 0.07, 0.5, lead );
  } else if ( gM == 11 ) { gCol = A * ( 0.8 + 0.4 * n2.r ); gRough = 0.5; gMetal = 0.6; }
  else if ( gM == 12 ) { gCol = A * ( 0.8 + 0.35 * n2.r ); gRough = 0.3; gMetal = 0.9; gEm = A * 0.04; }
  else if ( gM == 13 ) { gEm = A * ( 1.2 + 3.2 * gWear ); gCol = vec3( 0.02 ); }
  else if ( gM == 14 ) { gCol = A * ( 0.75 + 0.5 * n2.r ); gRough = 0.7; gEm = A * 0.012; }
  else if ( gM == 15 ) { float s = step( 0.5, fract( guv.x / 0.44 ) ); gCol = mix( A, vec3( 0.78, 0.73, 0.64 ), mix( s, 0.5, smoothstep( 0.1, 0.4, gpx ) ) ) * ( 0.86 + 0.2 * n2.r ); gRough = 0.9; gEm = gCol * 0.03; }
  else if ( gM == 16 ) { gCol = A * ( 0.75 + 0.4 * n2.r ); gRough = 0.48; gMetal = 0.35; }
  else if ( gM == 19 ) { gCol = A * ( 0.7 + 0.5 * n2.r ); gRough = 0.8; gHt = n2.g * 0.004; }
  else { vec4 b = texture2D( uNkmNoise, guv * vec2( 1.1, 0.35 ) + gSeed * 7.0 ); gCol = A * ( 0.86 + 0.24 * b.r ); gCol = mix( gCol, gCol * 1.5 + 0.012, smoothstep( 0.72, 0.9, b.g ) * ( 1.0 - gWear ) * 0.6 ); gRough = 0.42 + 0.2 * b.b; gHt = b.r * 0.0012; }
  if ( gM < 10 || gM > 17 ) { gCol *= 1.0 + ( n1.g - 0.5 ) * 0.2; gCol *= mix( vec3( 1.07, 1.0, 0.92 ), vec3( 0.94, 1.0, 1.08 ), n1.a ); gCol = mix( gCol, gCol * vec3( 0.52, 0.48, 0.42 ), ( 1.0 - gAO ) * smoothstep( 0.35, 0.75, n2.b ) * 0.8 ); }
}
diffuseColor.rgb = gCol;
`;
const FRAG_NORMAL = /* glsl */`
if ( gHt != 0.0 ) {
  float k = gGain * smoothstep( 0.08, 0.4, abs( dot( normal, normalize( vViewPosition ) ) ) ); vec3 sx = dFdx( - vViewPosition ), sy = dFdy( - vViewPosition ); vec2 dh = vec2( dFdx( gHt ), dFdy( gHt ) ) * k; vec3 r1 = cross( sy, normal ), r2 = cross( normal, sx ); float det = dot( sx, r1 );
  vec3 nn = abs( det ) * normal - sign( det ) * ( dh.x * r1 + dh.y * r2 ); float l2 = dot( nn, nn ); if ( l2 > 1e-24 ) { vec3 nu = nn * inversesqrt( l2 ); normal = normalize( mix( normal, nu, smoothstep( 0.55, 0.85, dot( nu, normal ) ) ) ); }
}
`;

/** noise: the material library's shared noise texture. level 0 = the full houses, 1 = the reduced ones (one mesh) */
export function genMaterial(noise, level) {
  const m = new THREE.MeshStandardMaterial({ name: `gen_${level}`, roughness: 0.8, metalness: 0 });
  m.envMapIntensity = 0.8;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, houseUniforms, { uNkmNoise: noise, uNkLod: lod.uniforms.uNkLod });
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${VERT_PARS}`)
      .replace('#include <project_vertex>', `#include <project_vertex>
  vGuv = aUv; vGcol = aCol; vGmat = aMat; vGpos = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz; vGnrm = mat3( modelMatrix ) * objectNormal;
  vGlod = distance( uGenHouse[ int( aMat.w * 255.0 + 0.5 ) ].xyz, cameraPosition );
  ${level ? 'if ( vGlod < uNkLod.x - uNkLod.y - 1.5 ) gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 );' : 'if ( vGlod > uNkLod.x + 0.5 ) gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 );'}`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${FRAG_PARS}`)
      .replace('void main() {', `void main() {
  { float n = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) ), f = clamp( ( vGlod${level ? ' + 1.0' : ''} - uNkLod.x ) / uNkLod.y + 1.0, 0.0, 1.0 ); if ( ${level ? 'n >= f' : 'n < f'} ) discard; }`)
      .replace('#include <color_fragment>', FRAG_COLOR)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = clamp( gRough, 0.05, 1.0 );')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = gMetal;')
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${FRAG_NORMAL}`)
      .replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= gAO; reflectedLight.directDiffuse *= 0.55 + 0.45 * gAO; reflectedLight.indirectSpecular *= gAO * mix( 1.0, 0.25, step( 0.6, gRough ) );')
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += gEm;');
  };
  m.customProgramCacheKey = () => `nk-gen-${level}`;
  return m;
}
