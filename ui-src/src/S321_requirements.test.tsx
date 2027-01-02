/** S321 source and ranking requirement evidence (design/FUNCTIONAL.md sections 2.1 and 2.2). */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { readMarkdown, type Board } from './App';
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
it('ac1_F_ITM_3_import_preserves_source_bytes', async () => {
  const source = '# Alpha\r\n\r\n- *Beta*  \né [x](y)\n';
  const file = new File([source], 'plan.md', { type: 'text/markdown' });
  const read = <T,>(load: (reader: FileReader) => void) => new Promise<T>((resolve, reject) => {
    const reader = new FileReader(); reader.onload = () => resolve(reader.result as T); reader.onerror = () => reject(reader.error); load(reader);
  });
  Object.defineProperty(file, 'text', { value: () => read<string>(reader => reader.readAsText(file)) });
  Object.defineProperty(file, 'arrayBuffer', { value: () => read<ArrayBuffer>(reader => reader.readAsArrayBuffer(file)) });
  const before = new Uint8Array(await file.arrayBuffer());
  const board: Board = { id: 'b', source: 'plan.md', space: 'default', scale: 's', ranking: 'r', items: [], dimensions: [], ratings: [], order: [], work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [] };
  const call = vi.fn(async (name: string, _args: unknown) => ({ ok: name === 'api.open-board' ? 'b' : name === 'api.continue-import' ? true : board }));
  window.watane = { call, on: vi.fn() }; const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  const input = host.querySelector<HTMLInputElement>('input[type=file]')!; Object.defineProperty(input, 'files', { configurable: true, value: [file] }); input.dispatchEvent(new Event('change', { bubbles: true }));
  const button = Array.from(host.querySelectorAll('button')).find(entry => entry.textContent === 'Create board')!; await vi.waitFor(() => expect(button.disabled).toBe(false)); button.click();
  // F-ITM-3: the actual import sends the exact source text to the provider.
  await vi.waitFor(() => expect(call.mock.calls.find(([name]) => name === 'api.open-board')?.[1]).toMatchObject({ markdown: source }));
  expect(new Uint8Array(await file.arrayBuffer())).toEqual(before);
  expect(call.mock.calls.map(([name]) => name).every(name => ['api.list-boards', 'api.open-board', 'api.continue-import', 'api.get', 'api.order-version'].includes(name))).toBe(true);
  dispose();
});
it('ac2_F_RNK_1_person_can_compare_and_see_updated_order', async () => {
  const items = ['Alpha', 'Beta'].map((title, index) => ({ subject: `i${index}`, title, body: '', link: `plan.md#L${index + 1}`, gone: false }));
  const base: Board = { id: 'b', source: 'plan.md', space: 's', scale: 's', ranking: 'r', items, dimensions: [], ratings: [], order: items.map(item => ({ subject: item.subject, title: item.title, 'score-milli': 500, certainty: 'uncertain', comparisons: 0 })), work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [] };
  let preferred = false; const call = vi.fn(async (name: string) => { if (name === 'api.prefer') { preferred = true; return { ok: 'p' }; } return { ok: name === 'api.continue-import' ? true : preferred ? { ...base, order: [...base.order].reverse() } : base }; });
  localStorage.setItem('triage-board', base.id); window.watane = { call, on: vi.fn() }; const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector<HTMLSelectElement>('[aria-label="First item"]')).not.toBeNull());
  for (const [label, value] of [['First item', 'i0'], ['Second item', 'i1']]) { const select = host.querySelector<HTMLSelectElement>(`[aria-label="${label}"]`)!; select.value = value; select.dispatchEvent(new Event('change', { bubbles: true })); }
  host.querySelector<HTMLButtonElement>('[aria-label^="Prefer first:"]')!.click();
  // F-RNK-1: the person's comparison is sent to ranking; the mock supplies the resulting order.
  await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.prefer', { board: 'b', a: 'i0', b: 'i1', choice: 'a' }));
  await vi.waitFor(() => expect(host.querySelector('.order li')?.textContent).toContain('Beta')); dispose();
});
