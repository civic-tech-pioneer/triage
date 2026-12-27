/** S636 round 2 user-sim regressions: blocker select and focus under board refreshes; TECHNICAL sections 5 and 9. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const titles = ['Repair bridge', 'Restore lights', 'Paint signs', 'Fund clinic'];
const board = (): Board => ({
  id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'ranking',
  items: titles.map((title, index) => ({ subject: 'abcd'[index], title, body: '', link: '', gone: false })),
  blockers: [], dimensions: [], ratings: [], order: ['a', 'b', 'c', 'd'].map((subject, index) => ({ subject, title: titles[index], 'score-milli': 500 - index * 10, certainty: 'likely', comparisons: 0 })),
  work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
});

function mount(current: Board) {
  localStorage.setItem('triage-board', current.id);
  let eventHandler: (event: { type: string; function?: string }) => void = () => undefined;
  let gate: Promise<void> = Promise.resolve();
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
      await gate;
      const request = args as { blocker: string; blocked: string; present: boolean };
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
  const hold = () => { let release = () => undefined as void; gate = new Promise<void>(resolve => { release = resolve; }); return () => release(); };
  return { host, dispose, event, open, hold };
}

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); vi.restoreAllMocks(); });

it('regress_S636_select_shows_pick_after_refresh', async () => {
  const current = board();
  const view = mount(current);
  await view.open('c');
  const select = () => view.host.querySelector<HTMLSelectElement>('.order li[data-subject="c"] [data-blocker-subject]')!;
  select().value = 'a'; select().dispatchEvent(new Event('change', { bubbles: true }));
  current.items[1].status = { value: 'in-progress', by: 'agent:builder', at: 2 };
  view.event();
  await vi.waitFor(() => expect(view.host.querySelector('.order li[data-subject="b"]')?.textContent).toMatch(/progress/i));
  await new Promise(resolve => setTimeout(resolve, 50));
  expect(select().value).toBe('a'); // Add still states "a"; the select must still show it.
  view.dispose();
});

it('regress_S636_agent_done_blocker_does_not_put_focus_on_other_remove', async () => {
  const current = board();
  current.blockers = [{ blocker: 'a', blocked: 'c', by: 'page', at: 1 }, { blocker: 'b', blocked: 'c', by: 'page', at: 1 }];
  const view = mount(current);
  await view.open('c');
  const removals = () => view.host.querySelectorAll<HTMLButtonElement>('.order li[data-subject="c"] .blocker-pill button');
  await vi.waitFor(() => expect(removals()).toHaveLength(2));
  removals()[0].focus();
  current.items[0].status = { value: 'done', by: 'agent:builder', at: 3 };
  view.event();
  await vi.waitFor(() => expect(removals()).toHaveLength(1));
  await new Promise(resolve => setTimeout(resolve, 50));
  expect((document.activeElement as HTMLElement).dataset.removeBlocker).toBeUndefined(); // next Enter must not remove another relation
  view.dispose();
});

// P2.3 (polish): own call returns after the person moved focus to body.
it('regress_S636_own_call_does_not_pull_focus_back_after_person_left', async () => {
  const current = board();
  current.blockers = [{ blocker: 'a', blocked: 'c', by: 'page', at: 1 }, { blocker: 'b', blocked: 'c', by: 'page', at: 1 }];
  const view = mount(current);
  await view.open('c');
  const removals = () => view.host.querySelectorAll<HTMLButtonElement>('.order li[data-subject="c"] .blocker-pill button');
  await vi.waitFor(() => expect(removals()).toHaveLength(2));
  const release = view.hold();
  removals()[0].focus(); removals()[0].click();
  document.dispatchEvent(new Event('pointerdown', { bubbles: true }));
  (document.activeElement as HTMLElement).blur();
  release();
  await vi.waitFor(() => expect(removals()).toHaveLength(1));
  await new Promise(resolve => setTimeout(resolve, 50));
  expect(document.activeElement).toBe(document.body);
  view.dispose();
});

it('s636_f2_1_arrow_keys_keep_the_pick_through_refreshes', async () => {
  const current = board();
  const view = mount(current);
  await view.open('c');
  const select = view.host.querySelector<HTMLSelectElement>('.order li[data-subject="c"] [data-blocker-subject]')!;
  select.focus();
  for (const picked of ['a', 'b', 'a', 'b']) {
    select.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowDown', bubbles: true }));
    // jsdom does not implement the native select's arrow default, so apply its resulting change.
    select.value = picked;
    select.dispatchEvent(new Event('change', { bubbles: true }));
    current.items[0].status = { value: 'in-progress', by: 'agent:builder', at: Date.now() };
    view.event();
    await vi.waitFor(() => expect(select.value).toBe(picked));
    await new Promise(resolve => setTimeout(resolve, 30));
    expect(select.value).toBe(picked);
  }
  expect(vi.mocked(window.watane.call).mock.calls.filter(([name]) => name === 'api.set-blocker')).toHaveLength(0);
  view.dispose();
});

it('s636_f2_1_add_requires_a_visible_current_option', async () => {
  const current = board();
  const view = mount(current);
  await view.open('c');
  const select = view.host.querySelector<HTMLSelectElement>('.order li[data-subject="c"] [data-blocker-subject]')!;
  const add = view.host.querySelector<HTMLButtonElement>('.order li[data-subject="c"] .blocker-add')!;
  select.value = 'b'; select.dispatchEvent(new Event('change', { bubbles: true }));
  current.items[1].status = { value: 'done', by: 'agent:builder', at: 2 };
  view.event();
  await vi.waitFor(() => expect(select.querySelector('option[value="b"]')).toBeNull());
  expect(add.disabled).toBe(true);
  add.click();
  expect(vi.mocked(window.watane.call).mock.calls.filter(([name]) => name === 'api.set-blocker')).toHaveLength(0);
  view.dispose();
});

it('s636_f2_2_agent_removal_with_a_pick_goes_to_summary', async () => {
  const current = board();
  current.blockers = [{ blocker: 'a', blocked: 'c', by: 'page', at: 1 }];
  const view = mount(current);
  await view.open('c');
  const row = view.host.querySelector<HTMLElement>('.order li[data-subject="c"]')!;
  const select = row.querySelector<HTMLSelectElement>('[data-blocker-subject]')!;
  select.value = 'b'; select.dispatchEvent(new Event('change', { bubbles: true }));
  row.querySelector<HTMLButtonElement>('[data-remove-blocker]')!.focus();
  current.items[0].status = { value: 'done', by: 'agent:builder', at: 2 };
  view.event();
  await vi.waitFor(() => expect(row.querySelector('[data-remove-blocker]')).toBeNull());
  await vi.waitFor(() => expect(document.activeElement).toBe(row.querySelector('.blocker-toggle')));
  view.dispose();
});

it('s636_p2_2_agent_done_during_other_status_call_keeps_neighbour_focus', async () => {
  const current = board();
  const view = mount(current);
  await vi.waitFor(() => expect(view.host.querySelectorAll('.order li[data-subject]')).toHaveLength(4));
  const original = window.watane.call;
  let release!: () => void;
  const gate = new Promise<void>(resolve => { release = resolve; });
  window.watane.call = vi.fn(async (name: string, args: unknown) => {
    if (name === 'api.set-status') { await gate; return { ok: null }; }
    return original(name, args);
  }) as typeof window.watane.call;
  view.host.querySelector<HTMLInputElement>('.order li[data-subject="a"] .start-work')!.click();
  view.host.querySelector<HTMLButtonElement>('.order li[data-subject="b"] .rating-detail-toggle')!.focus();
  current.items[1].status = { value: 'done', by: 'agent:builder', at: 2 };
  current.order = current.order.filter(row => row.subject !== 'b');
  view.event();
  await vi.waitFor(() => expect(view.host.querySelector('.order li[data-subject="b"]')).toBeNull());
  await vi.waitFor(() => expect((document.activeElement as HTMLElement).closest<HTMLElement>('.order li[data-subject]')?.dataset.subject).toBe('c'));
  release();
  view.dispose();
});

it('s636_p2_5_add_click_returns_focus_to_list', async () => {
  const current = board();
  const view = mount(current);
  await view.open('c');
  const row = view.host.querySelector<HTMLElement>('.order li[data-subject="c"]')!;
  const select = row.querySelector<HTMLSelectElement>('[data-blocker-subject]')!;
  select.value = 'a'; select.dispatchEvent(new Event('change', { bubbles: true }));
  const add = row.querySelector<HTMLButtonElement>('.blocker-add')!;
  add.focus(); add.click();
  await vi.waitFor(() => expect(row.querySelectorAll('.blocker-pill')).toHaveLength(1));
  await vi.waitFor(() => expect(document.activeElement).toBe(select));
  view.dispose();
});

it.each([
  ['item_done:a', 'Repair bridge is done. Set it back before adding a blocker.'],
  ['item_not_on_board:a', 'Repair bridge is no longer on this board.'],
  ['conflict', 'Someone changed the blockers at the same moment. Try again.'],
  ['blocker_cycle:a -> b -> a;hidden:a -> b:done:b', 'That makes a circle: Repair bridge → Restore lights → Repair bridge. Repair bridge blocks Restore lights is hidden while Restore lights is done.'],
  ['blocker_limit:1024:0', 'This board has reached its limit of 1024 blockers. Remove an existing blocker before adding another.'],
  ['blocker_limit:1024:1', 'This board has reached its limit of 1024 blockers. 1 relation is hidden while an item is done or gone. Remove a blocker to make room; an allowed caller can remove a hidden relation, or set its item back and remove it here.'],
  ['blocker_limit:1024:2', 'This board has reached its limit of 1024 blockers. 2 relations are hidden while items are done or gone. Remove a blocker to make room; an allowed caller can remove a hidden relation, or set its item back and remove it here.'],
])('s636_p2_4_refusal_%s', async (code, expected) => {
  const view = mount(board());
  await view.open('c');
  const original = window.watane.call;
  window.watane.call = vi.fn(async (name: string, args: unknown) => name === 'api.set-blocker' ? { err: code } : original(name, args)) as typeof window.watane.call;
  const row = view.host.querySelector<HTMLElement>('.order li[data-subject="c"]')!;
  const select = row.querySelector<HTMLSelectElement>('[data-blocker-subject]')!;
  select.value = 'a'; select.dispatchEvent(new Event('change', { bubbles: true }));
  row.querySelector<HTMLButtonElement>('.blocker-add')!.click();
  await vi.waitFor(() => expect(row.querySelector('.blocker-notice')?.textContent).toBe(expected));
  view.dispose();
});

it('regress_S636_own_last_remove_with_pick_next_enter_states_nothing', async () => {
  const current = board();
  current.blockers = [{ blocker: 'a', blocked: 'c', by: 'page', at: 1 }, { blocker: 'b', blocked: 'c', by: 'page', at: 1 }];
  const view = mount(current);
  await view.open('c');
  const row = () => view.host.querySelector<HTMLElement>('.order li[data-subject="c"]')!;
  const removals = () => row().querySelectorAll<HTMLButtonElement>('.blocker-pill button');
  await vi.waitFor(() => expect(removals()).toHaveLength(2));
  const select = row().querySelector<HTMLSelectElement>('[data-blocker-subject]')!;
  select.value = 'd'; select.dispatchEvent(new Event('change', { bubbles: true }));
  removals()[1].focus(); removals()[1].click(); // the person's Enter on the last pill's Remove
  await vi.waitFor(() => expect(removals()).toHaveLength(1));
  await new Promise(resolve => setTimeout(resolve, 50));
  const landed = document.activeElement as HTMLElement;
  expect(landed).toBe(row().querySelector('.blocker-toggle'));
  landed.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true })); // next Enter, meant as "remove"
  await new Promise(resolve => setTimeout(resolve, 50));
  expect(current.blockers.map(row => row.blocker).sort()).toEqual(['a']); // the pending pick "d" must not be stated
  view.dispose();
});

it('s636_p3_1_own_last_remove_without_pick_focuses_list', async () => {
  const current = board();
  current.blockers = [{ blocker: 'a', blocked: 'c', by: 'page', at: 1 }];
  const view = mount(current);
  await view.open('c');
  const row = view.host.querySelector<HTMLElement>('.order li[data-subject="c"]')!;
  row.querySelector<HTMLButtonElement>('[data-remove-blocker]')!.focus();
  row.querySelector<HTMLButtonElement>('[data-remove-blocker]')!.click();
  await vi.waitFor(() => expect(row.querySelector('[data-remove-blocker]')).toBeNull());
  await vi.waitFor(() => expect(document.activeElement).toBe(row.querySelector('[data-blocker-subject]')));
  view.dispose();
});
