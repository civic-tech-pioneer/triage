/** S323 event and grant regressions, owned by design/TECHNICAL.md section 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';
const board: Board = { id: 'b', source: 'plan.md', space: 's', scale: 's', ranking: 'r', items: [], dimensions: [], ratings: [], order: [], work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [] };
const sleep = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
it('s323_ac1_event_burst_gets_board_once', async () => {
  localStorage.setItem('triage-board', 'b');
  let notify: (event: { type: string; function?: string }) => void = () => {};
  const call = vi.fn(async (name: string) => name === 'api.continue-import' ? { ok: true } : { ok: board });
  window.watane = { call, on: fn => { notify = fn; } } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('nav select')).not.toBeNull());
  call.mockClear();
  for (let i = 0; i < 10; i++) notify({ type: i % 2 ? 'changed' : 'event', function: 'board-changed' });
  await vi.waitFor(() => expect(call.mock.calls.filter(([name]) => name === 'api.get')).toHaveLength(1));
  dispose();
});
it('s323_ac2_test_top_refusal_has_one_true_grant_line', async () => {
  localStorage.setItem('triage-board', 'b'); let refused = false;
  window.watane = { call: vi.fn(async (name: string) => { if (name === 'api.test-top') { refused = true; return { err: 'not_granted' }; } return { ok: name === 'api.continue-import' ? true : { ...board, 'test-issue': refused ? 'not_granted' : null } }; }), on: vi.fn() } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('section[aria-label="Top, tested"] button')).not.toBeNull());
  host.querySelector<HTMLButtonElement>('section[aria-label="Top, tested"] button')!.click();
  await vi.waitFor(() => expect(host.querySelectorAll('[role="alert"]')).toHaveLength(1));
  expect(host.querySelector('[role="alert"]')!.textContent).toContain("deliberation's access to triage items");
  expect(host.querySelector('[role="alert"]')!.textContent).toContain('Attitudes, then try again.');
  dispose();
});
it('regress_S323_spaced_burst_gets_once', async () => {
  localStorage.setItem('triage-board', 'b');
  let notify: (event: { type: string; function?: string }) => void = () => {};
  const call = vi.fn(async (name: string) => name === 'api.continue-import' ? { ok: true } : { ok: board });
  window.watane = { call, on: fn => { notify = fn; } } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('nav select')).not.toBeNull());
  call.mockClear();
  for (let i = 0; i < 10; i++) { notify({ type: i % 2 ? 'changed' : 'event', function: 'board-changed' }); await sleep(2); }
  await sleep(300);
  expect(call.mock.calls.filter(([name]) => name === 'api.get')).toHaveLength(1);
  dispose();
});
it('regress_S323_events_during_get_wait_for_one_followup', async () => {
  localStorage.setItem('triage-board', 'b');
  let notify: (event: { type: string }) => void = () => {};
  let release: (() => void) | undefined;
  let hold = false;
  let active = 0;
  let peak = 0;
  const call = vi.fn(async (name: string) => {
    if (name === 'api.get' && hold) {
      active++; peak = Math.max(peak, active);
      await new Promise<void>(resolve => { release = resolve; });
      active--;
    }
    return { ok: name === 'api.continue-import' ? true : board };
  });
  window.watane = { call, on: fn => { notify = fn; } } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('nav select')).not.toBeNull());
  call.mockClear(); hold = true;
  notify({ type: 'changed' });
  await vi.waitFor(() => expect(call.mock.calls.filter(([name]) => name === 'api.get')).toHaveLength(1));
  for (let i = 0; i < 10; i++) notify({ type: 'changed' });
  await sleep(100);
  expect(call.mock.calls.filter(([name]) => name === 'api.get')).toHaveLength(1);
  hold = false; release?.();
  await vi.waitFor(() => expect(call.mock.calls.filter(([name]) => name === 'api.get')).toHaveLength(2));
  expect(peak).toBe(1);
  dispose();
});
it('regress_S323_page_call_limit_not_raw', async () => {
  localStorage.setItem('triage-board', 'b');
  let notify: (event: { type: string; function?: string }) => void = () => {};
  let full = false;
  const call = vi.fn(async (name: string) => {
    if (full && name === 'api.get') { const error = new Error('too many page calls'); error.name = 'WataneError'; throw error; }
    return name === 'api.continue-import' ? { ok: true } : { ok: board };
  });
  window.watane = { call, on: fn => { notify = fn; } } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('nav select')).not.toBeNull());
  full = true; notify({ type: 'changed' }); await sleep(300);
  expect(host.textContent).not.toContain('too many page calls');
  expect(host.textContent).toContain('The board is busy. Wait a moment, then try again.');
  dispose();
});
it('regress_S323_other_refusal_not_hidden', async () => {
  localStorage.setItem('triage-board', 'b');
  const pendingBoard = { ...board, 'test-issue': 'not_granted' };
  window.watane = { call: vi.fn(async (name: string) => name === 'api.add-dimension' ? { err: 'not_granted' } : { ok: name === 'api.continue-import' ? true : pendingBoard }), on: vi.fn() } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('nav select')).not.toBeNull());
  const section = Array.from(host.querySelectorAll('section')).find(s => s.textContent?.includes('Add dimension'))!;
  const input = section.querySelector('input')!; input.value = 'effort'; input.dispatchEvent(new Event('input', { bubbles: true }));
  Array.from(section.querySelectorAll('button')).find(b => b.textContent === 'Add')!.click();
  await vi.waitFor(() => expect(window.watane.call).toHaveBeenCalledWith('api.add-dimension', expect.anything()));
  await sleep(50);
  expect(Array.from(host.querySelectorAll('[role="alert"]')).map(a => a.textContent).join(' | ')).toContain('Approve triage, rating, ranking and deliberation');
  dispose();
});
it('s333_ac1_f_itm_2_steady_stream_still_refreshes', async () => {
  localStorage.setItem('triage-board', 'b');
  let notify: (event: { type: string }) => void = () => {};
  const call = vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : board }));
  window.watane = { call, on: fn => { notify = fn; } } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('nav select')).not.toBeNull());
  call.mockClear();
  for (let i = 0; i < 40; i++) {
    notify({ type: 'changed' });
    if (i === 30) expect(call.mock.calls.filter(([name]) => name === 'api.get').length).toBeGreaterThan(0);
    await sleep(20);
  }
  dispose();
});
it('s333_ac2_unmount_does_not_schedule_a_followup_get', async () => {
  localStorage.setItem('triage-board', 'b');
  let notify: (event: { type: string }) => void = () => {};
  let release: (() => void) | undefined; let hold = false;
  const call = vi.fn(async (name: string) => {
    if (name === 'api.get' && hold) await new Promise<void>(resolve => { release = resolve; });
    return { ok: name === 'api.continue-import' ? true : board };
  });
  window.watane = { call, on: fn => { notify = fn; } } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('nav select')).not.toBeNull());
  call.mockClear(); hold = true; notify({ type: 'changed' });
  await vi.waitFor(() => expect(call.mock.calls.filter(([name]) => name === 'api.get')).toHaveLength(1));
  notify({ type: 'changed' }); await sleep(70); dispose(); release?.(); await sleep(100);
  expect(call.mock.calls.filter(([name]) => name === 'api.get')).toHaveLength(1);
});
it('s333_ac3_test_top_error_survives_failed_refresh', async () => {
  localStorage.setItem('triage-board', 'b'); let fail = false;
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.test-top') { fail = true; return { err: 'deliberation_unavailable' }; }
    if (name === 'api.get' && fail) return { err: 'too many page calls' };
    return { ok: name === 'api.continue-import' ? true : board };
  }), on: vi.fn() } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('section[aria-label="Top, tested"] button')).not.toBeNull());
  host.querySelector<HTMLButtonElement>('section[aria-label="Top, tested"] button')!.click();
  await vi.waitFor(() => expect(host.querySelector('[role="alert"]')?.textContent).toContain('Deliberation is unavailable right now. Try testing the top again later.'));
  expect(host.querySelector('[role="alert"]')?.textContent).not.toContain('deliberation_unavailable');
  dispose();
});
it('s339_ac2_later_grant_notice_replaces_action_error', async () => {
  localStorage.setItem('triage-board', 'b');
  let issue: string | null = null;
  let fail = false;
  let notify: (event: { type: string }) => void = () => {};
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.test-top') { fail = true; return { err: 'deliberation_unavailable' }; }
    if (name === 'api.get' && fail && issue === null) return { err: 'too many page calls' };
    return { ok: name === 'api.continue-import' ? true : { ...board, 'test-issue': issue } };
  }), on: fn => { notify = fn; } } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('section[aria-label="Top, tested"] button')).not.toBeNull());
  host.querySelector<HTMLButtonElement>('section[aria-label="Top, tested"] button')!.click();
  await vi.waitFor(() => expect(host.querySelector('[role="alert"]')?.textContent).toContain('Deliberation is unavailable'));
  issue = 'not_granted'; notify({ type: 'changed' });
  await vi.waitFor(() => expect(host.querySelector('[role="alert"]')?.textContent).toContain("Approve deliberation's access"));
  expect(host.querySelectorAll('[role="alert"]')).toHaveLength(1);
  dispose();
});
it('s339_ac3_reimport_stops_after_bounded_non_true_answers', async () => {
  localStorage.setItem('triage-board', 'b');
  const call = vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? false : board }));
  window.watane = { call, on: vi.fn() } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('[role="alert"]')?.textContent).toBe('Import is incomplete. Reload this page to continue it.'));
  expect(call.mock.calls.filter(([name]) => name === 'api.continue-import').length).toBeLessThanOrEqual(1024);
  dispose();
});
class WataneError extends Error { code = 'trap'; constructor(message: string) { super(message); this.name = 'WataneError'; } }
const trap = () => new WataneError('error while executing at wasm backtrace:\n    0: deliberation.wasm!abort\nprovider deliberation is disabled or unavailable\n');
it('regress_S339_unavailable_deliberation_plain_sentence', async () => {
  localStorage.setItem('triage-board', 'b');
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.test-top') throw trap();
    return { ok: name === 'api.continue-import' ? true : board };
  }), on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('section[aria-label="Top, tested"] button')).not.toBeNull());
  host.querySelector<HTMLButtonElement>('section[aria-label="Top, tested"] button')!.click();
  await vi.waitFor(() => expect(host.querySelector('[role="alert"]')).not.toBeNull());
  const text = host.querySelector('[role="alert"]')!.textContent ?? '';
  expect(text).not.toContain('wasm');
  expect(text).toContain('Deliberation is unavailable right now. Try testing the top again later.');
  dispose();
});
it('s339_ac2_any_failed_test_top_error_gives_way_to_grant_notice', async () => {
  localStorage.setItem('triage-board', 'b');
  let issue: string | null = null; let notify: (event: { type: string }) => void = () => {};
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.test-top') { issue = 'ranking_unavailable'; return { err: 'ranking_unavailable' }; }
    return { ok: name === 'api.continue-import' ? true : { ...board, 'test-issue': issue } };
  }), on: fn => { notify = fn; } } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('section[aria-label="Top, tested"] button')).not.toBeNull());
  host.querySelector<HTMLButtonElement>('section[aria-label="Top, tested"] button')!.click();
  await vi.waitFor(() => expect(host.querySelector('[role="alert"]')?.textContent).toContain('ranking_unavailable'));
  issue = 'not_granted'; notify({ type: 'changed' });
  await vi.waitFor(() => expect(host.querySelector('[role="alert"]')?.textContent).toContain("Approve deliberation's access"));
  expect(host.querySelectorAll('[role="alert"]')).toHaveLength(1);
  dispose();
});
it('s339_unrelated_action_error_keeps_test_top_grant_notice', async () => {
  localStorage.setItem('triage-board', 'b');
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.copy-order') return { err: 'role_disabled' };
    return { ok: name === 'api.continue-import' ? true : { ...board, 'test-issue': 'not_granted' } };
  }), on: vi.fn() } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.textContent).toContain("Approve deliberation's access"));
  host.querySelector<HTMLButtonElement>('nav button')!.click();
  await vi.waitFor(() => expect(host.textContent).toContain('This role is disabled'));
  expect(host.textContent).toContain("Approve deliberation's access");
  expect(host.querySelectorAll('[role="alert"]')).toHaveLength(1);
  expect(host.querySelector('[role="alert"]')?.textContent).toContain('This role is disabled');
  dispose();
});
it('s339_provider_error_and_stored_issue_show_one_error_without_event', async () => {
  localStorage.setItem('triage-board', 'b');
  let issue: string | null = null;
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.test-top') { issue = 'ranking_unavailable'; return { err: 'ranking_unavailable' }; }
    return { ok: name === 'api.continue-import' ? true : { ...board, 'test-issue': issue } };
  }), on: vi.fn() } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('section[aria-label="Top, tested"] button')).not.toBeNull());
  host.querySelector<HTMLButtonElement>('section[aria-label="Top, tested"] button')!.click();
  await vi.waitFor(() => expect(host.querySelector('.error')?.textContent).toContain('ranking_unavailable'));
  expect(host.querySelectorAll('.error')).toHaveLength(1);
  dispose();
});
it('s339_stored_unavailable_test_issue_is_plain', async () => {
  localStorage.setItem('triage-board', 'b');
  window.watane = { call: vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : { ...board, 'test-issue': 'deliberation_unavailable' } })), on: vi.fn() } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('[role="alert"]')).not.toBeNull());
  expect(host.querySelectorAll('[role="alert"]')).toHaveLength(1);
  expect(host.querySelector('[role="alert"]')?.textContent).toBe('Deliberation is unavailable right now. Try testing the top again later.');
  dispose();
});
