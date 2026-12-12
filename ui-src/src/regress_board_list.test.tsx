/** Tests that a page with no kept board finds the logic's boards: mod windows keep no storage once closed (design/TECHNICAL.md section 5). */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const view = (id: string, source: string): Board => ({
  id, source, space: 'default', scale: 'scale:1', ranking: 'ranking:1', items: [], dimensions: [], ratings: [], order: [], work: [],
  'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
});
const boards = [{ id: 'board:old', space: 'default', source: 'old.md' }, { id: 'board:new', space: 'default', source: 'demo-plan.md' }];
type Call = (name: string, args: Record<string, unknown>) => Promise<{ ok: unknown } | { err: string }>;
const mount = (call: Call) => {
  const spy = vi.fn(call);
  window.watane = { call: spy, on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  return { host, call: spy, dispose: render(() => <App />, host) };
};
const sourceLabel = (host: HTMLElement) => Array.from(host.querySelectorAll('label')).find(entry => entry.textContent?.startsWith('Source label'))!.querySelector('input')!;
const answer: Call = async (name, args) => {
  if (name === 'api.list-boards') return { ok: boards };
  if (name === 'api.continue-import') return { ok: true };
  if (name === 'api.get') return { ok: view(String(args.board), args.board === 'board:old' ? 'old.md' : 'demo-plan.md') };
  return { ok: null };
};

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });

it('a_page_with_no_kept_board_shows_the_newest_board_the_logic_holds', async () => {
  const { host, call, dispose } = mount(answer);
  await vi.waitFor(() => expect(sourceLabel(host).value).toBe('demo-plan.md'));
  expect(call).toHaveBeenCalledWith('api.get', expect.objectContaining({ board: 'board:new' }));
  dispose();
});

it('the_board_choice_switches_to_another_board', async () => {
  const { host, dispose } = mount(answer);
  await vi.waitFor(() => expect(sourceLabel(host).value).toBe('demo-plan.md'));
  const choice = Array.from(host.querySelectorAll('label')).find(entry => entry.textContent?.startsWith('Board'))!.querySelector('select')!;
  choice.value = 'board:old'; choice.dispatchEvent(new Event('change', { bubbles: true }));
  await vi.waitFor(() => expect(sourceLabel(host).value).toBe('old.md'));
  dispose();
});

it('a_kept_board_stays_selected_and_the_choice_lists_the_others', async () => {
  localStorage.setItem('triage-board', 'board:old');
  const { host, call, dispose } = mount(answer);
  await vi.waitFor(() => expect(sourceLabel(host).value).toBe('old.md'));
  const choice = () => Array.from(host.querySelectorAll('label')).find(entry => entry.textContent?.startsWith('Board'))?.querySelector('select');
  await vi.waitFor(() => expect(Array.from(choice()?.options ?? []).map(option => option.value)).toContain('board:new'));
  expect(choice()!.value).toBe('board:old');
  expect(call).not.toHaveBeenCalledWith('api.get', expect.objectContaining({ board: 'board:new' }));
  dispose();
});

it('a_logic_without_the_list_leaves_the_form', async () => {
  const { host, dispose } = mount(async name => name === 'api.list-boards' ? { err: 'unknown function' } : { ok: null });
  await vi.waitFor(() => expect(host.querySelector('button')?.textContent).toBe('Create board'));
  expect(host.querySelector('[role="alert"]')).toBeNull();
  dispose();
});
