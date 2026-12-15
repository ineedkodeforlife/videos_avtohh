# Видео для соискателей

Один ролик — одна проблема, действие и пример. Ведущие чередуются. Подпись содержит памятку, упоминание бота в профиле и ссылку на источник. Фразу можно изменить через PROFILE_CTA.

## Запуск в GitHub

1. В Settings → Secrets and variables → Actions добавь секрет GROQ_API_KEY.
2. Открой Actions → Career videos → Run workflow. Первый запуск создаёт до двух роликов. Скачай архив career-videos в разделе Artifacts этого запуска.
3. Для отправки добавь секреты TELEGRAM_BOT_TOKEN и TELEGRAM_CHAT_ID. Открой чат с ботом и нажми Start. При ручном запуске отметь deliver.
4. Для ежедневной отправки в 10:00 по Москве создай в Variables переменную CAREER_DAILY_ENABLED со значением true. Время старта может зависеть от очереди GitHub. История отправок сохраняется в used.json. Пробные запуски без отправки историю в репозитории не меняют.

## Локальный запуск

Python 3.12, FFmpeg с libass, шрифт DejaVu Sans. Скопируй .env.example в .env и укажи ключи.

```bash
python -m pip install -r requirements.txt
python main.py sources --n 8
python main.py scripts --n 2
python main.py render
python main.py send
```

Перед монтажом можно отредактировать out/<id>/script.json. Файлы video.mp4 и caption.txt создаются рядом. Команда send отправляет все готовые ролики без отметки в истории. Для полного цикла используй python main.py daily --n 2 --deliver. Без --deliver файлы остаются локально.

Доступные источники через --source — all, habr (описания RSS хаба «Карьера»), reddit (посты из jobs, resumes, cscareerquestions), hh (четыре редакционные заметки по справке hh.ru в sources.py). Сетевые ленты могут ограничивать доступ. Добавь свой REDDIT_USER_AGENT для Reddit. Если свежих материалов нет, запуск сообщит об этом.

Голос по умолчанию — Edge TTS. Можно настроить Yandex SpeechKit или ElevenLabs в config.py через переменные окружения. Свои видео положи в backgrounds/, музыку в music/. При отсутствии файлов доступны процедурные фоны, Pixabay и музыка Openverse.

Озвучка и монтаж адаптированы из [reddit_stories](https://github.com/ineedkodeforlife/reddit_stories).

