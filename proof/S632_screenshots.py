"""Capture S632 status controls and overview at 375 and 1280 px (TECHNICAL 5)."""
import subprocess
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'proof' / 'S632'
PORT = 4174
MOCK = r"""
localStorage.setItem('triage-board','board:demo');
const board = {
 id:'board:demo',source:'plan.md',space:'demo',scale:'scale:demo',ranking:'rank:demo',
 items:[
  {subject:'a',title:'Repair bridge',body:'Make the crossing safe.',link:'https://example.org/plan#L2',gone:false,status:null,'set-back':{value:'none',by:'page',at:1735272000000}},
  {subject:'b',title:'Restore lights',body:'The lamps are failing.',link:'https://example.org/plan#L4',gone:false,status:{value:'in-progress',by:'agent:builder',at:1735272000000}},
  {subject:'c',title:'Review crossings',body:'Check the busy intersections.',link:'https://example.org/plan#L6',gone:false,status:{value:'done',by:'page',at:1735272000000}},
  {subject:'d',title:'Old source task',body:'',link:'',gone:true,status:null}
 ],proposals:[],dimensions:[{id:'importance',name:'importance'},{id:'effort',name:'effort'}],
 ratings:[{subject:'a',score:5.4,quadrant:'do',cost:2,missing:[]},{subject:'b',score:4.2,quadrant:'schedule',cost:3,missing:[]}],
 order:[{subject:'a',title:'Repair bridge','score-milli':820,certainty:'likely',comparisons:2},{subject:'b',title:'Restore lights','score-milli':680,certainty:'likely',comparisons:1}],
 work:[], 'rater-profile':null,'comparer-profile':null,population:'people-first',basis:'both',
 'import-pending':0,'test-issue':null,'deliberation-roles':[],tested:[],carried:[],
 'legacy-confirmed':0,'legacy-holds':0,'legacy-pending':false,'legacy-updating':false,'legacy-issue':null,'triage-voice':'agent:local/triage'
};
window.watane={on:()=>{},call:async(name,args)=>{
 if(name==='api.list-boards') return {ok:[{id:board.id,space:board.space,source:board.source}]};
 if(name==='api.continue-import') return {ok:true};
 if(name==='api.get') return {ok:JSON.parse(JSON.stringify(board))};
 if(name==='api.set-status') {
  const item=board.items.find(row=>row.subject===args.subject);
  item.status={value:args.status,by:'page',at:1735272000000};
  if(args.status==='done') board.order=board.order.filter(row=>row.subject!==args.subject);
  return {ok:null};
 }
 return {ok:null};
}};
"""


def main():
    OUT.mkdir(exist_ok=True)
    server = subprocess.Popen([str(ROOT/'ui-src/node_modules/.bin/vite'),'--host','127.0.0.1','--port',str(PORT)], cwd=ROOT/'ui-src', stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{PORT}/',timeout=1)
                break
            except Exception:
                time.sleep(.1)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
            for width in (375,1280):
                context=browser.new_context(viewport={'width':width,'height':900},device_scale_factor=1)
                context.add_init_script(MOCK)
                page=context.new_page()
                page.goto(f'http://127.0.0.1:{PORT}/')
                page.locator('.order .start-work').wait_for()
                page.locator('.order').screenshot(path=str(OUT/f'order-{width}.png'),animations='disabled')
                page.locator('.overview').screenshot(path=str(OUT/f'overview-{width}.png'),animations='disabled')
                page.locator('.done-items summary').click()
                page.locator('.overview').screenshot(path=str(OUT/f'done-{width}.png'),animations='disabled')
                page.screenshot(path=str(OUT/f'board-{width}.png'),animations='disabled',full_page=True)
                context.close()
                legacy_mock = MOCK.replace("'legacy-confirmed':0", "'legacy-confirmed':1").replace("'legacy-holds':0", "'legacy-holds':1").replace("'legacy-pending':false", "'legacy-pending':true")
                legacy = browser.new_context(viewport={'width': width, 'height': 900}, device_scale_factor=1)
                legacy.add_init_script(legacy_mock)
                older = legacy.new_page()
                older.goto(f'http://127.0.0.1:{PORT}/')
                older.locator('.legacy-notices summary').wait_for()
                older.screenshot(path=str(OUT/f'older-board-{width}.png'), animations='disabled', full_page=True)
                legacy.close()
                updating_mock = legacy_mock.replace("'legacy-updating':false", "'legacy-updating':true")
                updating = browser.new_context(viewport={'width': width, 'height': 900}, device_scale_factor=1)
                updating.add_init_script(updating_mock)
                active = updating.new_page()
                active.goto(f'http://127.0.0.1:{PORT}/')
                active.locator('.legacy-notices[open] button').wait_for()
                active.screenshot(path=str(OUT/f'older-board-updating-{width}.png'), animations='disabled', full_page=True)
                updating.close()
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == '__main__': main()
