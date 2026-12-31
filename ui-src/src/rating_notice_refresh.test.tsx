/** Release page behavior across change events, owned by design/TECHNICAL.md section 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = {
  id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'rank',
  items: [{ subject: 'a', title: 'Alpha', body: '', link: '', gone: false }],
  dimensions: [{ id: 'importance', name: 'Importance' }], ratings: [], order: [], work: [],
  'rater-profile': null, 'comparer-profile': null, population: 'both',
  'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
};

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); vi.restoreAllMocks(); });

it.each(['before', 'after', 'mixed'])('rating_note_and_chosen_number_survive_change_events_%s', async sequence => {
  localStorage.setItem('triage-board', 'b');
  let changed: (event: { type: string; function?: string }) => void = () => undefined;
  let release!: () => void;
  const gate = new Promise<void>(resolve => { release = resolve; });
  window.watane = {
    on: vi.fn(handler => { changed = handler; }),
    call: vi.fn(async (name: string) => {
      if (name === 'api.list-boards') return { ok: [{ id: 'b', space: 's', source: 'plan.md' }] };
      if (name === 'api.continue-import') return { ok: true };
      if (name === 'api.get') return { ok: structuredClone(board) };
      if (name === 'api.rate') { await gate; return { ok: null }; }
      return { ok: null };
    }),
  } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  const select = await vi.waitFor(() => {
    const node = host.querySelector<HTMLSelectElement>('[aria-label="Alpha: Importance"]');
    expect(node).not.toBeNull(); return node!;
  });
  select.value = '8000'; select.dispatchEvent(new Event('change', { bubbles: true }));
  if (sequence !== 'after') changed({ type: 'event', function: 'board-changed' });
  release();
  await vi.waitFor(() => expect(host.querySelector('#rating-draft-a')?.textContent).toContain('Counted.'));
  if (sequence !== 'before') changed({ type: 'changed' });
  if (sequence === 'mixed') changed({ type: 'event', function: 'board-changed' });
  await new Promise(resolve => setTimeout(resolve, 180));
  expect(host.querySelector('#rating-draft-a')?.textContent).toContain('Counted.');
  expect(host.querySelector<HTMLSelectElement>('[aria-label="Alpha: Importance"]')?.value).toBe('8000');
  dispose();
});
