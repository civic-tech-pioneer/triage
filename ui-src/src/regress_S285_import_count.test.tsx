/** Regression from the S285 r1 review (P1.1): import progress counts the item open-board registered (design/TECHNICAL.md section 5). */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = {
  id: 'board:1', source: 'plan.md', space: 's', scale: 'scale:1', ranking: 'ranking:1',
  items: [], dimensions: [], ratings: [], order: [], work: [],
  'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
};

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
it('regress_S285_import_count_includes_open_board', async () => {
  let calls = 0;
  const call = vi.fn(async (name: string) => {
    if (name === 'api.open-board') return { ok: 'board:1' }; // registers item one
    if (name === 'api.continue-import') { calls += 1; if (calls === 2) await new Promise<void>(() => {}); return { ok: false }; } // registers item two, then pauses
    return { ok: board };
  });
  window.watane = { call, on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  const file = host.querySelector<HTMLInputElement>('input[type="file"]')!;
  const picked = new File(['- Alpha\n- Beta\n- Gamma'], 'plan.md');
  Object.defineProperty(picked, 'text', { value: async () => '- Alpha\n- Beta\n- Gamma' });
  Object.defineProperty(file, 'files', { value: [picked] });
  file.dispatchEvent(new Event('change', { bubbles: true }));
  const open = host.querySelector<HTMLButtonElement>('section[aria-label="Source"] button')!;
  await vi.waitFor(() => expect(open.disabled).toBe(false));
  open.click();
  await vi.waitFor(() => expect(host.querySelector('[role="status"]')?.textContent).toContain('Importing… Processing the source.'));
  dispose();
});
