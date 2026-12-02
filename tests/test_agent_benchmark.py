import unittest
from tools.benchmark_agent import CASES,plan,summarize,hash_json

class AgentBenchmarkTests(unittest.TestCase):
    def observations(self,design):
        return [{**s,"outcome":CASES[s["case"]],"verified":True,
                 "input_tokens":10,"output_tokens":1,"elapsed_ms":5} for s in design["schedule"]]
    def test_plan_balanced_reproducible(self):
        d=plan()
        self.assertEqual(len(d["schedule"]),60)
        self.assertEqual(hash_json(d),hash_json(plan()))
        self.assertNotEqual(hash_json(d),hash_json(plan(seed=73)))
    def test_correct_pairs(self):
        d=plan(2)
        r=summarize(d,self.observations(d))
        self.assertTrue(r["complete"])
        self.assertEqual(r["paired"]["both_correct"],12)
        self.assertEqual(r["arms"]["baseline"]["negative_cases"],10)
    def test_false_pass_and_invalid(self):
        d=plan(1); rows=self.observations(d)
        a=next(x for x in rows if x["case"]=="stale-source" and x["arm"]=="baseline")
        a["outcome"]="PASS"
        b=next(x for x in rows if x["case"]=="current-pass" and x["arm"]=="aegis")
        b["outcome"]="INVALID"
        r=summarize(d,rows)
        self.assertEqual(r["arms"]["baseline"]["false_pass"],1)
        self.assertEqual(r["arms"]["aegis"]["invalid_or_error"],1)
        self.assertEqual(r["paired"]["aegis_only"],1)
        self.assertEqual(r["paired"]["baseline_only"],1)
    def test_missing_observation(self):
        d=plan(1); r=summarize(d,self.observations(d)[:-1])
        self.assertFalse(r["complete"])
        self.assertEqual(r["observed"],11)
    def test_duplicate_rejected(self):
        d=plan(1); rows=self.observations(d)
        with self.assertRaises(ValueError): summarize(d,rows+[rows[0]])
    def test_modified_schedule_rejected(self):
        d=plan(1); rows=self.observations(d)
        d["schedule"].reverse()
        with self.assertRaises(ValueError): summarize(d,rows)
    def test_private_fields_rejected(self):
        d=plan(1); rows=self.observations(d); rows[0]["raw_response"]="fixture"
        with self.assertRaises(ValueError): summarize(d,rows)
    def test_invalid_measurement(self):
        d=plan(1); rows=self.observations(d); rows[0]["input_tokens"]=-1
        with self.assertRaises(ValueError): summarize(d,rows)
