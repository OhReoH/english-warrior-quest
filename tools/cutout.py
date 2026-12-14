#!/usr/bin/env python3
"""批量调用 WorkBuddy 官方抠图，把 /tmp/char_raw_v2 的角色图转成透明底，再裁掉留白。

用法：python3 tools/cutout.py <clientTempToken>
每个任务只提交一次，不自动重试；单个失败会记录并继续下一张。
"""
import json
import subprocess
import sys
from pathlib import Path
from PIL import Image

SCRIPT = '/Applications/WorkBuddy.app/Contents/Resources/app.asar.unpacked/resources/plugins/workbuddy-builtin/skills/buddy-image-processing/scripts/buddy-image-processing.py'
RAW = Path('/tmp/char_raw_v2')
OUT = Path('/Users/reo.he/WorkBuddy/2026-11-25-15-10-52/web/public/characters')
TMP = Path('/tmp/char_matted')
PAD = 6


def trim(src: Path, dst: Path) -> tuple[int, int]:
    im = Image.open(src).convert('RGBA')
    w, h = im.size
    px = im.load()
    pts = [(x, y) for y in range(h) for x in range(w) if px[x, y][3] > 128]
    if not pts:
        raise SystemExit(f'no opaque pixels in {src}')
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    crop = im.crop((max(0, x0 - PAD), max(0, y0 - PAD), min(w, x1 + PAD + 1), min(h, y1 + PAD + 1)))
    crop.save(dst, optimize=True)
    return crop.size


def matting(name: str, token: str) -> Path | None:
    cmd = [sys.executable, SCRIPT, 'image-edit', '--operation', 'matting',
           '--image-file', str(RAW / f'{name}.jpg'), '--token', token]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=620)
    out = r.stdout
    start = out.find('{')
    if start < 0:
        print(f'  {name}: no json output\n{out[-400:]}\n{r.stderr[-300:]}')
        return None
    data = json.loads(out[start:])
    files = data.get('result_files') or []
    if not files:
        print(f'  {name}: no result_files -> {data.get("status")}')
        return None
    return Path(files[0]['path'])


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit('usage: cutout.py <clientTempToken>')
    token = sys.argv[1]
    OUT.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    ok, fail = [], []
    names = [p.stem for p in sorted(RAW.glob('*.jpg'))]
    for i, name in enumerate(names, 1):
        print(f'[{i}/{len(names)}] {name}', flush=True)
        try:
            produced = matting(name, token)
        except subprocess.TimeoutExpired:
            print('  SUBMISSION_STATUS_UNKNOWN (timeout)')
            fail.append(name)
            continue
        if produced is None:
            fail.append(name)
            continue
        final = OUT / f'{name}.png'
        size = trim(produced, final)
        produced.unlink(missing_ok=True)
        ok.append(name)
        print(f'  OK {size[0]}x{size[1]} {final.stat().st_size // 1024}KB', flush=True)
    print(f'\nDONE {len(ok)}/{len(names)}', flush=True)
    if fail:
        print('FAILED:', ', '.join(fail), flush=True)


if __name__ == '__main__':
    main()
