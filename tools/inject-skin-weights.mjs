#!/usr/bin/env node
/** gltf-transform 自定义 transform：给模型注入极简 skin 权重（所有顶点 100% 给 joint 0），保留动画。
 * 用法：node inject-skin-weights.mjs <输入.glb> <输出.glb>
 */
import { NodeIO, Mesh, Skin, Animation, Node, Accessor } from '@gltf-transform/core';

async function injectSkinWeights(inputPath, outputPath) {
  const io = new NodeIO();
  const doc = await io.read(inputPath);
  console.log(`Loaded: ${inputPath}`);

  const root = doc.getRoot();
  const meshes = root.listMeshes();
  const skins = root.listSkins();
  const nodes = root.listNodes();
  const animations = root.listAnimations();

  console.log(`Meshes: ${meshes.length}, Skins: ${skins.length}, Nodes: ${nodes.length}, Animations: ${animations.length}`);
  for (const anim of animations) {
    console.log(`  Animation: ${anim.getName()} duration=${anim.getDuration()}s tracks=${anim.listTracks().length}`);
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
      const joints = new Uint16Array(vertexCount * 4).fill(0);
      const weights = new Float32Array(vertexCount * 4);
      for (let i = 0; i < vertexCount; i++) {
        weights[i * 4] = 1.0;
      }

      prim.setAttribute('JOINTS_0', doc.createAccessor(joints));
      prim.setAttribute('WEIGHTS_0', doc.createAccessor(weights));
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
    console.log(`  ${anim.getName()} duration=${anim.getDuration()}s tracks=${anim.listTracks().length}`);
  }

  await io.write(outputPath, doc);
  console.log(`Written: ${outputPath}`);
}

const [,, inputPath, outputPath] = process.argv;
if (!inputPath || !outputPath) {
  console.error('Usage: node inject-skin-weights.mjs <input.glb> <output.glb>');
  process.exit(1);
}

injectSkinWeights(inputPath, outputPath).catch(err => {
  console.error(err);
  process.exit(1);
});