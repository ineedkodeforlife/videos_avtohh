"""Shared plan for synthesis, visuals and post text."""
import re

def plan(draft):
    topic = (draft['topic']+' '+draft['title']).lower()
    if draft.get('bridge'):
        cta = BRIDGES[draft['bridge']]
    elif re.search('резюм|навык|опыт',topic):
        cta = 'Проверить резюме можно в боте «Эйч-эйч Автоотклик».'
    elif re.search('интервью|собесед|рекрутер',topic):
        cta = 'Пока готовишься к интервью, отклики можно поручить боту «Эйч-эйч Автоотклик».'
    elif re.search('фильтр|поиск|ваканси',topic):
        cta = 'Настроил поиск? Автоматизируй отклики с ботом «Эйч-эйч Автоотклик».'
    else:
        cta = 'Сэкономить время на откликах поможет бот «Эйч-эйч Автоотклик».'
    cta += ' Ссылка в профиле.'
    parts = draft.get('parts') or [dict(kind='tip',text=draft['script'])]
    if draft.get('format')=='sketch':
        return [dict(p,voice='f' if p['kind'] in ('hook','promise','returning','reaction') else 'm') for p in parts]
    result = []
    for part in parts+[dict(kind='cta',text=cta)]:
        voice = draft['voice']
        if draft.get('format')=='dialogue':
            voice = 'm' if part['kind'] in ('bad','good') else 'f'
        text = part['text'].strip()
        if not text.endswith(('.', '!', '?','…')):
            text += '.'
        result.append(dict(part,voice=voice,text=text))
    return result

BRIDGES = {
    "resume":"Перед отправкой проверь резюме в боте «Эйч-эйч Автоотклик».",
    "interview":"Пока готовишься к собеседованию, отклики можно поручить боту «Эйч-эйч Автоотклик».",
    "salary":"Хочешь сравнить предложения? С откликами поможет бот «Эйч-эйч Автоотклик».",
    "search":"Подобрал вакансии? Поручи отклики боту «Эйч-эйч Автоотклик».",
    "time":"А чтобы тратить меньше времени на отклики, попробуй бот «Эйч-эйч Автоотклик».",
}
