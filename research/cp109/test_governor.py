import concurrent.futures
import tempfile
import unittest
from pathlib import Path
from governor import Experiment, Governor, gpu_plan

D='a'*64

def spec(id, count=1, seconds=100):
    return Experiment(id,'laya','cp108','test hypothesis',D,D,D,42,count,seconds,'baseline')

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.path=Path(self.temp.name)/'journal.sqlite';self.g=Governor(self.path,approved_gpus=['0','1'],gpu_seconds_budget=400)
    def tearDown(self): self.temp.cleanup()
    def admit(self,id,count=1,seconds=100,**kwargs):
        return self.g.admit(spec(id,count,seconds),gpu_evidence=True,independent_evaluator=True,**kwargs)
    def test_plan(self):
        self.assertEqual(gpu_plan([])['allocated'],{});self.assertFalse(gpu_plan(['0','1','2','3'])['qwen_ddp']);self.assertTrue(gpu_plan(['0','1','2','3'],True)['qwen_ddp'])
    def test_admission_blocks_without_evidence(self):
        self.assertEqual(self.g.admit(spec('a'))[1],'INDEPENDENT_EVALUATOR_NOT_ADMITTED');self.assertEqual(self.g.admit(spec('a'),independent_evaluator=True)[1],'GPU_NOT_ADMITTED')
    def test_concurrent(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex: results=list(ex.map(lambda i:self.admit(str(i)),range(8)))
        accepted=[x for x,s in results if s=='ADMITTED'];self.assertEqual(len(accepted),2);self.assertEqual(len(set(x['slots'][0] for x in accepted)),2)
    def test_expired_not_reused(self):
        self.admit('a',2,now=0);self.assertEqual(self.g.expired(100),['a']);self.assertEqual(self.admit('b',now=101)[1],'CAPACITY_OR_BUDGET')
    def test_fencing_and_duplicate(self):
        a,_=self.admit('a');self.assertFalse(self.g.finish('a','bad',status='FAILED',evidence_sha256=D));self.assertTrue(self.g.finish('a',a['token'],status='DISCARDED',evidence_sha256=D));self.assertFalse(self.g.finish('a',a['token'],status='FAILED',evidence_sha256=D));self.assertEqual(self.admit('a')[1],'DUPLICATE_ID')
    def test_budget_persists(self):
        a,_=self.admit('a',2,200);self.g.finish('a',a['token'],status='EVALUATION_PENDING',evidence_sha256=D);self.g=Governor(self.path,approved_gpus=['0','1'],gpu_seconds_budget=400);self.assertEqual(self.admit('b')[1],'CAPACITY_OR_BUDGET')
    def test_no_promotion(self):
        a,_=self.admit('a');self.assertRaises(ValueError,self.g.finish,'a',a['token'],status='KEEP',evidence_sha256=D)
    def test_policy_conflict(self):
        self.assertRaises(ValueError,Governor,self.path,approved_gpus=['0','1'],gpu_seconds_budget=500)
    def test_invalid_budget(self):
        self.assertRaises(ValueError,self.g.admit,spec('a',5))

if __name__=='__main__': unittest.main()
