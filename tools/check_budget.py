#!/usr/bin/env python3
"""构建产物性能预算门槛：主 JS chunk 的 gzip 体积不得超过预算。

用法：python3 tools/check_budget.py <dist-dir> [--max-gzip-kb 160]
只检查 assets/ 下体积最大的 index-*.js 主 chunk，超预算时报非零退出码。
"""
import argparse
import gzip
import sys
from pathlib import Path

DEFAULT_MAX_GZIP_KB = 160.0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('dist', help='构建产物目录，如 dist-slim')
    parser.add_argument('--max-gzip-kb', type=float, default=DEFAULT_MAX_GZIP_KB)
    args = parser.parse_args()

    dist = Path(args.dist)
    if not dist.is_dir():
        print(f'❌ 目录不存在: {dist}')
        return 1
    assets = dist / 'assets'
    if not assets.is_dir():
        print(f'❌ 缺少 assets 目录: {assets}')
        return 1

    js_files = sorted(assets.glob('index-*.js'), key=lambda p: p.stat().st_size, reverse=True)
    if not js_files:
        print('❌ 未找到 index-*.js 主 chunk')
        return 1
    main_js = js_files[0]
    raw = main_js.read_bytes()
    gz = gzip.compress(raw)
    gz_kb = len(gz) / 1024

    ok = gz_kb <= args.max_gzip_kb
    status = '✅' if ok else '❌'
    print(f'{status} 主 chunk {main_js.name}: 原始 {len(raw)/1024:.1f} KB, gzip {gz_kb:.1f} KB / 预算 {args.max_gzip_kb:.0f} KB')
    if not ok:
        print('   超出性能预算：请检查新引入的依赖或数据文件，考虑拆分/瘦身。')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
