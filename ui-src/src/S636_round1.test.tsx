/** S636 round 1 regressions for blockers, focus and closed rows; TECHNICAL sections 5 and 9. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board = (): Board => ({
  id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'ranking',
  items: ['Repair bridge', 'Restore lights', 'Paint signs'].map((title, index) => ({ subject: 'abc'[index], title, body: '', link: '', gone: false })),
  blockers: [], dimensions: [], ratings: [], order: ['a', 'b', 'c'].map((subject, index) => ({ subject, title: ['Repair bridge', 'Restore lights', 'Paint signs'][index], 'score-milli': 500 - index * 10, certainty: 'likely', comparisons: 0 })),
  work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
});

function mount(current: Board) {
  localStorage.setItem('triage-board', current.id);
  let eventHandler: (event: { type: string; function?: string }) => void = () => undefined;
  const writes: Array<{ blocker: string; blocked: string; present: boolean }> = [];
  window.watane = { on: vi.fn(handler => { eventHandler = handler; }), call: vi.fn(async (name: string, args: unknown) => {
    if (name === 'api.list-boards') return { ok: [{ id: current.id, space: current.space, source: current.source }] };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') {
      const visible = structuredClone(current);
      visible.blockers = visible.blockers?.filter(row => [row.blocker, row.blocked].every(id => visible.items.some(item => item.subject === id && !item.gone && item.status?.value !== 'done')));
      return { ok: visible };
    }
    if (name === 'api.inspect-ratings') return { ok: [] };
    if (name === 'api.set-blocker') {
      const request = args as { blocker: string; blocked: string; present: boolean };
      writes.push(request);
      current.blockers = current.blockers?.filter(row => row.blocker !== request.blocker || row.blocked !== request.blocked);
      if (request.present) current.blockers?.push({ blocker: request.blocker, blocked: request.blocked, by: 'page', at: 1 });
      return { ok: null };
    }
    return { ok: null };
  }) } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  const event = () => eventHandler({ type: 'event', function: 'board-changed' });
  const open = async (subject: string) => {
    await vi.waitFor(() => expect(host.querySelector(`.order li[data-subject="${subject}"] .rating-detail-toggle`)).not.toBeNull());
    host.querySelector<HTMLButtonElement>(`.order li[data-subject="${subject}"] .rating-detail-toggle`)!.click();
    await vi.waitFor(() => expect(host.querySelector(`.order li[data-subject="${subject}"] .blocker-toggle`)).not.toBeNull());
    host.querySelector<HTMLElement>(`.order li[data-subject="${subject}"] .blocker-toggle`)!.click();
  };
  return { host, dispose, event, writes, open };
}

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); vi.restoreAllMocks(); });

it('s636_f1_3_closed_rows_have_no_blocker_control', async () => {
  const view = mount(board());
  await vi.waitFor(() => expect(view.host.querySelectorAll('.order li[data-subject]')).toHaveLength(3));
  expect(view.host.querySelectorAll('.order li[data-subject] .blocker-toggle')).toHaveLength(0);
  await view.open('c');
  expect(view.host.querySelectorAll('.order li[data-subject] .blocker-toggle')).toHaveLength(1);
  view.dispose();
});

it('s636_f1_4_select_changes_only_after_add_or_enter', async () => {
  const view = mount(board());
  await view.open('c');
  const select = view.host.querySelector<HTMLSelectElement>('.order li[data-subject="c"] [data-blocker-subject]')!;
  select.value = 'a'; select.dispatchEvent(new Event('change', { bubbles: true }));
  select.value = 'b'; select.dispatchEvent(new Event('change', { bubbles: true }));
  expect(view.writes).toHaveLength(0);
  view.host.querySelector<HTMLButtonElement>('.order li[data-subject="c"] .blocker-add')!.click();
  await vi.waitFor(() => expect(view.writes).toHaveLength(1));
  expect(view.writes[0].blocker).toBe('b');
  select.value = 'a'; select.dispatchEvent(new Event('change', { bubbles: true }));
  select.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }));
  await vi.waitFor(() => expect(view.writes).toHaveLength(2));
  expect(view.writes[1].blocker).toBe('a');
  view.dispose();
});

it('s636_f1_2_stale_add_field_does_not_take_focus_from_row', async () => {
  const current = board();
  const view = mount(current);
  await vi.waitFor(() => expect(view.host.querySelectorAll('.order li[data-subject]')).toHaveLength(3));
  const title = view.host.querySelector<HTMLInputElement>('.add-item input[required]')!;
  title.focus(); title.value = 'Half typed'; title.dispatchEvent(new Event('input', { bubbles: true }));
  view.host.querySelector<HTMLElement>('.order li[data-subject="b"] .rating-detail-toggle')!.focus();
  current.items[1].status = { value: 'done', by: 'agent:builder', at: 2 };
  current.order = current.order.filter(row => row.subject !== 'b');
  view.event();
  await vi.waitFor(() => expect(view.host.querySelector('.order li[data-subject="b"]')).toBeNull());
  await new Promise(resolve => setTimeout(resolve, 50));
  expect((document.activeElement as HTMLElement).closest<HTMLElement>('.order li[data-subject]')?.dataset.subject).toBe('c');
  view.dispose();
});

it('s636_f1_5_own_and_agent_pill_removal_keep_focus_in_row', async () => {
  const current = board();
  current.blockers = [{ blocker: 'a', blocked: 'c', by: 'page', at: 1 }, { blocker: 'b', blocked: 'c', by: 'page', at: 1 }];
  const view = mount(current);
  await view.open('c');
  const row = () => view.host.querySelector<HTMLElement>('.order li[data-subject="c"]')!;
  const removals = () => row().querySelectorAll<HTMLButtonElement>('.blocker-pill button');
  removals()[0].focus(); removals()[0].click();
  await vi.waitFor(() => expect(removals()).toHaveLength(1));
  expect(document.activeElement).toBe(removals()[0]);
  current.blockers = [{ blocker: 'a', blocked: 'c', by: 'agent:builder', at: 2 }, ...current.blockers!];
  view.event();
  await vi.waitFor(() => expect(removals()).toHaveLength(2));
  removals()[1].focus();
  current.items[1].status = { value: 'done', by: 'agent:builder', at: 3 };
  view.event();
  await vi.waitFor(() => expect(removals()).toHaveLength(1));
  await vi.waitFor(() => expect(document.activeElement).toBe(row().querySelector('[data-blocker-subject]')));
  view.dispose();
});

it('s636_p1_5_summary_separates_blocked_and_unlocks', async () => {
  const current = board();
  current.blockers = [{ blocker: 'a', blocked: 'b', by: 'page', at: 1 }, { blocker: 'b', blocked: 'c', by: 'page', at: 1 }];
  const view = mount(current);
  await vi.waitFor(() => expect(view.host.querySelector('.order li[data-subject="b"] .blocker-summary')).not.toBeNull());
  expect(view.host.querySelector('.order li[data-subject="b"] .blocker-summary')?.textContent).toContain('Repair bridge unlocks 1');
  view.dispose();
});
