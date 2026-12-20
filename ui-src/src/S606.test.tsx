/** Run until placed coverage, owned by design/TECHNICAL.md section 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const base: Board = {
  id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'rank',
  items: [
    { subject: 'a', title: 'Alpha', body: '', link: '', gone: false },
    { subject: 'b', title: 'Beta', body: '', link: '', gone: false },
  ],
  dimensions: [{ id: 'i', name: 'Importance' }, { id: 'u', name: 'Urgency' }, { id: 'h', name: 'holds up' }],
  ratings: [], order: [], work: [], 'rater-profile': 'rater', 'comparer-profile': 'comparer',
  population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
};
const mount = (turn: (name: string, args: Record<string, unknown>) => Promise<{ ok: unknown } | { err: string }>, initial = 'b') => {
  localStorage.setItem('triage-board', initial);
  window.watane = { call: vi.fn(async (name: string, args: Record<string, unknown>) => {
    if (name === 'api.continue-import') return { ok: true };
    return turn(name, args);
  }), on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  return { host, dispose, call: vi.mocked(window.watane.call) };
};
const action = (host: HTMLElement) => Array.from(host.querySelectorAll('button')).find(button => button.textContent === 'Run until placed')!;
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });

it('adv_S606_board_switch_mid_batch_moves_agent_turns_to_other_board', async () => {
  let release: () => void = () => {};
  const gate = new Promise<void>(resolve => { release = resolve; });
  const turns: string[] = [];
  let raters = 0;
  const { host, dispose } = mount(async (name, args) => {
    if (name === 'api.list-boards') return { ok: [{ id: 'a', space: 's', source: 'a.md' }, { id: 'c', space: 's', source: 'c.md' }] };
    if (name === 'api.get') return { ok: { ...base, id: args.board, source: `${args.board}.md` } };
    if (name === 'api.run-rater') { turns.push(`${name}:${args.board}`); if (++raters === 1) await gate; return { ok: 'rated' }; }
    if (name === 'api.run-comparer') { turns.push(`${name}:${args.board}`); return { err: 'no-pair' }; }
    return { ok: null };
  }, 'a');
  await vi.waitFor(() => expect(action(host)).toBeDefined());
  action(host).click();
  await vi.waitFor(() => expect(raters).toBe(1));
  const picker = Array.from(host.querySelectorAll('select')).find(select => select.closest('label')?.textContent?.startsWith('Board'))!;
  picker.value = 'c';
  picker.dispatchEvent(new Event('change', { bubbles: true }));
  release();
  await vi.waitFor(() => expect(action(host).disabled).toBe(false));
  expect(turns.filter(t => !t.endsWith(':a'))).toEqual([]);
  dispose();
});

it('ac1_awaits_all_rateable_jobs_then_pairs_until_exhausted_and_placed', async () => {
  // F-AGT-5: one run reaches all ratings and comparisons while the page is open.
  let release: () => void = () => {};
  const gate = new Promise<void>(resolve => { release = resolve; });
  let turns = 0;
  const { host, dispose, call } = mount(async name => {
    if (name === 'api.get') return { ok: { ...base, order: turns >= 3 ? base.items.map(item => ({ subject: item.subject, title: item.title, 'score-milli': 0, certainty: 'draft', comparisons: 1 })) : [] } };
    if (name === 'api.run-rater') { if (turns === 0) await gate; turns++; return { ok: 'rated' }; }
    if (name === 'api.run-comparer') { turns++; return turns <= 6 ? { ok: 'pair' } : { err: 'no-pair' }; }
    return { ok: null };
  });
  await vi.waitFor(() => expect(action(host)).toBeDefined());
  action(host).click();
  await vi.waitFor(() => expect(call.mock.calls.filter(([name]) => name === 'api.run-rater')).toHaveLength(1));
  expect(call.mock.calls.filter(([name]) => name === 'api.run-comparer')).toHaveLength(0);
  release();
  await vi.waitFor(() => expect(host.querySelector('[role=status]')?.textContent).toContain('Every item is placed'));
  expect(call.mock.calls.filter(([name]) => name === 'api.run-rater').map(([, args]) => (args as { dimension: string }).dimension)).toEqual(['i', 'u', 'i', 'u']);
  expect(call.mock.calls.filter(([name]) => name === 'api.run-comparer')).toHaveLength(3);
  expect(host.textContent).not.toContain('not placed yet');
  dispose();
});

it('ac2_reports_progress_in_the_existing_status_line', async () => {
  let release: () => void = () => {};
  const gate = new Promise<void>(resolve => { release = resolve; });
  const { host, dispose } = mount(async name => name === 'api.get' ? { ok: base } : name === 'api.run-rater' ? (await gate, { ok: 'rated' }) : { err: 'no-pair' });
  await vi.waitFor(() => expect(action(host)).toBeDefined());
  action(host).click();
  await vi.waitFor(() => expect(host.querySelector('[role=status]')?.textContent).toContain('1 of 4'));
  release();
  await vi.waitFor(() => expect(action(host).disabled).toBe(false));
  dispose();
});

it('ac2_accepts_exported_json_in_the_source_picker', async () => {
  const { host, dispose } = mount(async name => name === 'api.get' ? { ok: base } : { ok: null });
  await vi.waitFor(() => expect(host.querySelector('input[type=file]')).not.toBeNull());
  const picker = host.querySelector<HTMLInputElement>('input[type=file]')!;
  expect(picker.closest('label')?.textContent).toContain('Source file');
  expect(picker.accept).toContain('.json');
  expect(picker.accept).toContain('application/json');
  expect(host.textContent).toContain('exported target-work file');
  dispose();
});

it('ac3_skips_held_claims_stops_on_session_limit_and_exposes_other_errors', async () => {
  let turn = 0;
  const { host, dispose, call } = mount(async name => {
    if (name === 'api.get') return { ok: base };
    if (name === 'api.run-rater') return ++turn === 1 ? { err: 'claim-held' } : turn === 3 ? { err: 'session-limit' } : { ok: 'rated' };
    return { ok: null };
  });
  await vi.waitFor(() => expect(action(host)).toBeDefined());
  action(host).click();
  await vi.waitFor(() => expect(host.querySelector('[role=alert]')?.textContent).toContain('Board plan.md is blocked'));
  expect(host.querySelector('[role=status]')?.textContent).toContain('Skipped 1 held');
  expect(call.mock.calls.filter(([name]) => name === 'api.run-comparer')).toHaveLength(0);
  dispose();

  const second = mount(async name => name === 'api.get' ? { ok: base } : { err: 'unavailable' });
  await vi.waitFor(() => expect(action(second.host)).toBeDefined());
  action(second.host).click();
  await vi.waitFor(() => expect(second.host.querySelector('[role=alert]')?.textContent).toContain('unavailable'));
  second.dispose();
});

it('ac3_skips_a_held_pair_and_passes_its_id_to_later_turns', async () => {
  let pairs = 0;
  const { host, dispose, call } = mount(async name => {
    if (name === 'api.get') return { ok: base };
    if (name === 'api.run-comparer') return ++pairs === 1 ? { err: 'claim-held:pair-a' } : { err: 'no-pair' };
    return { ok: null };
  });
  await vi.waitFor(() => expect(action(host)).toBeDefined());
  action(host).click();
  await vi.waitFor(() => expect(action(host).disabled).toBe(false));
  expect(call.mock.calls.filter(([name]) => name === 'api.run-comparer').map(([, args]) => (args as { skip: string[] }).skip)).toEqual([[], ['pair-a']]);
  expect(host.querySelector('[role=status]')?.textContent).toContain('Skipped 1 held pair');
  dispose();
});

it('ac2_does_not_claim_placement_while_items_remain_unplaced', async () => {
  const { host, dispose } = mount(async name => name === 'api.get' ? { ok: base } : name === 'api.run-comparer' ? { err: 'no-pair' } : { ok: 'rated' });
  await vi.waitFor(() => expect(action(host)).toBeDefined());
  action(host).click();
  await vi.waitFor(() => expect(host.querySelector('[role=status]')?.textContent).toContain('2 items are not placed yet'));
  expect(host.querySelector('[role=status]')?.textContent).not.toContain('Every item is placed');
  dispose();
});

it('ac3_comparer_session_limit_stops_with_summary_and_other_comparer_errors_stay_visible', async () => {
  const limited = mount(async name => name === 'api.get' ? { ok: base } : name === 'api.run-comparer' ? { err: 'session-limit' } : { ok: 'rated' });
  await vi.waitFor(() => expect(action(limited.host)).toBeDefined());
  action(limited.host).click();
  await vi.waitFor(() => expect(limited.host.querySelector('[role=alert]')?.textContent).toContain('live-session limit'));
  expect(limited.host.querySelector('[role=status]')?.textContent).toContain('Ran 4 raters and compared 0 pairs.');
  limited.dispose();
  const failed = mount(async name => name === 'api.get' ? { ok: base } : name === 'api.run-comparer' ? { err: 'comparer-unavailable' } : { ok: 'rated' });
  await vi.waitFor(() => expect(action(failed.host)).toBeDefined());
  action(failed.host).click();
  await vi.waitFor(() => expect(failed.host.querySelector('[role=alert]')?.textContent).toContain('comparer-unavailable'));
  failed.dispose();
});
