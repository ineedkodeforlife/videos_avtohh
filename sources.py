"""Открытые ленты и редакционные заметки по справке hh.ru."""
import hashlib
import html
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

import requests

import config

GUIDES = [
    ("search", "Поиск по названию вакансии", "https://hh.ru/article/25295",
     'Для поиска по названию используй NAME:("аналитик данных" OR "data analyst"). '
     'Кавычки задают фразу, OR соединяет варианты. Скопируй этот запрос в подпись.'),
    ("resume", "Как показать свой опыт в резюме", "https://hh.ru/article/kak-sostavit-rezyume",
     "Сопоставь задачу вакансии с реальным опытом. Пример замены фразы «делал отчёты» — "
     "«Собрал в Power BI дашборд продаж по регионам для сравнения плана и факта»."),
    ("letter", "Что написать в сопроводительном письме", "https://feedback.hh.ru/knowledge-base/article/1846",
     "Поясни интерес к конкретной позиции и покажи один пример своей работы по требованию вакансии."),
    ("views", "Отклики смотрят без приглашений", "https://feedback.hh.ru/knowledge-base/article/00226",
     "В разделе «Отклики» виден статус «Резюме просмотрено». Он не раскрывает причины решения. "
     "Совет редакции — сравнить задачи трёх похожих вакансий с первыми пунктами своего резюме."),
]
FEEDS = {
    "habr": "https://habr.com/ru/rss/hubs/career/articles/all/?fl=ru",
    "reddit": "https://www.reddit.com/r/jobs+resumes+cscareerquestions/top.rss?t=week&limit=50",
}
TOPIC = re.compile(r"резюме|ваканси|собеседован|отклик|поиск работы|найти работу|трудоустрой|"
                   r"интервью|оффер|сопроводительн|resume|résumé|interview|job search|"
                   r"applications?|recruiter|cover letter|job offer", re.I)


def feed(name):
    if name == "hh":
        for key, title, url, body in GUIDES:
            yield dict(id="hh-" + key, title=title, url=url, text=body)
        return
    try:
        response = requests.get(FEEDS[name], timeout=20, headers={"User-Agent": config.REDDIT_USER_AGENT})
        response.raise_for_status()
        root = ET.fromstring(response.content)
    except (requests.RequestException, ET.ParseError) as error:
        print(name, error)
        return
    for node in root.findall(".//item") + root.findall("{*}entry"):
        title = node.findtext("{*}title") or ""
        link = node.find("{*}link")
        if link is None:
            continue
        url = (link.get("href") or link.text or "").strip().split("?")[0].split("#")[0]
        if not re.match(r"https://(?:www\.)?(?:habr\.com|reddit\.com)/", url):
            continue
        match = re.search(r"/(?:articles|comments)/([a-z0-9]+)/?", urlsplit(url).path)
        if not match:
            continue
        body = node.findtext("{*}content") or node.findtext("description") or ""
        body = body.split("<!-- SC_ON -->")[0]
        body = " ".join(html.unescape(re.sub("<[^>]+>", " ", body)).split())[:4000]
        if len(body) >= 70 and TOPIC.search(title + " " + body[:900]):
            yield dict(id=name + "-" + match[1], title=title[:250], url=url, text=body)


def candidates(source, known):
    if source in ("bank", "all"):
        yield from bank(known)
        if source == "bank":
            return
    names = ("hh", "habr", "reddit") if source == "all" else (source,)
    feeds = [feed(name) for name in names]
    seen = set(known)
    while feeds:
        for stream in feeds.copy():
            item = next(stream, None)
            if item is None:
                feeds.remove(stream)
            elif item["id"] not in seen:
                seen.add(item["id"])
                yield item


def bank(known):
    rows = (config.ROOT / "topics.txt").read_text(encoding="utf-8-sig").splitlines()
    for column in zip(*(line.split("|")[1:] for line in rows), strict=True):
        for row, title in zip(rows, column):
            uid = "bank-" + hashlib.sha256(title.encode()).hexdigest()[:16]
            if uid not in known:
                yield dict(id=uid, title=title, category=row.split("|")[0], url="",
                           text="Редакционная тема. Покажи условный пример, без вымышленных фактов.")
