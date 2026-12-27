/** Board-made items and the all-item overview, owned by design/TECHNICAL.md section 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
// @ts-expect-error Node runtime test utility has no types in the page compilation.
import { readFileSync } from 'node:fs';
import App, { type Board } from './App';

const board: Board = {
  id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'rank',
  items: [
    { subject: 'a', title: 'Alpha', body: '', link: 'https://example.com/a', gone: false },
    { subject: 'b', title: 'Beta', body: '', link: '', gone: false },
    { subject: 'gone', title: 'Gone', body: '', link: '', gone: true },
  ],
  dimensions: [{ id: 'i', name: 'importance' }, { id: 'u', name: 'urgency' }, { id: 'e', name: 'effort' }],
  ratings: [{ subject: 'a', quadrant: 'do', cost: 2, score: 3 }],
  order: [{ subject: 'a', title: 'Alpha', 'score-milli': 0, certainty: 'sure', comparisons: 2 }],
  work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both',
  'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
};

function mount(initial = board, addResult: { ok: string } | { err: string } = { ok: 'new' }, refreshFailsAfterAdd = false) {
  let view = initial;
  let added = false;
  localStorage.setItem('triage-board', 'b');
  const call = vi.fn(async (name: string, _args?: unknown) => {
    if (name === 'api.list-boards') return { ok: [{ id: 'b', source: 'plan.md', space: 's' }] };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.add-item') {
      if ('ok' in addResult) { added = true; view = { ...view, items: [...view.items, { subject: addResult.ok, title: 'New item', body: 'Details', link: 'https://example.com/new', gone: false, 'made-on-board': true }] }; }
      return addResult;
    }
    if (name === 'api.get' && added && refreshFailsAfterAdd) return { err: 'conflict' };
    return { ok: view };
  });
  window.watane = { call, on: vi.fn() };
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  return { host, call, dispose };
}
const type = (input: HTMLInputElement | HTMLTextAreaElement, value: string) => {
  input.value = value; input.dispatchEvent(new Event('input', { bubbles: true }));
};
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });

it('ac1_adds_once_clears_fields_and_shows_board_item_without_source_reload', async () => {
  const page = mount();
  await vi.waitFor(() => expect(page.host.querySelector('section[aria-label="Add item"]')).not.toBeNull());
  const form = page.host.querySelector('section[aria-label="Add item"]')!;
  const [title, body, link] = Array.from(form.querySelectorAll('input, textarea')) as HTMLInputElement[];
  type(title, ' New item '); type(body, 'Details'); type(link, 'https://example.com/new');
  form.querySelector('button')!.click();
  await vi.waitFor(() => expect(page.host.querySelector('[aria-label="Item overview"]')?.textContent).toContain('New item'));
  expect(page.call.mock.calls.filter(([name]) => name === 'api.add-item')).toEqual([['api.add-item', { board: 'b', title: 'New item', body: 'Details', link: 'https://example.com/new' }]]);
  expect(page.call.mock.calls.some(([name]) => name === 'api.reload')).toBe(false);
  expect([title.value, body.value, link.value]).toEqual(['', '', '']);
  expect(page.host.querySelector('[aria-label="Item overview"]')?.textContent).toContain('Made on board');
  page.dispose();
});

it('ac2_rejects_empty_title_and_preserves_fields_with_actionable_failure', async () => {
  const page = mount(board, { err: 'not_granted' });
  await vi.waitFor(() => expect(page.host.querySelector('section[aria-label="Add item"]')).not.toBeNull());
  const form = page.host.querySelector('section[aria-label="Add item"]')!;
  const [title, body, link] = Array.from(form.querySelectorAll('input, textarea')) as HTMLInputElement[];
  type(title, '   '); type(body, 'Keep body'); type(link, 'https://example.com');
  expect((form.querySelector('button') as HTMLButtonElement).disabled).toBe(true);
  expect(page.call.mock.calls.some(([name]) => name === 'api.add-item')).toBe(false);
  type(title, 'Retry me'); form.querySelector('button')!.click();
  await vi.waitFor(() => expect(form.querySelector('[role="alert"]')?.textContent).toContain('Attitudes'));
  expect([title.value, body.value, link.value]).toEqual(['Retry me', 'Keep body', 'https://example.com']);
  page.dispose();
});

it('r1_p1_3_explains_invalid_fields_and_busy_adds', async () => {
  for (const [failure, expected] of [['invalid_item', 'up to 200 characters'], ['conflict', 'The board is busy']]) {
    const page = mount(board, { err: failure });
    await vi.waitFor(() => expect(page.host.querySelector('section[aria-label="Add item"]')).not.toBeNull());
    const form = page.host.querySelector('section[aria-label="Add item"]')!;
    type(form.querySelector('input') as HTMLInputElement, 'A title');
    form.querySelector('button')!.click();
    await vi.waitFor(() => expect(form.querySelector('[role="alert"]')?.textContent).toContain(expected));
    if (failure === 'invalid_item') expect(form.querySelector('[role="alert"]')?.textContent).toContain('http:// or https://');
    page.dispose(); page.host.remove();
  }
});

it('r1_p1_6_title_form_submits_with_enter_semantics_and_bounds_input', async () => {
  const page = mount();
  await vi.waitFor(() => expect(page.host.querySelector('section[aria-label="Add item"] form')).not.toBeNull());
  const form = page.host.querySelector('section[aria-label="Add item"] form') as HTMLFormElement;
  const title = form.querySelector('input') as HTMLInputElement;
  expect(title.maxLength).toBe(200);
  type(title, 'New item');
  form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
  await vi.waitFor(() => expect(page.call.mock.calls.filter(([name]) => name === 'api.add-item')).toHaveLength(1));
  page.dispose();
});

it('r1_2_refresh_failure_after_add_is_a_read_error_without_a_second_add', async () => {
  const page = mount(board, { ok: 'new' }, true);
  await vi.waitFor(() => expect(page.host.querySelector('section[aria-label="Add item"]')).not.toBeNull());
  const form = page.host.querySelector('section[aria-label="Add item"]')!;
  const title = form.querySelector('input') as HTMLInputElement;
  type(title, 'New item');
  form.querySelector('button')!.click();
  await vi.waitFor(() => expect(title.value).toBe(''));
  await vi.waitFor(() => expect(page.host.querySelector('[role="alert"]')?.textContent).toContain('The board is busy'));
  expect(form.querySelector('[role="alert"]')).toBeNull();
  expect(page.call.mock.calls.filter(([name]) => name === 'api.add-item')).toHaveLength(1);
  expect(form.textContent).toContain('Added “New item”.');
  page.dispose();
});

it('r2_p2_3_preserves_pasted_body_and_link_for_validation', async () => {
  const page = mount();
  await vi.waitFor(() => expect(page.host.querySelector('section[aria-label="Add item"]')).not.toBeNull());
  const form = page.host.querySelector('section[aria-label="Add item"]')!;
  expect((form.querySelector('textarea') as HTMLTextAreaElement).maxLength).toBe(-1);
  expect((form.querySelector('input[type="url"]') as HTMLInputElement).maxLength).toBe(-1);
  page.dispose();
});

it('ac3_overview_has_every_active_item_once_with_current_lens_values', async () => {
  // F-OUT-2: one overview covers every active item with place and lens values.
  const page = mount({ ...board, items: [board.items[1], board.items[0], board.items[2]] });
  await vi.waitFor(() => expect(page.host.querySelectorAll('[aria-label="Item overview"] tbody tr')).toHaveLength(2));
  const rows = Array.from(page.host.querySelectorAll('[aria-label="Item overview"] tbody tr'));
  expect(rows[0].textContent).toMatch(/Alpha.*1.*sure.*do.*2\.0.*3\.0/);
  expect(rows[1].textContent).toMatch(/Beta.*not placed yet.*Unrated.*—/);
  expect(page.host.querySelector('[aria-label="Item overview"]')?.textContent).not.toContain('Gone');
  expect(rows[0].querySelectorAll('.tag')).toHaveLength(4); // status, quadrant, effort and score pills
  expect(rows[1].querySelector('td:nth-child(4) .tag')?.textContent).toBe('not placed yet');
  page.dispose();
});

it('ac4_older_board_uses_saved_columns_and_scrollable_table_without_status', async () => {
  // F-OUT-2: kept boards retain their columns and the overview remains scrollable.
  const old = { ...board, dimensions: board.dimensions.slice(0, 2), ratings: [{ subject: 'a', quadrant: 'do', score: 6 }] };
  const page = mount(old);
  await vi.waitFor(() => expect(page.host.querySelector('[aria-label="Item overview"]')).not.toBeNull());
  const overview = page.host.querySelector('[aria-label="Item overview"]')!;
  expect(overview.querySelector('.kit-table-scroll')).not.toBeNull();
  expect(overview.querySelector('thead')?.textContent).toContain('Score');
  expect(overview.querySelector('thead')?.textContent).not.toMatch(/Effort/);
  expect(overview.querySelector('tbody')?.textContent).toContain('6.0');
  const css = readFileSync('src/styles.css', 'utf8');
  expect(css).toMatch(/\.overview-scroll\s*\{[^}]*border:\s*0/);
  expect(css).toMatch(/\.overview table\s*\{[^}]*min-width:\s*42rem/);
  expect(css).toMatch(/\.overview th:first-child, \.overview td:first-child\s*\{[^}]*min-width:\s*12rem;[^}]*white-space:\s*normal/);
  expect(css).toMatch(/\.overview td:not\(:first-child\)\s*\{[^}]*white-space:\s*nowrap/);
  page.dispose();
});
