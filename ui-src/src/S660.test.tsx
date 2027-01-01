/** Published identity and refresh ordering on the board, owned by design/TECHNICAL.md sections 2 and 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { isCarriedAnswerSource, isTriageRatingVoice, type Board } from './App';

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

it('s652_ac1_f_top_4_published_voice_is_labelled_as_triage', async () => {
  const { host, dispose } = mount();
  await vi.waitFor(() => expect(host.querySelector('[aria-label="Move Beta up"]')).not.toBeNull());
  expect(Array.from(host.querySelectorAll('.overview-title .kit-subject strong')).map(node => node.textContent)).toEqual(['Alpha', 'Beta']);
  (host.querySelector('.rating-detail-toggle') as HTMLElement).click();
  await vi.waitFor(() => expect(host.querySelector('.row-detail a')?.textContent).toBe('from triage: deliberation'));
  dispose();
});

it('s652_p1_4_another_callers_answer_source_shows_raw_on_the_page', async () => {
  const foreign = 'caller:other/triage; deliberation answer@1 q:1';
  const { host, dispose } = mount(undefined, sample, undefined, foreign);
  await vi.waitFor(() => expect(host.querySelector('.rating-detail-toggle')).not.toBeNull());
  (host.querySelector('.rating-detail-toggle') as HTMLElement).click();
  await vi.waitFor(() => expect(host.querySelector('.row-detail td[data-label="Provenance"]')?.textContent).toBe(foreign));
  expect(host.querySelector('.row-detail a')?.textContent).not.toBe('from triage: deliberation');
  dispose();
});

it('s652_p1_4_only_the_exact_rating_voice_and_answer_source_get_the_triage_label', () => {
  const own = 'agent:publisher/triage';
  expect(isTriageRatingVoice('agent:local/rating/for:local/triage', 'agent:local/triage')).toBe(true);
  expect(isTriageRatingVoice('agent:other-publisher/rating/for:publisher/triage', own)).toBe(true);
  expect(isTriageRatingVoice('agent:other-publisher/rating/for:other/triage', own)).toBe(false);
  expect(isTriageRatingVoice('agent:other-publisher/triage/for:publisher/triage', own)).toBe(false);
  expect(isTriageRatingVoice('padded-agent:other-publisher/rating/for:publisher/triage', own)).toBe(false);
  expect(isTriageRatingVoice('agent:other-publisher/rating/for:publisher/triage:extra', own)).toBe(false);
  expect(isCarriedAnswerSource('caller:publisher/triage; deliberation answer@1 q:1', 'q:1', own)).toBe(true);
  expect(isCarriedAnswerSource('caller:publisher/triage; deliberation answer@1 q:12', 'q:1', own)).toBe(false);
  expect(isCarriedAnswerSource('caller:other/triage; deliberation answer@1 q:1', 'q:1', own)).toBe(false);
});

it('s652_p1_3_an_old_ranking_names_the_update_needed_on_the_page', async () => {
  const { host, dispose } = mount(undefined, { ...sample, 'comparer-profile': 'careful' },
    () => ({ err: 'ranking_role_voice_unavailable: no_function' }));
  await vi.waitFor(() => expect(Array.from(host.querySelectorAll('button')).find(button => button.textContent === 'Run comparer')).toBeDefined());
  Array.from(host.querySelectorAll('button')).find(button => button.textContent === 'Run comparer')!.click();
  await vi.waitFor(() => expect(host.querySelector('[role="alert"]')?.textContent).toContain('Ranking is too old for this board. Update Ranking'));
  dispose();
});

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

it('s652_ac3_refused_score_returns_to_rate_and_can_be_retried_after_approval', async () => {
  let allowed = false;
  const { host, call, dispose } = mount(() => allowed ? { ok: null } : { err: 'self_state_not_granted' });
  await vi.waitFor(() => expect(host.querySelector('[aria-label="Alpha: importance"]')).not.toBeNull());
  const score = host.querySelector('[aria-label="Alpha: importance"]') as HTMLSelectElement;
  score.value = '7000'; score.dispatchEvent(new Event('change', { bubbles: true }));
  await vi.waitFor(() => expect(host.querySelector('.items [role="status"]')?.textContent).toContain("can't state as you yet"));
  expect((host.querySelector('[aria-label="Alpha: importance"]') as HTMLSelectElement).value).toBe('');
  allowed = true; // the person grants Rating's self-state on Attitudes
  const attempts = call.mock.calls.filter(([name]) => name === 'api.rate').length;
  const retry = host.querySelector('[aria-label="Alpha: importance"]') as HTMLSelectElement;
  retry.value = '7000'; retry.dispatchEvent(new Event('change', { bubbles: true }));
  await vi.waitFor(() => expect(call.mock.calls.filter(([name]) => name === 'api.rate').length).toBe(attempts + 1));
  await vi.waitFor(() => expect(host.querySelector('.items [role="status"]')?.textContent).toContain('Counted.'));
  expect((host.querySelector('[aria-label="Alpha: importance"]') as HTMLSelectElement).value).toBe('7000');
  dispose();
});

it('s652_ac3_failed_score_returns_to_rate', async () => {
  const { host, dispose } = mount(() => { throw new Error('offline'); });
  await vi.waitFor(() => expect(host.querySelector('[aria-label="Alpha: importance"]')).not.toBeNull());
  const score = host.querySelector('[aria-label="Alpha: importance"]') as HTMLSelectElement;
  score.value = '7000'; score.dispatchEvent(new Event('change', { bubbles: true }));
  await vi.waitFor(() => expect(host.querySelector('[role="alert"]')?.textContent).toContain('offline'));
  expect((host.querySelector('[aria-label="Alpha: importance"]') as HTMLSelectElement).value).toBe('');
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
});

it('s660_r1_deputy8_quiet_page_waits_five_seconds_before_polling', async () => {
  const { host, call, dispose } = mount();
  await vi.waitFor(() => expect(host.querySelector('.order li')).not.toBeNull());
  await new Promise(resolve => setTimeout(resolve, 1200));
  expect(call.mock.calls.filter(([name]) => name === 'api.order-version')).toHaveLength(0);
  dispose();
});

it('s660_r1_deputy8_action_reads_order_version_at_once', async () => {
  const { host, call, dispose } = mount();
  await vi.waitFor(() => expect(host.querySelector('[aria-label="Pin Alpha"]')).not.toBeNull());
  (host.querySelector('[aria-label="Pin Alpha"]') as HTMLElement).click();
  await vi.waitFor(() => expect(call.mock.calls.some(([name]) => name === 'api.order-version')).toBe(true), { timeout: 750 });
  dispose();
});
