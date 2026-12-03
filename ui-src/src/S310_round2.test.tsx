/** S310 r2 regressions: an open rating detail stays steady while the board updates, owned by design/TECHNICAL.md section 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';
const entries = ['Alpha', 'Beta'].map((title, i) => ({ subject: `item:${i}`, title, body: '', link: `plan.md#L${i}`, gone: false }));
const row = (i: number) => ({ subject: entries[i].subject, title: entries[i].title, 'score-milli': 500, certainty: 'likely', comparisons: 1 });
const base: Board = { id: 'board:1', source: 'plan.md', space: 's', scale: 'scale:1', ranking: 'rank:1', items: entries, dimensions: [], ratings: [], order: [row(0), row(1)], work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [] };
const detail = (state: string) => ({ subject: 'item:0', dimension: 'importance', author: 'self', voice: 'self', basis: 'opinion', state, value: 8000, source: 'triage page' });
const mount = (handler: (name: string, args: Record<string, unknown>) => Promise<{ ok: unknown } | { err: string }>) => { localStorage.setItem('triage-board', base.id); const call = vi.fn(handler); let notify: ((event: { type: string; function?: string }) => void) | undefined; window.watane = { call, on: fn => { notify = fn; } } as typeof window.watane; const host = document.createElement('div'); document.body.append(host); return { host, notify: () => notify?.({ type: 'event', function: 'board-changed' }), dispose: render(() => <App />, host) }; };
const originalAnimate = Object.getOwnPropertyDescriptor(HTMLElement.prototype, 'animate');
afterEach(() => { vi.restoreAllMocks(); if (originalAnimate) Object.defineProperty(HTMLElement.prototype, 'animate', originalAnimate); else delete (HTMLElement.prototype as { animate?: unknown }).animate; localStorage.clear(); document.body.replaceChildren(); });
it('regress_S310_detail_no_flash_on_board_update', async () => {
  let state = 'draft'; let answer: ((value: { ok: unknown }) => void) | undefined;
  let inspections = 0;
  const { host, notify, dispose } = mount(async name => name === 'api.continue-import' ? { ok: true } : name === 'api.inspect-ratings' ? (++inspections > 1 ? await new Promise(resolve => { answer = resolve; }) : (answer = () => {}, { ok: [detail(state)] })) : { ok: base });
  await vi.waitFor(() => expect(host.querySelector('.order button')).not.toBeNull());
  host.querySelector<HTMLButtonElement>('.order button')!.click();
  await vi.waitFor(() => expect(host.querySelector('.row-detail table')).not.toBeNull());
  state = 'stated'; notify();
  await vi.waitFor(() => expect(inspections).toBe(2));
  await vi.waitFor(() => expect(answer).not.toBeUndefined());
  expect(host.querySelector('.row-detail')?.textContent, 'while the board refreshes, the open detail keeps its table instead of flashing "Loading ratings…"').not.toContain('Loading ratings');
  expect(host.querySelector('.row-detail table')).not.toBeNull();
  answer!({ ok: [detail(state)] });
  await vi.waitFor(() => expect(host.querySelector('.row-detail')?.textContent).toContain('stated'));
  dispose();
});
it('regress_S310_detail_item_leaves_board_no_error', async () => {
  let current = base;
  const { host, notify, dispose } = mount(async (name, args) => name === 'api.continue-import' ? { ok: true } : name === 'api.inspect-ratings' ? (current.items.find(entry => entry.subject === args.subject)?.gone ? { err: 'item_not_on_board' } : { ok: [detail('stated')] }) : { ok: current });
  await vi.waitFor(() => expect(host.querySelector('.order button')).not.toBeNull());
  host.querySelector<HTMLButtonElement>('.order button')!.click();
  await vi.waitFor(() => expect(host.querySelector('.row-detail table')).not.toBeNull());
  current = { ...base, items: [{ ...entries[0], gone: true }, entries[1]], order: [row(1)] };
  notify();
  await vi.waitFor(() => expect(host.querySelectorAll('.order li')).toHaveLength(1));
  await new Promise(resolve => setTimeout(resolve, 50));
  expect(host.querySelector('[role=alert]')?.textContent ?? '', 'the open item left the board on reload: the detail closes quietly').not.toContain('item_not_on_board');
  dispose();
});
it('regress_S310_open_another_row_clears_the_previous_rows', async () => {
  let answerB: ((value: { ok: unknown }) => void) | undefined;
  const { host, dispose } = mount(async (name, args) => name === 'api.continue-import' ? { ok: true } : name === 'api.inspect-ratings' && args.subject === 'item:1' ? await new Promise(resolve => { answerB = resolve; }) : name === 'api.inspect-ratings' ? { ok: [detail('stated')] } : { ok: base });
  await vi.waitFor(() => expect(host.querySelectorAll('.order button')).toHaveLength(2));
  const buttons = host.querySelectorAll<HTMLButtonElement>('.order button');
  buttons[0].click(); await vi.waitFor(() => expect(host.querySelector('.row-detail table')).not.toBeNull());
  buttons[1].click(); await vi.waitFor(() => expect(answerB).toBeDefined());
  expect(host.querySelector('.row-detail')?.textContent).toContain('Loading ratings');
  expect(host.querySelector('.row-detail table')).toBeNull();
  answerB!({ ok: [] }); dispose();
});
it('regress_S310_unchanged_rank_does_not_glide_after_detail_update', async () => {
  let calls = 0;
  vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) { calls++; return { top: Array.from(this.parentElement?.children ?? []).indexOf(this) * 40 + (calls > 2 ? 100 : 0) } as DOMRect; });
  const animate = vi.fn(); HTMLElement.prototype.animate = animate;
  const { host, notify, dispose } = mount(async name => name === 'api.continue-import' ? { ok: true } : name === 'api.inspect-ratings' ? { ok: [detail('stated')] } : { ok: base });
  await vi.waitFor(() => expect(host.querySelectorAll('.order li[data-subject]')).toHaveLength(2));
  host.querySelector<HTMLButtonElement>('.order button')!.click(); await vi.waitFor(() => expect(host.querySelector('.row-detail table')).not.toBeNull());
  notify(); await new Promise(resolve => setTimeout(resolve, 20));
  expect(animate).not.toHaveBeenCalled();
  dispose();
});
it('regress_S310_older_answer_for_same_row_is_ignored', async () => {
  let first: ((value: { ok: unknown }) => void) | undefined;
  let calls = 0;
  const { host, notify, dispose } = mount(async name => name === 'api.continue-import' ? { ok: true } : name === 'api.inspect-ratings' ? ++calls === 1 ? await new Promise(resolve => { first = resolve; }) : { ok: [detail('stated')] } : { ok: base });
  await vi.waitFor(() => expect(host.querySelector('.order button')).not.toBeNull());
  host.querySelector<HTMLButtonElement>('.order button')!.click(); await vi.waitFor(() => expect(first).toBeDefined());
  notify(); await vi.waitFor(() => expect(host.querySelector('.row-detail')?.textContent).toContain('stated'));
  first!({ ok: [detail('draft')] }); await new Promise(resolve => setTimeout(resolve, 0));
  expect(host.querySelector('.row-detail')?.textContent).not.toContain('draft'); dispose();
});
it('d3_1_rating_value_has_a_value_heading_without_a_subject_hint', async () => {
  const { host, dispose } = mount(async name => name === 'api.continue-import' ? { ok: true } : name === 'api.inspect-ratings' ? { ok: [detail('stated')] } : { ok: base });
  await vi.waitFor(() => expect(host.querySelector('.order button')).not.toBeNull());
  host.querySelector<HTMLButtonElement>('.order button')!.click();
  await vi.waitFor(() => expect(host.querySelector('.row-detail table')).not.toBeNull());
  expect(host.querySelector('.row-detail th')?.textContent).toBe('Value');
  expect(host.querySelector('.row-detail')?.textContent).not.toContain('The Subject column');
  dispose();
});
it('d3_2_phone_detail_stacks_every_column_at_375_px', async () => {
  const { host, dispose } = mount(async name => name === 'api.continue-import' ? { ok: true } : name === 'api.inspect-ratings' ? { ok: [{ ...detail('stated'), author: 'Long agent name', voice: 'agent:triage/rating/rater/careful/1' }] } : { ok: base });
  await vi.waitFor(() => expect(host.querySelector('.order button')).not.toBeNull());
  host.querySelector<HTMLButtonElement>('.order button')!.click();
  await vi.waitFor(() => expect(host.querySelector('.row-detail table')).not.toBeNull());
  const cells = Array.from(host.querySelectorAll<HTMLElement>('.row-detail tbody td'));
  expect(cells.map(cell => cell.dataset.label)).toEqual(['Value', 'Author and voice', 'Basis', 'State', 'Provenance']);
  // @ts-expect-error Node runtime test utility has no types in the page compilation.
  const { readFileSync } = await import('node:fs');
  const css = readFileSync('src/styles.css', 'utf8');
  expect(css).toMatch(/@media \(max-width: 1280px\)[\s\S]*?\.row-detail table[\s\S]*?display:\s*block/);
  expect(css).toMatch(/\.row-detail[^{}]*\.kit-voice[^{}]*\{[^}]*white-space:\s*normal/);
  dispose();
});
it('regress_S310_detail_with_no_ratings_no_flash_on_board_update', async () => {
  let calls = 0; let answer: ((value: { ok: unknown }) => void) | undefined;
  const { host, notify, dispose } = mount(async name => name === 'api.continue-import' ? { ok: true } : name === 'api.inspect-ratings' ? (++calls === 1 ? { ok: [] } : await new Promise(resolve => { answer = resolve; })) : { ok: base });
  await vi.waitFor(() => expect(host.querySelector('.order button')).not.toBeNull());
  host.querySelector<HTMLButtonElement>('.order button')!.click();
  await vi.waitFor(() => expect(host.querySelector('.row-detail')?.textContent).not.toContain('Loading ratings'));
  notify();
  await vi.waitFor(() => expect(answer).toBeDefined());
  expect(host.querySelector('.row-detail')?.textContent, 'an open row with no ratings keeps its view while the board refreshes').not.toContain('Loading ratings');
  answer!({ ok: [] }); dispose();
});
