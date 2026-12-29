import unittest
from unittest.mock import patch
import duo, episode, puppet, rewrite

class Show(unittest.TestCase):
    def test_caption(self):
        for bad in ("Ссылка в описании", "Ссылка в профиле", "Я"*100, "😀"*50):
            self.assertEqual(episode.caption(dict(caption=bad,title="Когда ждать ответ?")), "Когда ждать ответ? #поискработы")
        self.assertEqual(episode.caption(dict(caption="Попроси срок.")), "Попроси срок. #поискработы")

    def test_skit(self):
        raw=dict(title="Когда ждёшь ответ",topic="Интервью",caption="Попроси срок",
                 hook="Вы сейчас проходите другие собеседования?",reply="Да, общаюсь с двумя компаниями.",
                 promise="До пятницы точно отвечу!", later="Три месяца спустя",returning="Когда сможете выйти?",
                 mirror="До пятницы точно отвечу!",reaction="В эту пятницу?",punchline="В ту же, что и вы.")
        def ask(model,prompt,data):
            if "draft" in data: return raw
            if "variants" in data:
                assert data["variants"][0]["later"] == raw["later"]
                return dict(reviews=[dict(index=0,scores=[21,19,17,14,9,8],reject=False,reason="Хорошая шутка")])
            return dict(variants=[raw])
        with patch.object(duo.config,"api_key",return_value="test"),patch.object(rewrite,"query",ask):
            draft=duo.adapt(dict(title="Собеседование"),[],sketch=True)
        self.assertNotIn(raw["later"],draft["script"])
        parts=episode.plan(dict(draft,voice="f"))
        self.assertEqual([p["voice"] for p in parts],list("fmffmfmm"))
        self.assertEqual(parts[-1]["text"],episode.CTA)
        self.assertIsNone(rewrite.candidate(dict(raw,later="A"*50),"sketch",[]))

        self.assertIsNone(rewrite.candidate(dict(raw,punchline="Какую пятницу?"),"sketch",[]))
        self.assertIsNone(rewrite.candidate(dict(raw,promise=""),"sketch",[]))

    def test_frames(self):
        for g in 'fm':
            for n in range(5):
                for k in range(6):
                    self.assertEqual(puppet.pose(g,n,k).size,(720,720))

    def test_mouth(self):
        w=dict(text="О",start=0,end=1)
        self.assertEqual(puppet.viseme(w,.2,0),0)
        self.assertEqual(puppet.viseme(w,.2,.6),3)
        self.assertEqual(puppet.viseme(w,2,.6),0)
