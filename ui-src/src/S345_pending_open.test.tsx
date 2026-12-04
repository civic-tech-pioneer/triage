/** S345-2 (#71): a Create board refused with not_granted survives a page reload (design/TECHNICAL.md section 5). */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = {
  id: 'board:new', source: 'plan.md', space: 'fresh', scale: 'scale:1', ranking: 'ranking:1',
  items: [{ subject: 'item:1', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false }],
  dimensions: [], ratings: [], order: [], work: [], 'rater-profile': null, 'comparer-profile': null,
  population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
};
type Call = (name: string, args: Record<string, unknown>) => Promise<{ ok: unknown } | { err: string }>;
const mount = (call: Call) => {
  const spy = vi.fn(call);
  window.watane = { call: spy, on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  return { host, call: spy, dispose: render(() => <App />, host) };
};
const button = (host: HTMLElement, text: string) => Array.from(host.querySelectorAll('button')).find(entry => entry.textContent === text);
const input = (host: HTMLElement, label: string) => Array.from(host.querySelectorAll('label')).find(entry => entry.textContent?.startsWith(label))!.querySelector('input')!;
const NOTICE = 'Approve triage, rating and ranking for space “fresh” in Attitudes. The board is made when you come back to this page.';
const opens = (call: ReturnType<typeof vi.fn>) => call.mock.calls.filter(([name]) => name === 'api.open-board');
/** Creates a board in space "fresh" that Attitudes refuses, as the person does before a reload; `check` sees the page before it goes. */
const refusedCreate = async (refusal = 'not_granted', check: (host: HTMLElement) => void = () => {}) => {
  const first = mount(async name => name === 'api.open-board' ? { err: refusal } : { ok: true });
  const space = input(first.host, 'Space'); space.value = 'fresh'; space.dispatchEvent(new Event('input', { bubbles: true }));
  const field = input(first.host, 'Markdown file');
  const picked = new File(['- Alpha\n'], 'plan.md'); Object.defineProperty(picked, 'text', { value: async () => '- Alpha\n' });
  Object.defineProperty(field, 'files', { value: [picked] }); field.dispatchEvent(new Event('change', { bubbles: true }));
  await vi.waitFor(() => expect(button(first.host, 'Create board')?.disabled).toBe(false));
  button(first.host, 'Create board')!.click();
  await vi.waitFor(() => expect(first.host.querySelector('[role="alert"]')).not.toBeNull());
  check(first.host);
  first.dispose(); document.body.replaceChildren();
};

afterEach(() => { vi.restoreAllMocks(); localStorage.clear(); document.body.replaceChildren(); });
it('s345_2_ac1_f_itm_1_a_reload_keeps_the_pending_board_and_makes_it_on_return', async () => {
  await refusedCreate();
  // The reload: still refused, so the notice is back and names the space.
  const still = mount(async name => name === 'api.open-board' ? { err: 'not_granted' } : { ok: true });
  await vi.waitFor(() => expect(still.host.querySelector('[role="alert"]')?.textContent).toBe(NOTICE));
  expect(opens(still.call)[0][1]).toMatchObject({ space: 'fresh', source: 'plan.md', markdown: '- Alpha\n' });
  still.dispose(); document.body.replaceChildren();
  // Another reload after the approval: the board is made without a click.
  const back = mount(async name => name === 'api.open-board' ? { ok: board.id } : name === 'api.continue-import' ? { ok: true } : { ok: board });
  await vi.waitFor(() => expect(back.host.textContent).toContain('Board from plan.md'));
  expect(opens(back.call)).toHaveLength(1);
  expect(opens(back.call)[0][1]).toMatchObject({ space: 'fresh', source: 'plan.md', markdown: '- Alpha\n' });
  expect(back.host.querySelector('[role="alert"]')).toBeNull();
  expect(localStorage.getItem('triage-board')).toBe(board.id);
  back.dispose(); document.body.replaceChildren();
  // AC3: made once, forgotten: a later reload does not open it again.
  const later = mount(async name => name === 'api.continue-import' ? { ok: true } : { ok: board });
  await vi.waitFor(() => expect(later.host.textContent).toContain('Board from plan.md'));
  expect(opens(later.call)).toHaveLength(0);
  later.dispose();
});
it('s345_2_ac1_f_itm_1_the_kept_board_is_made_when_the_person_comes_back', async () => {
  await refusedCreate();
  let granted = false;
  const page = mount(async name => name === 'api.open-board' ? (granted ? { ok: board.id } : { err: 'not_granted' }) : name === 'api.continue-import' ? { ok: true } : { ok: board });
  await vi.waitFor(() => expect(page.host.querySelector('[role="alert"]')?.textContent).toBe(NOTICE));
  granted = true;
  window.dispatchEvent(new Event('focus'));
  await vi.waitFor(() => expect(page.host.textContent).toContain('Board from plan.md'));
  expect(page.host.querySelector('[role="alert"]')).toBeNull();
  page.dispose();
});
it('s345_2_ac2_f_itm_1_no_notice_after_a_reload_when_the_request_could_not_be_kept', async () => {
  const setItem = Storage.prototype.setItem;
  vi.spyOn(Storage.prototype, 'setItem').mockImplementation(function (this: Storage, key: string, value: string) { if (key === 'triage-pending-open') throw new DOMException('full', 'QuotaExceededError'); setItem.call(this, key, value); });
  // F1.1 (S345 r1): the page that could not keep the request does not promise it either.
  await refusedCreate('not_granted', host => expect(host.textContent).not.toContain('The board is made when you come back'));
  const page = mount(async name => name === 'api.open-board' ? { err: 'not_granted' } : { ok: true });
  await new Promise(resolve => setTimeout(resolve, 20));
  expect(page.host.querySelector('[role="alert"]')).toBeNull();
  expect(page.host.textContent).not.toContain('The board is made when you come back');
  expect(opens(page.call)).toHaveLength(0);
  page.dispose();
});
it('s345_2_ac3_f_itm_1_another_refusal_forgets_the_pending_board', async () => {
  await refusedCreate();
  const failed = mount(async name => name === 'api.open-board' ? { err: 'invalid_source' } : { ok: true });
  await vi.waitFor(() => expect(failed.host.querySelector('[role="alert"]')?.textContent).toContain('invalid_source'));
  failed.dispose(); document.body.replaceChildren();
  const later = mount(async () => ({ ok: true }));
  await new Promise(resolve => setTimeout(resolve, 20));
  expect(opens(later.call)).toHaveLength(0);
  expect(later.host.querySelector('[role="alert"]')).toBeNull();
  later.dispose();
});
