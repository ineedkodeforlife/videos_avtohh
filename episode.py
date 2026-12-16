"""Shared plan for synthesis, visuals and post text."""
import re

def plan(draft):
    topic = (draft['topic']+' '+draft['title']).lower()
    if re.search('резюм|навык|опыт',topic):
        cta = 'Проверить резюме можно в боте «Эйч-эйч Автоотклик».'
    elif re.search('интервью|собесед|рекрутер',topic):
        cta = 'Пока готовишься к интервью, отклики можно поручить боту «Эйч-эйч Автоотклик».'
    elif re.search('фильтр|поиск|ваканси',topic):
        cta = 'Настроил поиск? Автоматизируй отклики с ботом «Эйч-эйч Автоотклик».'
    else:
        cta = 'Сэкономить время на откликах поможет бот «Эйч-эйч Автоотклик».'
    cta += ' Ссылка в профиле.'
    parts = draft.get('parts') or [dict(kind='tip',text=draft['script'])]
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
