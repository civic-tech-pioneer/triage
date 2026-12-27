/** S640 unlocked score explanation and refresh ordering, owned by TECHNICAL sections 5 and 9. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board = (): Board => ({
  id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'ranking',
  items: [
    { subject: 'a', title: 'Repair bridge', body: '', link: '', gone: false },
    { subject: 'b', title: 'Restore lights', body: '', link: '', gone: false },
  ], blockers: [{ blocker: 'a', blocked: 'b', by: 'agent', at: 1 }],
  dimensions: [{ id: 'value', name: 'importance' }, { id: 'cost', name: 'effort' }],
  ratings: [{ subject: 'a', score: 4, quadrant: 'do', cost: 3, 'own-value': 3, 'unlocked-value': 9 }],
  order: [
    { subject: 'a', title: 'Repair bridge', 'score-milli': 800, certainty: 'likely', comparisons: 0 },
    { subject: 'b', title: 'Restore lights', 'score-milli': 700, certainty: 'likely', comparisons: 0 },
  ], work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both',
  'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
});

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); vi.restoreAllMocks(); });

it('s640_ac1_f_out_2_explains_both_parts_only_for_a_blocker', async () => {
  localStorage.setItem('triage-board', 'b');
  const data = board();
  let emit: (e: unknown) => void = () => undefined;
  window.watane = { on: vi.fn((cb: (e: unknown) => void) => { emit = cb; }), call: vi.fn(async (name: string) => {
    if (name === 'api.list-boards') return { ok: [{ id: 'b', space: 's', source: 'plan.md' }] };
    if (name === 'api.get') return { ok: structuredClone(data) };
    return { ok: true };
  }) } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('.unlocked-parts')?.textContent).toBe('value 3 + unlocks 9')); // F-OUT-2
  expect(host.querySelectorAll('.unlocked-parts')).toHaveLength(1);
  expect(host.querySelector('.overview .hint')).toBeNull();
  data.ratings[0]['own-value'] = 3.5;
  data.ratings[0]['unlocked-value'] = 9.25;
  emit({ type: 'event', function: 'board-changed' });
  await vi.waitFor(() => expect(host.querySelector('.unlocked-parts')?.textContent).toBe('value 3.5 + unlocks 9.3')); // F-OUT-2: decimal parts
  data.dimensions = [{ id: 'value', name: 'importance' }];
  data.ratings[0]['unlocked-value'] = null;
  dispose();
});

it('s640_f1_2_ranking_refusal_is_visible_beside_provider_notices', async () => {
  localStorage.setItem('triage-board', 'b');
  const data = board(); data['legacy-issue'] = 'Ranking: not_granted';
  window.watane = { on: vi.fn(), call: vi.fn(async (name: string) => name === 'api.list-boards'
    ? { ok: [{ id: 'b', space: 's', source: 'plan.md' }] }
    : name === 'api.get' ? { ok: structuredClone(data) } : { ok: true }) } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('.provider-notice')?.textContent).toContain("Ranking can't update the order yet"));
  expect(host.querySelector('.provider-notice a')?.getAttribute('href')).toContain('attitudes');
  dispose();
});

it('s640_ac2_f_out_2_older_board_names_effort_once', async () => {
  localStorage.setItem('triage-board', 'b');
  const data = board(); data.dimensions = [{ id: 'value', name: 'importance' }];
  window.watane = { on: vi.fn(), call: vi.fn(async (name: string) => name === 'api.list-boards'
    ? { ok: [{ id: 'b', space: 's', source: 'plan.md' }] }
    : name === 'api.get' ? { ok: structuredClone(data) } : { ok: true }) } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('.overview')?.textContent).toContain('Unlocked value needs effort scores')); // F-OUT-2
  expect(host.querySelectorAll('.overview .hint')).toHaveLength(1);
  dispose();
});

it('s640_ac4_f_rat_1_refresh_keeps_score_being_entered', async () => {
  localStorage.setItem('triage-board', 'b');
  const data = board();
  let emit: (e: unknown) => void = () => undefined;
  window.watane = { on: vi.fn((cb: (e: unknown) => void) => { emit = cb; }), call: vi.fn(async (name: string) => {
    if (name === 'api.list-boards') return { ok: [{ id: 'b', space: 's', source: 'plan.md' }] };
    if (name === 'api.get') return { ok: structuredClone(data) };
    return { ok: true };
  }) } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  const label = 'select[aria-label="Repair bridge: importance"]';
  await vi.waitFor(() => expect(host.querySelector(label)).not.toBeNull());
  const select = host.querySelector<HTMLSelectElement>(label)!;
  select.focus(); select.value = '7000';
  emit({ type: 'event', function: 'board-changed' });
  await new Promise(r => setTimeout(r, 200));
  const after = host.querySelector<HTMLSelectElement>(label)!;
  expect(after.value).toBe('7000'); // F-RAT-1
  expect(document.activeElement).toBe(after);
  dispose();
});
