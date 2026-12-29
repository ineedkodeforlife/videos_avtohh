"""Подготовка карьерных видео и отправка в Telegram."""
import argparse
import itertools
import json
from pathlib import Path

import config
import duo
import episode
import render
import rewrite
import sources
import subtitles
import telegram
from voice import narrate


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def prepare(args, history, pending):
    known = set(history) | {job.name for job in pending}
    posts = sources.candidates(args.source, known)
    if args.command == "sources":
        for post in itertools.islice(posts, args.n):
            print(post["title"], post["url"])
        return
    if not any(config.api_key(m) for m in config.LLM_MODELS):
        raise RuntimeError("Укажи NVIDIA_API_KEY" if config.nvidia(config.LLM_MODELS[0]) else "Укажи GROQ_API_KEY")
    topics = [topic for topic in history.values() if topic]
    topics.extend(read(job / "script.json")["topic"] for job in pending)
    needed = args.n
    misses = 0
    for post in itertools.islice(rewrite.ranked(itertools.islice(posts, 60), topics), max(16, args.n)):
        try:
            sketch = config.SHOW_STYLE == "sketch" or (config.SHOW_STYLE=="mixed"
                      and (args.n-needed)%2==0 and misses<3)
            if config.VIDEO_MODEL == "duo":
                draft = duo.adapt(post, topics, sketch=sketch)
            else:
                draft = rewrite.adapt(post, topics)
        except ValueError as error:
            print(error)
            continue
        if not draft:
            misses += 1
            if post["id"].startswith("bank-"):
                continue
            history[post["id"]] = None
            write(config.STATE, history)
            continue
        misses = 0
        draft["voice"] = "f" if draft.get("format") == "dialogue" or len(topics) % 2 else "m"
        draft["source"] = {key: post[key] for key in ("id", "url", "title")}
        job = config.OUT_DIR / post["id"]
        job.mkdir(exist_ok=True)
        write(job / "script.json", draft)
        pending.append(job)
        topics.append(draft["topic"])
        print(job, draft["title"])
        needed -= 1
        if not needed:
            break
    if needed == args.n and not pending:
        raise RuntimeError("Нет новых подходящих материалов")


def build(job, draft):
    video = job / "video.mp4"
    cartoon = config.SHOW_STYLE != "classic" or draft.get("format")=="sketch"
    stamp = job / "visual_style"
    style = "puppet_v2" if cartoon else "classic"
    if not video.exists() or not stamp.exists() or stamp.read_text()!=style:
        voice = draft["voice"]
        parts = episode.plan(draft)
        write(job / "plan.json", parts)
        words = narrate(job, [(p["text"],p["voice"]) for p in parts], draft.get("target_seconds"))
        for w in words:
            w["kind"] = parts[w["turn"]]["kind"]
        if not words:
            raise RuntimeError("Нет таймингов озвучки")

        write(job / "timeline.json", words)
        if cartoon:
            import puppet
            puppet.render(job,draft,words)
        else:
            subtitles.write_ass(words, draft["title"], job / "subs.ass")
            render.render(job, voice)
        stamp.write_text(style)
        (job / "speaker.mov").unlink(missing_ok=True)
    caption = job / "caption.txt"
    if not caption.exists() or not (job / "caption_v5").exists():
        lines = [draft["caption"], "Автоотклик — ссылка в профиле." if draft.get("format")=="sketch" else episode.plan(draft)[-1]["text"].replace("Эйч-эйч", "HH") if config.CTA.startswith("Другие разборы") else "HH Автоотклик — " + config.CTA, "#поискработы", draft["source"]["url"]]
        caption.write_text("\n\n".join(filter(None, lines)), encoding="utf-8")
        (job / "caption_v5").touch()
    print(video)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["sources", "scripts", "render", "send", "daily"])
    parser.add_argument("--source", choices=["bank", "all", "hh", "habr", "reddit"], default="bank")
    parser.add_argument("--n", type=int, default=2)
    parser.add_argument("--deliver", action="store_true", help="Отправить видео после daily")
    args = parser.parse_args()
    if args.n < 1:
        parser.error("--n должно быть положительным")
    deliver = args.command == "send" or (args.command == "daily" and args.deliver)
    if deliver and not telegram.configured():
        parser.error("Нужны TELEGRAM_BOT_TOKEN и TELEGRAM_CHAT_ID")
    for folder in (config.OUT_DIR, config.BACKGROUNDS_DIR, config.MUSIC_DIR):
        folder.mkdir(exist_ok=True)
    history = read(config.STATE)
    pending = [path.parent for path in sorted(config.OUT_DIR.glob("*/script.json"))
               if not history.get(path.parent.name)]
    if args.command in ("sources", "scripts", "daily"):
        prepare(args, history, pending)
        if args.command != "daily":
            return
    for job in pending:
        draft = read(job / "script.json")
        if args.command != "send":
            build(job, draft)
        if deliver and (job / "video.mp4").exists():
            caption = (job / "caption.txt").read_text(encoding="utf-8")
            try:
                telegram.send_video(job / "video.mp4", caption)
            except Exception as error:
                raise RuntimeError(f"Ошибка Telegram: {type(error).__name__}") from None
            history[job.name] = draft["topic"]
            write(config.STATE, history)


if __name__ == "__main__":
    main()
