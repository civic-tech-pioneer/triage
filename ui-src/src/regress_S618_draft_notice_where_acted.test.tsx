/** S618 outcome 5: a move, pin or score says where the person acts that it is a draft confirmed in Attitudes; design/TECHNICAL.md section 6. */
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

const mount = () => {
  localStorage.setItem('triage-board', 'b');
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.list-boards') return { ok: [{ id: 'b', space: 's', source: 'plan.md' }] };
    if (name === 'api.get') return { ok: board };
    return { ok: null };
  }), on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  return { host, dispose: render(() => <App />, host) };
};
const panel = (host: HTMLElement, heading: string) =>
  Array.from(host.querySelectorAll('h2')).find(h => h.textContent === heading)!.closest('.panel') as HTMLElement;
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });

it('regress_S618_draft_notice_where_acted', async () => {
  const { host, dispose } = mount();
  await vi.waitFor(() => expect(host.querySelector('[aria-label="Move Beta up"]')).not.toBeNull());
  (host.querySelector('[aria-label="Move Beta up"]') as HTMLElement).click();
  await vi.waitFor(() => expect(host.textContent).toContain('Move drafted'));
  expect(panel(host, 'Order').textContent).toMatch(/draft[\s\S]*Attitudes/);
  expect(panel(host, 'Order').querySelector('[role="status"] a[href*="attitudes"]')).not.toBeNull();
  const select = host.querySelector('[aria-label="Alpha: importance"]') as HTMLSelectElement;
  select.value = '9000';
  select.dispatchEvent(new Event('change', { bubbles: true }));
  await vi.waitFor(() => expect(panel(host, 'Rating').textContent).toMatch(/draft[\s\S]*Attitudes/));
  expect(panel(host, 'Rating').querySelector('[role="status"] a[href*="attitudes"]')).not.toBeNull();
  expect(panel(host, 'Order').textContent).not.toContain('Move drafted'); // P2.3: the next action clears stale notices.
  dispose();
});
