import unittest
from unittest.mock import patch

import requests
import duo


class DuoTest(unittest.TestCase):
    def generate(self, down=None, initial=21, final=20, reject=False):
        def query(model, prompt, data):
            if model == down:
                raise requests.Timeout()
            if "variants" in data:
                hook = final if len(data["variants"]) == 1 else initial
                return dict(reviews=[dict(index=i, scores=[hook,18,16,12,8,7],
                                          reason="Уточнить сроки", reject=reject)
                                     for i in range(len(data["variants"]))])
            if "draft" in data:
                return dict(data["draft"], tip="Спросите, когда ждать ответ и как с вами свяжутся.")
            return dict(variants=[dict(title="Ответ",topic="Встреча",caption="Совет",hook=q,
                                       tip="Уточните срок решения в конце разговора с рекрутером.")
                                  for q in ["Когда напомнить о себе?", "Как долго ждать ответа?"]])
        with patch.object(duo.config, "LLM_MODELS", ["a","b"]), patch.object(
                duo.config, "api_key", return_value="key"), patch.object(duo.rewrite,"query",query):
            return duo.adapt(dict(id="bank-test",title="Сроки",category="story"),[])

    def test_cross(self):
        d = self.generate()
        self.assertEqual(len(d["evaluations"]),5)
        for v in d["evaluations"][:4]:
            self.assertNotEqual(v["author_model"],v["review_model"])
        self.assertEqual(d["stage"],"review")

    def test_timeout(self):
        for model in ["a","b"]:
            d = self.generate(down=model)
            self.assertNotEqual(d["author_model"],model)
            self.assertEqual(d["review_model"],d["author_model"])

    def test_gate(self):
        self.assertIsNone(self.generate(initial=10,final=10))
        self.assertIsNone(self.generate(reject=True))
        self.assertEqual(self.generate(initial=10,final=19)["stage"],"final")

    def test_company_count(self):
        d = dict(format="dialogue",title="",topic="",caption="",parts=[
            dict(kind="bad",text="В пяти компаниях"),dict(kind="good",text="В двух компаниях")])
        self.assertTrue(duo.contradiction(d))
        d["parts"][1]["text"]="В пяти компаниях на разных этапах"
        self.assertFalse(duo.contradiction(d))

    def test_invalid_score(self):
        for val in [True, 26, -1, 21.3]:
            self.assertIsNone(duo.score(dict(scores=[val,20,20,15,10,10],reject=False,reason="ok")))
