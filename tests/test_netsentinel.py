import unittest
from netsentinel import *
class TestNetSentinel(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.model=read_json(BASE/"models/weights.json")
    def test_adaptation(self):
        events=demo_cases()[2]["events"]
        self.assertEqual(triage(events[:2],self.model)["hypothesis"],"optical_failure")
        self.assertEqual(triage(events,self.model)["hypothesis"],"congestion")
    def test_duplicate_invariance(self):
        events=demo_cases()[0]["events"]
        self.assertEqual(predict(events,self.model),predict(events[:-1],self.model))
        self.assertEqual(triage(events,self.model)["duplicate_alerts"],1)
    def test_empty(self): self.assertEqual(triage([],self.model)["status"],"provisional")
    def test_unknown(self):
        event=raw_event("new_signal","edge-01","Fabric",0)
        self.assertEqual(triage([event],self.model)["unrecognized_signals"],["new_signal"])
    def test_blast_radius(self):
        self.assertIn("app-pay",downstream("wan-01"))
        self.assertNotIn("app-ops",downstream("fw-01"))
    def test_benchmark(self):
        m=evaluation(read_json(BASE/"data/test.json"),self.model)
        self.assertGreater(m["complete_evidence_accuracy"],m["first_alert_accuracy"])
        self.assertEqual(m,read_json(BASE/"metrics.json"))
    def test_bad_input(self):
        with self.assertRaises(ValueError): normalize([{"source":"unknown"}])
if __name__=="__main__": unittest.main()
