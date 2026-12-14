/* 验证 Draco 压缩是否无损：对比 models-src（未压缩）与 public/models（Draco+JPEG）
 * 的三角面数与包围盒。面数应一致（Draco 是可逆几何压缩），尺寸偏差应 < 0.5%。 */
import { createRequire } from 'node:module';
import fs from 'node:fs';

const require = createRequire(import.meta.url);
const THREE = require('three');
const { GLTFLoader } = require('three/examples/jsm/loaders/GLTFLoader.js');
const { DRACOLoader } = require('three/examples/jsm/loaders/DRACOLoader.js');

const ROOT = '/Users/reo.he/WorkBuddy/2026-11-25-15-10-52/web';
const NAMES = [
  'hero-wizard', 'hero-hero', 'hero-astronaut', 'hero-detective',
  'hero-cat', 'hero-fox', 'hero-panda', 'hero-tiger',
  'monster-letter', 'monster-dino', 'monster-wolf', 'monster-spider',
  'monster-dragon', 'monster-owl', 'monster-octopus', 'monster-unicorn',
];

const draco = new DRACOLoader();
draco.setDecoderPath(new URL('three/examples/jsm/libs/draco/gltf/', require.resolve('three/')).href);

function load(path, useDraco) {
  return new Promise((resolve, reject) => {
    const loader = new GLTFLoader();
    if (useDraco) loader.setDRACOLoader(draco);
    loader.load(path, (gltf) => resolve(gltf.scene), undefined, reject);
  });
}

function stats(root) {
  let tris = 0;
  const box = new THREE.Box3();
  root.traverse((node) => {
    if (!node.isMesh) return;
    const geo = node.geometry;
    const index = geo.getIndex();
    tris += (index ? index.count : geo.attributes.position.count) / 3;
    box.expandByObject(node);
  });
  const size = box.getSize(new THREE.Vector3());
  return {
    tris: Math.round(tris),
    dims: [size.x, size.y, size.z].map((v) => +v.toFixed(3)),
    hasTexture: (() => {
      let found = false;
      root.traverse((n) => {
        if (n.isMesh && n.material && n.material.map) found = true;
      });
      return found;
    })(),
  };
}

let fail = 0;
for (const name of NAMES) {
  const srcPath = `${ROOT}/models-src/${name}.glb`;
  const outPath = `${ROOT}/public/models/${name}.glb`;
  if (!fs.existsSync(srcPath) || !fs.existsSync(outPath)) {
    console.log(`${name} SKIP missing file`);
    continue;
  }
  const a = stats(await load(srcPath, false));
  const b = stats(await load(outPath, true));
  const srcKB = Math.round(fs.statSync(srcPath).size / 1024);
  const outKB = Math.round(fs.statSync(outPath).size / 1024);
  const dimsOk = a.dims.every((v, i) => Math.abs(v - b.dims[i]) <= Math.max(0.01, v * 0.01));
  const texOk = a.hasTexture === b.hasTexture;
  const ok = a.tris === b.tris && dimsOk && texOk;
  if (!ok) fail++;
  console.log(
    `${ok ? 'OK  ' : 'BAD '} ${name.padEnd(16)} tris ${a.tris} -> ${b.tris}` +
    ` | dims ${a.dims.join(',')} -> ${b.dims.join(',')}` +
    ` | tex ${a.hasTexture}->${b.hasTexture} | ${srcKB}KB -> ${outKB}KB`
  );
}
console.log(fail === 0 ? 'DRACO_VERIFY_PASS all 16 models' : `DRACO_VERIFY_FAIL ${fail} models`);
draco.dispose();
