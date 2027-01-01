/** S658 review: "Use triage's current values" refused for want of "state as you"; design/TECHNICAL.md section 5. */
/** @vitest-environment-options {"url": "http://triage.home.test:8080/"} */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = {
  id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'rank',
  items: [{ subject: 'a', title: 'Alpha', body: '', link: '', gone: false }],
  dimensions: [{ id: 'importance', name: 'importance' }], ratings: [],
  order: [{ subject: 'a', title: 'Alpha', 'score-milli': 0, certainty: 'likely', comparisons: 0 }],
  work: [], 'rater-profile': null, 'comparer-profile': null,
  population: 'people-first', 'import-pending': 0, tested: [], 'test-issue': null,
  'deliberation-roles': [], carried: [{ subject: 'a', kind: 'rating score', source: 'scale' }],
  'legacy-confirmed': 4, 'legacy-holds': 0, 'legacy-pending': false, 'triage-voice': 'agent:local/triage',
};
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
it('regress_S658_use_values_asks_to_state_as_you', async () => {
  localStorage.setItem('triage-board', board.id);
  const call = vi.fn(async (name: string) => {
    if (name === 'api.list-boards') return { ok: [{ id: 'b', space: 's', source: 'plan.md' }] };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') return { ok: structuredClone(board) };
    if (name === 'api.use-triage-values') return { err: 'self_state_not_granted' };
    return { ok: null };
  });
  window.watane = { call, on: vi.fn() } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.textContent).toContain('4 earlier score priors remain yours'));
  (Array.from(host.querySelectorAll('button')).find(b => b.textContent === "Use triage's current values") as HTMLButtonElement).click();
  await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.use-triage-values', { board: 'b' }));
  await vi.waitFor(() => expect(host.textContent).toContain("Ranking can't state as you yet"));
  expect(host.textContent).not.toContain('Access not granted yet');
  expect(Array.from(host.querySelectorAll('[role="status"]')).find(p => p.textContent?.includes("Ranking can't state as you yet"))?.querySelector('a')?.textContent).toBe('Open Attitudes for this space');
  dispose();
});

it('regress_S658_test_top_asks_deliberation_to_state_as_you', async () => {
  localStorage.setItem('triage-board', board.id);
  const call = vi.fn(async (name: string) => {
    if (name === 'api.list-boards') return { ok: [{ id: 'b', space: 's', source: 'plan.md' }] };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') return { ok: structuredClone(board) };
    if (name === 'api.test-top') return { err: 'self_state_not_granted' };
    return { ok: null };
  });
  window.watane = { call, on: vi.fn() } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.textContent).toContain('Top, tested'));
  (Array.from(host.querySelectorAll('button')).find(b => b.textContent === 'Test the top') as HTMLButtonElement).click();
  await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.test-top', { board: 'b' }));
  await vi.waitFor(() => expect(host.textContent).toContain("Deliberation can't state as you yet"));
  expect(Array.from(host.querySelectorAll('p')).find(p => p.textContent?.includes('Open Attitudes for this space'))?.querySelector('a')).not.toBeNull();
  dispose();
});
