import unittest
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
            self.assertIn("резюме",parts[-1]['text'])
            self.assertEqual(len(set(p['voice'] for p in parts)),2 if i==1 else 1)
            if i==1:
                self.assertEqual(''.join(p['voice'] for p in parts),'fmfmff')
            words = [dict(w,start=n*3,end=n*3+2,turn=n) for n,w in enumerate(parts)]
            cards = [c[2] for c in montage.cues(words)]
            self.assertEqual(cards[-1],"cta")
            self.assertIn("HH Автоотклик"," ".join(montage.events(words,subtitles._ts)))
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

    def test_previous_script(self):
        old = dict(script="Проверь отклики.",title="Поиск",topic="Вакансии",voice="f")
        self.assertEqual(len(episode.plan(old)),2)
        self.assertIn('поиск',episode.plan(old)[-1]['text'])

if __name__=="__main__":
    unittest.main()
