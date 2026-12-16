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
        with patch.object(rewrite,"_ask",side_effect=[raw,review]):
            draft = rewrite.adapt({},["другая тема"]*index)
        draft['voice']='m'
        return draft

    def test_formats(self):
        for i,fmt in enumerate(['quick','dialogue','example']):
            d = self.draft(i,{"index":3})
            self.assertEqual(d['format'],fmt)
            self.assertEqual(d['selected'],3)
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

    def test_limit(self):
        self.assertEqual(self.draft(0)["selection"],"length")

    def test_previous_script(self):
        old = dict(script="Проверь отклики.",title="Поиск",topic="Вакансии",voice="f")
        self.assertEqual(len(episode.plan(old)),2)
        self.assertIn('поиск',episode.plan(old)[-1]['text'])

if __name__=="__main__":
    unittest.main()
