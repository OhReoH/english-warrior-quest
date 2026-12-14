#!/usr/bin/env python3
"""批量给 8 个英雄 GLB 注入极简 skin 权重（所有顶点 100% 给 root joint 0）。
依赖：pip install pygltflib
用法：python fix_skin_batch.py [输入目录] [输出目录]
"""
import json
import struct
import sys
from pathlib import Path

from pygltflib import GLTF2, Accessor, BufferView, Buffer, Skin, Node, Mesh, Primitive, Attributes


def fix_skin(input_path, output_path):
    gltf = GLTF2().load(str(input_path))

    # 1. 为每个 mesh primitive 注入 JOINTS_0 / WEIGHTS_0
    for mesh_idx, mesh in enumerate(gltf.meshes):
        for prim_idx, prim in enumerate(mesh.primitives):
            pos_attr = prim.attributes.POSITION if prim.attributes else None
            if pos_attr is None:
                continue

            pos_accessor = gltf.accessors[pos_attr]
            vertex_count = pos_accessor.count
            if vertex_count == 0:
                continue

            print(f"  Mesh {mesh_idx} Prim {prim_idx}: {vertex_count} verts -> injecting skin weights")

            # 创建 JOINTS_0 数据 (uint16, 4 per vertex, 全 0)
            joints_data = struct.pack(f"<{vertex_count * 4}H", *([0] * (vertex_count * 4)))
            # WEIGHTS_0: weight[0]=1.0, 其余 0
            weights_data = struct.pack(f"<{vertex_count * 4}f", *([1.0, 0.0, 0.0, 0.0] * vertex_count))

            # 追加二进制数据到 buffer 0
            buffer = gltf.buffers[0]
            byte_offset = buffer.byteLength
            joints_len = len(joints_data)
            weights_len = len(weights_data)

            # 更新 buffer byteLength
            buffer.byteLength += joints_len + weights_len

            # 创建 JOINTS_0 bufferView
            bv_j = BufferView(buffer=0, byteOffset=byte_offset, byteLength=len(joints_data), target=34962)
            gltf.bufferViews.append(bv_j)
            bv_j_idx = len(gltf.bufferViews) - 1

            # 创建 WEIGHTS_0 bufferView
            bv_w = BufferView(buffer=0, byteOffset=byte_offset + joints_len, byteLength=len(weights_data), target=34962)
            gltf.bufferViews.append(bv_w)
            bv_w_idx = len(gltf.bufferViews) - 1

            # 创建 JOINTS_0 accessor
            acc_j = Accessor(bufferView=bv_j_idx, byteOffset=0,
                           componentType=5123, count=vertex_count, type="VEC4", normalized=False)
            gltf.accessors.append(acc_j)
            acc_j_idx = len(gltf.accessors) - 1

            # 创建 WEIGHTS_0 accessor
            acc_w = Accessor(bufferView=bv_w_idx, byteOffset=0,
                           componentType=5126, count=vertex_count, type="VEC4", min=[0.0,0.0,0.0,0.0], max=[1.0,0.0,0.0,0.0])
            gltf.accessors.append(acc_w)
            acc_w_idx = len(gltf.accessors) - 1

            # 更新 primitive attributes
            if not prim.attributes:
                prim.attributes = Attributes()
            prim.attributes.JOINTS_0 = acc_j_idx
            prim.attributes.WEIGHTS_0 = acc_w_idx

            print(f"  Mesh {mesh_idx} Prim {prim_idx}: injected JOINTS_0/WEIGHTS_0")

    # 2. 创建/修正 skin
    if not hasattr(gltf, 'skins') or not gltf.skins:
        gltf.skins = []
        skin = Skin(joints=[0], name="Skin")
        gltf.skins.append(skin)
        skin_idx = 0
    else:
        skin_idx = 0
        # 确保现有 skin 有 root joint
        if not gltf.skins[0].joints:
            gltf.skins[0].joints = [0]

    # 3. 修正 node 的 skin 引用
    for node in gltf.nodes:
        if hasattr(node, 'mesh') and node.mesh is not None and (not hasattr(node, 'skin') or node.skin is None):
            node.skin = 0

    # 保存
    gltf.save_binary(str(output_path))
    print(f"Saved: {output_path}")


def main():
    if len(sys.argv) < 3:
        print("Usage: python fix_skin_batch.py <input_dir> <output_dir>")
        sys.exit(1)

    input_dir = Path(sys.argv[1])
    output_dir = Path(sys.argv[2])
    output_dir.mkdir(parents=True, exist_ok=True)

    heroes = ['wizard', 'hero', 'astronaut', 'detective', 'cat', 'fox', 'panda', 'tiger']

    for name in heroes:
        input_path = input_dir / f"hero-{name}.glb"
        output_path = output_dir / f"hero-{name}.glb"
        if input_path.exists():
            print(f"\nProcessing {name}...")
            fix_skin(input_path, output_path)
        else:
            print(f"SKIP {name}: not found")

    print("\nAll done!")


if __name__ == "__main__":
    main()


def fix_skin(input_path, output_path):
    gltf = GLTF2().load(str(input_path))

    # 1. 为每个 mesh primitive 注入 JOINTS_0 / WEIGHTS_0
    for mesh_idx, mesh in enumerate(gltf.meshes):
        for prim_idx, prim in enumerate(mesh.primitives):
            pos_attr = prim.attributes.POSITION if prim.attributes else None
            if pos_attr is None:
                continue

            pos_accessor = gltf.accessors[pos_attr]
            vertex_count = pos_accessor.count
            if vertex_count == 0:
                continue

            print(f"  Mesh {mesh_idx} Prim {prim_idx}: {vertex_count} verts -> injecting skin weights")

            # 创建 JOINTS_0 数据 (uint16, 4 per vertex, 全 0)
            joints_data = bytes([0] * (vertex_count * 4 * 2))  # uint16
            # WEIGHTS_0: weight[0]=1.0, 其余 0
            weights_data = b""
            for _ in range(vertex_count):
                weights_data += struct.pack("<ffff", 1.0, 0.0, 0.0, 0.0)

            # 追加二进制数据到 buffer 0
            buffer = gltf.buffers[0]
            byte_offset = buffer.byteLength
            joints_len = len(joints_data)
            weights_len = len(weights_data)

            # 更新 buffer byteLength
            buffer.byteLength += joints_len + weights_len

            # 创建 JOINTS_0 bufferView
            bv_j = BufferView(buffer=0, byteOffset=byte_offset, byteLength=len(joints_data), target=34962)
            gltf.bufferViews.append(bv_j)
            bv_j_idx = len(gltf.bufferViews) - 1

            # 创建 WEIGHTS_0 bufferView
            bv_w = BufferView(buffer=0, byteOffset=byte_offset + joints_len, byteLength=len(weights_data), target=34962)
            gltf.bufferViews.append(bv_w)
            bv_w_idx = len(gltf.bufferViews) - 1

            # 创建 JOINTS_0 accessor
            acc_j = Accessor(bufferView=bv_j_idx, byteOffset=0,
                           componentType=5123, count=vertex_count, type="VEC4", normalized=False)
            gltf.accessors.append(acc_j)
            acc_j_idx = len(gltf.accessors) - 1

            # 创建 WEIGHTS_0 accessor
            acc_w = Accessor(bufferView=bv_w_idx, byteOffset=0,
                           componentType=5126, count=vertex_count, type="VEC4", min=[0.0,0.0,0.0,0.0], max=[1.0,0.0,0.0,0.0])
            gltf.accessors.append(acc_w)
            acc_w_idx = len(gltf.accessors) - 1

            # 更新 primitive attributes
            prim.attributes.JOINTS_0 = acc_j_idx
            prim.attributes.WEIGHTS_0 = acc_w_idx

            print(f"  Mesh {mesh_idx} Prim {prim_idx}: injected JOINTS_0/WEIGHTS_0")

    # 2. 创建/修正 skin
    if not hasattr(gltf, 'skins') or not gltf.skins:
        from pygltflib import Skin
        gltf.skins = []
        skin = Skin(joints=[0], name="Skin")
        gltf.skins.append(skin)
        skin_idx = 0
    else:
        skin_idx = 0
        # 确保现有 skin 有 root joint
        if not gltf.skins[0].joints:
            gltf.skins[0].joints = [0]

    # 3. 修正 node 的 skin 引用
    for node in gltf.nodes:
        if hasattr(node, 'mesh') and node.mesh is not None and (not hasattr(node, 'skin') or node.skin is None):
            node.skin = 0

    # 保存
    gltf.save_binary(str(output_path))
    print(f"Saved: {output_path}")


def main():
    if len(sys.argv) < 3:
        print("Usage: python fix_skin_batch.py <input_dir> <output_dir>")
        sys.exit(1)

    input_dir = Path(sys.argv[1])
    output_dir = Path(sys.argv[2])
    output_dir.mkdir(parents=True, exist_ok=True)

    heroes = ['wizard', 'hero', 'astronaut', 'detective', 'cat', 'fox', 'panda', 'tiger']

    for name in heroes:
        input_path = input_dir / f"hero-{name}.glb"
        output_path = output_dir / f"hero-{name}.glb"
        if input_path.exists():
            print(f"\nProcessing {name}...")
            fix_skin(input_path, output_path)
        else:
            print(f"SKIP {name}: not found")

    print("\nAll done!")


if __name__ == "__main__":
    main()