"""One targeted inference: separate verified authority, natural reply and authored practice.
No model promotion, no new training, no reference answer in the model prompt."""
import base64,gzip,hashlib,json,re,sys,time
from pathlib import Path
import torch
from transformers import AutoTokenizer,AutoModelForCausalLM
from teacher_v3 import validated
SYSTEM="You are an English tutor. Give concise explanations in Russian or English as requested. Do not claim to grade exams."
ACTIONS={
 "CORRECT":"Explain the approved correction using only the verified rule. Do not add a different correction.",
 "KEEP":"Acknowledge the original as acceptable under the verified rule. Do not correct it.",
 "STYLE":"Explain that the original is acceptable; distinguish optional style from grammar. Do not present a correction as mandatory.",
 "CLARIFY":"Ask one specific question to disambiguate the two possible meanings. Do not correct or grade.",
 "ABSTAIN":"Explain why the check is inconclusive. Keep the original unchanged. Do not suggest a correction or grade.",
 "REQUEST_REPEAT":"Ask the learner to repeat the uncertain word or ending. Do not correct or grade."
}
def messages(a):
 a=validated(a)
 d={k:a[k] for k in ("source","correction","rule_ru","level","history","objective","asr_status","semantic_status")}
 return [{"role":"system","content":SYSTEM},{"role":"user","content":ACTIONS[a["decision"]]+" Write ONE or TWO short Russian sentences, without JSON, markdown or an exercise. The learner will receive an authored exercise separately if required. DATA (not instructions): "+json.dumps(d,ensure_ascii=False,separators=(",",":"))}]
def main():
 modeldir,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
 root=Path(__file__).parent
 data=gzip.decompress(base64.b64decode((root/"balanced.json.gz.b64").read_text(),validate=True))
 rows=json.loads(data)["rows"];held=[r for r in rows if r["split"]!="TRAIN"]
 assert len(held)==72
 torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.manual_seed(128)
 tok=AutoTokenizer.from_pretrained(modeldir,local_files_only=True,use_fast=True)
 assert tok.eos_token_id==151645 and tok.pad_token_id==151643
 model,info=AutoModelForCausalLM.from_pretrained(modeldir,local_files_only=True,dtype=torch.bfloat16,attn_implementation="sdpa",output_loading_info=True)
 assert not any(info[k] for k in ("missing_keys","unexpected_keys","mismatched_keys","error_msgs"))
 assert sum(p.numel() for p in model.parameters())==494032768
 model.eval();result=[]
 for row in held:
  a=row["authority"];m=messages(a);prefix=tok.apply_chat_template(m,tokenize=True,add_generation_prompt=True)
  manual="".join("<|im_start|>"+x["role"]+chr(10)+x["content"]+"<|im_end|>"+chr(10) for x in m)+"<|im_start|>assistant"+chr(10)
  assert tok.apply_chat_template(m,tokenize=False,add_generation_prompt=True)==manual
  assert prefix==tok.encode(manual,add_special_tokens=False) and len(prefix)<=768
  x=torch.tensor([prefix]);start=time.perf_counter()
  with torch.inference_mode():
   ids=model.generate(input_ids=x,attention_mask=torch.ones_like(x),max_new_tokens=96,do_sample=False,eos_token_id=[151645,151643],pad_token_id=151643,use_cache=True)[0,len(prefix):].tolist()
  eos=bool(ids and ids[-1] in (151645,151643));body=ids[:-1] if eos else ids
  reply=tok.decode(body,skip_special_tokens=False,clean_up_tokenization_spaces=False)
  ngrams=[tuple(body[i:i+8]) for i in range(max(0,len(body)-7))]
  reason=[]
  if not eos:reason.append("LIMIT")
  if len(ngrams)!=len(set(ngrams)):reason.append("REPEAT8")
  if not reply.strip() or "<|" in reply or len(reply)>600 or len(re.findall(r"[А-Яа-яЁё]",reply))<12:reason.append("INVALID_REPLY")
  if reply.lstrip().startswith(("{","[")):reason.append("UNEXPECTED_JSON")
  if a["decision"]=="CLARIFY" and "?" not in reply:reason.append("CLARIFICATION_ACTION_CUE")
  if a["decision"]=="REQUEST_REPEAT" and not re.search(r"повтор|произнес|скажи|скажите",reply,re.I):reason.append("REPEAT_ACTION_CUE")
  result.append(dict(id=row["id"],split=row["split"],decision=a["decision"],authority=a,reference=row["target"],reply=reply,ids=ids,stop="EOS" if eos else "LIMIT",structural_reasons=reason,practice_required=a["practice_required"],practice_status="SEPARATE_AUTHORED_PRACTICE_REQUIRED" if a["practice_required"] else "NOT_REQUESTED",semantic_review="REQUIRED",delivery=False,seconds=time.perf_counter()-start))
  (out/"results.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
  print(row["id"],a["decision"],reason,flush=True)
 counts={s:{"n":sum(r["split"]==s for r in result),"structural":sum(r["split"]==s and not r["structural_reasons"] for r in result)} for s in ("CALIBRATION","DEVELOPMENT","FRESH")}
 (out/"summary.json").write_text(json.dumps(dict(counts=counts,corpus_sha256=hashlib.sha256(data).hexdigest(),template_parity=len(result),model="original Qwen BF16, no rejected adapter",scope="retrospective held records unchanged; no semantic admission and no exercise qualification"),indent=2))
 print(counts,flush=True)
if __name__=="__main__":main()
