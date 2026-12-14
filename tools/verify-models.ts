/* 浏览器内模型压缩校验（开发用，不进构建产物）
 * 用与 battle-scene 完全相同的 Draco 配置，对比 models-src（未压缩）与
 * public/models（Draco + JPEG）的三角面数、包围盒与贴图存在性。
 * 打开 /tools/verify.html 运行，结果同时写入 window.__VERIFY__。 */
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';

const NAMES = [
  'hero-wizard', 'hero-hero', 'hero-astronaut', 'hero-detective',
  'hero-cat', 'hero-fox', 'hero-panda', 'hero-tiger',
  'monster-letter', 'monster-dino', 'monster-wolf', 'monster-spider',
  'monster-dragon', 'monster-owl', 'monster-octopus', 'monster-unicorn'
];

const draco = new DRACOLoader();
// 与 battle-scene 保持一致：解码器来自 public/draco/
draco.setDecoderPath('/draco/');

function load(url: string, useDraco: boolean): Promise<THREE.Object3D> {
  return new Promise((resolve, reject) => {
    const loader = new GLTFLoader();
    if (useDraco) loader.setDRACOLoader(draco);
    loader.load(url, (gltf) => resolve(gltf.scene), undefined, reject);
  });
}

function stats(root: THREE.Object3D) {
  let tris = 0;
  let textured = false;
  const box = new THREE.Box3();
  root.traverse((node) => {
    if (!(node instanceof THREE.Mesh)) return;
    const geo = node.geometry;
    const index = geo.getIndex();
    tris += (index ? index.count : geo.attributes.position.count) / 3;
    const material = node.material;
    if ((Array.isArray(material) ? material : [material]).some((m) => m && m.map)) textured = true;
    box.expandByObject(node);
  });
  const size = box.getSize(new THREE.Vector3());
  return { tris: Math.round(tris), dims: [size.x, size.y, size.z].map((v) => +v.toFixed(3)), textured };
}

interface Row { name: string; ok: boolean; src: unknown; packed: unknown; note: string }

async function main(): Promise<void> {
  const rows: Row[] = [];
  for (const name of NAMES) {
    try {
      const src = stats(await load(`/models-src/${name}.glb`, false));
      const packed = stats(await load(`/models/${name}.glb`, true));
      const trisOk = src.tris === packed.tris;
      const dimsOk = src.dims.every((v, i) => Math.abs(v - packed.dims[i]) <= Math.max(0.01, v * 0.01));
      const texOk = src.textured === packed.textured;
      const note = [trisOk ? '' : `tris ${src.tris}->${packed.tris}`,
        dimsOk ? '' : `dims ${src.dims}->${packed.dims}`,
        texOk ? '' : `tex ${src.textured}->${packed.textured}`].filter(Boolean).join('; ');
      rows.push({ name, ok: trisOk && dimsOk && texOk, src, packed, note });
    } catch (error) {
      rows.push({ name, ok: false, src: null, packed: null, note: String(error) });
    }
  }
  const bad = rows.filter((row) => !row.ok);
  const lines = rows.map((row) => `${row.ok ? 'OK ' : 'BAD'} ${row.name.padEnd(16)} tris ${row.src.tris}->${row.packed.tris} tex ${row.src.textured}->${row.packed.textured} ${row.note}`);
  document.querySelector('#out')!.textContent =
    `${lines.join('\n')}\n\n${bad.length === 0 ? 'DRACO_VERIFY_PASS' : 'DRACO_VERIFY_FAIL ' + bad.length}`;
  (window as unknown as { __VERIFY__: unknown }).__VERIFY__ = { rows, pass: bad.length === 0 };
}

main();
