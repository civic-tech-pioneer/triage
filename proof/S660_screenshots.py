"""Capture S660 order and unlocked-value overview at 375 and 1280 px (TECHNICAL 5)."""
import subprocess
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'proof' / 'S660'
PORT = 4177
MOCK = r"""
localStorage.setItem('triage-board','board:demo');
window.board = {
 id:'board:demo',source:'plan.md',space:'demo',scale:'scale:demo',ranking:'rank:demo',
 items:[
  {subject:'a',title:'Repair bridge',body:'Make the crossing safe.',link:'https://example.org/plan#L2',gone:false,status:null},
  {subject:'b',title:'Restore lights',body:'The lamps are failing.',link:'https://example.org/plan#L4',gone:false,status:null},
  {subject:'c',title:'Paint signs',body:'Improve visibility.',link:'https://example.org/plan#L6',gone:false,status:null},
  {subject:'d',title:'Clear drains',body:'Stop flooding.',link:'https://example.org/plan#L8',gone:false,status:null},
  {subject:'e',title:'Repair steps',body:'Make access safe.',link:'https://example.org/plan#L10',gone:false,status:null}
 ],blockers:[{blocker:'a',blocked:'b',by:'agent:builder',at:1735272000000},{blocker:'d',blocked:'b',by:'page',at:1735272000001},{blocker:'e',blocked:'b',by:'page',at:1735272000002},{blocker:'b',blocked:'c',by:'page',at:1735272000003}],proposals:[],dimensions:[{id:'importance',name:'importance'},{id:'effort',name:'effort'}],
 ratings:[{subject:'a',score:4.0,quadrant:'do',cost:3,missing:[],'own-value':3,'unlocked-value':9},{subject:'b',score:3.0,quadrant:'schedule',cost:3,missing:[],'own-value':9,'unlocked-value':0}],
 order:[{subject:'a',title:'Repair bridge','score-milli':820,certainty:'likely',comparisons:2},{subject:'b',title:'Restore lights','score-milli':680,certainty:'likely',comparisons:1},{subject:'c',title:'Paint signs','score-milli':500,certainty:'likely',comparisons:1},{subject:'d',title:'Clear drains','score-milli':470,certainty:'likely',comparisons:1},{subject:'e',title:'Repair steps','score-milli':450,certainty:'likely',comparisons:1}],
 work:[], 'rater-profile':null,'comparer-profile':null,population:'people-first',basis:'both',
 'import-pending':0,'test-issue':null,'deliberation-roles':[],tested:[],carried:[],
 'agent-set-omitted':0,'order-version':'1','legacy-confirmed':0,'legacy-holds':0,'legacy-pending':false,'legacy-updating':false,'legacy-issue':null,'triage-voice':'agent:local/triage'
};
if (localStorage.getItem('s660-overflow') === '1') board['agent-set-omitted'] = 2;
if (localStorage.getItem('s660-old') === '1') {
 board.dimensions = [{id:'importance',name:'importance'}];
 board.ratings[0]['unlocked-value'] = null;
}
window.watane={on:()=>{},call:async(name,args)=>{
 if(name==='api.list-boards') return {ok:[{id:board.id,space:board.space,source:board.source}]};
 if(name==='api.continue-import') return {ok:true};
 if(name==='api.get') return {ok:JSON.parse(JSON.stringify(board))};
 if(name==='api.order-version') return {ok:'1'};
 if(name==='api.set-blocker') { board.blockers=board.blockers.filter(row=>row.blocker!==args.blocker||row.blocked!==args.blocked); if(args.present) board.blockers.push({blocker:args.blocker,blocked:args.blocked,by:'page',at:1735272000000}); return {ok:null}; }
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
            browser = pw.chromium.launch(executable_path='/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None, args=['--no-sandbox'])
            for width in (375, 1280):
                context = browser.new_context(viewport={'width': width, 'height': 900}, device_scale_factor=1)
                context.add_init_script(MOCK)
                page = context.new_page()
                page.goto(f'http://127.0.0.1:{PORT}/')
                row = page.locator('.order li[data-subject="b"]')
                row.locator('.rating-detail-toggle').wait_for()
                summary = row.locator('.blocker-summary')
                assert 'blocked by Repair bridge' in summary.inner_text()
                assert '+2' in summary.inner_text()
                assert 'unlocks 1' in summary.inner_text()
                assert 'blocked by Repair bridge' in page.locator('.overview').inner_text()
                page.locator('.order').screenshot(path=str(OUT/f'order-{width}.png'), animations='disabled')
                assert 'value 3 + unlocks 9' in page.locator('.overview').inner_text()
                page.locator('.overview').screenshot(path=str(OUT/f'overview-{width}.png'), animations='disabled')
                page.locator('.overview-scroll').evaluate('(element) => { element.scrollLeft = element.scrollWidth; }')
                score_area = page.locator('.overview') if width == 375 else page.locator('.overview td:has(.unlocked-parts)')
                score_area.screenshot(path=str(OUT/f'overview-score-{width}.png'), animations='disabled')
                page.evaluate("localStorage.setItem('s660-old','1')")
                page.reload()
                page.get_by_text('Unlocked value needs effort scores', exact=False).wait_for()
                page.locator('.overview').screenshot(path=str(OUT/f'older-board-{width}.png'), animations='disabled')
                page.evaluate("localStorage.removeItem('s660-old'); localStorage.setItem('s660-overflow','1')")
                page.reload()
                page.get_by_text('2 blocker relations exceed', exact=False).wait_for()
                page.locator('.overview').screenshot(path=str(OUT/f'overflow-{width}.png'), animations='disabled')
                context.close()
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == '__main__':
    main()
