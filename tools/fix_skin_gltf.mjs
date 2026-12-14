#!/usr/bin/env node
/** gltf-transform 后处理：给现有 GLB 强制注入极简皮肤权重
 *  - 确保每个 mesh primitive 有 JOINTS_0 / WEIGHTS_0（所有顶点 100% 给 joint 0）
 *  - 确保 skin 节点正确关联 mesh
 *  - 保留原有动画 clip
 * 用法：node fix_skin_gltf.mjs <输入.glb> <输出.glb>
 */
import { NodeIO, Mesh, Skin, Animation } from '@gltf-transform/core';
import { meshopt } from '@gltf-transform/functions';

async function fixSkin(inputPath, outputPath) {
  const io = new NodeIO();
  const doc = await io.read(inputPath);
  console.log(`Loaded ${inputPath}`);

  const root = doc.getRoot();
  const skins = root.listSkins();
  const meshes = root.listMeshes();
  const nodes = root.listNodes();
  
  console.log(`Meshes: ${meshes.length}, Skins: ${skins.length}, Nodes: ${nodes.length}`);

  // 找到 root joint（index 0 通常是根骨）
  const rootJointIndex = 0;

  for (const mesh of meshes) {
    const prim = mesh.listPrimitives()[0];
    if (!prim) continue;
    
    const pos = prim.getAttribute('POSITION');
    if (!pos) continue;
    const vertexCount = pos.getCount();
    console.log(`Mesh "${mesh.getName()}" vertices: ${vertexCount}`);

    // 创建极简权重：所有顶点 100% 给 joint 0 (root)
    const joints = new Uint16Array(vertexCount * 4).fill(0);  // 每顶点 4 个 joint index，全 0
    const weights = new Float32Array(vertexCount * 4);
    for (let i = 0; i < vertexCount; i++) {
      weights[i * 4] = 1.0;  // joint 0 权重 1.0
      // weights[i*4+1..3] = 0.0 (默认)
    }

    prim.setAttribute('JOINTS_0', doc.createAccessor(joints));
    prim.setAttribute('WEIGHTS_0', doc.createAccessor(weights));
    console.log(`  Added JOINTS_0/WEIGHTS_0 (${vertexCount} verts)`);
  }

  // 确保有 skin 节点并正确关联 mesh
  let skin = skins[0];
  if (!skin) {
    skin = doc.createSkin('Skin');
    console.log('Created new Skin');
  }
  
  // 确保 skin 的 joints 包含根骨
  if (skin.listJoints().length === 0) {
    // 找到场景里的第一个 Bone 节点作为 joint
    const bones = root.listNodes().filter(n => n.getName().includes('Bone') || n.getName().includes('DEF-') || n.getName().includes('spine'));
    if (bones.length > 0) {
      skin.addJoint(bones[0]);
      console.log(`Skin added joint: ${bones[0].getName()}`);
    }
  }

  // 确保每个 mesh 的 node 引用 skin
  for (const mesh of meshes) {
    const meshNodes = nodes.filter(n => n.getMesh() === mesh);
    for (const node of meshNodes) {
      node.setSkin(skin);
      console.log(`Node "${node.getName()}" linked to skin`);
    }
  }

  // 保留动画
  const anims = root.listAnimations();
  console.log(`Animations preserved: ${anims.length} (${anims.map(a=>a.getName()).join(', ')})`);

  // 可选：meshopt 优化（压缩 geometry + animation）
  await doc.transform(meshopt({ compression: 'gzip' }));
  console.log('Applied meshopt optimization');

  await io.write(outputPath, doc);
  console.log(`Written ${outputPath}`);
}

const [,, inputPath, outputPath] = process.argv;
if (!inputPath || !outputPath) {
  console.error('Usage: node fix_skin_gltf.mjs <input.glb> <output.glb>');
  process.exit(1);
}

fixSkin(inputPath, outputPath).catch(err => {
  console.error(err);
  process.exit(1);
});