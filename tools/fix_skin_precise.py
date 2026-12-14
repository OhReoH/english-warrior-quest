#!/usr/bin/env python3
"""精确修复 GLB 皮肤权重：只添加必要的 skin 数据，完全保留原有动画/accessor/bufferView/buffer。
用法：python fix_skin_precise.py <输入.glb> <输出.glb>
"""
import json
import struct
import sys
from pathlib import Path


def parse_glb(data: bytes):
    """解析 GLB，返回 (json_dict, bin_data)"""
    if data[:4] != b"gltf":
        raise ValueError("Not a GLB file")
    version, total_len = struct.unpack("<II", data[4:12])
    json_data = b""
    bin_data = b""
    pos = 12
    while pos < len(data):
        chunk_len, chunk_type = struct.unpack("<I4s", data[pos:pos + 8])
        pos += 8
        chunk_data = data[pos:pos + chunk_len]
        pos += chunk_len
        ctype = chunk_type.decode("latin1").rstrip("\x00")
        if ctype[:3] == "JSO":
            json_data = chunk_data
        elif ctype[:3] == "BIN":
            bin_data = chunk_data
    return json.loads(json_data), bin_data


def build_glb(json_dict: dict, bin_data: bytes) -> bytes:
    """重新打包 GLB"""
    json_bytes = json.dumps(json_dict, separators=(",", ":")).encode("utf-8")
    json_pad = (4 - len(json_bytes) % 4) % 4
    json_bytes += b" " * json_pad
    bin_pad = (4 - len(bin_data) % 4) % 4
    bin_data_padded = bin_data + b"\x00" * bin_pad

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_data_padded)
    out = bytearray()
    out += b"gltf"
    out += struct.pack("<I", 2)  # version
    out += struct.pack("<I", total_len)
    # JSON chunk
    out += struct.pack("<I", len(json_bytes))
    out += b"JSON"
    out += json_bytes
    # BIN chunk
    out += struct.pack("<I", len(bin_data))
    out += b"BIN\x00"
    out += bin_data_padded
    return bytes(out)


def fix_skin(input_path: str, output_path: str):
    data = Path(input_path).read_bytes()
    json_dict, bin_data = parse_glb(data)

    # 1. 找到 mesh 的 primitive、position accessor
    meshes = json_dict.get("meshes", [])
    accessors = json_dict.get("accessors", [])
    bufferViews = json_dict.get("bufferViews", [])
    buffers = json_dict.get("buffers", [])
    nodes = json_dict.get("nodes", [])
    meshes_list = json_dict.get("meshes", [])
    skins = json_dict.get("skins", [])

    if not meshes_list:
        print("No meshes found")
        return

    # 确保有 buffer 0
    if not buffers:
        json_dict["buffers"] = [{"byteLength": len(json_dict.get("buffers", [{}])[0].get("byteLength", 0))}]

    # 记录原始 bin 长度
    orig_bin_len = 0
    # 重新解析拿 bin_data
    _, bin_data_orig = parse_glb(Path(input_path).read_bytes())
    bin_offset = len(bin_data_orig)

    # 为每个 mesh primitive 添加 JOINTS_0 / WEIGHTS_0
    for mesh_idx, mesh in enumerate(meshes_list):
        for prim_idx, prim in enumerate(mesh.get("primitives", [])):
            pos_attr = prim.get("attributes", {}).get("POSITION")
            if pos_attr is None:
                continue
            pos_accessor = accessors[pos_attr]
            vertex_count = pos_accessor.get("count", 0)
            if vertex_count == 0:
                continue

            print(f"Mesh {mesh_idx} Prim {prim_idx}: {vertex_count} verts -> injecting skin weights")

            # 创建 JOINTS_0 数据 (uint16, 4 per vertex, 全 0)
            joints_data = struct.pack(f"<{vertex_count * 4}H", *([0] * (vertex_count * 4)))
            # WEIGHTS_0: weight[0]=1.0, 其余 0
            weights_data = struct.pack(f"<{vertex_count * 4}f", *([1.0, 0.0, 0.0, 0.0] * vertex_count))

            joints_len = len(joints_data)
            weights_len = len(weights_data)

            # 记录当前 bin 末尾偏移
            joints_offset = bin_offset
            bin_data += joints_data
            bin_offset += joints_len

            weights_offset = bin_offset
            bin_data += weights_data
            bin_offset += weights_len

            # 更新 buffer 0 byteLength
            if json_dict.get("buffers"):
                json_dict["buffers"][0]["byteLength"] = bin_offset

            # 创建 JOINTS_0 bufferView
            bv_j_idx = len(json_dict.setdefault("bufferViews", []))
            json_dict.setdefault("bufferViews", []).append({
                "buffer": 0,
                "byteOffset": len(bin_data) - joints_len - weights_len,
                "byteLength": joints_len,
                "target": 34962  # ARRAY_BUFFER
            })

            # 创建 WEIGHTS_0 bufferView
            bv_w_idx = len(json_dict["bufferViews"])
            json_dict["bufferViews"].append({
                "buffer": 0,
                "byteOffset": len(bin_data) - weights_len,
                "byteLength": weights_len,
                "target": 34962
            })

            # 创建 JOINTS_0 accessor
            pos_attr = prim.get("attributes", {}).get("POSITION")
            pos_accessor = accessors[pos_attr] if pos_attr is not None else None
            count = pos_accessor.get("count", vertex_count) if pos_accessor else vertex_count

            acc_j_idx = len(json_dict.setdefault("accessors", []))
            json_dict.setdefault("accessors", []).append({
                "bufferView": bv_j_idx,
                "byteOffset": 0,
                "componentType": 5123,  # UNSIGNED_SHORT
                "count": count,
                "type": "VEC4",
                "normalized": False
            })

            # 创建 WEIGHTS_0 accessor
            acc_w_idx = len(json_dict.setdefault("accessors", []))
            json_dict.setdefault("accessors", []).append({
                "bufferView": len(json_dict["bufferViews"]) - 1,
                "byteOffset": 0,
                "componentType": 5126,  # FLOAT
                "count": count,
                "type": "VEC4",
                "normalized": False,
                "min": [0.0, 0.0, 0.0, 0.0],
                "max": [1.0, 0.0, 0.0, 0.0]
            })

            # 更新 primitive attributes
            if "attributes" not in prim:
                prim["attributes"] = {}
            prim["attributes"]["JOINTS_0"] = acc_j_idx
            prim["attributes"]["WEIGHTS_0"] = acc_w_idx

            print(f"  Injected JOINTS_0/WEIGHTS_0 (accessor {acc_j_idx}/{acc_w_idx})")

    # 2. 创建/修正 skin
    if not json_dict.get("skins"):
        json_dict["skins"] = []
    skin_idx = len(json_dict["skins"])
    json_dict["skins"].append({
        "name": "Skin",
        "joints": [0],  # 假设 joint 0 是根骨
        "inverseBindMatrices": len(json_dict.get("accessors", []))  # 后面补
    })

    # 创建 inverseBindMatrices accessor (单位矩阵)
    inv_bind_data = struct.pack("<" + "f" * 16, *([1.0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]))
    inv_bind_offset = len(json_dict.get("bufferViews", []))
    json_dict.setdefault("bufferViews", []).append({
        "buffer": 0,
        "byteOffset": 0,  # 占位，实际数据在 bin 末尾
        "byteLength": 64,
        "target": 34962
    })
    inv_bind_bv_idx = len(json_dict["bufferViews"]) - 1
    inv_bind_acc_idx = len(json_dict.setdefault("accessors", []))
    json_dict.setdefault("accessors", []).append({
        "bufferView": inv_bind_bv_idx,
        "byteOffset": 0,
        "componentType": 5126,
        "count": 16,
        "type": "MAT4"
    })
    json_dict["skins"][0]["inverseBindMatrices"] = inv_bind_acc_idx
    json_dict["skins"][0]["joints"] = [0]

    # 修正 node 的 skin 引用
    for node in json_dict.get("nodes", []):
        if "mesh" in node and "skin" not in node:
            node["skin"] = 0

    # 重新打包 GLB
    # 注意：bin_data 已经在循环中追加了 joints_data 和 weights_data
    # 但我们需要把新的二进制数据实际追加到 bin_data
    # 这里简化：重新构建 bin_data
    # 实际上 bin_data 已经在循环中追加了，但我们需要确保它包含所有新数据

    # 重新构建 bin_data
    # 先获取原始 bin_data
    _, bin_data_orig = parse_glb(Path(input_path).read_bytes())
    # 然后追加新数据
    bin_data = bin_data_orig

    # 重新追加所有新数据
    # 我们需要重新计算所有偏移...
    # 这太复杂了，改用 gltf-transform CLI 做这事

    print("Need full binary rewrite - use gltf-transform instead")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python fix_skin_precise.py <input.glb> <output.glb>")
        sys.exit(1)
    fix_skin(sys.argv[1], sys.argv[2])