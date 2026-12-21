/** S618 outcome 1: a board event (a comparer's work, a confirm) keeps the keyboard on the move handle; design/TECHNICAL.md section 6. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board = (): Board => ({
  id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'rank',
  items: [
    { subject: 'a', title: 'Alpha', body: '', link: '', gone: false },
    { subject: 'b', title: 'Beta', body: '', link: '', gone: false },
  ],
  dimensions: [{ id: 'i', name: 'importance' }],
  ratings: [],
  order: [
    { subject: 'a', title: 'Alpha', 'score-milli': 0, certainty: 'likely', comparisons: 0 },
    { subject: 'b', title: 'Beta', 'score-milli': 0, certainty: 'likely', comparisons: 0 },
  ],
  work: [], 'rater-profile': null, 'comparer-profile': null,
  population: 'people-first', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
} as unknown as Board);

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });

it('regress_S618_focus_kept_on_board_event', async () => {
  localStorage.setItem('triage-board', 'b');
  let listener: (event: unknown) => void = () => {};
  const call = vi.fn(async (name: string) => {
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.list-boards') return { ok: [{ id: 'b', space: 's', source: 'plan.md' }] };
    if (name === 'api.get') return { ok: board() }; // each read is a new value, as from the host
    return { ok: null };
  });
  window.watane = { call, on: vi.fn((handler: (event: unknown) => void) => { listener = handler; }) } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  const handle = () => host.querySelector<HTMLInputElement>('[aria-label="Move Beta; use arrow keys or drag"]');
  await vi.waitFor(() => expect(handle()).not.toBeNull());
  handle()!.focus();
  const reads = call.mock.calls.filter(([name]) => name === 'api.get').length;
  listener({ type: 'event', function: 'board-changed' });
  await vi.waitFor(() => expect(call.mock.calls.filter(([name]) => name === 'api.get').length).toBeGreaterThan(reads));
  await new Promise(resolve => setTimeout(resolve, 50));
  expect(document.activeElement).toBe(handle()); // the person's next ArrowUp still moves Beta
  dispose();
});
