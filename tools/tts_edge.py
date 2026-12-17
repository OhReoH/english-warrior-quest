#!/usr/bin/env python3
"""用免费的网络 TTS（edge-tts，微软 Edge 神经网络语音）重做全部听力音频。

为什么换方案：
- 原来的 macOS `say` 管道是本地合成，音色机械，句子朗读连读差，且字母只能靠
  "aitch / double you" 这种拼写近似，儿童听辨效果一般。
- edge-tts 走微软 Azure 语音的公开 Edge 端点：免费、无需注册、无需 API key、无积分，
  提供 en-US-AriaNeural / JennyNeural 等神经音色，连读与音质明显更好。

用法：
    python3 tools/tts_edge.py            # 重做题库引用的全部音频（已存在的会覆盖）
    python3 tools/tts_edge.py --missing  # 只补缺失的
    python3 tools/tts_edge.py --only s_ls43 w_bag l_z
    python3 tools/tts_edge.py --list     # 只打印将要合成的内容与音色

输出仍是 public/audios/*.m4a（AAC），与 questions.json 的 audio 字段、Service Worker
的 /audios/ 缓存策略完全一致，文件名不变，游戏代码零改动。
"""
import asyncio
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QFILE = ROOT / "src/core/questions.json"
AUDIO_DIR = ROOT / "public/audios"

VOICE = "en-US-JennyNeural"      # 美音女声，儿童向，吐字清晰
RATE_LETTER = "-25%"             # 字母题放慢，便于听辨
RATE_WORD = "-15%"
RATE_SENTENCE = "-10%"

# 字母 → 可读的字母名称（神经音色读这些词比读单字母更准）
LETTER_NAMES = {
    "a": "ay", "b": "bee", "c": "see", "d": "dee", "e": "ee", "f": "ef",
    "g": "gee", "h": "aitch", "i": "eye", "j": "jay", "k": "kay", "l": "el",
    "m": "em", "n": "en", "o": "oh", "p": "pee", "q": "cue", "r": "are",
    "s": "ess", "t": "tee", "u": "you", "v": "vee", "w": "double u",
    "x": "ex", "y": "why", "z": "zee",
}

# 听句理解：hint 前段即英文原句；ls21 之后由 SENTENCES 表提供规范句
SENTENCES = {
    "ls21": "I have a new bike.",
    "ls22": "She is singing a song.",
    "ls23": "We watch TV in the evening.",
    "ls24": "My cat drinks milk every day.",
    "ls25": "He is jumping very high.",
    "ls26": "The children are playing football.",
    "ls27": "I brush my teeth before bed.",
    "ls28": "My father drives to work.",
    "ls29": "There are many stars in the sky.",
    "ls30": "She can speak three languages.",
    "ls31": "We eat dumplings on New Year's Day.",
    "ls32": "The little bird is singing in the tree.",
    "ls33": "I lost my pen this morning.",
    "ls34": "He wears glasses to school.",
    "ls35": "My grandmother tells us stories.",
    "ls36": "The bus stops near our school.",
    "ls37": "They are watering the flowers.",
    "ls38": "It gets dark early in winter.",
    "ls39": "I want to be a doctor.",
    "ls40": "She is good at drawing pictures.",
    "ls41": "We visit my uncle on Sundays.",
    "ls42": "The elephant drinks a lot of water.",
    "ls43": "He fell off his bike yesterday.",
    "ls44": "My shoes are under the bed.",
    "ls45": "Please close the window.",
    "ls46": "The movie starts at seven.",
    "ls47": "I help my mother clean the room.",
    "ls48": "Look at the beautiful rainbow!",
    "ls49": "We planted trees in the park.",
    "ls50": "He is waiting for his friend.",
    "ls51": "My sister plays the piano well.",
    "ls52": "The train is very fast.",
    "ls53": "I will bring an umbrella tomorrow.",
    "ls54": "The dog is chasing the ball.",
    "ls55": "Do you like ice cream?",
    "ls56": "She found a little cat in the garden.",
    "ls57": "We clean our classroom every Friday.",
    "ls58": "He is reading a story about the sea.",
    "ls59": "My brother likes playing basketball.",
    "ls60": "The sun rises in the east.",
    "ls61": "She is wearing a red hat today.",
    "ls62": "We are planting flowers in the garden.",
    "ls63": "He can't find his keys.",
    "ls64": "The little girl is afraid of the dark.",
    "ls65": "I always walk to school.",
    "ls66": "There is a cat under the table.",
    "ls67": "My grandmother makes a big cake.",
    "ls68": "The wind is blowing very hard.",
    "ls69": "We should brush our teeth every day.",
    "ls70": "He is learning to ride a bike.",
    "ls71": "The library opens at eight o'clock.",
    "ls72": "I want a glass of water, please.",
    "ls73": "They are flying kites in the field.",
    "ls74": "Snow falls in winter here.",
    "ls75": "She tells me a funny story.",
    "ls76": "Our classroom is clean and bright.",
    "ls77": "He is good at swimming.",
    "ls78": "Look at the stars in the night sky.",
    "ls79": "My shoes are dirty, I must clean them.",
    "ls80": "The little bird builds a nest.",
    "ls81": "We must wait for the green light.",
    "ls82": "She is writing a letter to her friend.",
    "ls83": "I put my books in the schoolbag.",
    "ls84": "The train arrives at the station.",
    "ls85": "Do not run in the hallway.",
    "ls86": "He drinks a cup of milk before bed.",
    "ls87": "The farm has many animals.",
    "ls88": "I am learning English every day.",
    "ls89": "My uncle works in a hospital.",
    "ls90": "We go to the library on Saturdays.",
    "ls91": "The little cat drinks warm milk.",
    "ls92": "My new shoes are black and white.",
    "ls93": "Look out for the red traffic lights.",
    "ls94": "Winter is my favourite season.",
    "ls95": "Can you pass me the salt, please?",
    "ls96": "The moon is bright tonight.",
    "ls97": "I eat an egg for breakfast.",
    "ls98": "He swims in the pool every Sunday.",
    "ls99": "Be careful, the water is hot.",
    "ls100": "Where did you put my blue pen?",
    # ---- 2026-12 扩容批次（ls101–ls120，与 expand_bank.py 保持一致）----
    "ls101": "The children are riding their bikes.",
    "ls102": "My grandma lives in a small village.",
    "ls103": "We are reading books in the library.",
    "ls104": "The train leaves at six in the morning.",
    "ls105": "He is feeding the ducks by the river.",
    "ls106": "Bees make honey for us.",
    "ls107": "Stars shine in the dark sky.",
    "ls108": "I am learning to cook dinner.",
    "ls109": "Our dog runs very fast in the park.",
    "ls110": "The bus takes us to school every day.",
    "ls111": "She keeps a small notebook in her bag.",
    "ls112": "Rain falls on the green leaves.",
    "ls113": "My uncle fixes cars in his garage.",
    "ls114": "The kite flies high above the trees.",
    "ls115": "I brush my teeth twice a day.",
    "ls116": "The farmer plants rice in spring.",
    "ls117": "Birds build nests in that tall tree.",
    "ls118": "My sister draws pictures of flowers.",
    "ls119": "The shop opens at nine o'clock.",
    "ls120": "We play football after school.",
}


def build_jobs():
    """从题库推导 (音频相对路径, 朗读文本, 语速)。文本一律取自规范表，不再靠猜。"""
    bank = json.loads(QFILE.read_text(encoding="utf-8"))
    jobs = {}

    for key, items in bank.items():
        for q in items:
            audio = q.get("audio")
            if not audio:
                continue
            name = audio.rsplit("/", 1)[-1]

            if key == "listenLetter":
                letter = re.match(r"l_(.)\.m4a", name)
                if not letter:
                    print(f"  ! 跳过 {key}/{q['id']}：音频名无法解析 {name}")
                    continue
                letter = letter.group(1)
                text = LETTER_NAMES[letter]
                # 自检：要听的字母必须就是该题的正确答案
                answer_letter = q["options"][q["answer"]].lower()
                if answer_letter != letter:
                    print(f"  ! 警告 {key}/{q['id']}：音频字母 {letter} ≠ 正确选项 {answer_letter}")
                jobs[audio] = (text, RATE_LETTER)

            elif key == "listenWord":
                word = re.match(r"w_(\w+)\.m4a", name)
                if not word:
                    print(f"  ! 跳过 {key}/{q['id']}：音频名无法解析 {name}")
                    continue
                jobs[audio] = (word.group(1), RATE_WORD)

            elif key == "listenSentence":
                # 句子文本按题目 id 取，不从文件名反推（ls1–ls4 的文件名是 s1.m4a 形式）
                sentence = SENTENCES.get(q["id"]) or q["hint"].split(" = ")[0].strip()
                if not sentence or len(sentence) < 8:
                    print(f"  ! 跳过 {key}/{q['id']}：句子过短 → {sentence!r}")
                    continue
                jobs[audio] = (sentence, RATE_SENTENCE)

    # BGM 不属于 TTS 范畴，保留原有文件
    return jobs


async def synth_one(text: str, rate: str, out_mp3: Path, retries: int = 4):
    import edge_tts

    last = None
    for attempt in range(retries):
        try:
            communicate = edge_tts.Communicate(text, VOICE, rate=rate)
            await communicate.save(str(out_mp3))
            if out_mp3.exists() and out_mp3.stat().st_size > 1200:
                return True
            last = "输出过小或为空"
        except Exception as exc:  # noqa: BLE001 - 网络类异常一律重试
            last = f"{type(exc).__name__}: {exc}"
        await asyncio.sleep(6 * (attempt + 1))  # 免费端点限流，退避
    print(f"  × 失败 {text!r} → {last}")
    return False


def mp3_to_m4a(mp3: Path, m4a: Path) -> bool:
    try:
        subprocess.run(
            ["afconvert", "-f", "m4af", "-d", "aac", str(mp3), str(m4a)],
            check=True, capture_output=True,
        )
        return True
    except subprocess.CalledProcessError as exc:
        print(f"  × afconvert 失败 {mp3.name}: {exc.stderr.decode()[:200]}")
        return False


async def main() -> int:
    args = sys.argv[1:]
    only_missing = "--missing" in args
    show_list = "--list" in args
    only = []
    if "--only" in args:
        only = args[args.index("--only") + 1:]

    jobs = build_jobs()
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    print(f"题库引用的音频：{len(jobs)} 个 | 音色 {VOICE}")

    if show_list:
        for audio, (text, rate) in sorted(jobs.items()):
            print(f"  {audio:28s} [{rate}] {text}")
        return 0

    if only:
        jobs = {a: v for a, v in jobs.items() if any(o in a for o in only)}
    if only_missing:
        jobs = {a: v for a, v in jobs.items() if not (AUDIO_DIR / a.rsplit('/', 1)[-1]).exists()}

    # 备份旧音频（一次性，便于回退到 say 版本）
    backup_dir = ROOT / "backups/audios-say-2026-12-06"
    if not only_missing and not backup_dir.exists():
        backup_dir.mkdir(parents=True, exist_ok=True)
        for f in AUDIO_DIR.glob("*.m4a"):
            shutil.copy2(f, backup_dir / f.name)
        print(f"旧音频已备份：{backup_dir}（{len(list(backup_dir.glob('*.m4a')))} 个）")

    tmp = Path(tempfile.mkdtemp(prefix="tts_edge_"))
    sem = asyncio.Semaphore(3)  # 免费端点并发保守，避免 403/限流
    ok = fail = 0

    async def worker(audio: str, text: str, rate: str):
        nonlocal ok, fail
        name = audio.rsplit("/", 1)[-1]
        async with sem:
            mp3 = tmp / name.replace(".m4a", ".mp3")
            if not await synth_one(text, rate, mp3):
                fail += 1
                return
            target = AUDIO_DIR / name
            if not mp3_to_m4a(mp3, target):
                fail += 1
                return
            ok += 1
            if ok % 15 == 0:
                print(f"  已完成 {ok}/{len(jobs)} …")

    await asyncio.gather(*(worker(a, t, r) for a, (t, r) in jobs.items()))

    shutil.rmtree(tmp, ignore_errors=True)
    print(f"合成完成：成功 {ok} 个，失败 {fail} 个")
    if fail:
        print("失败项可重跑：python3 tools/tts_edge.py --missing")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
