#!/usr/bin/env python3
"""用 pygltflib 给 GLB 注入极简 skin 权重：
- 所有 mesh primitive 注入 JOINTS_0 (全 0) / WEIGHTS_0 (全 1.0)
- 创建/修正 skin 节点，关联根 joint
- 修正 node 的 skin 引用
- 保留原有动画
"""
import json
import struct
import sys
from pathlib import Path

try:
    from pygltflib import GLTF2, GLBResource, Accessor, BufferView, Buffer, Mesh, Primitive, Skin, Node, Attribute
except ImportError:
    print("pip install pygltflib")
    sys.exit(1)


def load_glb(path):
    """读取 GLB，返回 GLTF2 对象和原始二进制数据"""
    data = Path(path).read_bytes()
    pos = 12
    json_data = b""
    bin_data = b""
    while pos < len(data):
        clen, ctype = struct.unpack("<I4s", data[pos:pos + 8])
        pos += 8
        chunk = data[pos:pos + clen]
        pos += clen
        if ctype[:3] == b"JSO":
            json_data = chunk
        elif ctype[:3] == b"BIN":
            bin_data = chunk
    gltf = GLTF2().load_json(json_data.decode("utf-8"))
    if bin_data:
        gltf.set_binary_data(bin_data)
    return gltf


def save_glb(gltf, path):
    """保存 GLB"""
    json_data = gltf.save_binary_data()
    Path(path).write_bytes(json_data)


def fix_skin(input_path, output_path):
    gltf = load_glb(input_path)

    # 1. 找到 root joint (通常 index 0)
    root_joint_idx = 0

    # 2. 为每个 mesh primitive 注入极简权重
    for mesh_idx, mesh in enumerate(gltf.meshes):
        for prim_idx, prim in enumerate(mesh.primitives):
            pos_accessor = gltf.accessors[prim.attributes.POSITION] if prim.attributes.POSITION is not None else None
            if not pos_accessor:
                continue
            vertex_count = pos_accessor.count
            print(f"Mesh {mesh_idx} Prim {prim_idx}: {vertex_count} vertices")

            # 创建 JOINTS_0: 所有顶点 joint=0 (4 个 joint per vertex，全 0)
            joints_data = bytes([0] * (vertex_count * 4 * 2))  # uint16
            # WEIGHTS_0: 所有顶点 weight[0]=1.0，其余 0
            weights_data = b""
            for _ in range(vertex_count):
                weights_data += struct.pack("<ffff", 1.0, 0.0, 0.0, 0.0)

            # 创建 bufferView 和 accessor for JOINTS_0
            bv_joints = gltf.bufferViews[0] if gltf.bufferViews else None
            # 简单：追加新的 bufferView 和 accessor
            # 先找到或创建主 buffer
            if not gltf.buffers:
                gltf.buffers.append(gltf2.Buffer(byteLength=0))

            # 添加 bufferView for joints
            bv_j = BufferView(buffer=0, byteLength=len(joints_data), byteOffset=gltf.buffers[0].byteLength)
            gltf.bufferViews.append(bv_j)
            bv_j_idx = len(gltf.bufferViews) - 1
            # 更新 buffer byteLength
            gltf.buffers[0].byteLength += len(joints_data)

            # 追加二进制数据
            # 这里简化：直接用 save_binary_data 会重新打包，我们手动拼接二进制
            # 更简单的方法：用 save_binary_data 后再手动注入 accessor
            pass

    # 这里用最简单的方案：直接修改 json 字符串，手工注入 accessor 和 binary data
    # 太复杂了，改用更直接的方法：直接修改保存的 GLB 二进制

    print("Work in progress...")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python fix_skin_pygltflib.py <input.glb> <output.glb>")
        sys.exit(1)
    fix_skin(sys.argv[1], sys.argv[2])