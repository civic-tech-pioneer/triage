/** S552 F-ITM-2: a second page's busy import notice can be retried or clears on a later refresh; TECHNICAL section 7. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = { id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'ranking', items: [{ subject: 'a', title: 'Alpha', body: '', link: '', gone: false }], dimensions: [], ratings: [], order: [], work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 1, tested: [], 'test-issue': null, 'deliberation-roles': [] };
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });

it('regress_S552_busy_notice_clears_or_retries_after_board_shown', async () => {
  // Tab B opens while tab A imports: A's board-changed event shows the board before B's own
  // import step runs; B's step then conflicts twice with A's.
  localStorage.setItem('triage-board', board.id);
  let listed!: () => void;
  const listGate = new Promise<void>(resolve => { listed = resolve; });
  let handler: ((event: unknown) => void) | undefined;
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.list-boards') { await listGate; return { ok: [{ id: 'b', source: 'plan.md', space: 's' }] }; }
    if (name === 'api.continue-import') return { err: 'conflict' };
    if (name === 'api.get') return { ok: board };
    return { ok: null };
  }), on: vi.fn((fn: (event: unknown) => void) => { handler = fn; }) } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(handler).toBeDefined());
  handler!({ type: 'event', function: 'board-changed' });
  await vi.waitFor(() => expect(host.querySelector('nav select')).not.toBeNull());
  listed();
  await vi.waitFor(() => expect(host.querySelector('[role=alert]')?.textContent).toContain('busy'));
  // Tab A finishes the import; its events refresh tab B's board successfully.
  handler!({ type: 'event', function: 'board-changed' });
  await new Promise(resolve => setTimeout(resolve, 200));
  const alert = host.querySelector('[role=alert]');
  const retry = Array.from(host.querySelectorAll('button')).find(button => /try/i.test(button.textContent ?? ''));
  expect(alert === null || retry !== undefined, `still shown with no retry: ${alert?.textContent}`).toBe(true);
  dispose();
});
