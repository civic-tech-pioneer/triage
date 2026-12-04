/** S313 requirement evidence for linked order output (design/FUNCTIONAL.md section 2.5). */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';
const board: Board = { id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'ranking', items: [{ subject: 'i', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false }], dimensions: [], ratings: [], order: [{ subject: 'i', title: 'Alpha', 'score-milli': 500, certainty: 'likely', comparisons: 0 }], work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [] };
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); vi.unstubAllGlobals(); });
it('ac1_F_OUT_1_copies_order_with_source_links', async () => {
  localStorage.setItem('triage-board', board.id);
  const writeText = vi.fn(async () => {}); vi.stubGlobal('navigator', { clipboard: { writeText } });
  const call = vi.fn(async (name: string) => name === 'api.copy-order' ? { ok: '1. [Alpha](plan.md#L1)' } : { ok: name === 'api.continue-import' ? true : board });
  window.watane = { call, on: vi.fn() } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('nav button')).not.toBeNull()); host.querySelector<HTMLButtonElement>('nav button')!.click();
  // F-OUT-1: the copied order includes a link back to its source.
  await vi.waitFor(() => expect(writeText).toHaveBeenCalledWith('1. [Alpha](plan.md#L1)')); dispose();
});
