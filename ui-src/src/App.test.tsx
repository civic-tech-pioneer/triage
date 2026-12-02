/** Tests the visible board journey, owned by design/TECHNICAL.md section 5. */
import { render } from 'solid-js/web';
import { afterEach, describe, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const sample: Board = {
  id: 'board:1', source: 'plan.md', space: 's', scale: 'scale:1', ranking: 'ranking:1',
  items: [{ subject: 'item:1', title: 'Repair lights', body: 'Night safety', link: 'plan.md#L2', gone: false }],
  dimensions: [{ id: 'dim:1', name: 'importance' }],
  ratings: [{ subject: 'item:1', score: 7.5, quadrant: 'do' }],
  order: [{ subject: 'item:1', title: 'Repair lights', 'score-milli': 833, certainty: 'likely', comparisons: 2 }],
  work: [{ subject: 'item:1', other: null, need: 'split', reason: 'Different ratings', priority: 900, source: 'rating' }],
  'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0,
};

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
describe('triage page', () => {
  it('ac2_shows_quadrant_score_order_certainty_and_merged_work', async () => {
    localStorage.setItem('triage-board', sample.id);
    window.watane = { call: vi.fn(async () => ({ ok: sample })), on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.textContent).toContain('Repair lights'));
    expect(host.textContent).toContain('Score 7.50');
    expect(host.textContent).toContain('likely');
    expect(host.textContent).toContain('Different ratings');
    expect(host.querySelector('a[href="plan.md#L2"]')).not.toBeNull();
    dispose();
  });
  it('ac2_refreshes_after_a_composed_board_event', async () => {
    localStorage.setItem('triage-board', sample.id);
    const call = vi.fn(async () => ({ ok: sample }));
    let handler: ((event: { type: string; function?: string }) => void) | undefined;
    window.watane = { call, on: next => { handler = next; } };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(call).toHaveBeenCalledTimes(1));
    handler?.({ type: 'event', function: 'board-changed' });
    await vi.waitFor(() => expect(call).toHaveBeenCalledTimes(2));
    dispose();
  });
  it('ac3_switches_lens_and_reloads_board', async () => {
    localStorage.setItem('triage-board', sample.id);
    const call = vi.fn(async () => ({ ok: sample }));
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.querySelector('select')).not.toBeNull());
    const select = host.querySelector('select')!;
    select.value = 'people'; select.dispatchEvent(new Event('change', { bubbles: true }));
    await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.get', { board: sample.id, lens: { population: 'people' } }));
    dispose();
  });
  it('f1_3_compares_an_offered_worklist_pair', async () => {
    localStorage.setItem('triage-board', sample.id);
    const offered = { ...sample, work: [{ subject: 'item:1', other: 'item:2', need: 'compare', reason: 'Close', priority: 900, source: 'ranking' }] };
    const call = vi.fn(async () => ({ ok: offered }));
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.textContent).toContain('Close'));
    const button = [...host.querySelectorAll('button')].find(row => row.textContent === 'Equal');
    button?.click();
    await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.prefer', { board: sample.id, a: 'item:1', b: 'item:2', choice: 'equal' }));
    dispose();
  });
  it('f1_4_restores_the_effective_people_lens', async () => {
    localStorage.setItem('triage-board', sample.id);
    const call = vi.fn(async () => ({ ok: { ...sample, population: 'people' } }));
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.querySelector<HTMLSelectElement>('nav select')?.value).toBe('people'));
    dispose();
  });
  it('load_resumes_a_pending_import_before_showing_the_board', async () => {
    localStorage.setItem('triage-board', sample.id);
    let pending = 2;
    const call = vi.fn(async (name: string) => {
      if (name === 'api.continue-import') { pending -= 1; return { ok: pending === 0 }; }
      return { ok: { ...sample, 'import-pending': pending } };
    });
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(call.mock.calls.filter(c => c[0] === 'api.continue-import')).toHaveLength(2));
    await vi.waitFor(() => expect(call.mock.calls.at(-1)?.[0]).toBe('api.get'));
    expect(host.textContent).toContain('Repair lights');
    dispose();
  });
  it('import_ignores_board_events_until_continue_import_finishes', async () => {
    let handler: (e: { type: string; function?: string }) => void = () => {};
    const answers = [false, false, true];
    const call = vi.fn(async (name: string) => {
      if (name === 'api.open-board') return { ok: 'board:1' };
      if (name === 'api.continue-import') { handler({ type: 'event', function: 'board-changed' }); await Promise.resolve(); return { ok: answers.shift() ?? true }; }
      return { ok: sample };
    });
    window.watane = { call, on: next => { handler = next; } };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    const file = host.querySelector<HTMLInputElement>('input[type="file"]')!;
    const picked = new File(['- Alpha'], 'plan.md');
    Object.defineProperty(picked, 'text', { value: async () => '- Alpha' });
    Object.defineProperty(file, 'files', { value: [picked] });
    file.dispatchEvent(new Event('change', { bubbles: true }));
    const open = host.querySelector<HTMLButtonElement>('section[aria-label="Source"] button')!;
    await vi.waitFor(() => expect(open.disabled).toBe(false));
    open.click();
    await vi.waitFor(() => expect(host.textContent).toContain('Repair lights'));
    const names = call.mock.calls.map(c => c[0]);
    expect(names.indexOf('api.get')).toBeGreaterThan(names.lastIndexOf('api.continue-import'));
    dispose();
  });

});
