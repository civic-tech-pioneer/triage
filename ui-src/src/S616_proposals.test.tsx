/** S616 proposal controls, owned by design/TECHNICAL.md section 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = {
  id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'rank',
  items: [{ subject: 'a', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false }],
  proposals: [{ subject: 'p', title: '<script>New work', body: 'A draft', status: 'pending' }],
  dimensions: [], ratings: [], order: [], work: [], 'rater-profile': null,
  'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [],
  'test-issue': null, 'deliberation-roles': [],
};

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });

it('ac1_f_itm_6_lists_pending_proposals_separately_and_requests_one_text_turn', async () => {
  localStorage.setItem('triage-board', board.id);
  const call = vi.fn(async (name: string, _args?: unknown) => ({ ok: name === 'api.list-boards' ? [{ id: 'b', source: 'plan.md', space: 's' }] : name === 'api.continue-import' ? true : name === 'api.propose' ? 1 : board }));
  window.watane = { call, on: vi.fn() };
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('.proposals li')).not.toBeNull());
  expect(host.querySelector('.order')?.textContent).not.toContain('New work');
  expect(host.querySelector('.proposals li')?.textContent).toContain('<script>New work');
  expect(host.querySelector('.proposals script')).toBeNull();
  expect(host.querySelector<HTMLAnchorElement>('.proposals a')?.href).toContain('space=s#drafts');
  const section = host.querySelector('section[aria-label="Proposals"]')!;
  const inputs = section.querySelectorAll('input, textarea');
  for (const [input, text] of [[inputs[0], 'mock-proposer'], [inputs[1], 'Suggest a small task'] ] as const) {
    (input as HTMLInputElement).value = text;
    input.dispatchEvent(new Event('input', { bubbles: true }));
  }
  section.querySelector('button')!.click();
  await vi.waitFor(() => expect(call.mock.calls.some(args => args[0] === 'api.propose')).toBe(true));
  const args = call.mock.calls.find(args => args[0] === 'api.propose')![1] as Record<string, string>;
  expect(args).toMatchObject({ board: 'b', profile: 'mock-proposer', prompt: 'Suggest a small task' });
  expect(args.key.length).toBeGreaterThan(0);
  dispose();
});
