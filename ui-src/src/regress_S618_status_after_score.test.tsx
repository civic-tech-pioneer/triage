/** S618 outcome 5: after a score, no line of the board still says an earlier move was the last draft; design/TECHNICAL.md section 6. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = {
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
} as unknown as Board;

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });

it('regress_S618_status_after_score', async () => {
  localStorage.setItem('triage-board', 'b');
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.list-boards') return { ok: [{ id: 'b', space: 's', source: 'plan.md' }] };
    if (name === 'api.get') return { ok: board };
    return { ok: null };
  }), on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('[aria-label="Move Beta up"]')).not.toBeNull());
  (host.querySelector('[aria-label="Move Beta up"]') as HTMLElement).click();
  await vi.waitFor(() => expect(host.textContent).toContain('Move drafted'));
  const select = host.querySelector('[aria-label="Alpha: importance"]') as HTMLSelectElement;
  select.value = '9000';
  select.dispatchEvent(new Event('change', { bubbles: true }));
  await vi.waitFor(() => expect(host.textContent).toContain('Score drafted'));
  expect(host.textContent).not.toContain('Move drafted'); // the status line above the panels is stale
  dispose();
});
