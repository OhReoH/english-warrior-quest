import { Transform } from '@gltf-transform/core';

export default class AddSkinWeights extends Transform {
  async transform(doc) {
    const root = doc.getRoot();
    const meshes = root.listMeshes();
    const skins = root.listSkins();
    const nodes = root.listNodes();
    const animations = root.listAnimations();

    console.log(`Meshes: ${meshes.length}, Skins: ${skins.length}, Animations: ${animations.length}`);

    // 1. 确保有 skin
    let skin = this.skins?.[0];
    if (!skin) {
      skin = doc.createSkin('Skin');
    }
    if (skin.listJoints().length === 0) {
      const bones = root.listNodes().filter(n => n.getName().includes('Bone') || n.getName().includes('DEF-') || n.getName().includes('spine'));
      if (bones.length > 0) {
        skin.addJoint(bones[0]);
      } else {
        const joint = doc.createNode('Joint0');
        root.addNode(joint);
        skin.addJoint(joint);
      }
    }

    // 为每个 mesh 注入极简权重
    for (const mesh of this.meshes) {
      for (const prim of mesh.listPrimitives()) {
        const pos = prim.getAttribute('POSITION');
        if (!pos) continue;
        const vertexCount = pos.getCount();

        // 创建极简权重：所有顶点 100% 给 joint 0
        const joints = new Uint16Array(vertexCount * 4).fill(0);
        const weights = new Float32Array(vertexCount * 4);
        for (let i = 0; i < vertexCount; i++) {
          weights[i * 4] = 1.0;
        }

        prim.setAttribute('JOINTS_0', doc.createAccessor(joints));
        prim.setAttribute('WEIGHTS_0', doc.createAccessor(weights));
        console.log(`  Injected JOINTS_0/WEIGHTS_0 (${vertexCount} verts)`);
      }
    }

    // 关联 mesh 到 skin
    for (const mesh of this.meshes) {
      const meshNodes = doc.getRoot().listNodes().filter(n => n.getMesh() === mesh);
      for (const node of meshNodes) {
        node.setSkin(this.skins?.[0] || doc.getRoot().listSkins()[0]);
      }
    }
  }
}

export default AddSkinWeights;
