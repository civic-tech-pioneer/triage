/** S313 score and detail regressions, owned by design/TECHNICAL.md section 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
// @ts-expect-error Node runtime test utility has no types in page compilation.
import { readFileSync } from 'node:fs';
import App, { type Board } from './App';
const item = { subject: 'item:1', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false };
const board: Board = { id: 'board:1', source: 'plan.md', space: 's', scale: 'scale:1', ranking: 'rank:1', items: [item], dimensions: [], ratings: [{ subject: item.subject, score: 8000, quadrant: 'do' }], order: [{ subject: item.subject, title: item.title, 'score-milli': 500, certainty: 'likely', comparisons: 0 }], work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [] };
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
it('ac1_F_RAT_2_score_uses_rating_units_with_one_decimal', async () => {
  localStorage.setItem('triage-board', board.id);
  window.watane = { call: vi.fn(async name => name === 'api.inspect-ratings' ? { ok: [{ subject: item.subject, dimension: 'importance', author: 'Alice', voice: 'self', basis: 'opinion', state: 'stated', value: 8000, source: 'triage page' }] } : { ok: board }), on: vi.fn() } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.textContent).toContain('Score 8.0'));
  host.querySelector<HTMLButtonElement>('.order button')!.click();
  await vi.waitFor(() => expect(host.querySelector('.row-detail')?.textContent).toContain('8.0'));
  expect(host.textContent).not.toContain('8000.00'); dispose();
});
it('ac2_empty_row_says_no_ratings_after_loading', async () => {
  localStorage.setItem('triage-board', board.id);
  let answer: ((value: { ok: unknown }) => void) | undefined;
  window.watane = { call: vi.fn(async name => name === 'api.inspect-ratings' ? await new Promise(resolve => { answer = resolve; }) : { ok: board }), on: vi.fn() } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('.order button')).not.toBeNull()); host.querySelector<HTMLButtonElement>('.order button')!.click();
  expect(host.querySelector('.row-detail')?.textContent).toContain('Loading ratings'); await vi.waitFor(() => expect(answer).toBeDefined()); answer!({ ok: [] });
  await vi.waitFor(() => expect(host.querySelector('.row-detail')?.textContent).toContain('No ratings yet')); dispose();
});
it('ac3_detail_fields_stack_at_1280_and_375', () => {
  const css = readFileSync('src/styles.css', 'utf8');
  expect(css).toMatch(/@media \(max-width: 1280px\)[\s\S]*?\.row-detail table[^{}]*\{\s*display:\s*block/);
  expect(css).toMatch(/\.row-detail \.kit-table-scroll \{[^}]*overflow:\s*visible/);
  expect(css).toMatch(/\.row-detail td::before \{[^}]*attr\(data-label\)/);
});
