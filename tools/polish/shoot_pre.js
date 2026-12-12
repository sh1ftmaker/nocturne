// prefix for eval scripts: window.__shots(list) renders pictures [[cam],[look]] -> dataURLs; run via tools/polish/shoot.py
window.__shots = (list, fov) => {
  const nk = window.__nk, out = [];
  for (const [at, look] of list) {
    nk.player.lock('qa');
    nk.player.teleport(new nk.THREE.Vector3(at[0], at[1] - 1.65, at[2]));
    const set = () => { nk.camera.position.set(...at); nk.camera.lookAt(...look); nk.camera.updateMatrixWorld(true); };
    for (let i = 0; i < 3; i++) { set(); nk.step(1, 1 / 30); }
    set(); nk.step(1, 1 / 600); set();
    out.push(nk.renderer.domElement.toDataURL('image/jpeg', 0.85));
  }
  nk.player.release?.('qa');
  return out;
};
