"""Capture S629 board states at phone and desktop widths with scripted provider replies."""
import subprocess
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "proof" / "S629"
PORT = 4173
MOCK = r"""
localStorage.setItem('triage-board', 'board:demo');
const board = {
  id:'board:demo',source:'plan.md',space:'demo',scale:'scale:demo',ranking:'rank:demo',
  items:[
    {subject:'a',title:'Repair bridge',body:'Make the crossing safe.',link:'https://example.org/plan#L2',gone:false},
    {subject:'b',title:'Restore lights',body:'The lamps are failing.',link:'https://example.org/plan#L4',gone:false},
    {subject:'c',title:'Review crossings',body:'Check the busy intersections.',link:'https://example.org/plan#L6',gone:false}
  ],
  proposals:[],dimensions:[{id:'importance',name:'importance'},{id:'urgency',name:'urgency'},{id:'holds',name:'holds up'}],
  ratings:[{subject:'a',score:5.4,quadrant:'do',cost:2,missing:[]},{subject:'b',score:4.2,quadrant:'schedule',cost:3,missing:[]}],
  order:[
    {subject:'a',title:'Repair bridge','score-milli':820,certainty:'likely',comparisons:2},
    {subject:'b',title:'Restore lights','score-milli':680,certainty:'likely',comparisons:1},
    {subject:'c',title:'Review crossings','score-milli':510,certainty:'possible',comparisons:0}
  ],work:[], 'rater-profile':null,'comparer-profile':null,population:'people-first',basis:'both',
  'import-pending':0,'test-issue':null,'deliberation-roles':[],
  tested:[{subject:'a',question:'question:bridge',answer:760,'holds-up':7080,'judge-waiting':false}],
  carried:[{subject:'a',kind:'rating score',source:'scale:demo'},{subject:'a',kind:'deliberation',source:'question:bridge'}],
  'legacy-confirmed':0,'legacy-holds':0,'legacy-pending':false,'legacy-updating':false,'legacy-issue':null,'triage-voice':'agent:local/triage'
};
window.s629Board = board;
if (localStorage.getItem('s629Legacy') === 'yes') {
  board['legacy-confirmed'] = 2;
  board['legacy-holds'] = 1;
  board['legacy-pending'] = true;
}
if (localStorage.getItem('s629Retry') === 'yes') board['legacy-updating'] = true;
if (localStorage.getItem('s629RefuseUpgrade') === 'yes') board['legacy-issue'] = 'Ranking: not_granted';
window.s629Refuse = '';
window.watane = { on: () => {}, call: async (name, args) => {
  if (name === 'api.list-boards') return {ok:[{id:board.id,space:board.space,source:board.source}]};
  if (name === 'api.continue-import') return {ok:true};
  if (name === 'api.get') return {ok:JSON.parse(JSON.stringify(board))};
  if (name === 'api.inspect-ratings') return {ok:[
    {subject:args.subject,dimension:'importance',author:'Triage',voice:'agent:local/triage',basis:'assessment',state:'stated',value:7000,source:'rating scores@1 scale:demo'},
    {subject:args.subject,dimension:'holds up',author:'Triage',voice:'agent:local/triage',basis:'assessment',state:'stated',value:7080,source:'deliberation answer@1 question:bridge'}]};
  if (name === window.s629Refuse && name !== 'api.move-item') return {err:'self_state_not_granted'};
  if (name === 'api.move-item') {
    const row=board.order.splice(board.order.findIndex(x=>x.subject===args.subject),1)[0];
    board.order.splice(args.before ? board.order.findIndex(x=>x.subject===args.before)+1 : 0,0,row);
    if (name === window.s629Refuse) return {err:'self_state_not_granted'};
  }
  if (name === 'api.rate') board.ratings.find(x=>x.subject===args.subject).score=args.milli/1000;
  if (name === 'api.use-triage-values') board['legacy-confirmed']=0;
  return {ok:null};
}};
"""


def wait_server():
    for _ in range(100):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/", timeout=1)
            return
        except Exception:
            time.sleep(0.1)
    raise RuntimeError("Vite did not start")


def capture(page, name, section=None):
    if section is None:
        page.screenshot(path=str(OUT / name), animations="disabled", full_page=True)
    else:
        page.locator("h2", has_text=section).first.locator("..").screenshot(
            path=str(OUT / name), animations="disabled"
        )


def main():
    OUT.mkdir(exist_ok=True)
    server = subprocess.Popen([str(ROOT / "ui-src/node_modules/.bin/vite"), "--host", "127.0.0.1", "--port", str(PORT)],
                              cwd=ROOT / "ui-src", stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    try:
        wait_server()
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
            for width in (375, 1280):
                context = browser.new_context(viewport={"width": width, "height": 900}, device_scale_factor=1)
                context.add_init_script(MOCK)
                page = context.new_page()
                url = f"http://127.0.0.1:{PORT}/"
                page.goto(url)
                page.get_by_role("button", name="Move Restore lights up").wait_for()
                page.get_by_role("button", name="Move Restore lights up").click()
                page.locator(".order [role=status]").get_by_text("Counted.").wait_for()
                capture(page, f"move-{width}.png", "Order")

                page.goto(url)
                page.get_by_label("Repair bridge: importance").select_option("9000")
                page.locator(".items [role=status]").get_by_text("Counted.").wait_for()
                capture(page, f"score-{width}.png", "Rating")

                page.goto(url)
                page.get_by_text("from triage: deliberation").first.wait_for()
                capture(page, f"carried-{width}.png", "Order")

                page.goto(url)
                page.evaluate("window.s629Refuse = 'api.pin'")
                page.get_by_role("button", name="Pin Repair bridge", exact=True).click()
                page.get_by_text("Ranking can't state as you yet", exact=False).wait_for()
                capture(page, f"not-allowed-{width}.png", "Order")

                page.goto(url)
                page.evaluate("localStorage.setItem('s629Legacy', 'yes')")
                page.reload()
                page.get_by_text("2 earlier score priors remain yours", exact=False).wait_for()
                capture(page, f"older-board-{width}.png")
                (OUT / "r1").mkdir(exist_ok=True)
                page.goto(url)
                page.get_by_role("link", name="from triage: rating score").first.click()
                assert page.get_by_role("button", name="Ratings for Repair bridge").get_attribute("aria-expanded") == "true"
                page.get_by_text("Repair bridge: importance", exact=False).wait_for()
                capture(page, f"r1/rating-source-{width}.png", "Order")

                page.goto(url)
                page.get_by_role("button", name="Use triage's current values").click()
                page.get_by_text("Triage is using its current score values.").wait_for()
                capture(page, f"r1/reclaimed-{width}.png")

                page.evaluate("localStorage.setItem('s629Retry', 'yes')")
                page.reload()
                page.get_by_text("Updating this older board’s values is not finished", exact=False).wait_for()
                capture(page, f"r1/retry-{width}.png")

                (OUT / "r2").mkdir(exist_ok=True)
                page.evaluate("localStorage.setItem('s629RefuseUpgrade', 'yes')")
                page.reload()
                page.get_by_text("Ranking can't update them yet", exact=False).wait_for()
                capture(page, f"r2/retry-access-{width}.png")

                page.evaluate("localStorage.setItem('s629Legacy', 'no'); localStorage.setItem('s629Retry', 'no'); localStorage.setItem('s629RefuseUpgrade', 'no')")
                page.reload()
                page.evaluate("window.s629Refuse = 'api.move-item'")
                page.get_by_role("button", name="Move Restore lights up").click()
                page.get_by_text("Ranking can't state as you yet", exact=False).wait_for()
                capture(page, f"r1/partial-move-{width}.png", "Order")
                context.close()
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    main()
