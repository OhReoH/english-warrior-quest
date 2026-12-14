#!/usr/bin/env python3
"""诊断导出的 GLB 动画数据：sampler 时间轴与数值分布。"""
import json
import struct
import sys
from collections import Counter


def load_bin(path):
    with open(path, "rb") as f:
        raw = f.read()
    total_len = struct.unpack("<I", raw[8:12])[0]
    json_part, bin_part = b"", b""
    pos = 12
    chunks = []
    while pos + 8 <= total_len:
        clen, ctype = struct.unpack("<I4s", raw[pos:pos + 8])
        pos += 8
        data = raw[pos:pos + clen]
        chunks.append((ctype.decode("latin1").rstrip("\x00"), clen))
        pos += clen
        if ctype[:3] == b"JSO":
            json_part = data
        elif ctype[:3] == b"BIN":
            bin_part = data
    print(f"chunks={chunks} total_len={total_len} bin_len={len(bin_part)}")
    return json.loads(json_part), bin_part


def main():
    path = sys.argv[1]
    j, bin_part = load_bin(path)
    print(f"file: {path}  bin_len={len(bin_part)}")
    print(f"animations: {len(j.get('animations', []))}")
    for anim in j.get("animations", []):
        name = anim.get("name")
        smps = anim.get("samplers", [])
        chs = anim.get("channels", [])
        in_counts = Counter(j["accessors"][s["input"]]["count"] for s in smps)
        print(f"\n[{name}] samplers={len(smps)} channels={len(chs)} frames_field={anim.get('frames')}")
        print(f"  input accessor counts: {dict(in_counts)}")
        print(f"  target paths: {Counter(ch['target']['path'] for ch in chs)}")
        # 读第一个 sampler 的时间轴（position 通常排在前面，但这里都是 2118 个，取前几个不同 count 的）
        seen = set()
        shown = 0
        for i, s in enumerate(smps):
            in_acc = j["accessors"][s["input"]]
            cnt = in_acc["count"]
            if cnt in seen:
                continue
            seen.add(cnt)
            bv = j["bufferViews"][in_acc["bufferView"]]
            base = bv.get("byteOffset", 0)
            times = struct.unpack(f"<{cnt}f", bin_part[base:base + cnt * 4])
            print(f"  sampler[{i}] count={cnt} times={[round(t,4) for t in times]}")
            shown += 1
            if shown >= 4:
                break
        # 读一个 output 数值，看关键帧值是否有变化
        s0 = smps[0]
        out_acc = j["accessors"][s0["output"]]
        bv = j["bufferViews"][out_acc["bufferView"]]
        base = bv.get("byteOffset", 0)
        typ = out_acc["type"]
        comp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "MAT4": 16}[typ]
        vals = struct.unpack(f"<{out_acc['count']*comp}f", bin_part[base:base + out_acc['count']*comp*4])
        print(f"  sampler[0] output type={typ} count={out_acc['count']} values={[round(v,4) for v in vals[:12]]}")
        print(f"  sampler[0] channel target={chs[0]['target']}")


if __name__ == "__main__":
    main()
