/** S538 F2.1: board refreshes serialize reads across an import and a changed event; TECHNICAL section 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = {
  id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'ranking',
  items: [{ subject: 'a', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false }],
  dimensions: [], ratings: [], order: [], work: [], 'rater-profile': null,
  'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [],
  'test-issue': null, 'deliberation-roles': [],
};

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });

it('regress_S538_import_refresh_and_changed_40ms_later_do_not_overlap', async () => {
  localStorage.setItem('triage-board', board.id);
  let active = 0;
  let maximum = 0;
  let reads = 0;
  const release: Array<() => void> = [];
  let changed: (event: { type: string }) => void = () => undefined;
  const call = vi.fn(async (name: string) => {
    if (name === 'api.list-boards') return { ok: [] };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') {
      reads++;
      active++;
      maximum = Math.max(maximum, active);
      return new Promise<{ ok: Board }>(resolve => release.push(() => { active--; resolve({ ok: board }); }));
    }
    return { ok: null };
  });
  window.watane = { call, on: vi.fn(handler => { changed = handler; }) } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(reads).toBe(1));
  await new Promise(resolve => setTimeout(resolve, 40));
  changed({ type: 'changed' });
  await new Promise(resolve => setTimeout(resolve, 70));
  changed({ type: 'changed' });
  await new Promise(resolve => setTimeout(resolve, 80));
  expect(reads).toBe(1);
  expect(maximum).toBe(1);
  release.shift()!();
  await vi.waitFor(() => expect(reads).toBe(2));
  expect(maximum).toBe(1);
  release.shift()!();
  await vi.waitFor(() => expect(active).toBe(0));
  await new Promise(resolve => setTimeout(resolve, 80));
  expect(reads).toBe(2); // both events shared the one queued read
  expect(host.querySelector('[role=alert]')).toBeNull();
  dispose();
});

it('s547_ac1_queue_uses_latest_board_and_settles_waiters_on_dispose', async () => {
  const { makeRefreshQueue } = await import('./refreshQueue');
  let release: (() => void) | undefined;
  const read = vi.fn(async (id: string) => { if (id === 'b') await new Promise<void>(resolve => { release = resolve; }); });
  const queue = makeRefreshQueue(read);
  const first = queue.refresh('b');
  const replaced = queue.refresh('old');
  const latest = queue.refresh('c');
  release!();
  await Promise.all([first, replaced, latest]);
  expect(read.mock.calls.map(([id]) => id)).toEqual(['b', 'c']);
  const held = queue.refresh('b');
  const after = queue.refresh('c');
  queue.dispose();
  await after;
  release!();
  await held;
  expect(read.mock.calls.map(([id]) => id)).toEqual(['b', 'c', 'b']);
  await queue.refresh('after-dispose');
  expect(read.mock.calls.map(([id]) => id)).toEqual(['b', 'c', 'b']);
});

it('s552_ac3_app_cleanup_discards_pending_refresh', async () => {
  localStorage.setItem('triage-board', board.id);
  let release: (() => void) | undefined;
  let changed: (event: { type: string }) => void = () => undefined;
  const call = vi.fn(async (name: string) => {
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') return new Promise<{ ok: Board }>(resolve => { release = () => resolve({ ok: board }); });
    return { ok: [] };
  });
  window.watane = { call, on: vi.fn(handler => { changed = handler; }) } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(release).toBeDefined());
  changed({ type: 'changed' });
  await new Promise(resolve => setTimeout(resolve, 70));
  dispose();
  release!();
  await new Promise(resolve => setTimeout(resolve, 20));
  expect(call.mock.calls.filter(([name]) => name === 'api.get')).toHaveLength(1);
});
