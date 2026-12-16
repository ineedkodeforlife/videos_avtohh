import hashlib
import json
from pathlib import Path

import config
import render as rnd
import tts


def narrate(job: Path, segments: list[tuple[str, str]], target=None) -> list[dict]:
    """Озвучка с кешем: повторно платим только если текст изменился.

    segments — куски текста по порядку, у каждого свой голос ("m" / "f").
    """
    script = " ".join(text for text, _ in segments)
    voices = "".join(g for _, g in segments)
    profile = (config.YANDEX_VOICES, config.YANDEX_SPEED) if tts.engine() == "yandex" else ""
    h = hashlib.md5(f"v5{profile}{segments}{target}|{script}|{voices}|{tts.engine()}|{config.MAX_PAUSE}|{config.SPEED}".encode()).hexdigest()
    wfile, audio = job / "words.json", job / "voice.mp3"
    if wfile.exists() and audio.exists():
        cached = json.loads(wfile.read_text(encoding="utf-8"))
        if cached.get("hash") == h and all("pos" in w for w in cached["words"]):
            return cached["words"]
    print("  озвучка...")
    # длинный кусок движок может не принять целиком — режем его на части того же голоса
    pieces = [(piece, gender, turn) for turn,(text,gender) in enumerate(segments) for piece in tts.pieces(text)]
    segments = [(p,g) for p,g,_ in pieces]
    use_edge = len(set(voices)) > 1 and tts.engine() == "eleven" and not config.ELEVEN_VOICE_ID_F
    files = [job / f"voice_{i}.mp3" for i in range(len(segments))]
    chunks = [tts._edge(text, f, config.EDGE_VOICES[gender]) if use_edge else tts.synthesize(text, f, gender) for (text, gender), f in zip(segments, files)]
    if not all(chunks):
        raise RuntimeError("Нет таймингов одной из реплик. Проверь сервис озвучки.")
    # склеиваем куски и переводим время и позиции слов в общие для всего текста
    words, t0, pos0 = [], 0.0, 0
    for (text, gender, turn), chunk, dur in zip(pieces, chunks, rnd.join_voice(files, audio)):
        words += [{**w, "turn":turn, "voice":gender, "start": w["start"] + t0, "end": w["end"] + t0, "pos": w["pos"] + pos0} for w in chunk]
        t0, pos0 = t0 + dur, pos0 + len(text) + 1
    words = rnd.trim_pauses(audio, words)
    # ролик должен уложиться в MAX_SECONDS: если озвучка длиннее — ускоряем её сильнее обычного
    limit = config.MAX_SECONDS - rnd.TAIL - 0.3
    before = rnd.duration(audio)
    factor = max(before / limit, config.SPEED)
    if target:
        preferred = min(config.MAX_SPEEDUP, max(0.92, before / target[1], min(config.SPEED, before / target[0])))
        factor = max(before / limit, preferred)
    if factor > config.MAX_SPEEDUP:
        audio.unlink()
        raise RuntimeError(f"текст слишком длинный: {len(script.split())} слов, "
                           f"сократи script примерно до {config.MAX_WORDS}")
    if factor > config.SPEED:
        print(f"  ускоряю озвучку в {factor:.2f} раза, чтобы уложиться в {config.MAX_SECONDS} c")
    if abs(factor-1) > .001:
        rnd.speed_up(audio, factor)
        scale = rnd.duration(audio) / before   # по факту, а не по расчёту
        words = [{**w, "start": w["start"] * scale, "end": w["end"] * scale} for w in words]
    wfile.write_text(json.dumps({"hash": h, "words": words}, ensure_ascii=False), encoding="utf-8")
    return words


