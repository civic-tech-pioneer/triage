/** S345-3 (#73, #72): the S339 leftovers on the page: alerts, wording and tested rows (design/TECHNICAL.md sections 5 and 7). */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = {
  id: 'b', source: 'plan.md', space: 's', scale: 's', ranking: 'r',
  items: [{ subject: 'item:1', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false }],
  dimensions: [], ratings: [], order: [], work: [], 'rater-profile': null, 'comparer-profile': null,
  population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
};
type Call = (name: string, args: Record<string, unknown>) => Promise<{ ok: unknown } | { err: string }>;
const mount = (call: Call) => {
  localStorage.setItem('triage-board', 'b');
  const spy = vi.fn(call);
  window.watane = { call: spy, on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  return { host, call: spy, dispose: render(() => <App />, host) };
};
const button = (host: HTMLElement, text: string) => Array.from(host.querySelectorAll('button')).find(entry => entry.textContent === text);
const top = (host: HTMLElement) => host.querySelector<HTMLButtonElement>('section[aria-label="Top, tested"] button')!;
const alerts = (host: HTMLElement) => Array.from(host.querySelectorAll('[role="alert"]')).map(entry => entry.textContent);

afterEach(() => { vi.unstubAllGlobals(); localStorage.clear(); document.body.replaceChildren(); });
it('s345_3_ac2_f_top_1_a_failed_detail_load_after_a_failed_test_top_shows', async () => {
  let issue: string | null = null;
  const { host, dispose } = mount(async name => {
    if (name === 'api.test-top') { issue = 'ranking_unavailable'; return { err: 'ranking_unavailable' }; }
    if (name === 'api.inspect-ratings') return { err: 'item_not_on_board' };
    return { ok: name === 'api.continue-import' ? true : { ...board, 'test-issue': issue } };
  });
  await vi.waitFor(() => expect(top(host)).not.toBeNull()); top(host).click();
  await vi.waitFor(() => expect(alerts(host).join(' ')).toContain('ranking_unavailable'));
  await vi.waitFor(() => expect(top(host).disabled).toBe(false));
  button(host, 'Ratings for Alpha')!.click();
  await vi.waitFor(() => expect(alerts(host).join(' ')).toContain('item_not_on_board'));
  dispose();
});
it('s345_3_ac3_f_agt_2_a_refused_board_load_names_every_mod_the_board_reads', async () => {
  const { host, dispose } = mount(async () => ({ err: 'not_granted' }));
  await vi.waitFor(() => expect(alerts(host)).toEqual(['Access not granted yet. Approve triage, rating, ranking and deliberation in Attitudes, then try again.']));
  dispose();
});
it('s345_3_ac4_f_agt_2_the_grant_notice_clears_when_the_person_comes_back', async () => {
  let granted = false;
  const { host, dispose } = mount(async name => name === 'api.get' && !granted ? { err: 'not_granted' } : { ok: name === 'api.continue-import' ? true : board });
  await vi.waitFor(() => expect(alerts(host)[0]).toContain('Access not granted yet.'));
  window.dispatchEvent(new Event('focus'));
  await new Promise(resolve => setTimeout(resolve, 20));
  expect(alerts(host)[0]).toContain('Access not granted yet.');
  granted = true;
  document.dispatchEvent(new Event('visibilitychange'));
  await vi.waitFor(() => expect(host.textContent).toContain('Board from plan.md'));
  expect(alerts(host)).toEqual([]);
  dispose();
});
it('s345_3_ac5_f_out_1_a_clipboard_refusal_reads_as_a_sentence', async () => {
  vi.stubGlobal('navigator', { clipboard: { writeText: vi.fn(async () => { throw new DOMException('Write permission denied.', 'NotAllowedError'); }) } });
  const { host, dispose } = mount(async name => ({ ok: name === 'api.continue-import' ? true : name === 'api.copy-order' ? '1. [Alpha](plan.md#L1)' : board }));
  await vi.waitFor(() => expect(button(host, 'Copy linked order')).toBeDefined());
  button(host, 'Copy linked order')!.click();
  await vi.waitFor(() => expect(alerts(host)).toEqual(['The browser did not let the page copy the order. Allow clipboard access for this page, then try again.']));
  dispose();
});
it('s345_3_ac6_f_top_1_the_test_top_label_before_and_after_a_first_test', async () => {
  let tested = false;
  const { host, dispose } = mount(async name => {
    if (name === 'api.test-top') { tested = true; return { ok: null }; }
    return { ok: name === 'api.continue-import' ? true : tested ? { ...board, tested: [{ subject: 'item:1', question: 'q:9', answer: null, 'holds-up': null }] } : board };
  });
  await vi.waitFor(() => expect(top(host)?.textContent).toBe('Test the top'));
  top(host).click();
  await vi.waitFor(() => expect(top(host).textContent).toBe('Test the top again'));
  dispose();
});
it('s345_3_ac7_f_top_1_a_tested_row_names_its_item_and_shows_no_question_id', async () => {
  const { host, dispose } = mount(async name => ({ ok: name === 'api.continue-import' ? true : { ...board, tested: [{ subject: 'item:1', question: 'question:7f3a', answer: 400, 'holds-up': null }] } }));
  const row = () => host.querySelector('.tested li');
  await vi.waitFor(() => expect(row()).not.toBeNull());
  expect(row()!.textContent).toContain('Alpha');
  expect(row()!.textContent).toContain('Open in Deliberation');
  expect(row()!.textContent).not.toContain('question:7f3a');
  dispose();
});
