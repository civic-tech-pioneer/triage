/** adv S613: a new board's Judge choice while another board is shown (TECHNICAL 9.4). */
import { render } from 'solid-js/web';
import { expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const shown: Board = {
  id: 'b', source: 'plan.md', space: 'space-a', scale: 's', ranking: 'r',
  items: [{ subject: 'a', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false }],
  dimensions: [], ratings: [], order: [], work: [], 'rater-profile': null, 'comparer-profile': null,
  population: 'people', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': ['proposer', 'judge'],
};

it('adv_S613_new_board_can_be_created_without_judge_while_a_judge_board_is_shown', async () => {
  localStorage.setItem('triage-board', shown.id);
  const calls: [string, any][] = [];
  window.watane = { call: vi.fn(async (name: string, args: any) => { calls.push([name, args]); return { ok: name === 'api.continue-import' ? true : name === 'api.list-boards' ? [{ id: 'b', source: 'plan.md', space: 'space-a' }] : name === 'api.open-board' ? 'new' : shown }; }), on: vi.fn() };
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('.tested')).not.toBeNull());
  const source = host.querySelector('section[aria-label="Source"]')!;
  const inputs = Array.from(source.querySelectorAll<HTMLInputElement>('input'));
  const spaceInput = inputs[0]; spaceInput.value = 'space-b'; spaceInput.dispatchEvent(new Event('input', { bubbles: true }));
  const label = inputs.find(i => i.placeholder === 'factory/PLAN.md')!; label.value = 'new.md'; label.dispatchEvent(new Event('input', { bubbles: true }));
  const judge = Array.from(source.querySelectorAll('label')).find(l => l.textContent?.includes('Judge (Jev)'))!.querySelector('input')!;
  judge.click(); // the person unchecks Judge for the new board
  const fileInput = source.querySelector<HTMLInputElement>('input[type=file]')!;
  const file = new File(['- One\n- Two\n'], 'new.md'); Object.defineProperty(file, 'text', { value: async () => '- One\n- Two\n' });
  Object.defineProperty(fileInput, 'files', { value: [file] }); fileInput.dispatchEvent(new Event('change', { bubbles: true }));
  const open = Array.from(source.querySelectorAll('button')).find(b => b.textContent?.includes('Open or reload'))!; await vi.waitFor(() => expect(open.disabled).toBe(false)); open.click();
  await vi.waitFor(() => expect(calls.some(([n]) => n === 'api.open-board')).toBe(true));
  const args = calls.find(([n]) => n === 'api.open-board')![1];
  expect(args.space).toBe('space-b');
  expect(args['deliberation-roles']).not.toContain('judge');
  dispose();
});
