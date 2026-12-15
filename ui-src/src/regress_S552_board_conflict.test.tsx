/** S552 F-ITM-2: a host read conflict is recoverable on the page; TECHNICAL section 7. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = { id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'ranking', items: [], dimensions: [], ratings: [], order: [], work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [] };
class WataneError extends Error { constructor(public code: string, message: string) { super(message); this.name = 'WataneError'; } }
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });

it('s552_ac1_mount_host_conflict_has_busy_words_and_retry', async () => {
  localStorage.setItem('triage-board', board.id);
  let gets = 0;
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get' && ++gets === 1) throw new WataneError('conflict', 'state key "ranking-index" changed after this call read it');
    return name === 'api.get' ? { ok: board } : { ok: [] };
  }), on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('[role=alert]')).not.toBeNull());
  expect(host.querySelector('[role=alert]')?.textContent).toContain('busy');
  expect(host.querySelector('[role=alert]')?.textContent).not.toContain('WataneError');
  const retry = Array.from(host.querySelectorAll('button')).find(button => button.textContent === 'Try loading board again');
  expect(retry).toBeDefined();
  retry!.click();
  await vi.waitFor(() => expect(host.querySelector('nav select')).not.toBeNull());
  expect(host.querySelector('[role=alert]')).toBeNull();
  expect(gets).toBe(2);
  dispose();
});

it('s552_r1_p1_2_later_event_clears_mount_conflict', async () => {
  localStorage.setItem('triage-board', board.id);
  let gets = 0;
  let changed: (event: { type: string }) => void = () => undefined;
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get' && ++gets === 1) throw new WataneError('conflict', 'state key "ranking-index" changed');
    return name === 'api.get' ? { ok: board } : { ok: [] };
  }), on: vi.fn(handler => { changed = handler; }) } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('[role=alert]')?.textContent).toContain('busy'));
  changed({ type: 'changed' });
  await vi.waitFor(() => expect(gets).toBe(2));
  await vi.waitFor(() => expect(host.querySelector('[role=alert]')).toBeNull());
  dispose();
});

it('s552_r1_p1_2_action_conflict_with_board_shown_offers_retry', async () => {
  localStorage.setItem('triage-board', board.id);
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') return { ok: board };
    if (name === 'api.copy-order') return { err: 'conflict' };
    return { ok: [] };
  }), on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('nav select')).not.toBeNull());
  const copy = Array.from(host.querySelectorAll('button')).find(button => button.textContent === 'Copy linked order')!;
  copy.click();
  await vi.waitFor(() => expect(host.querySelector('[role=alert]')?.textContent).toContain('busy'));
  const retry = Array.from(host.querySelectorAll('button')).find(button => button.textContent === 'Try loading board again');
  expect(retry).toBeDefined();
  retry!.click();
  await vi.waitFor(() => expect(host.querySelector('[role=alert]')).toBeNull());
  dispose();
});

it('s552_r1_p1_3_import_retries_host_conflict_code', async () => {
  localStorage.setItem('triage-board', board.id);
  let steps = 0;
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.continue-import' && ++steps === 1) throw new WataneError('conflict', 'state key "boards" changed');
    if (name === 'api.continue-import') return { ok: true };
    return name === 'api.get' ? { ok: board } : { ok: [] };
  }), on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('nav select')).not.toBeNull());
  expect(steps).toBe(2);
  expect(host.querySelector('[role=alert]')).toBeNull();
  dispose();
});
