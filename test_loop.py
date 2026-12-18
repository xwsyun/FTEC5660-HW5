"""Local checks for HW5. No network, no course data files."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import hw5 as h


class Model:
    def __init__(self, replies):
        self.replies = iter(replies)
        self.prompts = []

    def calls(self):
        return len(self.prompts)

    def invoke(self, messages):
        self.prompts.append(messages)
        return SimpleNamespace(content=next(self.replies))


def mistake(i=0):
    return {"correct": 0, "question": "What was the ratio of A to B in 2004?",
            "id": str(i), "report": "TABLE\n | 2004\nA | 8\nB | 4\n\nTEXT\nunused",
            "correct_answer": 2, "model_answer": 200}


class TestLoop(unittest.TestCase):
    def test_calculator(self):
        model = Model(['{"formula":"(45-60)/60*100"}', '{"formula":"(8/2)^(1/2)"}',
                       '{"formula":"1/0"}', '{"answer":"(135)"}', ''])
        for expected in [-25, 2, None, -135, None]:
            self.assertEqual(h.answer(model, "neutral", h.question_only(mistake())), expected)
        self.assertEqual(model.calls(), 5)

    def test_accept_reject_and_stop(self):
        analyst = Model([])
        creator = Model(['v1','v2','v3','unused'])
        learn, check = [mistake()], [mistake(9)]
        observed = []
        def fake_score(model, prompt, items):
            if items is learn:
                observed.append(prompt)
                return 0, [mistake()]
            return {h.INITIAL_INSTRUCTIONS:51, 'v1':89, 'v2':60, 'v3':90}[prompt], []
        with patch.object(h, 'score', fake_score):
            best, history = h.improve(analyst, creator, learn, check)
        self.assertEqual(best, 'v1')
        self.assertEqual(observed, [h.INITIAL_INSTRUCTIONS, 'v1'])
        self.assertEqual([r['kept'] for r in history], [True, True, False, False])
        self.assertEqual(creator.calls(), 3)
        self.assertIn('Mistake', creator.prompts[0][-1][1])
        self.assertNotIn('unused', creator.prompts[0][-1][1])

    def test_perfect_and_empty_optimizer_reply(self):
        for response, expected in [('perfect','perfect'),('',h.INITIAL_INSTRUCTIONS)]:
            creative = Model([response])
            with patch.object(h, 'score', side_effect=[(99, []),(0,[mistake()]),(100, [])]):
                best, _ = h.improve(Model([]),creative,[mistake()],[mistake()])
            self.assertEqual(best,expected)

    def test_hard_round_cap(self):
        c = Model(['a','b','c','d','e'])
        scores = [(5, [])]
        for i in range(1,6):
            scores.extend([(0,[mistake()]), (5+3*i, [])])
        with patch.object(h, 'score', side_effect=scores):
            best, history = h.improve(Model([]), c, [mistake()], [mistake()], 50)
        self.assertEqual((best,len(history)), ('e',6))

    def test_call_budget_and_zero_rounds(self):
        for count, rounds in [(1499,5), (0,0)]:
            with patch.object(h, 'score', return_value=(40, [])):
                best, hist = h.improve(SimpleNamespace(calls=lambda: count), Model([]),
                                       [mistake()],[mistake()],rounds)
            self.assertEqual((best,len(hist)),(h.INITIAL_INSTRUCTIONS,1))

if __name__ == '__main__':
    unittest.main()
