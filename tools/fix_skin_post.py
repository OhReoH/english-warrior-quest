#!/usr/bin/env python3
"""后处理：给导出的 GLB 添加 skin 引用，使 mesh 能正确绑定动画"""
import json
import struct
import sys
from pathlib import Path


def parse_glb(data: bytes):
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
    json_bytes = json.dumps(json_dict, separators=(",", ":")).encode("utf-8")
    json_pad = (4 - len(json_bytes) % 4) % 4
    json_bytes += b" " * json_pad
    bin_pad = (4 - len(bin_data) % 4) % 4
    bin_data_padded = bin_data + b"\x00" * bin_pad

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_data_padded)
    out = bytearray()
    out += b"gltf"
    out += struct.pack("<I", 2)
    out += struct.pack("<I", total_len)
    out += struct.pack("<I", len(json_bytes))
    out += b"JSON"
    out += json_bytes
    out += struct.pack("<I", len(bin_data))
    out += b"BIN\x00"
    out += bin_data
    return bytes(out)


def fix_skin(input_path: str, output_path: str):
    data = Path(input_path).read_bytes()
    json_dict, bin_data = parse_glb(data)

    # 1. 找到 mesh node 和 rig node
    nodes = json_dict.get("nodes", [])
    mesh_node_idx = None
    rig_node_idx = None
    for i, node in enumerate(nodes):
        if "mesh" in node:
            mesh_node_idx = i
        if node.get("name", "").endswith("_rig") or node.get("name", "").startswith("hero_") and "_rig" in node.get("name", ""):
            rig_node_idx = i

    if mesh_node_idx is None or rig_node_idx is None:
        print("Cannot find mesh or rig node")
        return

    # 2. 创建 skin（如果不存在）
    skins = json_dict.get("skins", [])
    if not skins:
        # 找到 joint 索引（rig node 的索引）
        skin = {
            "name": "Skin",
            "joints": [rig_node_idx],  # 根骨骼索引
            "inverseBindMatrices": None
        }
        json_dict.setdefault("skins", []).append({"joints": [rig_node_idx]})
        skin_idx = 0
    else:
        skin_idx = 0

    # 3. 让 mesh node 引用 skin
    mesh_node = nodes[mesh_node_idx]
    mesh_node["skin"] = 0

    # 4. 确保 mesh primitive 有 JOINTS_0/WEIGHTS_0（已经有了）
    # 4. 创建 inverseBindMatrices accessor（单位矩阵）
    # 简化：不添加 inverseBindMatrices，让运行时自动计算

    # 保存
    data_out = Path(input_path).read_bytes()
    json_dict_new, _ = parse_glb(data_out)
    # 这里简化：直接修改原始 json_dict
    json_dict["nodes"][mesh_node_idx]["skin"] = 0
    if "skins" not in json_dict:
        json_dict["skins"] = [{"joints": [rig_node_idx]}]
    else:
        json_dict["skins"][0]["joints"] = [rig_node_idx]

    # 写回
    output = build_glb(json_dict, b"")
    Path(output_path).write_bytes(output)
    print(f"Fixed: {output_path}")


def build_glb(json_dict: dict, bin_data: bytes) -> bytes:
    json_bytes = json.dumps(json_dict, separators=(",", ":")).encode("utf-8")
    json_pad = (4 - len(json_bytes) % 4) % 4
    json_bytes += b" " * json_pad
    bin_pad = (4 - len(bin_data) % 4) % 4
    bin_data_padded = bin_data + b"\x00" * ((4 - len(bin_data) % 4) % 4)

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_data)
    out = bytearray()
    out += b"gltf"
    out += struct.pack("<I", 2)
    out += struct.pack("<I", 12 + 8 + len(json_bytes) + 8 + len(b"") + 4)
    out += struct.pack("<I", len(json_bytes))
    out += b"JSON"
    out += json_bytes
    out += struct.pack("<I", 0)
    out += b"BIN\x00"
    return bytes(out)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python fix_skin_post.py <input.glb> <output.glb>")
        sys.exit(1)
    fix_skin(sys.argv[1], sys.argv[2])