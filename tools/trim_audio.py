#!/usr/bin/env python3
"""裁掉听力音频两端的静音，让答题节奏更紧凑。

edge-tts 的输出固定带 ~0.2s 前静音 + ~1.0s 后静音（微软端点的行为，不是文本里的静音）。
游戏里音频只是提示，长尾静音会让「下一题」显得拖沓，也让离线缓存白白变大。

保留策略：
  前静音保留 LEAD_KEEP（默认 120ms，避免首音被切）
  后静音保留 TAIL_KEEP（默认 220ms）
处理范围：questions.json 引用到的 /audios/*.m4a；bgm.m4a 一律不动。

用法：
    python3 tools/trim_audio.py            # 就地裁剪（自动备份到 backups/audios-pre-trim-<date>/）
    python3 tools/trim_audio.py --dry      # 只看会裁掉多少，不写文件
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
QFILE = ROOT / "src/core/questions.json"
AUDIO_DIR = ROOT / "public/audios"

THRESHOLD = 0.025        # 相对满刻度的振幅门限
MIN_SPEECH_SECONDS = 0.18
LEAD_KEEP = 0.12
TAIL_KEEP = 0.22


def referenced() -> list[str]:
    bank = json.loads(QFILE.read_text(encoding="utf-8"))
    out: list[str] = []
    for items in bank.values():
        for q in items:
            audio = q.get("audio")
            if audio and audio not in out:
                out.append(audio)
    return out


def decode(m4a: Path) -> tuple[np.ndarray, int]:
    fd, wav_name = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    wav = Path(wav_name)
    try:
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16", str(m4a), str(wav)], check=True)
        import wave as wave_mod
        with wave_mod.open(str(wav)) as w:
            channels = w.getnchannels()
            rate = w.getframerate()
            raw = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
        if channels > 1:
            raw = raw.reshape(-1, channels).mean(axis=1)
        return raw.astype(np.float32) / 32768.0, rate
    finally:
        wav.unlink(missing_ok=True)


def trim(samples: np.ndarray, rate: int) -> np.ndarray | None:
    amp = np.abs(samples)
    voiced = np.where(amp > THRESHOLD)[0]
    if len(voiced) == 0:
        return None
    first, last = int(voiced[0]), int(voiced[-1])
    new_start = max(0, first - int(LEAD_KEEP * rate))
    new_end = min(len(samples), last + 1 + int(TAIL_KEEP * rate))
    if (new_end - new_start) / rate < MIN_SPEECH_SECONDS:
        return None
    if new_start == 0 and new_end == len(samples):
        return None
    out = samples[new_start:new_end].copy()
    edge = int(0.012 * rate)  # 12ms 淡入淡出，避免裁剪点爆音
    if edge > 0 and len(out) > edge * 2:
        ramp = np.linspace(0.0, 1.0, edge, dtype=np.float32)
        out[:edge] *= ramp
        out[-edge:] *= ramp[::-1]
    return out


def encode(samples: np.ndarray, rate: int, out_m4a: Path) -> bool:
    pcm = np.clip(samples * 32768.0, -32768, 32767).astype("<i2")
    fd, wav_name = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    wav = Path(wav_name)
    try:
        import wave as wave_mod
        with wave_mod.open(str(wav), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(pcm.tobytes())
        target = out_m4a.with_suffix(".new.m4a")
        subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", str(wav), str(target)], check=True)
        if not target.exists() or target.stat().st_size < 600:
            return False
        target.replace(out_m4a)
        return True
    except subprocess.CalledProcessError as exc:
        print(f"  × 编码失败 {out_m4a.name}: {exc.stderr.decode()[:160] if exc.stderr else exc}")
        return False
    finally:
        wav.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry", action="store_true", help="只报告，不写文件")
    args = parser.parse_args()

    refs = referenced()
    print(f"题库引用音频：{len(refs)} 个（bgm 不动）")

    if not args.dry:
        stamp = datetime.date.today().isoformat()
        backup = ROOT / f"backups/audios-pre-trim-{stamp}"
        if not backup.exists():
            backup.mkdir(parents=True, exist_ok=True)
            for audio in refs:
                src = AUDIO_DIR / audio.rsplit("/", 1)[-1]
                if src.exists():
                    shutil.copy2(src, backup / src.name)
            print(f"已备份到 {backup}")

    changed = skipped = failed = 0
    saved = 0
    for audio in refs:
        path = AUDIO_DIR / audio.rsplit("/", 1)[-1]
        if not path.exists():
            skipped += 1
            continue
        original_size = path.stat().st_size
        samples, rate = decode(path)
        trimmed = trim(samples, rate)
        if trimmed is None:
            skipped += 1
            continue
        before = len(samples) / rate
        after = len(trimmed) / rate
        if args.dry:
            print(f"  {path.name:16s} {before:.2f}s -> {after:.2f}s")
            changed += 1
            saved += original_size - int(original_size * after / before)
            continue
        if not encode(trimmed, rate, path):
            failed += 1
            continue
        delta = original_size - path.stat().st_size
        saved += delta
        changed += 1
        if changed % 20 == 0:
            print(f"  已处理 {changed}/{len(refs)} …")

    print(f"裁剪完成：{changed} 个，跳过 {skipped} 个，失败 {failed} 个，节省 {saved / 1024:.0f} KB")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
