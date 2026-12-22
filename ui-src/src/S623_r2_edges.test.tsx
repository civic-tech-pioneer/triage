/** Round 2 return and kept-add boundaries; design/TECHNICAL.md sections 4 and 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board = (id = 'a', items: Board['items'] = []): Board => ({
  id, source: `${id}.md`, space: 's', scale: 'scale', ranking: 'ranking', items,
  dimensions: [], ratings: [], order: [], work: [], 'rater-profile': null,
  'comparer-profile': null, population: 'people-first', 'import-pending': 0,
  tested: [], 'test-issue': null, 'deliberation-roles': [],
});
const refs = [{ id: 'a', space: 's', source: 'a.md' }, { id: 'b', space: 's', source: 'b.md' }];
const enter = (input: HTMLInputElement | HTMLTextAreaElement, value: string) => {
  input.value = value; input.dispatchEvent(new Event('input', { bubbles: true }));
};
const mount = (handler: (name: string, args: Record<string, unknown>) => Promise<{ ok: unknown } | { err: string }>) => {
  localStorage.setItem('triage-board', 'a');
  const call = vi.fn(handler);
  let changed: (event: unknown) => void = () => {};
  window.watane = { call, on: vi.fn((listener: (event: unknown) => void) => { changed = listener; }) } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  return { host, call, changed: (event: unknown) => changed(event), dispose: render(() => <App />, host) };
};
const form = (host: HTMLElement) => host.querySelector('section[aria-label="Add item"]')!;
afterEach(() => { vi.restoreAllMocks(); localStorage.clear(); document.body.replaceChildren(); });

it('s623_r2_return_guard_rearms_on_hidden_and_blur', async () => {
  const page = mount(async (name) => name === 'api.list-boards' ? { ok: refs } : name === 'api.get' ? { ok: board() } : { ok: true });
  await vi.waitFor(() => expect(form(page.host)).not.toBeNull());
  const reads = () => page.call.mock.calls.filter(([name]) => name === 'api.get').length;
  const initial = reads();
  window.dispatchEvent(new Event('blur'));
  window.dispatchEvent(new Event('focus'));
  window.dispatchEvent(new Event('focus'));
  await vi.waitFor(() => expect(reads()).toBe(initial + 1));
  const visibility = vi.spyOn(document, 'visibilityState', 'get');
  visibility.mockReturnValue('hidden'); document.dispatchEvent(new Event('visibilitychange'));
  visibility.mockReturnValue('visible'); document.dispatchEvent(new Event('visibilitychange'));
  await vi.waitFor(() => expect(reads()).toBe(initial + 2));
  window.dispatchEvent(new Event('blur')); window.dispatchEvent(new Event('focus'));
  await vi.waitFor(() => expect(reads()).toBe(initial + 3));
  page.dispose();
});

it('s623_r2_return_retries_one_conflict_and_keeps_notice_until_complete', async () => {
  let granted = false; let returns = 0;
  let release: () => void = () => {};
  const last = new Promise<void>(resolve => { release = resolve; });
  const page = mount(async name => {
    if (name === 'api.list-boards') return { ok: refs };
    if (name === 'api.continue-import') {
      if (!granted) return { err: 'not_granted' };
      returns++;
      if (returns === 1) return { err: 'conflict' };
      if (returns === 2) return { ok: false };
      await last; return { ok: true };
    }
    if (name === 'api.get') return { ok: board() };
    return { ok: null };
  });
  await vi.waitFor(() => expect(page.host.textContent).toContain('Access not granted'));
  granted = true; window.dispatchEvent(new Event('blur')); window.dispatchEvent(new Event('focus'));
  await vi.waitFor(() => expect(returns).toBe(3));
  expect(page.host.textContent).toContain('Access not granted');
  expect(page.host.textContent).not.toContain('Importing…');
  expect((page.host.querySelector('section[aria-label="Source"] button') as HTMLButtonElement).disabled).toBe(false);
  release();
  await vi.waitFor(() => expect(page.host.textContent).toContain('Board from a.md'));
  expect(page.host.textContent).not.toContain('Access not granted');
  page.dispose();
});

it('s623_r2_switch_during_return_stops_old_board_batches', async () => {
  let granted = false; let release: () => void = () => {};
  const held = new Promise<void>(resolve => { release = resolve; });
  let returning = 0;
  const page = mount(async (name, args) => {
    if (name === 'api.list-boards') return { ok: refs };
    if (name === 'api.continue-import') {
      if (args.board === 'a' && !granted) return { err: 'not_granted' };
      if (args.board === 'a') { returning++; await held; return { ok: false }; }
      return { ok: true };
    }
    if (name === 'api.get') return args.board === 'a' && !granted ? { err: 'not_granted' } : { ok: board(String(args.board)) };
    return { ok: null };
  });
  await vi.waitFor(() => expect(page.host.textContent).toContain('Access not granted'));
  granted = true; window.dispatchEvent(new Event('blur')); window.dispatchEvent(new Event('focus'));
  await vi.waitFor(() => expect(returning).toBe(1));
  const choice = page.host.querySelector('section[aria-label="Source"] select') as HTMLSelectElement;
  choice.value = 'b'; choice.dispatchEvent(new Event('change', { bubbles: true }));
  await vi.waitFor(() => expect(page.host.textContent).toContain('Board from b.md'));
  release();
  await new Promise(resolve => setTimeout(resolve, 50));
  expect(returning).toBe(1);
  expect(page.host.textContent).not.toContain('Board from a.md');
  page.dispose();
});

it('s623_r2_kept_add_captures_body_and_link_and_preserves_later_edits', async () => {
  let first = true; let release: () => void = () => {};
  const held = new Promise<void>(resolve => { release = resolve; });
  const sent: Record<string, unknown>[] = [];
  let stored = false;
  const page = mount(async (name, args) => {
    if (name === 'api.list-boards') return { ok: refs };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.add-item') {
      sent.push({ ...args });
      if (first) { first = false; await held; return { err: 'not_granted' }; }
      stored = true; return { ok: 'new' };
    }
    if (name === 'api.get') return { ok: board('a', stored ? [{ subject: 'new', title: 'New work', body: 'Original', link: 'https://old.test', gone: false, 'made-on-board': true }] : []) };
    return { ok: null };
  });
  await vi.waitFor(() => expect(form(page.host)).not.toBeNull());
  enter(form(page.host).querySelector('input')!, 'New work');
  enter(form(page.host).querySelector('textarea')!, 'Original');
  enter(form(page.host).querySelector('input[type="url"]')!, 'https://old.test');
  form(page.host).querySelector('button')!.click();
  await vi.waitFor(() => expect(sent).toHaveLength(1));
  enter(form(page.host).querySelector('textarea')!, 'Edited');
  enter(form(page.host).querySelector('input[type="url"]')!, 'https://new.test');
  window.dispatchEvent(new Event('blur')); window.dispatchEvent(new Event('focus')); // busy return is not consumed
  release();
  await vi.waitFor(() => expect(form(page.host).querySelector('[role="alert"]')).not.toBeNull());
  window.dispatchEvent(new Event('focus'));
  await vi.waitFor(() => expect(sent).toHaveLength(2));
  expect(sent[1]).toEqual({ board: 'a', title: 'New work', body: 'Original', link: 'https://old.test' });
  await vi.waitFor(() => expect(form(page.host).textContent).toContain('Added “New work”.'));
  expect((form(page.host).querySelector('textarea') as HTMLTextAreaElement).value).toBe('Edited');
  expect((form(page.host).querySelector('input[type="url"]') as HTMLInputElement).value).toBe('https://new.test');
  page.dispose();
});

it('s623_r2_refused_add_shows_only_the_form_notice_when_read_is_refused', async () => {
  let refusedRead = false;
  const page = mount(async name => {
    if (name === 'api.list-boards') return { ok: refs };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') return refusedRead ? { err: 'not_granted' } : { ok: board() };
    if (name === 'api.add-item') { refusedRead = true; return { err: 'not_granted' }; }
    return { ok: null };
  });
  await vi.waitFor(() => expect(form(page.host)).not.toBeNull());
  enter(form(page.host).querySelector('input')!, 'New work');
  form(page.host).querySelector('button')!.click();
  await vi.waitFor(() => expect(form(page.host).querySelector('[role="alert"]')).not.toBeNull());
  page.changed({ type: 'event', function: 'board-changed' });
  await vi.waitFor(() => expect(page.call.mock.calls.filter(([name]) => name === 'api.get')).toHaveLength(2));
  expect(page.host.querySelectorAll('[role="alert"]')).toHaveLength(1);
  page.dispose();
});
