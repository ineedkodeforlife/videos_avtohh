"""Shared narration plan and copy-ready Shorts caption."""
import re
BOT_HANDLE = "@hhappplicationbot"

CTA = ("Чтобы сэкономить время на откликах, воспользуйтесь сервисом автооткликов. "
       "Ссылку на него найдёте в описании профиля.")


def caption(draft):
    tag = " #поискработы"
    for key in ("caption", "title", "topic"):
        text = re.sub(r"https?://\S+|#\w+|[<>]", "", draft.get(key) or "", flags=re.I)
        text = " ".join(text.split())
        if not text or re.search(r"ссылк|в профиле|описани[ие] профиля|автоотклик|t\.me/|@\w", text, re.I):
            continue
        if len((text + tag).encode("utf-16-le")) <= 200:
            return text + tag
    return "Как сэкономить время при поиске работы?" + tag


def plan(draft):
    parts = draft.get('parts') or [dict(kind='tip', text=draft['script'])]
    fmt = draft.get('format')
    result = []
    for part in parts + [dict(kind='cta', text=CTA)]:
        voice = draft['voice']
        if fmt == 'sketch':
            voice = 'f' if part['kind'] in ('hook','promise','returning','reaction') else 'm'
        elif fmt == 'dialogue':
            voice = 'm' if part['kind'] in ('bad','good') else 'f'
        text = part['text'].strip()
        if not text.endswith(('.', '!', '?','…')):
            text += '.'
        result.append(dict(part,voice=voice,text=text))
    return result
