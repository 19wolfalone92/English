import asyncio,threading,json,datetime
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'app/src/main/assets'
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
async def main():
 server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ASSETS)))
 threading.Thread(target=server.serve_forever,daemon=True).start()
 try:
  async with async_playwright() as p:
   browser=await p.chromium.launch(headless=True)
   ctx=await browser.new_context(viewport={'width':360,'height':820})
   page=await ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   await page.clock.install(time=datetime.datetime(2026,1,1,12,tzinfo=datetime.timezone.utc))
   await page.goto(f'http://127.0.0.1:{server.server_port}/index.html',wait_until='networkidle')
   saved=lambda:page.evaluate("JSON.parse(localStorage.getItem('wolfie-progress'))")
   await page.locator('#open-foundations').click()
   await page.locator('button.course-day').first.click()
   await page.get_by_role('button',name='Грамматика',exact=True).click()
   select=page.locator('.foundation-shell select').first
   await select.select_option('0')
   await page.get_by_role('button',name='Проверить',exact=True).first.click()
   st=await saved()
   L=st['learnerPracticeV1'];assert len(L['events'])==1 and not L['events'][0][4],L
   assert L['state']['level']=='UNASSESSED'
   # Reload the real UI, use recovered lesson; verify exact journal readback.
   await page.reload(wait_until='networkidle')
   assert (await saved())['learnerPracticeV1']==L
   await page.locator('.foundation-shell').get_by_role('button',name='← Карта A0–B2').click()
   await page.get_by_role('button',name='← Главная',exact=True).click()
   await page.locator('#open-learner-review').click()
   assert await page.get_by_text('Доступно: 0.',exact=False).count()==1
   await page.clock.fast_forward(86400000)
   await page.get_by_role('button',name='← Главная',exact=True).click()
   await page.locator('#open-learner-review').click()
   await page.get_by_role('button',name='is',exact=True).click()
   st=await saved();events=st['learnerPracticeV1']['events']
   assert len(events)==2 and events[1][4] and not events[1][5],events
   assert events[1][3]==events[0][3]+1
   assert st['learnerPracticeV1']['state']['items']['grammar:foundation-v1-001:g']['stage']==1
   await page.get_by_role('button',name='← Главная',exact=True).click()
   # Actual contextual course route and checked grammar exercise.
   day=61;month=page.locator('.course-month').nth((day-1)//30)
   if not await month.evaluate('(e)=>e.open'):await month.locator('summary').click()
   await page.locator(f'[data-course="{day-1}"]').click()
   await page.locator('#begin-course').click()
   await page.locator('#study-context').click()
   await page.locator('[data-ctx-tab="grammar"]').click()
   k=await page.evaluate("""()=>{const p=window.WOLFIE_CONTEXT.packs.find(x=>x.day===61);const i=p.grammar.exercises.findIndex(e=>e[0]==='choice');return [i,p.grammar.exercises[i][3]]}""")
   await page.locator(f'[name="ctx-g-{k[0]}"][value="{k[1]}"]').check()
   await page.locator(f'#ctx-gcheck-{k[0]}').click()
   st=await saved();assert len(st['learnerPracticeV1']['events'])==3
   assert st['learnerPracticeV1']['events'][-1][1]=='grammar'
   assert st['learnerPracticeV1']['events'][-1][2].startswith('mission-v2-061:')
   assert st['learnerPracticeV1']['events'][-1][4]
   # Writing draft is deliberately excluded from objective grading.
   await page.locator('[data-ctx-tab="writing"]').click()
   await page.locator('#ctx-writing').fill('I am practising my English.')
   assert len((await saved())['learnerPracticeV1']['events'])==3
   await page.reload(wait_until='networkidle')
   assert await page.locator('#ctx-writing').input_value()=='I am practising my English.'
   assert len((await saved())['learnerPracticeV1']['events'])==3
   assert not errors,errors
   await ctx.close();await browser.close()
   print('PASS: foundation wrong answer, actual persisted journal, spaced review next day, contextual grammar, ungraded free writing, reload recovery')
 finally:server.shutdown();server.server_close()
if __name__=='__main__':asyncio.run(main())
