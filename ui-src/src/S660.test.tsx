/** Published identity and refresh ordering on the board, owned by design/TECHNICAL.md sections 2 and 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const sample: Board = {
  id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'rank',
  items: [
    { subject: 'a', title: 'Alpha', body: '', link: '', gone: false },
    { subject: 'b', title: 'Beta', body: '', link: '', gone: false },
  ],
  dimensions: [{ id: 'i', name: 'importance' }], ratings: [],
  order: ['a', 'b'].map(subject => ({ subject, title: subject === 'a' ? 'Alpha' : 'Beta', 'score-milli': 0, certainty: 'likely', comparisons: 0 })),
  work: [], 'rater-profile': null, 'comparer-profile': null, population: 'people-first',
  'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
  'triage-voice': 'agent:publisher/triage', carried: [{ subject: 'a', kind: 'deliberation', source: 'q:1' }],
};

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });

function mount(rateResult: () => { ok: null } | { err: string } | Promise<{ ok: null } | { err: string }> = () => ({ ok: null }),
               shown: Board = sample, comparerResult: () => { err: string } | { ok: string } = () => ({ err: 'no-pair' }),
               answerSource = 'caller:publisher/triage; deliberation answer@1 q:1',
               pinResult: () => { ok: null } | Promise<{ ok: null }> = () => ({ ok: null })) {
  localStorage.setItem('triage-board', 'b');
  let changed: (event: { type: string; function?: string }) => void = () => {};
  const call = vi.fn(async (name: string) => {
    if (name === 'api.list-boards') return { ok: [{ id: 'b', space: 's', source: 'plan.md' }] };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') return { ok: structuredClone(shown) };
    if (name === 'api.run-comparer') return comparerResult();
    if (name === 'api.pin' || name === 'api.rate') { changed({ type: 'event', function: 'board-changed' }); changed({ type: 'changed' }); return name === 'api.rate' ? rateResult() : pinResult(); }
    if (name === 'api.inspect-ratings') return { ok: [{ subject: 'a', dimension: 'importance', author: 'Triage', voice: 'agent:other-publisher/rating/for:publisher/triage', basis: 'assessment', state: 'stated', value: 5000, source: answerSource }] };
    return { ok: null };
  });
  window.watane = { call, on: handler => { changed = handler; } } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  return { host, call, changed: (type: 'event' | 'changed' = 'event') => changed(type === 'event' ? { type, function: 'board-changed' } : { type }), dispose: render(() => <App />, host) };
}

it('s660_ac3_f_agt_2_action_note_survives_unordered_change_events_after_reply', async () => {
  const { host, call, changed, dispose } = mount();
  await vi.waitFor(() => expect(host.querySelector('[aria-label="Pin Alpha"]')).not.toBeNull());
  changed();
  (host.querySelector('[aria-label="Pin Alpha"]') as HTMLElement).click();
  await vi.waitFor(() => expect(host.querySelector('.order [role="status"]')?.textContent).toContain('Counted.'));
  const reads = call.mock.calls.filter(([name]) => name === 'api.get').length;
  changed(); changed(); changed();
  await vi.waitFor(() => expect(call.mock.calls.filter(([name]) => name === 'api.get').length).toBeGreaterThan(reads));
  expect(host.querySelector('.order [role="status"]')?.textContent).toContain('Counted.');
  dispose();
});

it('s660_ac3_f_agt_2_numeric_score_choice_survives_unordered_refreshes', async () => {
  const { host, call, changed, dispose } = mount();
  await vi.waitFor(() => expect(host.querySelector('[aria-label="Alpha: importance"]')).not.toBeNull());
  const score = host.querySelector('[aria-label="Alpha: importance"]') as HTMLSelectElement;
  score.value = '7000'; score.dispatchEvent(new Event('change', { bubbles: true }));
  await vi.waitFor(() => expect(host.querySelector('.items [role="status"]')?.textContent).toContain('Counted.'));
  const reads = call.mock.calls.filter(([name]) => name === 'api.get').length;
  changed(); changed(); changed();
  await vi.waitFor(() => expect(call.mock.calls.filter(([name]) => name === 'api.get').length).toBeGreaterThan(reads));
  expect((host.querySelector('[aria-label="Alpha: importance"]') as HTMLSelectElement).value).toBe('7000');
  dispose();
});

const s660Board = (): Board => ({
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

it('s660_ac1_f_out_2_explains_both_parts_only_for_a_blocker', async () => {
  localStorage.setItem('triage-board', 'b');
  const data = s660Board();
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
  emit({ type: 'event', function: 'board-changed' });
  await vi.waitFor(() => expect(host.textContent).toContain('Unlocked value needs effort scores')); // F-OUT-2: older board hint.
  data['agent-set-omitted'] = 2;
  emit({ type: 'event', function: 'board-changed' });
  await vi.waitFor(() => expect(host.textContent).toContain('2 score priors exceed Ranking’s 1024 prior limit')); // P1.6: count and name the omitted kind.
  dispose();
});


it.each([['event', 'changed'], ['changed', 'event']] as const)(
  's660_ac3_f_agt_2_action_note_survives_%s_then_%s_around_reply', async (first, last) => {
    let reply: (value: { ok: null }) => void = () => undefined;
    const pending = new Promise<{ ok: null }>(resolve => { reply = resolve; });
    const { host, changed, dispose } = mount(undefined, sample, undefined, undefined, () => pending);
    await vi.waitFor(() => expect(host.querySelector('[aria-label="Pin Alpha"]')).not.toBeNull());
    (host.querySelector('[aria-label="Pin Alpha"]') as HTMLElement).click();
    changed(first);
    reply({ ok: null });
    await vi.waitFor(() => expect(host.querySelector('.order [role="status"]')?.textContent).toContain('Counted.'));
    changed(last);
    await vi.waitFor(() => expect(host.querySelector('.order [role="status"]')?.textContent).toContain('Counted.')); // F-AGT-2
    dispose();
  },
);

it.each([['event', 'changed'], ['changed', 'event']] as const)(
  's660_ac3_f_agt_2_typed_number_survives_%s_then_%s_around_reply', async (first, last) => {
    let reply: (value: { ok: null }) => void = () => undefined;
    const pending = new Promise<{ ok: null }>(resolve => { reply = resolve; });
    const { host, changed, dispose } = mount(() => pending);
    await vi.waitFor(() => expect(host.querySelector('[aria-label="Alpha: importance"]')).not.toBeNull());
    const score = host.querySelector<HTMLSelectElement>('[aria-label="Alpha: importance"]')!;
    score.value = '7000'; score.dispatchEvent(new Event('change', { bubbles: true }));
    changed(first);
    reply({ ok: null });
    await vi.waitFor(() => expect(host.querySelector('.items [role="status"]')?.textContent).toContain('Counted.'));
    changed(last);
    await vi.waitFor(() => expect((host.querySelector('[aria-label="Alpha: importance"]') as HTMLSelectElement).value).toBe('7000')); // F-AGT-2
    dispose();
  },
);

it('s660_ac5_f_rnk_1_open_page_recovers_without_the_last_event', async () => {
  localStorage.setItem('triage-board', 'b');
  const shown = { ...sample, 'order-version': '1' };
  let mark = '1';
  const call = vi.fn(async (name: string) => {
    if (name === 'api.list-boards') return { ok: [{ id: 'b', space: 's', source: 'plan.md' }] };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') return { ok: structuredClone(shown) };
    if (name === 'api.order-version') return { ok: mark };
    return { ok: null };
  });
  window.watane = { call, on: vi.fn() } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('.order li')?.getAttribute('data-subject')).toBe('a'));
  shown.order = [...shown.order].reverse(); shown['order-version'] = '2'; mark = '2';
  await vi.waitFor(() => expect(host.querySelector('.order li')?.getAttribute('data-subject')).toBe('b'), { timeout: 6500 }); // F-RNK-1: no event arrived.
  dispose();
}, 7500);

it('s660_r1_deputy8_quiet_page_waits_five_seconds_before_polling', async () => {
  const { host, call, dispose } = mount();
  await vi.waitFor(() => expect(host.querySelector('.order li')).not.toBeNull());
  await vi.waitFor(() => expect(call.mock.calls.some(([name]) => name === 'api.order-version')).toBe(true));
  const first = call.mock.calls.filter(([name]) => name === 'api.order-version').length;
  await new Promise(resolve => setTimeout(resolve, 1200));
  expect(call.mock.calls.filter(([name]) => name === 'api.order-version')).toHaveLength(first);
  dispose();
});

it('s660_r1_deputy8_action_reads_order_version_at_once', async () => {
  const { host, call, dispose } = mount();
  await vi.waitFor(() => expect(host.querySelector('[aria-label="Pin Alpha"]')).not.toBeNull());
  (host.querySelector('[aria-label="Pin Alpha"]') as HTMLElement).click();
  await vi.waitFor(() => expect(call.mock.calls.some(([name]) => name === 'api.order-version')).toBe(true), { timeout: 750 });
  dispose();
});
