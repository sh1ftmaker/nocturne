// Where everything is, worked out before each picture: three.js does it for every object there is, and most of them are
// out of sight (a mascot is 300 to 700 bones and knots, hidden or behind the guest's back). Here what is not shown keeps
// its old place and is put right when it is shown again, or at one picture in eight, for whoever asks meanwhile.
//
// Besides what is not visible: an object with nkQuiet = true, and one with nkBound (a sphere round all there is of it,
// in its own space) that the camera does not see (people/vrmActor.js).
// Only the renderer's own call goes this way: scene.updateMatrixWorld(true) and any object's own calls are as ever.
import * as THREE from 'three';

const plain = THREE.Object3D.prototype.updateMatrixWorld, skinned = THREE.SkinnedMesh.prototype.updateMatrixWorld;
let turn = 0;
const _frustum = new THREE.Frustum(), _m = new THREE.Matrix4(), _s = new THREE.Sphere();

function walk(o, force) {
  const own = o.updateMatrixWorld;
  if (own !== plain && own !== skinned) { own.call(o, force); return; } // cameras, lights' helpers, rides/kit.js
  if (o.matrixAutoUpdate) o.updateMatrix();
  if (o.matrixWorldNeedsUpdate || force) {
    if (o.matrixWorldAutoUpdate) o.matrixWorld.multiplyMatrices(o.parent.matrixWorld, o.matrix);
    o.matrixWorldNeedsUpdate = false;
    force = true;
    if (own === skinned) {
      if (o.bindMode === 'attached') o.bindMatrixInverse.copy(o.matrixWorld).invert();
      else o.bindMatrixInverse.copy(o.bindMatrix).invert();
    }
  }
  const { children } = o;
  if (!children.length) return;
  if ((!o.visible || o.nkQuiet || (o.nkBound && !_frustum.intersectsSphere(_s.copy(o.nkBound).applyMatrix4(o.matrixWorld)))) && (turn + o.id) & 7) { if (force) o.nkStale = true; return; }
  if (o.nkStale) { force = true; o.nkStale = false; }
  for (let i = 0; i < children.length; i++) walk(children[i], force);
}

export function onlyTheShown(scene, camera) {
  if (/[?&]matrices=all\b/.test(location.search)) return; // (to compare)
  scene.updateMatrixWorld = function (force) {
    if (force) { plain.call(this, true); return; }
    turn++;
    camera.updateMatrixWorld(); // (where it is now, not at the last picture)
    _frustum.setFromProjectionMatrix(_m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    if (this.matrixAutoUpdate) this.updateMatrix();
    this.matrixWorld.copy(this.matrix);
    this.matrixWorldNeedsUpdate = false;
    for (const c of this.children) walk(c, false);
  };
}
