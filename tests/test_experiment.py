import tempfile
import unittest
from pathlib import Path
from frontier import store, experiment
from frontier.tasks import dataset, fingerprint
from frontier.memory import Memory
from frontier.providers import DeterministicProvider

class LabTests(unittest.TestCase):
    def test_reproducibility(self):
        self.assertEqual(fingerprint(dataset(10,8)), fingerprint(dataset(10,8)))
        self.assertNotEqual(fingerprint(dataset(10,8)), fingerprint(dataset(11,8)))

    def test_verified_memory(self):
        for case in dataset(2,12):
            evidence = Memory(case.events).retrieve(case.subject,case.field,"verified")
            answer = DeterministicProvider().answer(case.question,case.subject,case.field,evidence)
            self.assertEqual(answer.text,case.expected)

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            with store.connect(Path(tmp)/"lab.db") as db:
                provider = DeterministicProvider()
                rid = experiment.run(db,provider,10,8)
                r = experiment.report(db,rid)
                self.assertEqual(r["metrics"]["verified"]["accuracy"],1)
                self.assertEqual(r["metrics"]["history"]["accuracy"],.5)
                self.assertEqual(r["metrics"]["window"]["accuracy"],.25)
                self.assertEqual(r["paired_vs_window"]["verified"]["paired_n"],8)
                a = store.approve(db,rid,"verified","reviewer","synthetic evidence")
                with self.assertRaises(ValueError):
                    experiment.validate(db,provider,a,10,8,300)
                held = experiment.validate(db,provider,a,11,8,300)
                self.assertEqual(experiment.report(db,held)["metrics"]["verified"]["accuracy"],1)
                with self.assertRaises(ValueError):
                    experiment.run(db,provider,10,8,max_calls=1)

    def test_error_accounting(self):
        class Broken(DeterministicProvider):
            def answer(self,*args):
                raise RuntimeError("secret")
        with store.connect(":memory:") as db:
            r = experiment.report(db,experiment.run(db,Broken(),10,4))
            self.assertEqual(r["metrics"]["verified"]["errors"],4)
            self.assertEqual(r["metrics"]["verified"]["accuracy"],0)
            self.assertNotIn("secret",str(list(db.execute("SELECT error FROM results"))))

if __name__ == "__main__":
    unittest.main()
