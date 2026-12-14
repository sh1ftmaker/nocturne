// WebGPU-safe upgrades for modelled water and waterfall materials (no raw GLSL onBeforeCompile).
export function upgradeWater(mat) {
  if (!mat || mat.userData?.nkWaterUpgrade) return;
  mat.userData.nkWaterUpgrade = 'water';
  if (typeof mat.roughness === 'number') mat.roughness = Math.min(mat.roughness, 0.14);
  if (typeof mat.metalness === 'number') mat.metalness = Math.max(mat.metalness, 0.12);
  if (mat.emissive) {
    mat.emissive.setRGB(0.04, 0.14, 0.18);
    mat.emissiveIntensity = Math.max(mat.emissiveIntensity || 0, 0.6);
  }
}

export function upgradeWaterfall(mat) {
  if (!mat || mat.userData?.nkWaterUpgrade) return;
  mat.userData.nkWaterUpgrade = 'waterfall';
  mat.transparent = true;
  mat.opacity = Math.min(mat.opacity ?? 0.75, 0.72);
  mat.depthWrite = false;
  if (mat.emissive) {
    mat.emissive.setRGB(0.28, 0.42, 0.52);
    mat.emissiveIntensity = Math.max(mat.emissiveIntensity || 0, 0.5);
  }
}
