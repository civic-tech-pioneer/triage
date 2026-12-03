/** S321 source and ranking requirement evidence (design/FUNCTIONAL.md sections 2.1 and 2.2). */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { readMarkdown, type Board } from './App';
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
it('ac1_F_ITM_3_reading_source_preserves_its_contents', async () => {
  const source = '# Alpha\nbody'; const file = { size: source.length, name: 'plan.md', text: async () => source } as File;
  expect(await readMarkdown(file)).toBe(source);
  // F-ITM-3: reading the source leaves its bytes and identity unchanged.
  expect(await file.text()).toBe(source); expect(file.name).toBe('plan.md');
});
it('ac2_F_RNK_1_person_can_compare_and_see_updated_order', async () => {
  const items = ['Alpha', 'Beta'].map((title, index) => ({ subject: `i${index}`, title, body: '', link: `plan.md#L${index + 1}`, gone: false }));
  const base: Board = { id: 'b', source: 'plan.md', space: 's', scale: 's', ranking: 'r', items, dimensions: [], ratings: [], order: items.map(item => ({ subject: item.subject, title: item.title, 'score-milli': 500, certainty: 'uncertain', comparisons: 0 })), work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [] };
  let preferred = false; const call = vi.fn(async (name: string) => { if (name === 'api.prefer') { preferred = true; return { ok: 'p' }; } return { ok: name === 'api.continue-import' ? true : preferred ? { ...base, order: [...base.order].reverse() } : base }; });
  localStorage.setItem('triage-board', base.id); window.watane = { call, on: vi.fn() }; const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector<HTMLSelectElement>('[aria-label="First item"]')).not.toBeNull());
  for (const [label, value] of [['First item', 'i0'], ['Second item', 'i1']]) { const select = host.querySelector<HTMLSelectElement>(`[aria-label="${label}"]`)!; select.value = value; select.dispatchEvent(new Event('change', { bubbles: true })); }
  host.querySelector<HTMLButtonElement>('[aria-label^="Prefer first:"]')!.click();
  // F-RNK-1: the person's comparison is sent to ranking and the order reflects its result.
  await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.prefer', { board: 'b', a: 'i0', b: 'i1', choice: 'a' }));
  await vi.waitFor(() => expect(host.querySelector('.order li')?.textContent).toContain('Beta')); dispose();
});
