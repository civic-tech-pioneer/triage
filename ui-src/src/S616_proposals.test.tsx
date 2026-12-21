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

it('s616_return_from_attitudes_moves_confirmed_proposal_into_the_order', async () => {
  localStorage.setItem('triage-board', board.id);
  let accepted = false;
  const confirmed: Board = {
    ...board,
    items: [...board.items, { subject: 'p', title: '<script>New work', body: 'A draft', link: '', gone: false }],
    proposals: [],
    order: [{ subject: 'p', title: '<script>New work', 'score-milli': 0, certainty: 'placed', comparisons: 0 }],
  };
  window.watane = { call: vi.fn(async (name: string) => ({ ok: name === 'api.list-boards' ? [{ id: 'b', source: 'plan.md', space: 's' }] : name === 'api.continue-import' ? true : accepted ? confirmed : board })), on: vi.fn() };
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('.proposals li')).not.toBeNull());
  accepted = true;
  window.dispatchEvent(new Event('focus'));
  await vi.waitFor(() => expect(host.querySelector('.order')?.textContent).toContain('New work'));
  expect(host.querySelector('.proposals li')).toBeNull();
  dispose();
});

it('s616_unsent_proposal_does_not_claim_to_wait_for_a_decision', async () => {
  localStorage.setItem('triage-board', board.id);
  window.watane = { call: vi.fn(async (name: string) => ({ ok: name === 'api.list-boards' ? [{ id: 'b', source: 'plan.md', space: 's' }] : name === 'api.continue-import' ? true : { ...board, proposals: [{ ...board.proposals![0], status: 'not-sent' }] } })), on: vi.fn() };
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('.proposals li')).not.toBeNull());
  expect(host.querySelector('.proposals li')?.textContent).toContain('Not sent for review');
  expect(host.querySelector('.proposals li')?.textContent).not.toContain('Waiting for your decision');
  dispose();
});

it('s616_equal_titles_label_the_accepted_proposal', async () => {
  localStorage.setItem('triage-board', board.id);
  const duplicate: Board = { ...board, proposals: [], items: [
    { ...board.items[0], title: 'Same title', proposed: false },
    { subject: 'p', title: 'Same title', body: 'Agent work', link: '', gone: false, proposed: true },
  ], order: [{ subject: 'p', title: 'Same title', 'score-milli': 0, certainty: 'placed', comparisons: 0 }] };
  window.watane = { call: vi.fn(async (name: string) => ({ ok: name === 'api.list-boards' ? [{ id: 'b', source: 'plan.md', space: 's' }] : name === 'api.continue-import' ? true : duplicate })), on: vi.fn() };
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('.order')?.textContent).toContain('Same title (proposed)'));
  expect(Array.from(host.querySelectorAll('option')).some(option => option.textContent === 'Same title (proposed)')).toBe(true);
  dispose();
});

it('s616_r2_new_ask_after_invalid_answer_uses_a_fresh_turn_key', async () => {
  localStorage.setItem('triage-board', board.id);
  const keys: string[] = [];
  const call = vi.fn(async (name: string, args?: unknown) => {
    if (name === 'api.propose') { keys.push((args as { key: string }).key); return { err: 'invalid_proposal_answer' }; }
    return { ok: name === 'api.list-boards' ? [{ id: 'b', source: 'plan.md', space: 's' }] : name === 'api.continue-import' ? true : { ...board, proposals: [] } };
  });
  window.watane = { call, on: vi.fn() };
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('section[aria-label="Proposals"]')).not.toBeNull());
  const section = host.querySelector('section[aria-label="Proposals"]')!;
  const [profile, prompt] = Array.from(section.querySelectorAll('input, textarea')) as HTMLInputElement[];
  const type = (input: HTMLInputElement, text: string) => { input.value = text; input.dispatchEvent(new Event('input', { bubbles: true })); };
  type(profile, 'mock-proposer'); type(prompt, 'Suggest a small task');
  section.querySelector('button')!.click();
  await vi.waitFor(() => expect(keys.length).toBe(1));
  await vi.waitFor(() => expect(section.querySelector('button')!.disabled).toBe(false));
  type(prompt, 'Suggest one task, as plain JSON');
  section.querySelector('button')!.click();
  await vi.waitFor(() => expect(keys.length).toBe(2));
  expect(keys[1]).not.toBe(keys[0]);
  dispose();
});

it.each(['invalid_proposal_answer', 'invalid_proposal_count', 'invalid_proposal_entry', 'proposal_answer_too_large', 'role_turn:unreadable:bad text'])('s616_r2_%s_clears_the_turn_key', async (failure) => {
  localStorage.setItem('triage-board', board.id);
  const keys: string[] = [];
  window.watane = { call: vi.fn(async (name: string, args?: unknown) => {
    if (name === 'api.propose') { keys.push((args as { key: string }).key); return { err: failure }; }
    return { ok: name === 'api.list-boards' ? [{ id: 'b', source: 'plan.md', space: 's' }] : name === 'api.continue-import' ? true : board };
  }), on: vi.fn() };
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('section[aria-label="Proposals"]')).not.toBeNull());
  const section = host.querySelector('section[aria-label="Proposals"]')!;
  const [profile, prompt] = Array.from(section.querySelectorAll('input, textarea')) as HTMLInputElement[];
  for (const [input, text] of [[profile, 'mock-proposer'], [prompt, 'Suggest a small task']] as const) {
    input.value = text; input.dispatchEvent(new Event('input', { bubbles: true }));
  }
  section.querySelector('button')!.click();
  await vi.waitFor(() => expect(keys.length).toBe(1));
  await vi.waitFor(() => expect(section.querySelector('button')!.disabled).toBe(false));
  section.querySelector('button')!.click();
  await vi.waitFor(() => expect(keys.length).toBe(2));
  expect(keys[1]).not.toBe(keys[0]);
  expect(host.textContent).not.toContain('request key');
  dispose();
});

it('s616_r2_editing_a_profile_after_grant_refusal_uses_a_new_turn', async () => {
  localStorage.setItem('triage-board', board.id);
  const keys: string[] = [];
  window.watane = { call: vi.fn(async (name: string, args?: unknown) => {
    if (name === 'api.propose') { keys.push((args as { key: string }).key); return { err: 'not_granted' }; }
    return { ok: name === 'api.list-boards' ? [{ id: 'b', source: 'plan.md', space: 's' }] : name === 'api.continue-import' ? true : board };
  }), on: vi.fn() };
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('section[aria-label="Proposals"]')).not.toBeNull());
  const section = host.querySelector('section[aria-label="Proposals"]')!;
  const [profile, prompt] = Array.from(section.querySelectorAll('input, textarea')) as HTMLInputElement[];
  const type = (input: HTMLInputElement, text: string) => { input.value = text; input.dispatchEvent(new Event('input', { bubbles: true })); };
  type(profile, 'mock-proposer'); type(prompt, 'Suggest work');
  section.querySelector('button')!.click();
  await vi.waitFor(() => expect(keys.length).toBe(1));
  await vi.waitFor(() => expect(section.querySelector('button')!.disabled).toBe(false));
  expect(host.textContent).toContain('Approve triage proposals in Attitudes');
  type(profile, 'another-proposer');
  section.querySelector('button')!.click();
  await vi.waitFor(() => expect(keys.length).toBe(2));
  expect(keys[1]).not.toBe(keys[0]);
  dispose();
});
