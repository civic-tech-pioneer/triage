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
  'rater-profile': null, 'comparer-profile': null,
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
});
