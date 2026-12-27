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
  'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
};

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
describe('S618 board corrections', () => {
  it('s629_ac1_f_agt_2_moves_and_pins_count', async () => {
    localStorage.setItem('triage-board', sample.id);
    const second = { subject: 'item:2', title: 'Repair bridge', body: '', link: '', gone: false };
    const view = { ...sample, population: 'people-first' as const, items: [...sample.items, second], order: [...sample.order, { subject: second.subject, title: second.title, 'score-milli': 0, certainty: '', comparisons: 0 }] };
    const call = vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : view }));
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.querySelector('[aria-label="Move Repair bridge up"]')).not.toBeNull());
    expect(host.querySelector<HTMLSelectElement>('[aria-label="Voices"]')?.value).toBe('people-first');
    (host.querySelector('[aria-label="Move Repair bridge up"]') as HTMLButtonElement).click();
    await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.move-item', { board: sample.id, subject: 'item:2', before: '', after: 'item:1' }));
    await vi.waitFor(() => expect(host.querySelector<HTMLInputElement>('[aria-label="Pin Repair lights"]')?.disabled).toBe(false));
    host.querySelector<HTMLInputElement>('[aria-label="Pin Repair lights"]')?.click();
    await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.pin', { board: sample.id, subject: 'item:1', pinned: true }));
    await vi.waitFor(() => expect(host.querySelector<HTMLInputElement>('[aria-label="Unpin Repair lights"]')?.disabled).toBe(false));
    host.querySelector<HTMLInputElement>('[aria-label="Unpin Repair lights"]')?.click();
    await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.pin', { board: sample.id, subject: 'item:1', pinned: false }));
    await vi.waitFor(() => expect(host.querySelector<HTMLInputElement>('[aria-label="Move Repair lights down"]')?.disabled).toBe(false));
    host.querySelector<HTMLInputElement>('[aria-label="Move Repair lights down"]')?.click();
    await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.move-item',
      { board: sample.id, subject: 'item:1', before: 'item:2', after: '' }));
    await vi.waitFor(() => expect(host.textContent).toContain('Counted.'));
    dispose();
  });
  it('s618_ac4_f_agt_3_keeps_rating_work_visible', async () => {
    localStorage.setItem('triage-board', sample.id);
    window.watane = { call: vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : sample })), on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.textContent).toContain('Different ratings'));
    dispose();
  });
  it('s618_ac1_f_agt_2_keyboard_and_drag_use_the_same_neighbour_call', async () => {
    localStorage.setItem('triage-board', sample.id);
    const second = { subject: 'item:2', title: 'Repair bridge', body: '', link: '', gone: false };
    const view = { ...sample, items: [...sample.items, second], order: [...sample.order,
      { subject: second.subject, title: second.title, 'score-milli': 0, certainty: '', comparisons: 0 }] };
    const call = vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : view }));
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.querySelector<HTMLInputElement>('[aria-label^="Move Repair bridge;"]')).not.toBeNull());
    const handle = host.querySelector<HTMLInputElement>('[aria-label^="Move Repair bridge;"]')!;
    handle.focus();
    handle.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowUp', bubbles: true }));
    await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.move-item',
      { board: sample.id, subject: 'item:2', before: '', after: 'item:1' }));
    await vi.waitFor(() => expect(handle.disabled).toBe(false));
    await vi.waitFor(() => expect(document.activeElement).toBe(handle)); // P2.4: keyboard focus stays on the moved handle.
    const transfer = { kind: '', value: '', types: [] as string[], setData(kind: string, value: string) { this.kind = kind; this.value = value; this.types = [kind]; }, getData(kind: string) { return kind === this.kind ? this.value : ''; } };
    const start = new Event('dragstart', { bubbles: true });
    Object.defineProperty(start, 'dataTransfer', { value: transfer });
    handle.dispatchEvent(start);
    expect(transfer.kind).toBe('application/x-triage-order-subject');
    expect(transfer.value).toBe('item:2');
    const drop = new Event('drop', { bubbles: true, cancelable: true });
    Object.defineProperty(drop, 'dataTransfer', { value: transfer });
    host.querySelector<HTMLElement>('.order li[data-subject="item:1"]')!.dispatchEvent(drop);
    await vi.waitFor(() => expect(call.mock.calls.filter(([name]) => name === 'api.move-item')).toHaveLength(2));
    const external = { getData: (kind: string) => kind === 'text/plain' ? 'item:2' : '', types: ['text/plain'] };
    const otherDrop = new Event('drop', { bubbles: true, cancelable: true });
    Object.defineProperty(otherDrop, 'dataTransfer', { value: external });
    host.querySelector<HTMLElement>('.order li[data-subject="item:1"]')!.dispatchEvent(otherDrop);
    expect(call.mock.calls.filter(([name]) => name === 'api.move-item')).toHaveLength(2);
    dispose();
  });
  it('s618_r1_f1_1_unplaced_items_keep_move_and_pin_controls', async () => {
    localStorage.setItem('triage-board', sample.id);
    const second = { subject: 'item:2', title: 'Repair bridge', body: '', link: '', gone: false };
    const view = { ...sample, population: 'people-first' as const, items: [...sample.items, second], order: [] };
    const call = vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : view }));
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.querySelector('[aria-label="Move Repair bridge up"]')).not.toBeNull());
    host.querySelector<HTMLInputElement>('[aria-label="Move Repair bridge up"]')?.click();
    await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.move-item',
      { board: sample.id, subject: 'item:2', before: '', after: 'item:1' }));
    expect(host.querySelector('[aria-label="Pin Repair bridge"]')).not.toBeNull();
    dispose();
  });
});
describe('triage page', () => {
  it('ac2_F_RAT_2_F_RNK_2_shows_quadrant_score_order_certainty_and_merged_work', async () => {
    localStorage.setItem('triage-board', sample.id);
    window.watane = { call: vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : sample })), on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.textContent).toContain('Repair lights'));
    expect(host.querySelector<HTMLElement>('.items article')?.textContent).toContain('do · Score 7.5'); // F-RAT-2: quadrant and score are shown together.
    expect(host.textContent).toContain('likely'); // F-RNK-2: certainty is shown per item.
    expect(host.textContent).toContain('Different ratings');
    expect(host.querySelector('a[href="plan.md#L2"]')).toBeNull();
    expect(host.querySelector('.link-back')?.textContent).toContain('plan.md#L2');
    dispose();
  });
  it('ac2_refreshes_after_a_composed_board_event', async () => {
    localStorage.setItem('triage-board', sample.id);
    const call = vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : sample }));
    let handler: ((event: { type: string; function?: string }) => void) | undefined;
    window.watane = { call, on: next => { handler = next; } };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.textContent).toContain('Repair lights'));
    const before = call.mock.calls.length;
    handler?.({ type: 'event', function: 'board-changed' });
    await vi.waitFor(() => expect(call).toHaveBeenCalledTimes(before + 1));
    expect(call.mock.calls.at(-1)?.[0]).toBe('api.get');
    dispose();
  });
  it('ac3_switches_lens_and_reloads_board', async () => {
    localStorage.setItem('triage-board', sample.id);
    const call = vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : sample }));
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.querySelector('select')).not.toBeNull());
    const select = host.querySelector('select')!;
    select.value = 'people'; select.dispatchEvent(new Event('change', { bubbles: true }));
    await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.get', { board: sample.id, lens: { population: 'people', basis: 'both' } }));
    dispose();
  });
  it('s618_r1_p1_2_passes_selected_basis_to_set_lens', async () => {
    localStorage.setItem('triage-board', sample.id);
    const call = vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : sample }));
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.querySelector<HTMLSelectElement>('[aria-label="Basis"]')).not.toBeNull());
    const select = host.querySelector<HTMLSelectElement>('[aria-label="Basis"]')!;
    select.value = 'opinion'; select.dispatchEvent(new Event('change', { bubbles: true }));
    await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.set-lens',
      { board: sample.id, lens: { population: 'both', basis: 'opinion' } }));
    dispose();
  });
  it('f1_3_compares_an_offered_worklist_pair', async () => {
    localStorage.setItem('triage-board', sample.id);
    const offered = { ...sample, items: [...sample.items, { subject: 'item:2', title: 'Repair bridge', body: '', link: 'plan.md#L3', gone: false }], work: [{ subject: 'item:1', other: 'item:2', need: 'compare', reason: 'Close', priority: 900, source: 'ranking' }] };
    const call = vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : offered }));
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.textContent).toContain('Close'));
    const button = [...host.querySelectorAll('ol.work li')].find(row => row.textContent?.includes('Close'))?.querySelector<HTMLButtonElement>('.compare button:last-child');
    button?.click();
    await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.prefer', { board: sample.id, a: 'item:1', b: 'item:2', choice: 'equal' }));
    dispose();
  });
  it('ac3_known_and_unknown_worklist_rows_stay_distinct', async () => {
    localStorage.setItem('triage-board', sample.id);
    const offered = { ...sample, items: [...sample.items, { subject: 'item:2', title: 'Repair bridge', body: '', link: 'plan.md#L3', gone: false }], work: [
      { subject: 'item:1', other: 'item:2', need: 'compare', reason: 'Known pair', priority: 900, source: 'ranking' },
      { subject: 'missing:1', other: 'item:2', need: 'compare', reason: 'Unknown pair', priority: 800, source: 'ranking' },
      { subject: 'item:1', other: 'missing:2', need: 'compare', reason: 'Unknown other', priority: 700, source: 'ranking' },
    ] };
    const call = vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : offered }));
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.querySelectorAll('ol.work li')).toHaveLength(3));
    const rows = host.querySelectorAll('ol.work li');
    expect(rows[0].textContent).toContain('Repair lights');
    expect(rows[1].textContent).toContain('Unknown item');
    expect(rows[1].textContent).not.toContain('missing:1');
    expect(rows[0].querySelector<HTMLButtonElement>('.compare button:last-child')?.disabled).toBe(false);
    expect(rows[1].querySelector<HTMLButtonElement>('.compare button:last-child')?.disabled).toBe(true);
    expect(rows[2].querySelector<HTMLButtonElement>('.compare button:last-child')?.disabled).toBe(true);
    rows[0].querySelector<HTMLButtonElement>('.compare button:last-child')?.click();
    await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.prefer', { board: sample.id, a: 'item:1', b: 'item:2', choice: 'equal' }));
    dispose();
  });
  it('f1_4_restores_the_effective_people_lens', async () => {
    localStorage.setItem('triage-board', sample.id);
    const call = vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : { ...sample, population: 'people' } }));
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
    const names = call.mock.calls.map(c => c[0]);
    expect(names.indexOf('api.get')).toBeGreaterThan(names.lastIndexOf('api.continue-import'));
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
  it('s538_f_rnk_1_batch_awaits_each_comparer_turn', async () => {
    localStorage.setItem('triage-board', sample.id);
    const comparing = { ...sample, 'comparer-profile': 'comparer' };
    let next = 1;
    const call = vi.fn(async (name: string) => {
      if (name === 'api.run-comparer') return next > 3 ? { err: 'no-pair' } : { ok: `pair:${next++}` };
      return { ok: name === 'api.continue-import' ? true : comparing };
    });
    window.watane = { call, on: vi.fn() } as unknown as typeof window.watane;
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    const button = (text: string) => [...host.querySelectorAll('button')].find(row => row.textContent === text)!;
    await vi.waitFor(() => expect(button('Run comparer')).toBeDefined());
    button('Run comparer').click();
    await vi.waitFor(() => expect(button('Run comparer').disabled).toBe(false));
    button('Run up to 20 pairs').click();
    await vi.waitFor(() => expect(call.mock.calls.filter(([name]) => name === 'api.run-comparer')).toHaveLength(4));
    await vi.waitFor(() => expect(button('Run up to 20 pairs').disabled).toBe(false));
    const pairs = call.mock.calls.filter(([name]) => name.endsWith('-comparer'));
    expect(pairs).toHaveLength(4);
    expect(host.querySelector('[role="alert"]')).toBeNull();
    expect(host.textContent).not.toContain('Complete comparer:');
    dispose();
  });
  it('s285_import_shows_progress_and_disables_create_board', async () => {
    let release: () => void = () => {};
    let calls = 0;
    const call = vi.fn(async (name: string) => {
      if (name === 'api.open-board') return { ok: 'board:1' };
      if (name === 'api.continue-import') { calls += 1; if (calls === 3) await new Promise<void>(resolve => { release = resolve; }); return { ok: calls >= 3 }; }
      return { ok: sample };
    });
    window.watane = { call, on: vi.fn() };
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
    await vi.waitFor(() => expect(host.querySelector('[role="status"]')?.textContent).toContain('Importing… Processing the source.'));
    expect(open.disabled).toBe(true);
    release();
    await vi.waitFor(() => expect(host.textContent).toContain('Repair lights'));
    expect(host.querySelector('[role="status"]')).toBeNull();
    dispose();
  });
  it('s285_not_granted_reads_as_what_to_do_with_the_attitudes_path', async () => {
    localStorage.setItem('triage-board', sample.id);
    window.watane = { call: vi.fn(async () => ({ err: 'not_granted' })), on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.querySelector('[role="alert"]')).not.toBeNull());
    const alert = host.querySelector('[role="alert"]')!;
    expect(alert.textContent).toBe('Access not granted yet. Approve triage, rating, ranking and deliberation in Attitudes, then try again.');
    expect(alert.querySelector('a')?.getAttribute('href')).toMatch(/^http:\/\/attitudes\b.*\/$/);
    dispose();
  });
  it('s285_other_errors_show_as_before', async () => {
    localStorage.setItem('triage-board', sample.id);
    window.watane = { call: vi.fn(async () => ({ err: 'board_missing' })), on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.querySelector('[role="alert"]')?.textContent).toBe('Error: board_missing'));
    dispose();
  });
  it('s285_absolute_links_back_open_in_a_new_tab', async () => {
    localStorage.setItem('triage-board', sample.id);
    const linked = { ...sample, items: [{ ...sample.items[0], link: 'https://example.org/plan.md#L2' }] };
    window.watane = { call: vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : linked })), on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.textContent).toContain('Repair lights'));
    const links = host.querySelectorAll<HTMLAnchorElement>('a[href="https://example.org/plan.md#L2"]');
    expect(links.length).toBe(3); // overview, order and rating each link to the source
    for (const link of links) {
      expect(link.target).toBe('_blank');
      expect(link.rel).toBe('noopener noreferrer');
    }
    expect(host.querySelector('.link-back')).toBeNull();
    dispose();
  });
  it('ac1_open_board_sends_the_checked_deliberation_roles', async () => {
    const call = vi.fn(async (name: string) => ({ ok: name === 'api.open-board' ? 'board:1' : name === 'api.continue-import' ? true : sample }));
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    const boxes = () => [...host.querySelectorAll<HTMLInputElement>('section[aria-label="Source"] input[type="checkbox"]')];
    expect(boxes().map(box => box.checked)).toEqual([true, true]);
    expect(host.textContent).toContain('Proposer explores');
    expect(host.textContent).toContain('Judge (Jev) weighs');
    boxes()[1].click();
    const file = host.querySelector<HTMLInputElement>('input[type="file"]')!;
    const picked = new File(['# x'], 'plan.md'); Object.defineProperty(picked, 'text', { value: async () => '# x' });
    Object.defineProperty(file, 'files', { value: [picked] });
    file.dispatchEvent(new Event('change', { bubbles: true }));
    const create = host.querySelector<HTMLButtonElement>('section[aria-label="Source"] button')!;
    await vi.waitFor(() => expect(create.disabled).toBe(false));
    create.click();
    await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.open-board', expect.objectContaining({ 'deliberation-roles': ['proposer'] })));
    dispose();
  });
  it('f1_2_existing_board_shows_its_saved_judge_choice', async () => {
    localStorage.setItem('triage-board', sample.id);
    const saved = { ...sample, 'deliberation-roles': ['judge'] };
    window.watane = { call: vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : saved })), on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    const boxes = () => [...host.querySelectorAll<HTMLInputElement>('section[aria-label="Source"] input[type="checkbox"]')];
    await vi.waitFor(() => expect(boxes().map(box => box.checked)).toEqual([false, true]));
    expect(boxes().every(box => box.disabled)).toBe(true);
    expect(host.textContent).toContain('Judge choice is saved when a new board is created');
    dispose();
  });
  it('ac2_ac5_lists_the_tested_top_and_tests_again', async () => {
    localStorage.setItem('triage-board', sample.id);
    const tested = { ...sample, tested: [{ subject: 'item:1', question: 'q:9', answer: 400, 'holds-up': 4200 }, { subject: 'item:2', question: 'q:10', answer: null, 'holds-up': null }], 'test-issue': 'not_granted' };
    const call = vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : tested }));
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    const panel = () => host.querySelector('section[aria-label="Top, tested"]')!;
    await vi.waitFor(() => expect(panel()).not.toBeNull());
    expect(panel().textContent).toContain('answer 0.40');
    expect(panel().textContent).toContain('holds up 4.2');
    expect(panel().textContent).not.toContain('q:9'); // S345-3 AC7 (#72): no raw question id
    expect(panel().textContent).toContain('no answer yet');
    expect(panel().textContent).toContain("Approve deliberation's access to triage items in Attitudes");
    expect(panel().textContent).not.toContain('counts once confirmed in Attitudes');
    expect(panel().querySelector<HTMLAnchorElement>('li a')?.href).toContain('?space=s&question=q%3A9');
    [...panel().querySelectorAll('button')].find(button => button.textContent === 'Test the top again')!.click();
    await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.test-top', { board: sample.id }));
    dispose();
  });
  it('ac1_open_board_sends_both_roles_by_default', async () => {
    const call = vi.fn(async (name: string) => ({ ok: name === 'api.open-board' ? 'board:1' : name === 'api.continue-import' ? true : sample }));
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    const file = host.querySelector<HTMLInputElement>('input[type="file"]')!;
    const picked = new File(['# x'], 'plan.md'); Object.defineProperty(picked, 'text', { value: async () => '# x' });
    Object.defineProperty(file, 'files', { value: [picked] });
    file.dispatchEvent(new Event('change', { bubbles: true }));
    const create = host.querySelector<HTMLButtonElement>('section[aria-label="Source"] button')!;
    await vi.waitFor(() => expect(create.disabled).toBe(false));
    create.click();
    await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.open-board', expect.objectContaining({ 'deliberation-roles': ['proposer', 'judge'] })));
    dispose();
  });
  it('ac2_ac5_tested_rows_name_and_link_each_item_and_test_top_refreshes', async () => {
    localStorage.setItem('triage-board', sample.id);
    const two = { ...sample, 'rater-profile': 'rater', items: [...sample.items, { subject: 'item:2', title: 'Fix benches', body: '', link: 'plan.md#L5', gone: false }], tested: [{ subject: 'item:1', question: 'q:9', answer: 400, 'holds-up': 4200 }, { subject: 'item:2', question: 'q:10', answer: null, 'holds-up': null }] };
    const call = vi.fn(async (name: string) => ({ ok: name === 'api.test-top' ? null : name === 'api.continue-import' ? true : two }));
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    const panel = () => host.querySelector('section[aria-label="Top, tested"]')!;
    await vi.waitFor(() => expect(panel().querySelectorAll('li').length).toBe(2));
    const rows = [...panel().querySelectorAll('li')];
    expect(rows.map(row => row.querySelector('strong')?.textContent)).toEqual(['Repair lights', 'Fix benches']);
    expect(rows.every(row => row.querySelector('a')?.textContent === 'Open in Deliberation')).toBe(true);
    for (const subject of ['item:1', 'item:2']) {
      const item = host.querySelector(`[id="item-${subject}"]`)!;
      expect([...item.querySelectorAll('button')].some(button => button.textContent === 'Run rater')).toBe(true);
    }
    [...panel().querySelectorAll('button')].find(button => button.textContent === 'Test the top again')!.click();
    await vi.waitFor(() => expect(call.mock.calls.findIndex(([name]) => name === 'api.test-top')).toBeGreaterThan(-1));
    const at = call.mock.calls.findIndex(([name]) => name === 'api.test-top');
    await vi.waitFor(() => expect(call.mock.calls.slice(at + 1).some(([name]) => name === 'api.get')).toBe(true));
    dispose();
  });
  it('ac3_ac4_crux_rows_lead_to_deliberation_and_holds_up_is_not_rated_by_hand', async () => {
    localStorage.setItem('triage-board', sample.id);
    const crux = { ...sample, dimensions: [...sample.dimensions, { id: 'dim:2', name: 'holds up' }], 'rater-profile': 'rater', work: [{ subject: 'item:1', other: 'item:2', need: 'crux', reason: 'Judges disagree', priority: 900, source: 'deliberation' }] };
    const call = vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : crux }));
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    const work = () => host.querySelector('section[aria-label="Worklist"]')!;
    await vi.waitFor(() => expect(work().textContent).toContain('crux'));
    expect(work().textContent).toContain('Judges disagree');
    expect(work().querySelector<HTMLAnchorElement>('a')?.href).toMatch(/^http:\/\/deliberation\b/);
    expect(work().textContent).not.toContain('Prefer');
    expect(host.querySelector('select[aria-label="Repair lights: holds up"]')).toBeNull();
    expect(host.querySelector('select[aria-label="Repair lights: importance"]')).not.toBeNull();
    [...host.querySelectorAll('button')].find(button => button.textContent === 'Run raters for all items')!.click();
    await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.run-rater', { board: sample.id, subject: 'item:1', dimension: 'dim:1' }));
    expect(call).not.toHaveBeenCalledWith('api.run-rater', expect.objectContaining({ dimension: 'dim:2' }));
    dispose();
  });
});

describe('S632 board status', () => {
  it('regress_S632_agent_status_on_another_item_keeps_focus', async () => {
    localStorage.setItem('triage-board', sample.id);
    let current: Board = { ...sample, items: [
      { ...sample.items[0], title: 'Alpha', status: { value: 'in-progress', by: 'page', at: 1 } },
      { subject: 'item:2', title: 'Beta', body: '', link: '', gone: false, status: null },
      { subject: 'item:3', title: 'Gamma', body: '', link: '', gone: false, status: null },
    ], order: [
      { ...sample.order[0], title: 'Alpha' },
      { subject: 'item:2', title: 'Beta', 'score-milli': 700, certainty: 'likely', comparisons: 0 },
      { subject: 'item:3', title: 'Gamma', 'score-milli': 600, certainty: 'likely', comparisons: 0 },
    ] };
    let fire = (_event: { type: string; function?: string }) => {};
    window.watane = { call: vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : name === 'api.get' ? structuredClone(current) : null })), on: handler => { fire = handler; } };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    const ctl = () => host.querySelector<HTMLSelectElement>('[aria-label="Status for Alpha"]');
    await vi.waitFor(() => expect(ctl()).not.toBeNull());
    ctl()!.focus();
    current = { ...current, items: current.items.map(item => item.subject === 'item:3' ? { ...item, status: { value: 'in-progress', by: 'agent:builder', at: 2 } } : item) };
    fire({ type: 'event', function: 'board-changed' });
    await new Promise(resolve => setTimeout(resolve, 100));
    expect((document.activeElement as HTMLElement).closest('li')?.dataset.subject).toBe('item:1');
    dispose();
  });

  it('regress_S632_focus_moves_to_the_next_row_when_done_leaves', async () => {
    localStorage.setItem('triage-board', sample.id);
    let current: Board = { ...sample, items: [
      { ...sample.items[0], subject: 'a', title: 'Alpha', status: { value: 'in-progress', by: 'page', at: 1 } },
      { subject: 'b', title: 'Beta', body: '', link: '', gone: false, status: { value: 'in-progress', by: 'page', at: 1 } },
      { subject: 'c', title: 'Gamma', body: '', link: '', gone: false, status: { value: 'in-progress', by: 'page', at: 1 } },
    ], order: ['a', 'b', 'c'].map((subject, index) => ({ subject, title: ['Alpha', 'Beta', 'Gamma'][index], 'score-milli': 900 - index * 100, certainty: 'likely', comparisons: 0 })) };
    const call = vi.fn(async (name: string, args: { subject?: string; status?: string }) => {
      if (name === 'api.set-status') current = { ...current, items: current.items.map(item => item.subject === args.subject ? { ...item, status: { value: args.status!, by: 'page', at: 2 } } : item), order: current.order.filter(row => row.subject !== args.subject) };
      return { ok: name === 'api.continue-import' ? true : name === 'api.get' ? structuredClone(current) : null };
    });
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    const ctl = () => host.querySelector<HTMLSelectElement>('[aria-label="Status for Beta"]');
    await vi.waitFor(() => expect(ctl()).not.toBeNull());
    ctl()!.value = 'done'; ctl()!.dispatchEvent(new Event('change', { bubbles: true }));
    await vi.waitFor(() => expect(ctl()).toBeNull());
    await new Promise(resolve => setTimeout(resolve, 100));
    expect((document.activeElement as HTMLElement | null)?.closest('li')?.dataset.subject).toBe('c');
    dispose();
  });

  it('s632_r1_p1_5_shows_agent_and_set_back_with_gone_separate_from_done', async () => {
    localStorage.setItem('triage-board', sample.id);
    let current: Board = { ...sample, items: [
      { ...sample.items[0], status: { value: 'in-progress', by: 'page', at: 1735000000000 } },
      { subject: 'item:2', title: 'Done task', body: '', link: '', gone: false, status: { value: 'done', by: 'agent:builder', at: 1735000000000 } },
      { subject: 'item:3', title: 'Old task', body: '', link: '', gone: true, status: null },
    ] };
    let fire = (_event: { type: string; function?: string }) => {};
    window.watane = { call: vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : name === 'api.get' ? structuredClone(current) : null })), on: handler => { fire = handler; } };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.querySelector('.done-items summary')).not.toBeNull());
    expect(host.querySelector('.overview')?.textContent).toContain('by you');
    expect(host.querySelector('.done-items')?.textContent).toContain('by agent builder');
    expect(host.querySelector('.done-items')?.textContent).not.toContain('Old task');
    expect(host.textContent).toContain('Gone from source');
    current = { ...current, items: current.items.map(item => item.subject === 'item:1' ? { ...item, status: null, 'set-back': { value: 'none', by: 'page', at: 1735000000000 } } : item) };
    fire({ type: 'event', function: 'board-changed' });
    await vi.waitFor(() => expect(host.querySelector('.overview')?.textContent).toContain('set back by you'));
    expect(host.querySelector('.overview')?.textContent).toContain('No status');
    dispose();
  });

  it('regress_S632_agent_done_on_focused_row_moves_focus_to_next_row', async () => {
    localStorage.setItem('triage-board', sample.id);
    let current: Board = { ...sample, items: [
      { ...sample.items[0], title: 'Alpha', status: null },
      { subject: 'item:2', title: 'Beta', body: '', link: '', gone: false, status: { value: 'in-progress', by: 'page', at: 1 } },
      { subject: 'item:3', title: 'Gamma', body: '', link: '', gone: false, status: null },
    ], order: [
      { ...sample.order[0], title: 'Alpha' },
      { subject: 'item:2', title: 'Beta', 'score-milli': 700, certainty: 'likely', comparisons: 0 },
      { subject: 'item:3', title: 'Gamma', 'score-milli': 600, certainty: 'likely', comparisons: 0 },
    ] };
    let fire = (_event: { type: string; function?: string }) => {};
    const call = vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : name === 'api.get' ? structuredClone(current) : null }));
    window.watane = { call, on: handler => { fire = handler; } };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    const ctl = () => host.querySelector<HTMLSelectElement>('[aria-label="Status for Beta"]');
    await vi.waitFor(() => expect(ctl()).not.toBeNull());
    ctl()!.focus();
    current = { ...current,
      items: current.items.map(item => item.subject === 'item:2' ? { ...item, status: { value: 'done', by: 'agent:builder', at: 2 } } : item),
      order: current.order.filter(row => row.subject !== 'item:2') };
    fire({ type: 'event', function: 'board-changed' });
    await vi.waitFor(() => expect(ctl()).toBeNull());
    await new Promise(resolve => setTimeout(resolve, 100));
    const focused = document.activeElement as HTMLElement;
    expect(focused).toBe(host.querySelector('.order li[data-subject="item:3"]'));
    expect(focused.tabIndex).toBe(-1);
    focused.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowDown', bubbles: true }));
    expect(call.mock.calls.some(([name]) => name === 'api.set-status')).toBe(false);
    dispose();
  });

  it('s632_r1_f1_4_start_work_keeps_focus_in_its_row', async () => {
    localStorage.setItem('triage-board', sample.id);
    let current: Board = { ...sample, items: [sample.items[0], { subject: 'item:2', title: 'Beta', body: '', link: '', gone: false, status: null }], order: [...sample.order, { subject: 'item:2', title: 'Beta', 'score-milli': 600, certainty: 'likely', comparisons: 0 }] };
    let fire = (_event: { type: string; function?: string }) => {};
    const call = vi.fn(async (name: string, args: { subject?: string; status?: string }) => {
      if (name === 'api.set-status') { current = { ...current, items: current.items.map(item => item.subject === args.subject ? { ...item, status: { value: args.status!, by: 'page', at: 2 } } : item) }; queueMicrotask(() => fire({ type: 'event', function: 'board-changed' })); }
      return { ok: name === 'api.continue-import' ? true : name === 'api.get' ? structuredClone(current) : null };
    });
    window.watane = { call, on: handler => { fire = handler; } };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.querySelector('.order li[data-subject="item:2"] .start-work')).not.toBeNull());
    host.querySelector<HTMLInputElement>('.order li[data-subject="item:2"] .start-work')!.click();
    await vi.waitFor(() => expect(host.querySelector<HTMLSelectElement>('[aria-label="Status for Beta"]')).not.toBeNull());
    await vi.waitFor(() => expect((document.activeElement as HTMLElement | null)?.closest('li')?.dataset.subject).toBe('item:2'));
    dispose();
  });

  it('regress_S632_unplaced_focus_kept', async () => {
    localStorage.setItem('triage-board', sample.id);
    const current: Board = { ...sample, order: [], items: [
      { subject: 'item:1', title: 'Alpha', body: '', link: '', gone: false, status: { value: 'in-progress', by: 'page', at: 1 } },
      { subject: 'item:2', title: 'Beta', body: '', link: '', gone: false, status: { value: 'in-progress', by: 'page', at: 1 } },
      { subject: 'item:3', title: 'Gamma', body: '', link: '', gone: false, status: null } ] };
    let fire = (_e: { type: string; function?: string }) => {};
    window.watane = { call: vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : name === 'api.get' ? structuredClone(current) : null })), on: h => { fire = h; } };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    const ctl = () => host.querySelector<HTMLSelectElement>('[aria-label="Status for Beta"]');
    await vi.waitFor(() => expect(ctl()).not.toBeNull());
    ctl()!.focus();
    fire({ type: 'event', function: 'board-changed' }); await new Promise(r => setTimeout(r, 100));
    expect(document.activeElement).toBe(ctl());
    dispose();
  });

  it('regress_S632_agent_change_keeps_focus_on_another_unplaced_row', async () => {
    localStorage.setItem('triage-board', sample.id);
    let current: Board = { ...sample, order: [], items: [
      { ...sample.items[0], title: 'Alpha', status: { value: 'in-progress', by: 'page', at: 1 } },
      { subject: 'item:2', title: 'Beta', body: '', link: '', gone: false, status: { value: 'in-progress', by: 'page', at: 1 } },
      { subject: 'item:3', title: 'Gamma', body: '', link: '', gone: false, status: null } ] };
    let fire = (_e: { type: string; function?: string }) => {};
    window.watane = { call: vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : name === 'api.get' ? structuredClone(current) : null })), on: h => { fire = h; } };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    const ctl = () => host.querySelector<HTMLSelectElement>('[aria-label="Status for Beta"]');
    await vi.waitFor(() => expect(ctl()).not.toBeNull());
    ctl()!.focus();
    current = { ...current, items: current.items.map(item => item.subject === 'item:3' ? { ...item, status: { value: 'in-progress', by: 'agent:builder', at: 2 } } : item) };
    fire({ type: 'event', function: 'board-changed' });
    await vi.waitFor(() => expect(host.querySelector<HTMLSelectElement>('[aria-label="Status for Gamma"]')).not.toBeNull());
    await new Promise(r => setTimeout(r, 100));
    expect(document.activeElement).toBe(ctl());
    dispose();
  });

  async function mountLegacyNotes(updating: boolean) {
    localStorage.setItem('triage-board', sample.id);
    let current: Board = { ...sample, 'legacy-confirmed': 1, 'legacy-updating': updating };
    let fire = (_e: { type: string; function?: string }) => {};
    const call = vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : name === 'api.get' ? structuredClone(current) : null }));
    window.watane = { call, on: h => { fire = h; } };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    const notes = () => host.querySelector<HTMLDetailsElement>('.legacy-notices');
    await vi.waitFor(() => expect(notes()).not.toBeNull());
    const changed = async () => {
      const reads = call.mock.calls.filter(([name]) => name === 'api.get').length;
      fire({ type: 'event', function: 'board-changed' });
      await vi.waitFor(() => expect(call.mock.calls.filter(([name]) => name === 'api.get').length).toBeGreaterThan(reads));
      await new Promise(r => setTimeout(r, 50));
    };
    const updatingChanged = async (value: boolean) => { current = { ...current, 'legacy-updating': value }; await changed(); };
    return { notes, changed, updatingChanged, dispose };
  }

  it('regress_S632_legacy_notes_kept_open', async () => {
    const { notes, changed, dispose } = await mountLegacyNotes(false);
    expect(notes()!.querySelector('summary')?.textContent).toBe('Older board: 1 note');
    notes()!.open = true;
    await changed();
    expect(notes()!.open).toBe(true);
    dispose();
  });

  it('s632_r3_legacy_notes_follow_updating_transitions', async () => {
    const { notes, updatingChanged, dispose } = await mountLegacyNotes(false);
    expect(notes()!.open).toBe(false);
    await updatingChanged(true);
    expect(notes()!.open).toBe(true);
    await updatingChanged(false);
    expect(notes()!.open).toBe(false);
    dispose();
  });

  it('regress_S632_legacy_notes_kept_closed', async () => {
    const { notes, changed, dispose } = await mountLegacyNotes(true);
    expect(notes()!.open).toBe(true);
    notes()!.open = false;
    await changed();
    expect(notes()!.open).toBe(false);
    dispose();
  });

  it('s636_p5_1_use_triage_values_keeps_confirmation_outside_details', async () => {
    localStorage.setItem('triage-board', sample.id);
    let current: Board = { ...sample, 'legacy-confirmed': 1 };
    const call = vi.fn(async (name: string) => {
      if (name === 'api.use-triage-values') { current = { ...current, 'legacy-confirmed': 0 }; return { ok: null }; }
      return { ok: name === 'api.continue-import' ? true : name === 'api.get' ? structuredClone(current) : null };
    });
    window.watane = { call, on: () => {} };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    const notes = () => host.querySelector<HTMLDetailsElement>('.legacy-notices');
    await vi.waitFor(() => expect(notes()).not.toBeNull());
    notes()!.open = true;
    const button = [...notes()!.querySelectorAll('button')].find(b => b.textContent === "Use triage's current values")!;
    button.click();
    await vi.waitFor(() => expect(host.querySelector('[role=status]')?.textContent).toContain('Triage is using its current score values.'));
    await new Promise(r => setTimeout(r, 50));
    expect(notes()).toBeNull();
    expect(host.querySelector('[role=status]')?.closest('.legacy-notices')).toBeNull();
    dispose();
  });

  async function mountAgentStatusFocus(value: string | null, placed: boolean) {
    localStorage.setItem('triage-board', sample.id);
    const beta = { subject: 'item:2', title: 'Beta', body: '', link: '', gone: false,
      status: value ? { value, by: 'page', at: 1 } : null };
    let current: Board = { ...sample, items: [sample.items[0], beta], order: placed ? [
      { subject: 'item:2', title: 'Beta', 'score-milli': 700, certainty: 'likely', comparisons: 0 },
    ] : [] };
    let fire = (_event: { type: string; function?: string }) => {};
    const call = vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : name === 'api.get' ? structuredClone(current) : null }));
    window.watane = { call, on: handler => { fire = handler; } };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    const control = () => host.querySelector<HTMLElement>('.order li[data-subject="item:2"] [data-status-subject="item:2"]');
    await vi.waitFor(() => expect(control()).not.toBeNull());
    const changed = async (next: Board) => {
      current = next;
      fire({ type: 'event', function: 'board-changed' });
      await new Promise(r => setTimeout(r, 100));
    };
    const board = () => current;
    return { host, dispose, control, changed, board, call };
  }

  it('s632_p4_2_agent_button_to_list_restores_same_item_focus', async () => {
    const { control, changed, board, dispose } = await mountAgentStatusFocus(null, false);
    const old = control()!;
    expect(old.tagName).toBe('INPUT'); old.focus();
    await changed({ ...board(), items: board().items.map(item => item.subject === 'item:2' ? { ...item, status: { value: 'start-requested', by: 'agent:builder', at: 2 } } : item) });
    expect(control()?.tagName).toBe('SELECT');
    expect(document.activeElement).toBe(control());
    dispose();
  });

  it('s632_p4_2_agent_list_to_button_restores_same_item_focus', async () => {
    const { control, changed, board, dispose } = await mountAgentStatusFocus('in-progress', false);
    expect(control()?.tagName).toBe('SELECT'); control()!.focus();
    await changed({ ...board(), items: board().items.map(item => item.subject === 'item:2' ? { ...item, status: null } : item) });
    expect(control()?.tagName).toBe('INPUT');
    expect(document.activeElement).toBe(control());
    dispose();
  });

  it('s632_p4_2_agent_unplaced_to_placed_restores_same_item_focus', async () => {
    const { control, changed, board, dispose } = await mountAgentStatusFocus('in-progress', false);
    control()!.focus();
    await changed({ ...board(), order: [{ subject: 'item:2', title: 'Beta', 'score-milli': 700, certainty: 'likely', comparisons: 0 }] });
    expect(control()?.closest('li')?.classList.contains('unplaced')).toBe(false);
    expect(document.activeElement).toBe(control());
    dispose();
  });

  it('s632_p4_2_agent_placed_to_unplaced_restores_same_item_focus', async () => {
    const { control, changed, board, dispose } = await mountAgentStatusFocus('in-progress', true);
    control()!.focus();
    await changed({ ...board(), order: [] });
    expect(control()?.closest('li')?.classList.contains('unplaced')).toBe(true);
    expect(document.activeElement).toBe(control());
    dispose();
  });

  it('s632_p4_2_refresh_does_not_take_focus_from_another_field', async () => {
    const { host, control, changed, board, dispose } = await mountAgentStatusFocus(null, false);
    control()!.focus();
    const other = host.querySelector<HTMLInputElement>('.add-item input')!;
    other.focus();
    await changed({ ...board(), items: board().items.map(item => item.subject === 'item:2' ? { ...item, status: { value: 'start-requested', by: 'agent:builder', at: 2 } } : item) });
    expect(document.activeElement).toBe(other);
    dispose();
  });

  it('s632_p4_4_agent_done_unplaced_item_focuses_neighbour_row', async () => {
    const { host, control, changed, board, call, dispose } = await mountAgentStatusFocus('in-progress', false);
    control()!.focus();
    await changed({ ...board(), items: board().items.map(item => item.subject === 'item:2' ? { ...item, status: { value: 'done', by: 'agent:builder', at: 2 } } : item) });
    const row = host.querySelector<HTMLElement>('.order li[data-subject="item:1"]');
    expect(document.activeElement).toBe(row);
    expect(row?.tabIndex).toBe(-1);
    row!.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowDown', bubbles: true }));
    expect(call.mock.calls.some(([name]) => name === 'api.set-status')).toBe(false);
    dispose();
  });

  it('s632_r1_p1_2_older_board_notice_is_before_add_item', async () => {
    localStorage.setItem('triage-board', sample.id);
    const current: Board = { ...sample, 'legacy-confirmed': 1, 'legacy-holds': 1, 'legacy-pending': true };
    window.watane = { call: vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : current })), on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.querySelector('.legacy-notices')?.textContent).toContain('earlier score'));
    const notices = host.querySelector('.legacy-notices')!;
    expect(notices.tagName).toBe('DETAILS');
    expect((notices as HTMLDetailsElement).open).toBe(false);
    expect(notices.querySelector('summary')?.textContent).toContain('3 notes');
    const add = host.querySelector('.add-item')!;
    expect(notices.compareDocumentPosition(add) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    dispose();
  });

  it('s632_r2_p2_6_keeps_older_board_notes_open_while_updating', async () => {
    localStorage.setItem('triage-board', sample.id);
    const current: Board = { ...sample, 'legacy-confirmed': 1, 'legacy-holds': 1, 'legacy-pending': true, 'legacy-updating': true };
    window.watane = { call: vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : current })), on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.querySelector<HTMLDetailsElement>('.legacy-notices')?.open).toBe(true));
    expect(host.querySelector('.legacy-notices summary')?.textContent).toContain('4 notes');
    dispose();
  });

  it('s632_ac1_f_itm_8_page_sets_status_and_done_can_return', async () => {
    localStorage.setItem('triage-board', sample.id);
    let current = sample;
    const call = vi.fn(async (name: string, args: any) => {
      if (name === 'api.set-status') current = { ...current, items: current.items.map(item => item.subject === args.subject ? { ...item, status: { value: args.status, by: 'page', at: 1735000000000 } } : item), order: args.status === 'done' ? [] : sample.order };
      return { ok: name === 'api.continue-import' ? true : name === 'api.get' ? current : null };
    });
    window.watane = { call, on: vi.fn() };
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    await vi.waitFor(() => expect(host.querySelector('.start-work')).not.toBeNull());
    host.querySelector<HTMLInputElement>('.start-work')!.click();
    await vi.waitFor(() => expect(call).toHaveBeenCalledWith('api.set-status', { board: sample.id, subject: 'item:1', status: 'start-requested' }));
    await vi.waitFor(() => expect(host.querySelector<HTMLSelectElement>('[aria-label="Status for Repair lights"]')).not.toBeNull());
    const select = host.querySelector<HTMLSelectElement>('[aria-label="Status for Repair lights"]')!;
    select.value = 'done'; select.dispatchEvent(new Event('change', { bubbles: true }));
    await vi.waitFor(() => expect(host.querySelector('.order li')).toBeNull());
    expect(host.querySelector('.done-items summary')?.textContent).toContain('Done (1)');
    await vi.waitFor(() => expect(document.activeElement).toBe(host.querySelector('.done-items summary')));
    const back = host.querySelector<HTMLSelectElement>('.done-items select')!;
    back.value = 'none'; back.dispatchEvent(new Event('change', { bubbles: true }));
    await vi.waitFor(() => expect(host.querySelector('.start-work')).not.toBeNull());
    dispose();
  });
});
