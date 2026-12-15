/** S538 regression: awaited raters have no pending completion after reload (design/TECHNICAL.md section 5). */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = {
  id: 'board:1', source: 'plan.md', space: 's', scale: 'scale:1', ranking: 'ranking:1',
  items: [{ subject: 'item:1', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false }],
  dimensions: [{ id: 'dim:1', name: 'importance' }], ratings: [], order: [], work: [],
  'rater-profile': 'rater', 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
};
const button = (host: HTMLElement, text: string) => Array.from(host.querySelectorAll('button')).find(entry => entry.textContent === text);
const mount = (call: (name: string) => Promise<{ ok: unknown } | { err: string }>) => {
  window.watane = { call: vi.fn(call), on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  return { host, dispose: render(() => <App />, host) };
};
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });

it('s538_f_agt_4_reload_has_no_pending_rater_completion', async () => {
  localStorage.setItem('triage-board', board.id);
  localStorage.setItem(`triage-pending:${board.id}`, JSON.stringify({ raters: [{ subject: 'item:1', dimension: 'dim:1' }], pairs: [] }));
  const call = async (name: string) => ({ ok: name === 'api.continue-import' ? true : board });
  const first = mount(call);
  await vi.waitFor(() => expect(button(first.host, 'Run rater')).toBeDefined());
  expect(button(first.host, 'Complete rater')).toBeUndefined();
  first.dispose(); document.body.replaceChildren();
  const second = mount(call);
  await vi.waitFor(() => expect(button(second.host, 'Run rater')).toBeDefined());
  expect(button(second.host, 'Complete rater')).toBeUndefined();
  second.dispose();
});

it('s538_f_agt_4_claim_held_skips_a_rater_and_continues', async () => {
  localStorage.setItem('triage-board', board.id);
  const two = { ...board, dimensions: [...board.dimensions, { id: 'dim:2', name: 'urgency' }] };
  const turns: string[] = [];
  const { host, dispose } = mount(async (name: string) => {
    if (name === 'api.run-rater') { turns.push(name); return turns.length === 1 ? { err: 'claim-held' } : { ok: 'a:1' }; }
    return { ok: name === 'api.continue-import' ? true : two };
  });
  await vi.waitFor(() => expect(button(host, 'Run raters for all items')).toBeDefined());
  button(host, 'Run raters for all items')!.click();
  await vi.waitFor(() => expect(host.textContent).toContain('Ran 1 rater.'));
  expect(turns).toHaveLength(2);
  expect(host.querySelector('[role="alert"]')).toBeNull();
  dispose();
});

it('s538_f_agt_4_per_item_raters_continue_past_a_held_dimension', async () => {
  localStorage.setItem('triage-board', board.id);
  const two = { ...board, dimensions: [...board.dimensions, { id: 'dim:2', name: 'urgency' }] };
  const turns: string[] = [];
  window.watane = { call: vi.fn(async (name: string, args: { dimension?: string }) => {
    if (name === 'api.run-rater') { turns.push(args.dimension!); return args.dimension === 'dim:1' ? { err: 'claim-held' } : { ok: 'a:1' }; }
    return { ok: name === 'api.continue-import' ? true : two };
  }), on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(button(host, 'Run rater')).toBeDefined());
  button(host, 'Run rater')!.click();
  await vi.waitFor(() => expect(turns).toEqual(['dim:1', 'dim:2']));
  expect(host.querySelector('[role="alert"]')).toBeNull();
  dispose();
});
