import unittest
import config, sources, compare
from unittest.mock import patch
import rewrite, episode, montage, subtitles


class StudioTest(unittest.TestCase):
    def draft(self,index,review=None):
        raw = dict(title="Что писать в резюме?",topic="Опыт в резюме",caption="Приведи пример.",
                   hooks=["Что писать в резюме?", "Какие задачи ты решал?", "Опыта мало?", "Как показать результат?", "Чем подтвердить навык?"],
                   bad="Готовил отчёты.",good="Собрал отчёт по продажам.",
                   feedback="Для кого ты готовил отчёт?",
                   tip="Укажи одну задачу и объясни, кто использовал результат и зачем.")
        raw["hook"]=raw.pop("hooks")[0]
        post=dict(title=["Моя история","Собеседование","Резюме"][index])
        alt=dict(raw,hook="Как показать свой опыт в резюме?")
        with patch.object(rewrite,"_ask",side_effect=[dict(variants=[raw,alt]),review]):
            draft = rewrite.adapt(post,[])
        if draft:
            draft['voice']='m'
        return draft

    def test_formats(self):
        for i,fmt in enumerate(['quick','dialogue','example']):
            d = self.draft(i,{"index":1,"bridge":"resume"})
            self.assertEqual(d['format'],fmt)
            self.assertEqual(d['selected'],1)
            parts = episode.plan(d)
            self.assertEqual([p['kind'] for p in parts].count('cta'),1)
            self.assertIn("сервисом автооткликов",parts[-1]['text'])
            self.assertEqual(len(set(p['voice'] for p in parts)),2 if i==1 else 1)
            if i==1:
                self.assertEqual(''.join(p['voice'] for p in parts),'fmfmff')
            words = [dict(w,start=n*3,end=n*3+2,turn=n) for n,w in enumerate(parts)]
            cards = [c[2] for c in montage.cues(words)]
            self.assertEqual(cards[-1],"cta")
            self.assertIn("@hhappplicationbot"," ".join(montage.events(words,subtitles._ts)))
            if i:
                self.assertLess(cards.index("bad"),cards.index("good"))

    def test_editor(self):
        self.assertIsNone(self.draft(0,{"skip":True}))
        with self.assertRaises(ValueError):
            self.draft(0,{"index":3,"bridge":"time"})
        with patch.object(rewrite,"_exhausted",set()),patch.object(rewrite.config,"LLM_MODELS",["one"]):
            with self.assertRaises(rewrite.LimitError):
                self.draft(0)

    def test_technical(self):
        with patch.object(rewrite,"_ask") as ask:
            self.assertIsNone(rewrite.adapt(dict(title="Объясни поведение горутин на собеседовании"),[]))
            ask.assert_not_called()
        for phrase in ["wg.Wait()", "HR", "СУБД", "горутин", "100"]:
            raw=dict(title="Поиск",topic="Поиск",caption="Совет",hook="Как начать поиск работы?",
                     tip="Проверь своё резюме и укажи в нём "+phrase)
            self.assertIsNone(rewrite.candidate(raw,"quick",[]))

    def test_topic(self):
        topics=[]
        pool=rewrite.ranked([dict(title=x) for x in ["Оклад","Резюме","Собеседование"]],topics)
        for title in ["Собеседование","Резюме","Оклад"]:
            self.assertEqual(next(pool)["title"],title)
            topics.append(title)

    def test_card(self):
        def labels(line):
            words=[dict(text=t,start=i+5,end=i+6,kind="tip") for i,t in enumerate(line.split())]
            return [c[3][0] for c in montage.cues(words)]
        self.assertEqual(labels("отправляют данные через канал"),[])
        self.assertEqual(labels("отправь резюме на почту"),["Резюме"])

    def test_bank(self):
        rows = list(sources.candidates("bank", set()))
        self.assertEqual(len(rows), 200)
        self.assertEqual(len({p["title"] for p in rows}), 200)
        self.assertEqual(len({p["id"] for p in rows}), 200)
        self.assertEqual([rewrite.category(p) for p in rows], rewrite.ROTATION * 10)
        self.assertEqual(list(sources.bank({rows[0]["id"]})), rows[1:])
        self.assertIsNone(rewrite.category(dict(title="Три задачи с технического собеседования по теме обработки данных")))

    def test_compare(self):
        post = next(sources.bank(set()))
        with patch.object(config, "api_key", return_value="test"), patch.object(
                rewrite, "adapt", side_effect=[None, ValueError()] + [None] * (len(config.MODELS)-2)) as adapt:
            rows = list(compare.compare([post]))
        self.assertEqual(len(rows), len(config.MODELS))
        for call, model in zip(adapt.call_args_list, config.MODELS.values()):
            self.assertEqual(call.args, (post, []))
            self.assertEqual(call.kwargs["models"], [model])

    def test_speaker(self):
        raw = dict(title="Собеседование", topic="Встреча", caption="Вопросы",
                   hook="Рекрутер: «Когда вы готовы выйти?»", bad="Кандидат: Скоро.",
                   feedback="Что значит скоро?", good="Через две недели.", tip="Назовите срок.")
        draft = rewrite.candidate(raw, "dialogue", [])
        self.assertEqual(draft["parts"][0]["text"], "Когда вы готовы выйти?")
        self.assertNotIn("Кандидат",draft["script"])
        raw["feedback"] = "«Что значит скоро?»."
        self.assertEqual(rewrite.candidate(raw,"dialogue",[])["parts"][2]["text"],"Что значит скоро?")
        raw["good"] = "Потому что…"
        self.assertIsNone(rewrite.candidate(raw,"dialogue",[]))

    def test_api(self):
        with patch.object(rewrite.requests, "post") as send, patch.object(config, "api_key", return_value="test"):
            send.return_value.status_code = 200
            send.return_value.json.return_value = {"choices":[{"message":{"content":'{"skip":true}'}}]}
            for name, model in config.MODELS.items():
                self.assertTrue(rewrite.query(model, "Тест", {})["skip"])
                body = send.call_args.kwargs["json"]
                if name=="nemotron":
                    self.assertEqual(body["reasoning_effort"], "none")
                    self.assertNotIn("chat_template_kwargs", body)
                self.assertIn("JSON",body["messages"][0]["content"])
                self.assertIn("api.groq.com" if name=="groq" else "integrate.api.nvidia.com", send.call_args.args[0])

    def test_previous_script(self):
        old = dict(script="Проверь отклики.",title="Поиск",topic="Вакансии",voice="f")
        self.assertEqual(len(episode.plan(old)),2)
        self.assertIn('сервисом автооткликов',episode.plan(old)[-1]['text'])

if __name__=="__main__":
    unittest.main()
