import json,threading,datetime,os
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
ASSETS=Path(os.environ.get("WOLFIE_ASSETS",ROOT.parent/"app/src/main/assets"))
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ASSETS)))
threading.Thread(target=server.serve_forever,daemon=True).start()
try:
 with sync_playwright() as p:
  args={"headless":True}
  if os.environ.get("CHROMIUM"):args["executable_path"]=os.environ["CHROMIUM"]
  browser=p.chromium.launch(**args)
  page=browser.new_page(viewport={"width":360,"height":820})
  errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
  page.clock.install(time=datetime.datetime(2026,1,1,12,tzinfo=datetime.timezone.utc))
  page.goto(f"http://127.0.0.1:{server.server_port}/index.html",wait_until="networkidle")
  def state():return page.evaluate("JSON.parse(localStorage.getItem('wolfie-progress')||'{}')")
  # Actual course route: checked wrong grammar and reading answer, assisted listening.
  month=page.locator(".course-month").nth(2)
  if not month.evaluate("(e)=>e.open"):month.locator("summary").click()
  page.locator('[data-course="60"]').click()
  page.locator("#begin-course").click()
  page.locator("#study-context").click()
  page.locator('[data-ctx-tab="grammar"]').click()
  idx,correct,nopt=page.evaluate("()=>{const p=window.WOLFIE_CONTEXT.packs.find(x=>x.day===61);const i=p.grammar.exercises.findIndex(e=>e[0]==='choice');return [i,p.grammar.exercises[i][3],p.grammar.exercises[i][2].length]}")
  page.locator(f'[name="ctx-g-{idx}"][value="{(correct+1)%nopt}"]').check()
  page.locator(f"#ctx-gcheck-{idx}").click()
  page.locator('[data-ctx-tab="reading"]').click()
  readcorrect,readn=page.evaluate("(()=>{const q=window.WOLFIE_CONTEXT.packs.find(x=>x.day===61).reading.questions[0];return [q[2],q[1].length]})()")
  page.locator(f'[name="ctx-mc-r0"][value="{(readcorrect+1)%readn}"]').check()
  page.locator("#ctx-mc-r0").click()
  page.locator('[data-ctx-tab="audio"]').click()
  page.locator("#ctx-transcript summary").click()
  ac=page.evaluate("window.WOLFIE_CONTEXT.packs.find(x=>x.day===61).listening[2]")
  page.locator(f'[name="ctx-mc-audio"][value="{ac}"]').check()
  page.locator("#ctx-mc-audio").click()
  events=state()["learnerPracticeV1"]["events"]
  assert len(events)==3 and [e[1] for e in events]==["grammar","reading","listening"],events
  assert [e[4] for e in events]==[False,False,True] and events[2][5],events
  page.reload(wait_until="networkidle")
  assert state()["learnerPracticeV1"]["events"]==events
  page.locator("#ctx-exit").click();page.locator("#study-exit").click()
  page.locator("#open-learner-review").click()
  assert page.get_by_text("Доступно: 0.",exact=False).count()==1
  page.clock.fast_forward(86400000)
  page.get_by_role("button",name="← Главная",exact=True).click()
  page.locator("#open-learner-review").click()
  assert page.get_by_text("Доступно: 3.",exact=False).count()==1
  sections=page.locator(".studio-card")
  assert sections.count()==3
  # The listening item must actually expose the original local audio, not its transcript.
  player=sections.locator("audio")
  assert player.count()==1
  page.wait_for_function("document.querySelector('.studio-card audio').readyState>=1")
  assert player.evaluate("(x)=>Number.isFinite(x.duration)&&x.duration>5")
  audio_section=sections.filter(has=page.locator("audio"))
  audio_section.locator("button").first.click()
  assert len(state()["learnerPracticeV1"]["events"])==3
  assert audio_section.get_by_text("Сначала прослушай запись полностью.").is_visible()
  # Grammar and reading review are real interactions; locate by authored prompt.
  g=page.evaluate(f"window.WOLFIE_CONTEXT.packs.find(x=>x.day===61).grammar.exercises[{idx}]")
  r=page.evaluate("window.WOLFIE_CONTEXT.packs.find(x=>x.day===61).reading.questions[0]")
  sections.filter(has=page.get_by_role("heading",name=g[1],exact=True)).get_by_role("button",name=g[2][g[3]],exact=True).click()
  sections.filter(has=page.get_by_role("heading",name=r[0],exact=True)).get_by_role("button",name=r[1][r[2]],exact=True).click()
  ev=state()["learnerPracticeV1"]["events"]
  assert len(ev)==5 and all(e[4] and not e[5] for e in ev[-2:])
  assert all(e[3]==events[0][3]+1 for e in ev[-2:])
  # Fixture: completed source selection, not actual neural inference. Exercise is
  # read from the frozen grammar quiz, not from any generated response.
  page.get_by_role("button",name="← Главная",exact=True).click()
  def teacher_turn(turn,source):
   return page.evaluate("""({turn,source})=>{
    const s=window.WOLFIE_KNOWLEDGE.corpus().find(x=>x.id===source);
    const digest='a'.repeat(64),transcript='I have a question.';
    if(!window.WOLFIE_RECOVERY.beginVoice({id:turn,transcript,topic:s.title,digest,locale:'en-US'}))return null;
    if(!window.WOLFIE_VOICE_HISTORY.save(transcript,transcript,source,s.examples[0],turn))return null;
    return window.WOLFIE_LEARNER_BRIDGE.practiceForVoice(turn);
   }""",{"turn":turn,"source":source})
  t1="v"+"1"*24
  q=teacher_turn(t1,"course:Present Simple")
  assert q and q["item"].startswith("quiz:") and len(q["options"])>=2,q
  correct=page.evaluate("(id)=>Object.values(window.WOLFIE_GRAMMAR_QUIZ).flat().find(x=>'quiz:'+x.id===id).correct",q["item"])
  assert not page.evaluate("({t,i})=>window.WOLFIE_LEARNER_BRIDGE.recordVoicePractice(t,i,0).saved",{"t":t1,"i":"quiz:invented"})
  res=page.evaluate("({t,i,c})=>window.WOLFIE_LEARNER_BRIDGE.recordVoicePractice(t,i,c)",{"t":t1,"i":q["item"],"c":(correct+1)%len(q["options"])})
  assert res["saved"] and not res["correct"],res
  assert not page.evaluate("({t,i,c})=>window.WOLFIE_LEARNER_BRIDGE.recordVoicePractice(t,i,c).saved",{"t":t1,"i":q["item"],"c":correct})
  # The next turn prioritises the actual weak exercise (not a fixed response).
  t2="v"+"2"*24
  q2=teacher_turn(t2,"course:Present Simple")
  assert q2["item"]==q["item"]
  assert page.evaluate("({t,i,c})=>window.WOLFIE_LEARNER_BRIDGE.recordVoicePractice(t,i,c).saved",{"t":t2,"i":q2["item"],"c":correct})
  after=state()["learnerPracticeV1"]
  assert len(after["events"])==7 and after["events"][-1][5] and after["state"]["level"]=="UNASSESSED"
  page.reload(wait_until="networkidle")
  assert state()["learnerPracticeV1"]==after
  assert not errors,errors
  print(json.dumps({"status":"PASS","real_browser_course_events":3,"real_browser_spaced_review":2,"audio_guard":"PASS; original audio metadata; no completion asserted","fixture_teacher_exercises":2,"no_duplicate_or_forged_practice":True,"persisted_reload":True,"scope":"host browser; virtual next-day clock; fixture neural selection; no Android or model qualification"}))
  browser.close()
finally:server.shutdown();server.server_close()
