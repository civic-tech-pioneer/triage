/** S623 upkeep of board item recovery and notices; design/TECHNICAL.md sections 4 and 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const view = (id: string, items: Board['items'] = []): Board => ({
  id, source: `${id}.md`, space: 's', scale: 'scale', ranking: 'ranking', items,
  dimensions: [], ratings: [], order: [], work: [], 'rater-profile': null,
  'comparer-profile': null, population: 'people-first', 'import-pending': 0,
  tested: [], 'test-issue': null, 'deliberation-roles': [],
});
const boards = [{ id: 'a', source: 'a.md', space: 's' }, { id: 'b', source: 'b.md', space: 's' }];
const type = (input: HTMLInputElement, value: string) => {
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
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });

it('s623_ac1_f_itm_7_refused_add_finishes_on_return_and_notice_goes_only_after_visible', async () => {
  let pending = false; let granted = false; let registered = false;
  const page = mount(async (name) => {
    if (name === 'api.list-boards') return { ok: boards };
    if (name === 'api.add-item') { pending = true; return { err: 'not_granted' }; }
    if (name === 'api.continue-import') { if (pending && !granted) return { err: 'not_granted' }; if (pending) registered = true; return { ok: true }; }
    if (name === 'api.get') return { ok: view('a', registered ? [{ subject: 'new', title: 'New work', body: 'Details', link: '', gone: false, 'made-on-board': true }] : []) };
    return { ok: null };
  });
  await vi.waitFor(() => expect(form(page.host)).not.toBeNull());
  type(form(page.host).querySelector('input')!, 'New work');
  type(form(page.host).querySelector('textarea') as unknown as HTMLInputElement, 'Details');
  form(page.host).querySelector('button')!.click();
  await vi.waitFor(() => expect(form(page.host).querySelector('[role="alert"]')?.textContent).toContain('access is back'));
  expect(page.host.querySelectorAll('[role="alert"]')).toHaveLength(1);
  page.changed({ type: 'event', function: 'board-changed' });
  await new Promise(resolve => setTimeout(resolve, 100));
  expect(form(page.host).querySelector('[role="alert"]')).not.toBeNull();
  granted = true; window.dispatchEvent(new Event('focus'));
  await vi.waitFor(() => expect(page.host.querySelector('[aria-label="Item overview"]')?.textContent).toContain('New work'));
  expect(form(page.host).querySelector('[role="alert"]')).toBeNull();
  expect(form(page.host).textContent).toContain('Added “New work”.');
  expect((form(page.host).querySelector('input') as HTMLInputElement).value).toBe('');
  expect((form(page.host).querySelector('textarea') as HTMLTextAreaElement).value).toBe('');
  page.dispose();
});

it('s623_ac2_f_itm_7_added_status_clears_on_board_switch_and_title_edit', async () => {
  const page = mount(async (name, args) => {
    if (name === 'api.list-boards') return { ok: boards };
    if (name === 'api.add-item') return { ok: 'new' };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') return { ok: view(String(args.board)) };
    return { ok: null };
  });
  await vi.waitFor(() => expect(form(page.host)).not.toBeNull());
  const title = form(page.host).querySelector('input')!;
  type(title, 'First'); form(page.host).querySelector('button')!.click();
  await vi.waitFor(() => expect(form(page.host).textContent).toContain('Added “First”.'));
  type(title, 'Second');
  expect(form(page.host).textContent).not.toContain('Added “First”.');
  form(page.host).querySelector('button')!.click();
  await vi.waitFor(() => expect(form(page.host).textContent).toContain('Added “Second”.'));
  type(form(page.host).querySelector('textarea') as unknown as HTMLInputElement, 'A body');
  expect(form(page.host).textContent).not.toContain('Added “Second”.');
  type(title, 'Second');
  form(page.host).querySelector('button')!.click();
  await vi.waitFor(() => expect(form(page.host).textContent).toContain('Added “Second”.'));
  type(form(page.host).querySelector('input[type="url"]')!, 'https://example.test');
  expect(form(page.host).textContent).not.toContain('Added “Second”.');
  const choice = page.host.querySelector('section[aria-label="Source"] select')! as HTMLSelectElement;
  choice.value = 'b'; choice.dispatchEvent(new Event('change', { bubbles: true }));
  await vi.waitFor(() => expect(choice.value).toBe('b'));
  expect(form(page.host).textContent).not.toContain('Added “Second”.');
  page.dispose();
});

it('s623_ac3_f_itm_7_invalid_item_message_names_character_and_byte_limits', async () => {
  const page = mount(async (name, args) => {
    if (name === 'api.list-boards') return { ok: boards };
    if (name === 'api.add-item') return { err: 'invalid_item' };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') return { ok: view(String(args.board)) };
    return { ok: null };
  });
  await vi.waitFor(() => expect(form(page.host)).not.toBeNull());
  type(form(page.host).querySelector('input')!, 'New work');
  form(page.host).querySelector('button')!.click();
  await vi.waitFor(() => expect(form(page.host).querySelector('[role="alert"]')).not.toBeNull());
  expect(form(page.host).querySelector('[role="alert"]')?.textContent).toMatch(/4,096 characters.*8,192 UTF-8 bytes/);
  page.dispose();
});

it('regress_S623_click_on_return_is_kept', async () => {
  const page = mount(async (name) => {
    if (name === 'api.list-boards') return { ok: boards };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') return { ok: view('a') };
    return { ok: 'new' };
  });
  await vi.waitFor(() => expect(form(page.host)).not.toBeNull());
  type(form(page.host).querySelector('input')!, 'New work');
  await new Promise(resolve => setTimeout(resolve, 50));
  window.dispatchEvent(new Event('focus'));          // mousedown into the window
  form(page.host).querySelector('button')!.click();   // then the click
  await new Promise(resolve => setTimeout(resolve, 100));
  expect(page.call.mock.calls.some(([name]) => name === 'api.add-item')).toBe(true);
  page.dispose();
});

it('s623_r1_return_without_pending_uses_one_refresh_and_keeps_controls_ready', async () => {
  const page = mount(async (name) => {
    if (name === 'api.list-boards') return { ok: boards };
    if (name === 'api.get') return { ok: view('a') };
    return { ok: true };
  });
  await vi.waitFor(() => expect(form(page.host)).not.toBeNull());
  type(form(page.host).querySelector('input')!, 'New work');
  await vi.waitFor(() => expect(form(page.host).querySelector('button')!.hasAttribute('disabled')).toBe(false));
  const reads = page.call.mock.calls.filter(([name]) => name === 'api.get').length;
  window.dispatchEvent(new Event('blur'));
  window.dispatchEvent(new Event('focus'));
  window.dispatchEvent(new Event('focus'));
  expect(form(page.host).querySelector('button')!.hasAttribute('disabled')).toBe(false);
  expect(page.host.textContent).not.toContain('Importing…');
  await vi.waitFor(() => expect(page.call.mock.calls.filter(([name]) => name === 'api.get')).toHaveLength(reads + 1));
  expect(page.call.mock.calls.filter(([name]) => name === 'api.continue-import')).toHaveLength(1);
  page.dispose();
});

it('s623_r1_second_refusal_keeps_the_form_notice', async () => {
  let adds = 0;
  const page = mount(async (name) => {
    if (name === 'api.list-boards') return { ok: boards };
    if (name === 'api.get') return { ok: view('a') };
    if (name === 'api.add-item') { adds++; return { err: 'not_granted' }; }
    return { ok: true };
  });
  await vi.waitFor(() => expect(form(page.host)).not.toBeNull());
  type(form(page.host).querySelector('input')!, 'New work');
  form(page.host).querySelector('button')!.click();
  await vi.waitFor(() => expect(form(page.host).querySelector('[role="alert"]')).not.toBeNull());
  window.dispatchEvent(new Event('blur'));
  window.dispatchEvent(new Event('focus'));
  await vi.waitFor(() => expect(adds).toBe(2));
  expect(form(page.host).querySelector('[role="alert"]')?.textContent).toContain('access is back');
  expect(page.host.querySelectorAll('[role="alert"]')).toHaveLength(1);
  page.dispose();
});

it('regress_S623_add_refused_before_stored_joins_on_return', async () => {
  let granted = false; let stored = false;
  const page = mount(async (name) => {
    if (name === 'api.list-boards') return { ok: boards };
    if (name === 'api.add-item') { if (!granted) return { err: 'not_granted' }; stored = true; return { ok: 'new' }; }
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') return { ok: view('a', stored ? [{ subject: 'new', title: 'New work', body: '', link: '', gone: false, 'made-on-board': true }] : []) };
    return { ok: null };
  });
  await vi.waitFor(() => expect(form(page.host)).not.toBeNull());
  type(form(page.host).querySelector('input')!, 'New work');
  form(page.host).querySelector('button')!.click();
  await vi.waitFor(() => expect(form(page.host).querySelector('[role="alert"]')?.textContent).toContain('access is back'));
  granted = true; window.dispatchEvent(new Event('focus'));
  await vi.waitFor(() => expect(page.host.querySelector('[aria-label="Item overview"]')?.textContent).toContain('New work'), { timeout: 3000 });
  expect(form(page.host).querySelector('[role="alert"]')).toBeNull();
  page.dispose();
});
