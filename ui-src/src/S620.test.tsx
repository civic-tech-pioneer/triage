/** Effort, score and three-dimension runs on the board, owned by design/TECHNICAL.md section 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = {
  id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'rank',
  items: [{ subject: 'a', title: 'Alpha', body: '', link: '', gone: false }],
  dimensions: [{ id: 'i', name: 'importance' }, { id: 'u', name: 'urgency' }, { id: 'e', name: 'effort' }],
  ratings: [{ subject: 'a', quadrant: 'do', cost: 2, score: 3, missing: [] }],
  order: [], work: [], 'rater-profile': 'rater', 'comparer-profile': 'comparer',
  population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
};

const mount = (view: Board) => {
  localStorage.setItem('triage-board', 'b');
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.list-boards') return { ok: [{ id: 'b', source: 'plan.md', space: 's' }] };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') return { ok: view };
    if (name === 'api.run-rater') return { ok: 'rated' };
    if (name === 'api.run-comparer') return { err: 'no-pair' };
    return { ok: null };
  }), on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  return { host, dispose, call: vi.mocked(window.watane.call) };
};

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });

it('s620_ac1_f_rat_2_shows_quadrant_effort_score_and_missing_side', async () => {
  const first = mount(board);
  await vi.waitFor(() => expect(first.host.querySelector('#item-a .rating-badges')?.textContent).toContain('Value ÷ effort 3.0'));
  expect(first.host.querySelector('#item-a .rating-badges')?.textContent).toContain('do'); // F-RAT-2
  expect(first.host.querySelector('#item-a .rating-badges')?.textContent).toContain('Effort 2.0'); // F-RAT-2
  first.dispose(); first.host.remove();
  const missing = mount({ ...board, ratings: [{ subject: 'a', quadrant: 'do', cost: null, score: null, missing: ['cost'] }] });
  await vi.waitFor(() => expect(missing.host.querySelector('#item-a .rating-badges')?.textContent).toContain('Missing effort'));
  missing.dispose(); missing.host.remove();
});

it('s620_ac3_f_agt_5_runs_all_three_dimensions_before_pairs', async () => {
  const page = mount(board);
  await vi.waitFor(() => expect(page.host.textContent).toContain('Run until placed'));
  Array.from(page.host.querySelectorAll('button')).find(button => button.textContent === 'Run until placed')!.click();
  await vi.waitFor(() => expect(page.call.mock.calls.filter(([name]) => name === 'api.run-comparer')).toHaveLength(1));
  expect(page.call.mock.calls.filter(([name]) => name === 'api.run-rater').map(([, args]) => (args as { dimension: string }).dimension)).toEqual(['i', 'u', 'e']); // F-RAT-1
  page.dispose();
});

it('s620_ac4_kept_board_shows_its_original_score_without_effort', async () => {
  const page = mount({ ...board, dimensions: board.dimensions.slice(0, 2), ratings: [{ subject: 'a', quadrant: 'do', score: 6 }] });
  await vi.waitFor(() => expect(page.host.querySelector('#item-a .rating-badges')?.textContent).toContain('Score 6.0'));
  expect(page.host.querySelector('#item-a .rating-badges')?.textContent).not.toContain('Effort'); // F-RAT-1
  page.dispose();
});
