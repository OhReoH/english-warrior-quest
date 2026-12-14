#!/usr/bin/env node
/** 独立脚本：用 @gltf-transform/core 给模型注入 skin 权重，完全保留动画。
 * 用法：node inject-skin.mjs <输入.glb> <输出.glb>
 */
import { NodeIO } from '@gltf-transform/core';

async function injectSkinWeights(inputPath, outputPath) {
  const io = new NodeIO();
  const doc = await io.read(inputPath);
  console.log(`Loaded: ${inputPath}`);

  const root = doc.getRoot();
  const meshes = root.listMeshes();
  const skins = root.listSkins();
  const nodes = root.listNodes();
  const animations = root.listAnimations();

  console.log(`Loaded: ${inputPath}`);
  console.log(`Meshes: ${meshes.length}, Skins: ${skins.length}, Nodes: ${nodes.length}, Animations: ${animations.length}`);
  for (const anim of animations) {
    let dur = 'unknown';
    let trackCount = 'unknown';
    try {
      if (typeof anim.duration === 'number') {
        dur = anim.duration.toFixed(2);
      }
      if (typeof anim.listTracks === 'function') {
        trackCount = anim.listTracks().length;
      }
    } catch (e) {
      dur = 'unknown';
    }
    console.log(`  Animation: ${anim.getName()} duration=${dur}s tracks=${trackCount}`);
  }

  // 1. 确保有 skin
  let skin = skins[0];
  if (!skin) {
    skin = doc.createSkin('Skin');
    console.log('Created new Skin');
  }
  // 确保 skin 有 root joint
  if (skin.listJoints().length === 0) {
    // 找到场景里的第一个 Bone 节点作为 joint
    const bones = nodes.filter(n => n.getName().includes('Bone') || n.getName().includes('DEF-') || n.getName().includes('spine'));
    if (bones.length > 0) {
      skin.addJoint(bones[0]);
      console.log(`Skin added joint: ${bones[0].getName()}`);
    } else {
      // 创建一个虚拟 joint 节点
      const joint = doc.createNode('Joint0');
      root.addNode(joint);
      skin.addJoint(joint);
      console.log('Created and added virtual joint');
    }
  }

  // 2. 为每个 mesh 注入极简权重
  for (const mesh of meshes) {
    for (const prim of mesh.listPrimitives()) {
      const pos = prim.getAttribute('POSITION');
      if (!pos) continue;
      const vertexCount = pos.getCount();
      console.log(`Mesh "${mesh.getName()}" vertices: ${vertexCount}`);

      // 创建极简权重：所有顶点 100% 给 joint 0 (root)
      const jointsData = new Uint16Array(vertexCount * 4).fill(0);
      const weightsData = new Float32Array(vertexCount * 4);
      for (let i = 0; i < vertexCount; i++) {
        weightsData[i * 4] = 1.0;
      }

      const jointsAccessor = doc.createAccessor()
        .setArray(jointsData)
        .setType('VEC4');

      const weightsAccessor = doc.createAccessor()
        .setArray(weightsData)
        .setType('VEC4');

      // Set componentType as property (glTF-Transform 4.x doesn't have setComponentType method)
      jointsAccessor.componentType = 5123; // UNSIGNED_SHORT
      weightsAccessor.componentType = 5126; // FLOAT

      prim.setAttribute('JOINTS_0', jointsAccessor);
      prim.setAttribute('WEIGHTS_0', weightsAccessor);
      console.log(`  Injected JOINTS_0/WEIGHTS_0 (${vertexCount} verts)`);
    }

    // 关联 mesh 到 skin
    const meshNodes = nodes.filter(n => n.getMesh() === mesh);
    for (const node of meshNodes) {
      node.setSkin(skin);
      console.log(`Node "${node.getName()}" linked to skin`);
    }
  }

  console.log(`Animations preserved: ${animations.length}`);
  for (const anim of animations) {
    let dur = 'unknown';
    let trackCount = 'unknown';
    try {
      if (typeof anim.duration === 'number') {
        dur = anim.duration.toFixed(2);
      }
      if (typeof anim.listTracks === 'function') {
        trackCount = anim.listTracks().length;
      }
    } catch (e) {
      dur = 'unknown';
    }
    console.log(`  Animation: ${anim.getName()} duration=${dur}s tracks=${trackCount}`);
  }

  const writeIO = new NodeIO();
  await writeIO.write(outputPath, doc);
  console.log(`Written: ${outputPath}`);
}

const [,, inputPath, outputPath] = process.argv;
if (!inputPath || !outputPath) {
  console.error('Usage: node inject-skin.mjs <input.glb> <output.glb>');
  process.exit(1);
}

injectSkinWeights(inputPath, outputPath).catch(err => {
  console.error(err);
  process.exit(1);
});