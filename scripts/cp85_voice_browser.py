"""Browser-only lifecycle qualification. Mock bridge events, never neural inference evidence."""
import asyncio, json, threading, pathlib
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.async_api import async_playwright
ROOT=pathlib.Path('candidate/app/src/main/assets').resolve()
OUT=pathlib.Path('voice-ui-evidence');OUT.mkdir(exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
BRIDGE="""window.__voiceCalls=[];window.__busy=false;
window.WolfieLocal={
 inventory:()=>JSON.stringify({audio:[],models:[{digest:'a'.repeat(64),bytes:491400032}],native:true}),
 gecAvailable:()=>true,speechPackReady:()=>true,operationBusy:()=>window.__busy,
 whisperStartFor:id=>{window.__busy=true;__voiceCalls.push(['record',id]);},
 whisperStop:()=>__voiceCalls.push(['end']),
 reviewGec:(s,id)=>{window.__busy=true;__voiceCalls.push(['gec',s,id]);},
 generateTutor:(d,p,id)=>{window.__busy=true;__voiceCalls.push(['llm',d,p,id]);},
 piperSpeakFor:(s,l,id)=>{window.__busy=true;__voiceCalls.push(['tts',s,l,id]);},
 cancel:()=>{__voiceCalls.push(['cancel']);},
 stopLocalSpeech:()=>{}
};"""
async def main():
 server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)));threading.Thread(target=server.serve_forever,daemon=True).start()
 results=[]
 try:
  async with async_playwright() as p:
   browser=await p.chromium.launch(headless=True)
   for width in (360,700):
    ctx=await browser.new_context(viewport={'width':width,'height':820});await ctx.add_init_script(BRIDGE)
    page=await ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    async def state(s):await page.wait_for_function("(s)=>document.querySelector('#voice-tutor')?.dataset.voiceState===s",arg=s,timeout=5000)
    async def call(kind):return await page.evaluate("(kind)=>__voiceCalls.filter(x=>x[0]===kind).at(-1)",kind)
    async def ev(t,v=''):await page.evaluate("([t,v])=>WOLFIE_LOCAL_EVENT(t,v)",[t,v])
    async def idle():await page.evaluate("()=>{__busy=false;WOLFIE_LOCAL_EVENT('idle','');}")
    await page.goto(f'http://127.0.0.1:{server.server_port}/index.html',wait_until='load')
    await page.locator('#local-tools-button').click();await state('ready')
    await page.locator('#voice-record').click();await state('recording')
    rec=await call('record');assert rec and rec[1].startswith('v')
    assert await page.locator('#local-generate').is_disabled()
    await ev('voice-asr-recording:'+rec[1]);await page.locator('#voice-end').click();await state('recognizing')
    await ev('voice-asr-done:'+rec[1],'She needs a instrument.');await idle();await state('recognized')
    assert await page.locator('#voice-transcript').input_value()=='She needs a instrument.'
    await page.locator('#voice-topic').fill('Why do we choose a and an by sound?')
    await page.locator('#voice-process').click();await state('gec')
    gec=await call('gec');assert gec[1]=='She needs a instrument.'
    await ev('gec-done:'+gec[2],'She needs an instrument.');await state('gec-idle');assert await call('llm') is None
    await idle();await state('llm');llm=await call('llm')
    opts=json.loads(llm[2].split('DATA=',1)[1])['source_options']
    selected=next(x for x in opts if x['id'] in ('rule:article-sound','rule:phonetic-article'))
    await ev('knowledge-start:'+llm[3]);await ev('knowledge-token:'+llm[3],json.dumps({'id':selected['id']}));await ev('knowledge-done:'+llm[3]);await state('llm-idle')
    assert await call('tts') is None;await idle();await state('tts');tts=await call('tts')
    assert tts[1]==selected['examples'][0]
    await ev('voice-tts-playing:'+tts[3]);await state('playing')
    assert not await page.evaluate("!!WOLFIE_VOICE_HISTORY.read()")
    await idle();await ev('voice-tts-done:'+tts[3]);await state('complete')
    saved=await page.evaluate('WOLFIE_VOICE_HISTORY.read()')
    assert saved['status']=='ungraded' and saved['transcript']==gec[1] and saved['source']==selected['id']
    assert await page.locator('#local-generate').is_enabled()
    await page.screenshot(path=str(OUT/f'complete-{width}.png'))
    await page.reload(wait_until='load');await page.locator('#local-tools-button').click();await state('ready')
    assert await page.evaluate('WOLFIE_VOICE_HISTORY.read()')==saved
    await page.locator('#voice-transcript').fill('I am learning English.');await page.locator('#voice-process').click();await state('gec')
    gec=await call('gec');await page.locator('#voice-cancel').click();await state('cancelled')
    await ev('gec-done:'+gec[2],'I am learning English.');await idle();await state('cancelled')
    assert await page.evaluate('WOLFIE_VOICE_HISTORY.read()')==saved
    assert await page.locator('#local-generate').is_enabled()
    assert not errors,errors
    results.append({'width':width,'record_to_confirm':True,'ordered_gec_llm_tts':True,'wait_until_idle':True,'no_save_before_playback':True,'verified_reload':True,'cancel_stale_event_no_save':True,'controls_restored':True,'page_errors':errors,'scope':'browser with simulated bridge events only'})
    await ctx.close()
   await browser.close()
 finally:server.shutdown();server.server_close()
 (OUT/'results.json').write_text(json.dumps(results,indent=2));print(json.dumps(results))
if __name__=='__main__':asyncio.run(main())
