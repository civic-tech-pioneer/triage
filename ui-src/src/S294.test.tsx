/** Tests the S294 board polish: the form follows the board, grants, the full order, batch progress (design/TECHNICAL.md section 5). */
import { render } from 'solid-js/web';
import { afterEach, describe, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const items = ['Alpha', 'Beta', 'Gamma'].map((title, index) => ({ subject: `local/triage#triage.item:${index + 1}`, title, body: '', link: `plan.md#L${index + 1}`, gone: false }));
const board: Board = {
  id: 'board:1', source: 'https://example.org/plan.md', space: 'team', scale: 'scale:1', ranking: 'ranking:1',
  items: [...items, { subject: 'local/triage#triage.item:9', title: 'Old', body: '', link: '', gone: true }],
  dimensions: [{ id: 'dim:1', name: 'importance' }, { id: 'dim:2', name: 'urgency' }, { id: 'dim:3', name: 'holds up' }], ratings: [],
  order: [{ subject: items[0].subject, title: 'Alpha', 'score-milli': 600, certainty: 'likely', comparisons: 1 }, { subject: items[1].subject, title: 'Beta', 'score-milli': 400, certainty: 'likely', comparisons: 1 }],
  work: [{ subject: items[0].subject, other: null, need: 'split', reason: 'importance: spread', priority: 700, source: 'rating' }],
  'rater-profile': 'rater', 'comparer-profile': 'comparer', population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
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
const status = (host: HTMLElement) => Array.from(host.querySelectorAll('[role="status"]')).map(entry => entry.textContent).join(' ');
const pickFile = (host: HTMLElement) => {
  const field = input(host, 'Markdown file');
  const picked = new File(['- Alpha\n'], 'plan.md'); Object.defineProperty(picked, 'text', { value: async () => '- Alpha\n' });
  Object.defineProperty(field, 'files', { value: [picked] });
  field.dispatchEvent(new Event('change', { bubbles: true }));
};

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
describe('S294-3 the form and the grants', () => {
  it('s294_3_ac1_a_loaded_board_sets_the_space_and_source_label', async () => {
    localStorage.setItem('triage-board', board.id);
    const { host, dispose } = mount(async name => name === 'api.continue-import' ? { ok: true } : { ok: board });
    await vi.waitFor(() => expect(input(host, 'Space').value).toBe('team'));
    expect(input(host, 'Source label').value).toBe('https://example.org/plan.md');
    dispose();
  });
  it('s294_3_ac2_a_refused_create_board_names_the_space_and_retries_on_return', async () => {
    let refusals = 1;
    const { host, call, dispose } = mount(async name => {
      if (name === 'api.open-board') return refusals-- > 0 ? { err: 'not_granted' } : { ok: board.id };
      if (name === 'api.continue-import') return { ok: true };
      return { ok: board };
    });
    const space = input(host, 'Space'); space.value = 'fresh'; space.dispatchEvent(new Event('input', { bubbles: true }));
    pickFile(host);
    await vi.waitFor(() => expect(button(host, 'Create board')?.disabled).toBe(false));
    button(host, 'Create board')!.click();
    await vi.waitFor(() => expect(host.querySelector('[role="alert"]')?.textContent).toBe('Approve triage, rating and ranking for space “fresh” in Attitudes. The board is made when you come back to this page.'));
    expect(host.querySelector('[role="alert"] a')?.getAttribute('href')).toMatch(/^http:\/\/attitudes\b/);
    window.dispatchEvent(new Event('focus'));
    document.dispatchEvent(new Event('visibilitychange'));
    await vi.waitFor(() => expect(host.textContent).toContain('Gamma'));
    expect(call.mock.calls.filter(([name]) => name === 'api.open-board')).toHaveLength(2);
    expect(call.mock.calls.filter(([name]) => name === 'api.open-board')[1][1]).toMatchObject({ space: 'fresh', source: 'plan.md' });
    expect(host.querySelector('[role="alert"]')).toBeNull();
    window.dispatchEvent(new Event('focus'));
    await new Promise(resolve => setTimeout(resolve, 20));
    expect(call.mock.calls.filter(([name]) => name === 'api.open-board')).toHaveLength(2);
    dispose();
  });
  it('s294_3_ac3_titles_show_without_subject_ids', async () => {
    localStorage.setItem('triage-board', board.id);
    const { host, dispose } = mount(async name => name === 'api.continue-import' ? { ok: true } : { ok: board });
    await vi.waitFor(() => expect(host.textContent).toContain('Gamma'));
    expect(host.textContent).not.toContain('triage.item:');
    dispose();
  });
});
describe('S294-4 the order lists every item', () => {
  it('s294_4_ac1_ac3_unplaced_items_follow_the_placed_ones_and_gone_items_stay_out', async () => {
    localStorage.setItem('triage-board', board.id);
    const { host, dispose } = mount(async name => name === 'api.continue-import' ? { ok: true } : { ok: board });
    await vi.waitFor(() => expect(host.querySelectorAll('ol.order li')).toHaveLength(3));
    const rows = Array.from(host.querySelectorAll('ol.order li')).map(row => row.textContent);
    expect(rows[2]).toContain('Gamma'); expect(rows[2]).toContain('not placed yet');
    expect(rows.join(' ')).not.toContain('Old');
    dispose();
  });
  it('s294_4_ac2_the_note_shows_only_while_an_item_is_unplaced', async () => {
    localStorage.setItem('triage-board', board.id);
    let current = board;
    const { host, dispose } = mount(async name => name === 'api.continue-import' ? { ok: true } : { ok: current });
    await vi.waitFor(() => expect(host.textContent).toContain('1 item not placed yet: compare it, or confirm its draft prior in Attitudes.'));
    dispose(); document.body.replaceChildren();
    current = { ...board, order: [] };
    const none = mount(async name => name === 'api.continue-import' ? { ok: true } : { ok: current });
    await vi.waitFor(() => expect(none.host.textContent).toContain('3 items not placed yet: compare them, or confirm their draft priors in Attitudes.'));
    none.dispose(); document.body.replaceChildren();
    current = { ...board, order: [...board.order, { subject: items[2].subject, title: 'Gamma', 'score-milli': 100, certainty: 'likely', comparisons: 1 }] };
    const all = mount(async name => name === 'api.continue-import' ? { ok: true } : { ok: current });
    await vi.waitFor(() => expect(all.host.querySelectorAll('ol.order li')).toHaveLength(3));
    expect(all.host.textContent).not.toContain('not placed yet');
    all.dispose();
  });
});
describe('S294-5 batch runs report progress', () => {
  it('s294_5_ac1_ac2_raters_show_n_of_n_and_complete_each_before_the_next', async () => {
    localStorage.setItem('triage-board', board.id);
    let release: () => void = () => {};
    const gate = new Promise<void>(resolve => { release = resolve; });
    const completed: string[] = [];
    const { host, dispose } = mount(async (name, args) => {
      if (name === 'api.run-rater') { if (args.subject === items[1].subject && args.dimension === 'dim:1') await gate; return { ok: 'session:1' }; }
      if (name === 'api.complete-rater') { completed.push(`${String(args.subject)}/${String(args.dimension)}`); return { ok: 'a:1' }; }
      if (name === 'api.continue-import') return { ok: true };
      return { ok: board };
    });
    await vi.waitFor(() => expect(button(host, 'Run raters for all items')).toBeDefined());
    button(host, 'Run raters for all items')!.click();
    await vi.waitFor(() => expect(status(host)).toContain('Running raters: 3 of 6…'));
    // The two raters before the gated one were completed before it started (at most 4 sessions live).
    expect(completed).toHaveLength(2);
    release();
    await vi.waitFor(() => expect(status(host)).toContain('Ran 6 raters.'));
    expect(completed).toHaveLength(6);
    expect(button(host, 'Complete all raters')).toBeUndefined();
    dispose();
  });
  it('s294_5_run_all_completes_pending_raters_before_starting_new_sessions', async () => {
    localStorage.setItem('triage-board', board.id);
    const seeded = [{ subject: 'local/triage#triage.item:9', dimension: 'dim:1' }, { subject: 'local/triage#triage.item:9', dimension: 'dim:2' }, { subject: items[0].subject, dimension: 'dim:1' }, { subject: items[0].subject, dimension: 'dim:2' }];
    localStorage.setItem(`triage-pending:${board.id}`, JSON.stringify({ raters: seeded, pairs: [] }));
    let live = seeded.length;
    const log: string[] = [];
    const { host, dispose } = mount(async (name, args) => {
      if (name === 'api.run-rater') { log.push('run'); if (live >= 4) return { err: 'session_limit: four live sessions' }; live++; return { ok: 'session:1' }; }
      if (name === 'api.complete-rater') { log.push('complete'); live--; return { ok: 'a:1' }; }
      if (name === 'api.continue-import') return { ok: true };
      return { ok: board };
    });
    await vi.waitFor(() => expect(button(host, 'Run raters for all items')).toBeDefined());
    button(host, 'Run raters for all items')!.click();
    await vi.waitFor(() => expect(status(host)).toContain('Ran 6 raters.'));
    expect(host.querySelector('[role="alert"]')).toBeNull();
    expect(log.slice(0, 4)).toEqual(['complete', 'complete', 'complete', 'complete']);
    expect(log.indexOf('run')).toBe(4);
    expect(live).toBe(0);
    dispose();
  });
  it('s294_5_ac3_no_pairs_left_is_said', async () => {
    localStorage.setItem('triage-board', board.id);
    const { host, dispose } = mount(async name => name === 'api.run-comparer' ? { err: 'no_pair' } : name === 'api.continue-import' ? { ok: true } : { ok: board });
    await vi.waitFor(() => expect(button(host, 'Run up to 20 pairs')).toBeDefined());
    button(host, 'Run up to 20 pairs')!.click();
    await vi.waitFor(() => expect(status(host)).toContain('No pairs left to compare.'));
    expect(host.querySelector('[role="alert"]')).toBeNull();
    dispose();
  });
  it('s294_5_ac3_pairs_compared_are_counted', async () => {
    localStorage.setItem('triage-board', board.id);
    let left = 2;
    const { host, dispose } = mount(async name => {
      if (name === 'api.run-comparer') return left-- > 0 ? { ok: `pair:${left}` } : { err: 'no_pair' };
      if (name === 'api.complete-comparer') return { ok: 'a:1' };
      if (name === 'api.continue-import') return { ok: true };
      return { ok: board };
    });
    await vi.waitFor(() => expect(button(host, 'Run up to 20 pairs')).toBeDefined());
    button(host, 'Run up to 20 pairs')!.click();
    await vi.waitFor(() => expect(status(host)).toContain('Compared 2 pairs. No more pairs left.'));
    dispose();
  });
});
