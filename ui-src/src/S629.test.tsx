/** S629 board feedback and provenance, owned by design/TECHNICAL.md section 5. */
/** @vitest-environment-options {"url": "http://triage.home.test:8080/"} */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = {
  id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'rank',
  items: [
    { subject: 'a', title: 'Alpha', body: '', link: '', gone: false },
    { subject: 'b', title: 'Beta', body: '', link: '', gone: false },
  ],
  dimensions: [{ id: 'importance', name: 'importance' }], ratings: [],
  order: [
    { subject: 'a', title: 'Alpha', 'score-milli': 0, certainty: 'likely', comparisons: 0 },
    { subject: 'b', title: 'Beta', 'score-milli': 0, certainty: 'likely', comparisons: 0 },
  ], work: [], 'rater-profile': null, 'comparer-profile': null,
  population: 'people-first', 'import-pending': 0, tested: [],
  'test-issue': null, 'deliberation-roles': [],
  carried: [{ subject: 'a', kind: 'rating score', source: 'scale' }, { subject: 'a', kind: 'deliberation', source: 'q:1' }],
  'legacy-confirmed': 2, 'legacy-pending': true,
};
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
function mount(refused = '') {
  localStorage.setItem('triage-board', board.id);
  const call = vi.fn(async (name: string) => {
    if (name === 'api.list-boards') return { ok: [{ id: 'b', space: 's', source: 'plan.md' }] };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') return { ok: board };
    if (name === refused) return { err: 'self_state_not_granted' };
    return { ok: null };
  });
  window.watane = { call, on: vi.fn() } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  return { host, call, dispose: render(() => <App />, host) };
}
it('s629_ac1_f_agt_2_move_and_score_count_at_row', async () => {
  const { host, dispose } = mount();
  await vi.waitFor(() => expect(host.querySelector('[aria-label="Move Beta up"]')).not.toBeNull());
  (host.querySelector('[aria-label="Move Beta up"]') as HTMLElement).click();
  await vi.waitFor(() => expect(host.querySelector('.order [role="status"]')?.textContent).toContain('Counted.'));
  const score = host.querySelector('[aria-label="Alpha: importance"]') as HTMLSelectElement;
  score.value = '9000'; score.dispatchEvent(new Event('change', { bubbles: true }));
  await vi.waitFor(() => expect(host.querySelector('.items [role="status"]')?.textContent).toContain('Counted.'));
  expect(host.querySelector('.order [role="status"]')).toBeNull();
  dispose();
});
it('s629_ac5_f_agt_2_refusal_names_provider_without_a_draft', async () => {
  const { host, dispose } = mount('api.pin');
  await vi.waitFor(() => expect(host.querySelector('[aria-label="Pin Alpha"]')).not.toBeNull());
  (host.querySelector('[aria-label="Pin Alpha"]') as HTMLElement).click();
  await vi.waitFor(() => expect(host.querySelector('.order [role="status"]')?.textContent).toContain("Ranking can't state as you yet"));
  expect(host.querySelector('.order [role="status"] a')?.getAttribute('href')).toContain('attitudes');
  expect(host.textContent).not.toContain('Pin drafted');
  dispose();
});
it('s629_ac4_ac6_f_top_4_kept_values_and_sources', async () => {
  const { host, call, dispose } = mount();
  await vi.waitFor(() => expect(host.textContent).toContain('2 values confirmed earlier remain yours'));
  expect(host.textContent).toContain('Earlier drafts are still pending');
  const carried = Array.from(host.querySelectorAll<HTMLAnchorElement>('.order a')).filter(a => a.textContent?.startsWith('from triage'));
  expect(carried.map(a => a.textContent)).toEqual(['from triage: rating score', 'from triage: deliberation']);
  expect(carried[1]?.href).toContain('question=q%3A1');
  (Array.from(host.querySelectorAll('button')).find(b => b.textContent === "Use triage's current values") as HTMLButtonElement).click();
  await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.use-triage-values', { board: 'b' }));
  dispose();
});
it('s629_f1_5_rating_source_opens_its_item_detail', async () => {
  const { host, dispose } = mount();
  await vi.waitFor(() => expect(host.querySelector('.order a')).not.toBeNull());
  const source = Array.from(host.querySelectorAll<HTMLAnchorElement>('.order a')).find(a => a.textContent === 'from triage: rating score');
  expect(source).toBeDefined();
  source!.click();
  await vi.waitFor(() => expect(host.querySelector('.order li[data-subject="a"] .rating-detail-toggle')?.getAttribute('aria-expanded')).toBe('true'));
  expect(host.querySelector('.order li[data-subject="a"] .row-detail')).not.toBeNull();
  dispose();
});
