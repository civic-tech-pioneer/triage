/** F-TOP-4 page routes for carried values, owned by design/TECHNICAL.md sections 2 and 5. */
/** @vitest-environment-options {"url": "http://triage.home.test:8080/b?x=1#h"} */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const item = { subject: 'item:1', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false };
const board: Board = { id: 'board:1', source: 'plan.md', space: 's', scale: 'scale:1', ranking: 'rank:1', items: [item], dimensions: [], ratings: [], order: [], work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [{ subject: item.subject, question: 'q:1', answer: 400, 'holds-up': 4200, 'judge-waiting': false }], 'test-issue': null, 'deliberation-roles': [] };
afterEach(() => { localStorage.clear(); document.body.innerHTML = ''; });

// F-TOP-4 (part): checks the question deep link and directs confirmation to Attitudes.
it('ac1_answer_origin_and_confirmation_f_top_4', async () => {
  localStorage.setItem('triage-board', board.id);
  window.watane = { call: vi.fn(async name => ({ ok: name === 'api.continue-import' ? true : board })), on: vi.fn() } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('.tested li')).not.toBeNull());
  const panel = host.querySelector('section[aria-label="Top, tested"]')!;
  expect(panel.querySelector('li')?.textContent).toContain('holds up draft 4.2');
  expect(panel.querySelector('li')?.textContent).not.toContain('Waiting for Jev');
  const origin = panel.querySelector<HTMLAnchorElement>('li a');
  expect(origin?.href).toBe('http://deliberation.home.test:8080/?space=s&question=q%3A1');
  expect(origin?.textContent).toBe('Open in Deliberation');
  expect(panel.textContent).toContain('counts once confirmed in Attitudes');
  dispose();
});

// F-TOP-4 (part): checks the unplaced-order hint routes draft priors to Attitudes and their source scores to Rating; ranking provider confirmation is outside the page.
it('ac2_prior_draft_confirmation_route_f_top_4', async () => {
  localStorage.setItem('triage-board', board.id);
  window.watane = { call: vi.fn(async name => ({ ok: name === 'api.continue-import' ? true : board })), on: vi.fn() } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('.unplaced')).not.toBeNull());
  const panel = host.querySelector('.grid .panel')!;
  expect(panel.textContent).toContain('confirm its draft prior in Attitudes');
  const hint = panel.querySelector('.hint')!;
  expect(Array.from(hint.querySelectorAll('a')).map(a => [a.textContent, a.href])).toEqual([
    ['Attitudes', 'http://attitudes.home.test:8080/'],
    ['Open Rating', 'http://rating.home.test:8080/'],
  ]);
  dispose();
});
