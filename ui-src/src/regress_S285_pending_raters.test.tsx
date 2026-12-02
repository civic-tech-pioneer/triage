/** Regression from the S285 user-sim (F3): pending raters can be finished after a page reload (design/TECHNICAL.md section 5). */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = {
  id: 'board:1', source: 'plan.md', space: 's', scale: 'scale:1', ranking: 'ranking:1',
  items: [{ subject: 'item:1', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false }],
  dimensions: [{ id: 'dim:1', name: 'importance' }], ratings: [], order: [], work: [],
  'rater-profile': 'rater', 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
};

// Rating holds a rater's claim until it is completed: a second run is refused.
const rating = () => {
  const claims = new Set<string>(); const completed: string[] = [];
  const call = vi.fn(async (name: string, args: { subject?: string; dimension?: string }) => {
    const key = `${args.subject}/${args.dimension}`;
    if (name === 'api.run-rater') { if (claims.has(key)) return { err: 'already_claimed' }; claims.add(key); return { ok: 'session:1' }; }
    if (name === 'api.complete-rater') { if (!claims.delete(key)) return { err: 'claim_missing' }; completed.push(key); return { ok: 'a:1' }; }
    if (name === 'api.continue-import') return { ok: true };
    return { ok: board };
  });
  return { call, claims, completed };
};
const mount = (call: ReturnType<typeof rating>['call']) => {
  window.watane = { call, on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  return { host, dispose: render(() => <App />, host) };
};
const button = (host: HTMLElement, text: string) => Array.from(host.querySelectorAll('button')).find(entry => entry.textContent === text);

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
it('regress_S285_pending_rater_survives_reload', async () => {
  localStorage.setItem('triage-board', board.id);
  const server = rating();
  const first = mount(server.call);
  await vi.waitFor(() => expect(button(first.host, 'Run rater')).toBeDefined());
  button(first.host, 'Run rater')!.click();
  await vi.waitFor(() => expect(button(first.host, 'Complete rater')).toBeDefined());
  first.dispose(); document.body.replaceChildren();
  const second = mount(server.call);
  await vi.waitFor(() => expect(button(second.host, 'Complete rater')).toBeDefined());
  button(second.host, 'Complete rater')!.click();
  await vi.waitFor(() => expect(server.completed).toEqual(['item:1/dim:1']));
  second.dispose();
});
it('regress_S285_claimed_rater_can_be_completed', async () => {
  localStorage.setItem('triage-board', board.id);
  const server = rating();
  server.claims.add('item:1/dim:1'); // claimed in another browser or before the page remembered it
  const { host, dispose } = mount(server.call);
  await vi.waitFor(() => expect(button(host, 'Run rater')).toBeDefined());
  button(host, 'Run rater')!.click();
  await vi.waitFor(() => expect(button(host, 'Complete rater')).toBeDefined());
  expect(host.textContent).not.toContain('already_claimed');
  button(host, 'Complete rater')!.click();
  await vi.waitFor(() => expect(server.completed).toEqual(['item:1/dim:1']));
  dispose();
});
