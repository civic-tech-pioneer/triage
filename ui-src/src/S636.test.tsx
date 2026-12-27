/** S636 board blockers and event refreshes; TECHNICAL sections 5 and 9. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const makeBoard = (): Board => ({
  id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'ranking',
  items: [
    { subject: 'a', title: 'Repair bridge', body: '', link: '', gone: false },
    { subject: 'b', title: 'Restore lights', body: '', link: '', gone: false },
  ], blockers: [], dimensions: [], ratings: [], order: [
    { subject: 'a', title: 'Repair bridge', 'score-milli': 500, certainty: 'likely', comparisons: 0 },
    { subject: 'b', title: 'Restore lights', 'score-milli': 400, certainty: 'likely', comparisons: 0 },
  ], work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both',
  'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
});

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); vi.restoreAllMocks(); });

it.each(['before', 'after', 'mixed'])('s640_ac3_f_itm_9_f_out_2_events_%s_keep_note_number_and_open_control', async order => {
  localStorage.setItem('triage-board', 'b');
  const board = makeBoard();
  let handler: (event: { type: string; function?: string }) => void = () => undefined;
  let release!: () => void;
  const gate = new Promise<void>(resolve => { release = resolve; });
  window.watane = { on: vi.fn(fn => { handler = fn; }), call: vi.fn(async (name: string, args: unknown) => {
    if (name === 'api.list-boards') return { ok: [{ id: 'b', space: 's', source: 'plan.md' }] };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') return { ok: structuredClone(board) };
    if (name === 'api.inspect-ratings') return { ok: [] };
    if (name === 'api.set-blocker') {
      await gate;
      const request = args as { blocker: string; blocked: string };
      board.blockers = [{ ...request, by: 'page', at: 1735272000000 }];
      return { ok: null };
    }
    return { ok: null };
  }) } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelectorAll('.order li[data-subject]')).toHaveLength(2));
  const row = host.querySelector<HTMLElement>('.order li[data-subject="b"]')!;
  row.querySelector<HTMLButtonElement>('.rating-detail-toggle')!.click();
  row.querySelector<HTMLElement>('.blocker-toggle')!.click();
  const select = row.querySelector<HTMLSelectElement>('[data-blocker-subject]')!;
  select.value = 'a'; select.dispatchEvent(new Event('change', { bubbles: true }));
  select.focus();
  row.querySelector<HTMLButtonElement>('.blocker-add')!.click();
  if (order !== 'after') handler({ type: 'event', function: 'board-changed' });
  release();
  await vi.waitFor(() => expect(row.textContent).toContain('Blocker added.'));
  const title = host.querySelector<HTMLInputElement>('.add-item input[required]')!;
  const note = host.querySelector<HTMLTextAreaElement>('.add-item textarea')!;
  title.value = '42'; title.dispatchEvent(new Event('input', { bubbles: true }));
  note.value = 'A note after the action'; note.dispatchEvent(new Event('input', { bubbles: true }));
  if (order !== 'before') handler({ type: 'changed' });
  if (order === 'mixed') handler({ type: 'event', function: 'board-changed' });
  await new Promise(resolve => setTimeout(resolve, 180));
  expect(row.querySelector('.blocker-editor')).not.toBeNull();
  expect(row.textContent).toContain('Blocker added.'); // F-ITM-9: later action notice survives events.
  expect(row.textContent).toContain('blocked by Repair bridge'); // F-OUT-2
  expect(title.value).toBe('42');
  expect(note.value).toBe('A note after the action');
  expect(document.activeElement).toBe(select); // F-ITM-9: change events keep focus on the row's control.
  dispose();
});

it('s636_p5_2_p5_3_status_done_focuses_neighbour_without_taking_a_later_field', async () => {
  localStorage.setItem('triage-board', 'b');
  const board = makeBoard();
  board.items.forEach(row => { row.status = { value: 'in-progress', by: 'page', at: 100 }; });
  let release!: () => void;
  let gate = new Promise<void>(resolve => { release = resolve; });
  window.watane = { on: vi.fn(), call: vi.fn(async (name: string, args: unknown) => {
    if (name === 'api.list-boards') return { ok: [{ id: 'b', space: 's', source: 'plan.md' }] };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') return { ok: structuredClone(board) };
    if (name === 'api.set-status') {
      await gate;
      const { subject, status } = args as { subject: string; status: string };
      board.items.find(row => row.subject === subject)!.status = { value: status, by: 'page', at: 1000 };
      board.order = board.order.filter(row => row.subject !== subject);
      return { ok: null };
    }
    return { ok: null };
  }) } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelectorAll('.order li[data-subject]')).toHaveLength(2));
  const first = host.querySelector<HTMLSelectElement>('.order li[data-subject="a"] [data-status-subject]')!;
  first.focus(); first.value = 'done'; first.dispatchEvent(new Event('change', { bubbles: true }));
  release();
  await vi.waitFor(() => expect(host.querySelector('.order li[data-subject="a"]')).toBeNull());
  await vi.waitFor(() => expect((document.activeElement as HTMLElement)?.dataset.statusSubject).toBe('b')); // P5.2
  gate = new Promise<void>(resolve => { release = resolve; });
  const second = host.querySelector<HTMLSelectElement>('.order li[data-subject="b"] [data-status-subject]')!;
  second.value = 'done'; second.dispatchEvent(new Event('change', { bubbles: true }));
  const title = host.querySelector<HTMLInputElement>('.add-item input[required]')!;
  title.focus(); title.value = '42'; title.dispatchEvent(new Event('input', { bubbles: true }));
  release();
  await vi.waitFor(() => expect(host.querySelector('.order li[data-subject="b"]')).toBeNull());
  await new Promise(resolve => setTimeout(resolve, 20));
  expect(document.activeElement).toBe(host.querySelector('.add-item input[required]')); // P5.3
  expect(host.querySelector<HTMLInputElement>('.add-item input[required]')?.value).toBe('42');
  dispose();
});

it('s636_p5_1_confirmation_is_visible_after_details_close', async () => {
  localStorage.setItem('triage-board', 'b');
  const board = makeBoard();
  board['legacy-confirmed'] = 1;
  window.watane = { on: vi.fn(), call: vi.fn(async (name: string) => {
    if (name === 'api.list-boards') return { ok: [{ id: 'b', space: 's', source: 'plan.md' }] };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') return { ok: structuredClone(board) };
    if (name === 'api.use-triage-values') { board['legacy-confirmed'] = 0; return { ok: null }; }
    return { ok: null };
  }) } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('.legacy-notices summary')).not.toBeNull());
  host.querySelector<HTMLElement>('.legacy-notices summary')!.click();
  const action = Array.from(host.querySelectorAll<HTMLButtonElement>('.legacy-notices button')).find(button => button.textContent?.includes('Use triage'))!;
  action.click();
  await vi.waitFor(() => expect(host.querySelector('[role=status]')?.textContent).toContain('Triage is using'));
  expect(host.querySelector('.legacy-notices [role=status]')).toBeNull(); // P5.1
  dispose();
});
