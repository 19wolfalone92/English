"""Actual browser DOM and persisted draft; bridge stub tests readiness, not neural execution."""
from pathlib import Path
import asyncio,json,threading,os
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from playwright.async_api import async_playwright
PIN='74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db'
ROOT=Path(__file__).resolve().parents[1]
ASSETS=Path(os.environ.get('WOLFIE_TEST_ASSETS',ROOT/'app/src/main/assets'))
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
async def main():
 server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ASSETS)))
 threading.Thread(target=server.serve_forever,daemon=True).start()
 try:
  async with async_playwright() as pw:
   browser=await pw.chromium.launch(executable_path=os.environ.get('WOLFIE_CHROMIUM') or None,headless=True,args=['--no-sandbox'])
   for label,models,busy,native,expected in [
    ('missing-draft-single-qualified',[{'digest':PIN,'bytes':491400032}],False,True,PIN),
    ('missing-draft-multiple',[{'digest':PIN,'bytes':491400032},{'digest':'b'*64,'bytes':1}],False,True,''),
    ('missing-draft-unqualified',[{'digest':'b'*64,'bytes':1}],False,True,''),
    ('missing-draft-empty',[],False,True,''),
    ('busy',[{'digest':PIN,'bytes':491400032}],True,True,PIN),
    ('native-unavailable',[{'digest':PIN,'bytes':491400032}],False,False,PIN)]:
    ctx=await browser.new_context();page=await ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    await page.goto(f'http://127.0.0.1:{server.server_port}/index.html',wait_until='networkidle')
    await page.evaluate('''([models,busy,native])=>{window.calls=[];window.WolfieLocal={inventory:()=>JSON.stringify({models,audio:[],native}),gecAvailable:()=>true,speechPackReady:()=>true,operationBusy:()=>busy,reviewGec:(...a)=>calls.push(a),cancel:()=>{},stopLocalSpeech:()=>{}};}''',[models,busy,native])
    assert await page.evaluate('''WOLFIE_RECOVERY.beginVoice({id:'v0123456789abcdef01234567',transcript:'He has a red coat.',topic:'Articles',digest:'a'.repeat(64),locale:'en-GB'})''')
    before=await page.evaluate("localStorage.getItem('wolfie-progress')")
    await page.locator('#local-tools-button').click()
    assert await page.locator('#local-model-select').input_value()==expected,label
    assert await page.locator('#voice-transcript').input_value()=='He has a red coat.'
    assert await page.evaluate("localStorage.getItem('wolfie-progress')")==before
    assert await page.evaluate('calls.length')==0
    assert await page.locator('#voice-tutor').get_attribute('data-voice-state')=='recovered'
    # explicit new confirmation only, no automatic inference
    await page.locator('#voice-process').click()
    ok=bool(expected and not busy and native)
    assert await page.evaluate('calls.length')==int(ok),label
    if ok:
     assert await page.evaluate("WOLFIE_RECOVERY.readVoiceDraft().digest")==PIN
     assert await page.evaluate('calls[0][0]')=='He has a red coat.'
    else:
     assert await page.evaluate("localStorage.getItem('wolfie-progress')")==before
     assert await page.locator('#voice-tutor').get_attribute('data-voice-state')=='recovered'
    assert not errors,errors
    await ctx.close();print('PASS',label)
   await browser.close()
 finally:server.shutdown();server.server_close()
if __name__=='__main__':asyncio.run(main())
