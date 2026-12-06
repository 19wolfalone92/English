"""Local research admission journal. Not a distributed executor or trust boundary."""
import hashlib
import json
import re
import secrets
import sqlite3
import time
from dataclasses import dataclass, asdict

HEX = re.compile(r'[0-9a-f]{64}\Z')
ID = re.compile(r'[A-Za-z0-9_-]{1,80}\Z')
COMPONENTS = {'t5','bert','laya','qwen','hybrid'}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


@dataclass(frozen=True)
class Experiment:
    id: str
    component: str
    parent: str
    hypothesis: str
    config_sha256: str
    data_sha256: str
    evaluator_sha256: str
    seed: int
    gpu_count: int
    wall_seconds: int
    baseline: str

    def validate(self):
        if not ID.fullmatch(self.id) or self.component not in COMPONENTS:
            raise ValueError('bad identity')
        if not self.parent or not self.hypothesis.strip() or not self.baseline:
            raise ValueError('missing experiment metadata')
        if not all(HEX.fullmatch(v) for v in (self.config_sha256,self.data_sha256,self.evaluator_sha256)):
            raise ValueError('bad digest')
        if type(self.seed) is not int or type(self.gpu_count) is not int or not 0 <= self.gpu_count <= 4 or type(self.wall_seconds) is not int or not 1 <= self.wall_seconds <= 86400:
            raise ValueError('bad budget')


def gpu_plan(available, nccl_verified=False):
    """One host only. No fabricated GPU IDs; no DDP across Kaggle sessions."""
    ids=list(available)
    if len(set(ids))!=len(ids) or len(ids)>4 or any(not isinstance(i,str) or not i for i in ids):
        raise ValueError('bad inventory')
    jobs={}
    if ids: jobs['t5']=ids[:1]
    if len(ids)>1: jobs['laya_or_bert']=ids[1:2]
    if len(ids)>2: jobs['qwen']=ids[2:] if len(ids)==4 and nccl_verified else ids[2:3]
    if len(ids)==4 and not nccl_verified: jobs['independent_validation']=ids[3:4]
    return {'allocated':jobs,'queued':[c for c in ('t5','laya_or_bert','qwen') if c not in jobs], 'qwen_ddp':len(jobs.get('qwen',[]))==2}


class Governor:
    def __init__(self, path, *, approved_gpus, gpu_seconds_budget):
        self.path=str(path); self.gpus=tuple(approved_gpus)
        gpu_plan(self.gpus)
        if type(gpu_seconds_budget) is not int or gpu_seconds_budget<0: raise ValueError('bad quota')
        self.budget=gpu_seconds_budget
        with self.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS policy (id INTEGER PRIMARY KEY CHECK(id=1), inventory TEXT, budget INTEGER)')
            db.execute('INSERT OR IGNORE INTO policy VALUES(1,?,?)',(json.dumps(self.gpus),self.budget))
            if db.execute('SELECT inventory,budget FROM policy WHERE id=1').fetchone()!=(json.dumps(self.gpus),self.budget): raise ValueError('policy mismatch')
            db.execute('CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, manifest TEXT, digest TEXT, slots TEXT, reserved INTEGER, token TEXT, expires REAL, status TEXT, evidence TEXT)')

    def connect(self): return sqlite3.connect(self.path,timeout=10)

    def admit(self, spec, *, now=None, gpu_evidence=False, independent_evaluator=False):
        spec.validate()
        if not independent_evaluator: return None, 'INDEPENDENT_EVALUATOR_NOT_ADMITTED'
        if spec.gpu_count and not gpu_evidence: return None, 'GPU_NOT_ADMITTED'
        now=time.time() if now is None else now
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            if db.execute('SELECT 1 FROM runs WHERE id=?',(spec.id,)).fetchone(): return None,'DUPLICATE_ID'
            used={s for (slots,) in db.execute("SELECT slots FROM runs WHERE status='ACTIVE'") for s in json.loads(slots)}
            free=[s for s in self.gpus if s not in used]
            reserved=spec.gpu_count*spec.wall_seconds
            total=db.execute('SELECT COALESCE(SUM(reserved),0) FROM runs').fetchone()[0]
            if len(free)<spec.gpu_count or total+reserved>self.budget: return None,'CAPACITY_OR_BUDGET'
            token=secrets.token_hex(16); manifest=asdict(spec); slots=free[:spec.gpu_count]
            db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?,?,?)',(spec.id,json.dumps(manifest,sort_keys=True),digest(manifest),json.dumps(slots),reserved,token,now+spec.wall_seconds,'ACTIVE',None))
            return {'id':spec.id,'token':token,'slots':slots,'expires':now+spec.wall_seconds},'ADMITTED'

    def finish(self, id, token, *, status, evidence_sha256):
        # Terminal proof is supplied by caller; this local journal cannot verify remote termination.
        # No KEEP or release path is exposed before an independent evaluator is actually deployed.
        if status not in {'FAILED','DISCARDED','EVALUATION_PENDING'} or not HEX.fullmatch(evidence_sha256): raise ValueError('bad terminal status/evidence')
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            cur=db.execute("UPDATE runs SET status=?, evidence=? WHERE id=? AND token=? AND status='ACTIVE'",(status,evidence_sha256,id,token))
            return cur.rowcount==1

    def expired(self, now=None):
        # Expired reservations are not automatically reused: worker termination is not proven.
        now=time.time() if now is None else now
        with self.connect() as db:
            return [r[0] for r in db.execute("SELECT id FROM runs WHERE status='ACTIVE' AND expires<=? ORDER BY id",(now,))]
