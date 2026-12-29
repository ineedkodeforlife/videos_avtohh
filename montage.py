"""Timed vector illustrations, rendered by libass at video resolution."""
import re
import config
from episode import BOT_HANDLE

# keyword stems, headline, vector illustration in a 100x100 view box
ART = [
 ("резюме","Резюме","m 18 5 l 65 5 84 24 84 95 18 95 m 30 24 l 30 36 50 36 50 24 m 30 48 l 30 55 72 55 72 48 m 30 68 l 30 75 65 75 65 68"),
 ("фильтр","Фильтры поиска","m 5 12 l 95 12 60 55 60 83 40 94 40 55"),
 ("зарплат|оклад|доход|деньг","Зарплата","m 6 90 l 6 60 28 60 28 90 m 39 90 l 39 36 61 36 61 90 m 72 90 l 72 10 94 10 94 90"),
 ("собесед|интервью|рекрутер","Собеседование","m 4 10 l 96 10 96 75 46 75 22 94 22 75 4 75 m 19 30 l 19 38 81 38 81 30 m 19 48 l 19 56 61 56 61 48"),
 ("письм|сопровод","Почта","m 3 19 l 97 19 50 54 m 3 30 l 50 65 97 30 97 83 3 83"),
 ("отклик","Отклики","m 3 42 l 97 5 66 96 45 62 81 21 35 54"),
 ("ваканси","Вакансии","m 4 28 l 30 28 30 10 70 10 70 28 96 28 96 52 4 52 m 40 28 l 60 28 60 19 40 19 m 4 59 l 42 59 42 69 58 69 58 59 96 59 96 89 4 89"),
 ("поиск","Поиск","m 43 4 b 95 4 95 79 43 79  -8 79 -8 4 43 4 m 43 17 b 9 17 9 66 43 66 77 66 77 17 43 17 m 62 70 l 72 60 98 86 88 96"),
]
BOX="m 30 0 l 730 0 b 747 0 760 13 760 30 l 760 142 b 760 159 747 172 730 172 l 30 172 b 13 172 0 159 0 142 l 0 30 b 0 13 13 0 30 0"

def cues(words):
    from itertools import groupby
    used = set()
    for kind, group in groupby(words,key=lambda w:w.get('kind','tip')):
        part = list(group)
        a,b = part[0]['start'],part[-1]['end']
        if kind in ('bad','good','cta'):
            yield a,b+(.25 if kind=='cta' else 0),kind,None
        elif kind in ('tip','feedback'):
            last = config.TITLE_SECONDS
            for w in part:
                when = w['start']
                if when < last or b-when < 1.3 or len(used)>=5:
                    continue
                token = re.sub('[^а-яё]','',w['text'].lower())
                for pattern,label,icon in ART:
                    if label in ("Поиск","Фильтры поиска") and not re.search("работ|ваканси|должност", " ".join(x["text"].lower() for x in part)):
                        continue
                    if re.match(pattern,token) and label not in used:
                        used.add(label)
                        yield when,min(b,when+2.6),'topic',(label,icon)
                        last = when+4
                        break


def events(words,ts):
    lines = []
    for a,b,kind,art in cues(words):
        def add(x,y,color,value,size=0):
            style = rf"\an7\move({x},{y+30},{x},{y},0,165)\fad(105,100)\bord0\shad0\1c&H{color}&"
            style += rf"\fs{size}" if size else r"\p1"
            lines.append(f"Dialogue: 3,{ts(a)},{ts(b)},Word,,0,0,0,,{{{style}}}{value}")
        accent = "B9F653"
        if kind=="bad":
            label,sub,accent = "Слабый пример","ЧТО МОЖНО УЛУЧШИТЬ","8181FF"
            icon = "m 12 23 l 23 12 50 39 77 12 88 23 61 50 88 77 77 88 50 61 23 88 12 77 39 50"
        elif kind=="good":
            label,sub = "Удачный пример","ТАК ПОНЯТНЕЕ"
            icon = "m 4 52 l 17 39 39 61 82 13 96 25 40 85"
        elif kind=="cta":
            add(160,200,"352018",BOX)
            add(206,221,"FFFFFF","Сервис автооткликов в Telegram-боте",32)
            add(206,278,accent,BOT_HANDLE,53)
            continue
        else:
            label,icon = art
            sub = "ПОИСК РАБОТЫ"
        add(160,200,"352018",BOX)
        add(202,236,accent,icon)
        add(342,220,"FFFFFF",label,60)
        add(345,295,accent,sub,36)
    if len({w.get('voice') for w in words})>1:
        for x,role in [(280,"РЕКРУТЕР"),(800,"КАНДИДАТ")]:
            lines.append(rf"Dialogue: 2,{ts(0)},{ts(words[-1]['end'])},Word,,0,0,0,,{{\pos({x},1084)\fs38\bord4\shad0}}{role}")
    return lines


def effects(words,path):
    import wave
    import numpy as np
    rate = 44100
    samples = np.zeros(int((words[-1]["end"]+1)*rate))
    for a,b,kind,_ in cues(words):
        notes = {"bad":[335,245],"good":[590,885],"topic":[670],"cta":[495,740]}[kind]
        for i,hz in enumerate(notes):
            start = int((a+.09*i)*rate)
            t = np.arange(int(.21*rate))/rate
            samples[start:start+len(t)] += .068*np.sin(2*np.pi*hz*t)*np.exp(-20*t)*np.minimum(t*180,1)
    with wave.open(str(path),"wb") as stream:
        stream.setparams((1,2,rate,0,"NONE","NONE"))
        stream.writeframes((samples*32767).astype('<i2').tobytes())
