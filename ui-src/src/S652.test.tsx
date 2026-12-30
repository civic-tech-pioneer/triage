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

function mount() {
  localStorage.setItem('triage-board', 'b');
  let changed: (event: { type: string; function?: string }) => void = () => {};
  const call = vi.fn(async (name: string) => {
    if (name === 'api.list-boards') return { ok: [{ id: 'b', space: 's', source: 'plan.md' }] };
    if (name === 'api.continue-import') return { ok: true };
    if (name === 'api.get') return { ok: structuredClone(sample) };
    if (name === 'api.pin' || name === 'api.rate') { changed({ type: 'event', function: 'board-changed' }); changed({ type: 'changed' }); return { ok: null }; }
    if (name === 'api.inspect-ratings') return { ok: [{ subject: 'a', dimension: 'importance', author: 'Triage', voice: 'agent:other-publisher/rating/for:publisher/triage', basis: 'assessment', state: 'stated', value: 5000, source: 'deliberation answer@1 q:1' }] };
    return { ok: null };
  });
  window.watane = { call, on: handler => { changed = handler; } } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  return { host, call, changed: () => changed({ type: 'event', function: 'board-changed' }), dispose: render(() => <App />, host) };
}

it('s652_ac1_f_top_4_published_voice_is_labelled_as_triage', async () => {
  const { host, dispose } = mount();
  await vi.waitFor(() => expect(host.querySelector('[aria-label="Move Beta up"]')).not.toBeNull());
  (host.querySelector('.rating-detail-toggle') as HTMLElement).click();
  await vi.waitFor(() => expect(host.querySelector('.row-detail a')?.textContent).toBe('from triage: deliberation'));
  dispose();
});

it('s652_ac2_f_agt_2_action_note_survives_change_events_after_the_reply', async () => {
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

it('s652_ac3_f_agt_2_numeric_score_choice_survives_multiple_refreshes', async () => {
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
