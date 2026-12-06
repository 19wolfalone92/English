import unittest
from arbiter import QUESTIONS, decide, shadow_predict


def positive():
    return {k: {'choice':'yes','probabilities':{'yes':.98,'no':.01,'unclear':.01}} for k in QUESTIONS}


class TestArbiter(unittest.TestCase):
    def run_gate(self, a=None, **kw):
        opts = dict(threshold=.9, calibrated=True, complete=True, anchor_safe=True, explanation_present=True)
        opts.update(kw)
        return decide(positive() if a is None else a, **opts)

    def test_accept(self): self.assertEqual(self.run_gate().decision, 'ACCEPT')
    def test_uncalibrated(self): self.assertEqual(self.run_gate(calibrated=False).decision, 'ABSTAIN')
    def test_no_threshold(self): self.assertEqual(self.run_gate(threshold=None).decision, 'ABSTAIN')
    def test_truncation(self): self.assertEqual(self.run_gate(complete=False).decision, 'ABSTAIN')
    def test_anchors(self): self.assertEqual(self.run_gate(anchor_safe=False).decision, 'ABSTAIN')
    def test_missing_explanation(self): self.assertEqual(self.run_gate(explanation_present=False).decision, 'ABSTAIN')
    def test_clean(self):
        a=positive(); a['error']={'choice':'no','probabilities':{'yes':.01,'no':.98,'unclear':.01}}
        self.assertEqual(self.run_gate(a).decision, 'REJECT')
    def test_meaning(self):
        a=positive(); a['meaning']={'choice':'no','probabilities':{'yes':.01,'no':.98,'unclear':.01}}
        self.assertEqual(self.run_gate(a).reason, 'MEANING_NEGATIVE')
    def test_nan(self):
        a=positive(); a['correct']['probabilities']['yes']=float('nan')
        self.assertEqual(self.run_gate(a).reason, 'INVALID_BACKEND_OUTPUT')
    def test_missing(self): self.assertEqual(self.run_gate({}).decision, 'ABSTAIN')
    def test_low_confidence(self):
        a=positive(); a['necessary']={'choice':'yes','probabilities':{'yes':.6,'no':.2,'unclear':.2}}
        self.assertEqual(self.run_gate(a).decision, 'ABSTAIN')
    def test_backend_review(self):
        a=positive(); a['necessary']['route']='review'
        self.assertEqual(self.run_gate(a).decision, 'ABSTAIN')
    def test_order(self):
        class Backend:
            def predict(self,state,qs):
                a=positive()
                if next(iter(qs['error']['criteria']))=='unclear':
                    a['error']={'choice':'no','probabilities':{'yes':.01,'no':.98,'unclear':.01}}
                return {'answers':a,'usage':{'truncated':False,'state_tokens_dropped':0}}
        self.assertEqual(shadow_predict(Backend(),'state',threshold=.9,calibrated=True,anchor_safe=True,explanation_present=True).reason,'OPTION_ORDER_DISAGREEMENT')
    def test_backend_failure(self): self.assertEqual(shadow_predict(None,'state').decision,'ABSTAIN')

if __name__ == '__main__': unittest.main()
