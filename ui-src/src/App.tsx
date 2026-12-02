/** Picked markdown plans and the composed board, owned by design/TECHNICAL.md section 5. */
import { createSignal, For, Show, onMount, type JSX } from 'solid-js';
import { Subject } from './kit';

type Result<T> = { ok: T } | { err: string };
type Watane = { call: (name: string, args: unknown) => Promise<Result<unknown>>; on: (handler: (event: { type: string; function?: string; args?: { scale?: string } }) => void) => void };
declare global { interface Window { watane: Watane } }
const HOLDS_UP = 'holds up';
type Population = 'people' | 'agents' | 'both';
type Item = { subject: string; title: string; body: string; link: string; gone: boolean };
type Dimension = { id: string; name: string };
type Rating = { subject: string; score: number | null; quadrant: string | null };
type Ordered = { subject: string; title: string; 'score-milli': number; certainty: string; comparisons: number };
type Work = { subject: string; other: string | null; need: string; reason: string; priority: number; source: string };
type Tested = { subject: string; question: string; answer: number | null; 'holds-up': number | null };
export type Board = { id: string; source: string; space: string; scale: string; ranking: string; items: Item[]; dimensions: Dimension[]; ratings: Rating[]; order: Ordered[]; work: Work[]; 'rater-profile': string | null; 'comparer-profile': string | null; population: Population; 'import-pending': number; tested: Tested[]; 'test-issue': string | null; 'deliberation-roles': string[] };
const call = async <T,>(name: string, args: unknown): Promise<T> => {
  const result = await window.watane.call(`api.${name}`, args);
  if ('err' in result) throw new Error(result.err);
  return result.ok as T;
};
export const readMarkdown = async (file: File): Promise<string> => {
  if (file.size > 1_000_000) throw new Error('Markdown file exceeds the 1,000,000 byte call limit');
  return file.text();
};
/** Waits for an agent's answer: attitudes reports `session_incomplete` until the role's session is idle. */
export const ANSWER_WAIT = { first: 100, most: 2000, limit: 600_000 };
export const awaitAnswer = async <T,>(complete: () => Promise<T>): Promise<T> => {
  const start = Date.now();
  for (let delay = ANSWER_WAIT.first; ; delay = Math.min(delay * 2, ANSWER_WAIT.most)) {
    try { return await complete(); }
    catch (reason) { if (!String(reason).includes('session_incomplete') || Date.now() - start > ANSWER_WAIT.limit) throw reason; }
    await new Promise(resolve => setTimeout(resolve, delay));
  }
};
type Pending = { raters: { subject: string; dimension: string }[]; pairs: string[] };
/** Pending raters and pairs, kept per board so a reload can still complete them (their claims outlive the page). */
const loadPending = (id: string): Pending => {
  try { const kept = JSON.parse(localStorage.getItem(`triage-pending:${id}`) ?? '') as Pending; return { raters: kept.raters ?? [], pairs: kept.pairs ?? [] }; }
  catch { return { raters: [], pairs: [] }; }
};
const savePending = (id: string, pending: Pending) => {
  try { if (id) localStorage.setItem(`triage-pending:${id}`, JSON.stringify(pending)); } catch { /* the page still works for this visit */ }
};
export const checkSourceCallSize = (args: unknown): void => {
  if (new TextEncoder().encode(JSON.stringify(args)).length > 1_000_000) throw new Error('Markdown call exceeds the 1,000,000 byte call limit');
};
/** A link back to the source: a web address opens in a new tab; a file on the device shows its place as text. */
export function LinkBack(props: { link: string | undefined; children: JSX.Element }) {
  return <Show when={props.link && /^https?:\/\//.test(props.link) ? props.link : undefined} fallback={<span class="link-back">{props.children}<Show when={props.link}>{link => <small> {link()}</small>}</Show></span>}>{href => <a href={href()} target="_blank" rel="noopener noreferrer">{props.children}</a>}</Show>;
}
const rateable = (dimension: Dimension) => dimension.name !== HOLDS_UP;
export default function App() {
  const [board, setBoard] = createSignal<Board | null>(null);
  const [boardId, setBoardId] = createSignal(localStorage.getItem('triage-board') ?? '');
  const [space, setSpace] = createSignal('default');
  const [file, setFile] = createSignal<File | null>(null);
  const [sourceLabel, setSourceLabel] = createSignal('');
  const [population, setPopulation] = createSignal<Population>('both');
  const [rater, setRater] = createSignal('');
  const [comparer, setComparer] = createSignal('');
  const [dimensionName, setDimensionName] = createSignal('');
  const [error, setError] = createSignal('');
  const [busy, setBusy] = createSignal(false);
  const [importing, setImporting] = createSignal(false);
  const [imported, setImported] = createSignal(0);
  const [pending, setPending] = createSignal<Pending>(loadPending(boardId()));
  const pendingRaters = () => pending().raters;
  const pendingPairs = () => pending().pairs;
  const keep = (next: Pending) => { setPending(next); savePending(boardId(), next); };
  const addRater = (subject: string, dimension: string) => { if (!pendingRaters().some(item => item.subject === subject && item.dimension === dimension)) keep({ ...pending(), raters: [...pendingRaters(), { subject, dimension }] }); };
  const dropRater = (subject: string, dimension: string) => keep({ ...pending(), raters: pendingRaters().filter(item => item.subject !== subject || item.dimension !== dimension) });
  const addPair = (pair: string) => keep({ ...pending(), pairs: [...pendingPairs(), pair] });
  const siblingUrl = (host: string) => { const url = new URL(window.location.href); url.hostname = url.hostname.replace(/^[^.]+/, host); url.pathname = '/'; url.search = ''; url.hash = ''; return url.toString(); };
  const attitudesUrl = () => siblingUrl('attitudes');
  const deliberationUrl = () => siblingUrl('deliberation');
  const [proposer, setProposer] = createSignal(true);
  const [judge, setJudge] = createSignal(true);
  const roles = () => [...(proposer() ? ['proposer'] : []), ...(judge() ? ['judge'] : [])];
  const item$ = (subject: string) => board()?.items.find(entry => entry.subject === subject);
  const lens = () => ({ population: population() });
  const refresh = async (id = boardId()) => { if (id) { let next = await call<Board>('get', { board: id, lens: lens() }); if (next.population && next.population !== population()) { setPopulation(next.population); next = await call<Board>('get', { board: id, lens: lens() }); } setBoard(next); } };
  const run = async (action: () => Promise<void>) => { setBusy(true); try { await action(); setError(''); } catch (reason) { setError(String(reason)); } finally { setBusy(false); } };
  const finishImport = async (id = boardId(), registered = 0) => {
    setImporting(true); setImported(registered);
    try { while (!await call<boolean>('continue-import', { board: id })) setImported(imported() + 1); }
    finally { setImporting(false); }
  };
  const importFile = () => run(async () => {
    const picked = file(); if (!picked) throw new Error('Choose a markdown file');
    const markdown = await readMarkdown(picked);
    if (board()?.source === (sourceLabel() || picked.name)) {
      const args = { board: boardId(), markdown }; checkSourceCallSize(args); await call<null>('reload', args);
    } else {
      const args = { space: space(), source: sourceLabel() || picked.name, markdown, 'rater-profile': rater() || null, 'comparer-profile': comparer() || null, 'deliberation-roles': roles() }; checkSourceCallSize(args); const id = await call<string>('open-board', args);
      setBoardId(id); localStorage.setItem('triage-board', id); setPending(loadPending(id));
    }
    await finishImport(boardId(), 1); // open-board and reload register the first item themselves
    await refresh();
  });
  const rate = (subject: string, dimension: string, milli: number) => run(async () => { await call<string>('rate', { board: boardId(), subject, dimension, milli }); await refresh(); });
  const compare = (a: string, b: string, choice: string) => run(async () => { await call<string>('prefer', { board: boardId(), a, b, choice }); await refresh(); });
  const completePair = async (pair: string) => {
    try { await awaitAnswer(() => call<string>('complete-comparer', { board: boardId(), pair })); }
    catch (reason) { if (!String(reason).includes('claim_missing')) throw reason; } // the claim expired: nothing left to complete
    keep({ ...pending(), pairs: pendingPairs().filter(id => id !== pair) });
  };
  // Ranking holds one claim per role until it is completed: wait for each pair's answer before the next.
  const runPairs = () => run(async () => {
    for (const pair of pendingPairs()) await completePair(pair);
    for (let count = 0; count < 20; count++) {
      let pair: string;
      try { pair = await call<string>('run-comparer', { board: boardId(), lens: lens() }); }
      catch (reason) {
        if (/no_pair|already_claimed/.test(String(reason))) break;
        throw reason;
      }
      addPair(pair);
      await completePair(pair);
    }
    await refresh();
  });
  // Rating holds a rater's claim until it is completed: a refused run is a rater still pending.
  const runRater = async (subject: string, dimension: string) => {
    try { await call<string>('run-rater', { board: boardId(), subject, dimension }); }
    catch (reason) { if (!String(reason).includes('already_claimed')) throw reason; }
    addRater(subject, dimension);
  };
  const completeRaters = async (subject: string) => {
    for (const rater of pendingRaters().filter(item => item.subject === subject)) {
      try { await awaitAnswer(() => call<string>('complete-rater', { board: boardId(), subject: rater.subject, dimension: rater.dimension })); }
      catch (reason) { if (!String(reason).includes('claim_missing')) throw reason; }
      dropRater(rater.subject, rater.dimension);
    }
  };
  const copy = () => run(async () => {
    const text = await call<string>('copy-order', { board: boardId(), lens: lens() });
    await navigator.clipboard.writeText(text);
  });
  onMount(() => {
    window.watane.on(event => { if (!importing() && ((event.type === 'event' && event.function === 'board-changed') || event.type === 'changed')) void refresh().catch(reason => setError(String(reason))); });
    void run(async () => { if (boardId()) await finishImport(); await refresh(); });
  });
  const activeItems = () => board()?.items.filter(item => !item.gone) ?? [];
  const item = (subject: string) => board()?.items.find(entry => entry.subject === subject);
  const rating = (subject: string) => board()?.ratings.find(entry => entry.subject === subject);
  return <main class="shell">
    <header><p class="eyebrow">Collective capabilities / triage</p><h1>Triage a plan</h1><p>Bring work in from a markdown file, then rate and rank it together.</p></header>
    <section class="panel" aria-label="Source"><h2>Source</h2><p class="hint">Approve triage, rating and ranking access in <a href={attitudesUrl()}>Attitudes</a> when prompted.</p><label>Space <input value={space()} onInput={event => setSpace(event.currentTarget.value)} /></label><label>Markdown file <input type="file" accept=".md,text/markdown,text/plain" onChange={event => { const picked = event.currentTarget.files?.[0] ?? null; setFile(picked); if (picked && !sourceLabel()) setSourceLabel(picked.name); }} /></label><label>Source label <input value={sourceLabel()} onInput={event => setSourceLabel(event.currentTarget.value)} placeholder="factory/PLAN.md" /></label><p class="hint">Give the file's web address as the label to make each item link back to it.</p><label><input type="checkbox" checked={proposer()} onChange={event => setProposer(event.currentTarget.checked)} /> Proposer explores</label><label><input type="checkbox" checked={judge()} onChange={event => setJudge(event.currentTarget.checked)} /> Judge (Jev) weighs</label><label>Rater profile (optional) <input value={rater()} onInput={event => setRater(event.currentTarget.value)} /></label><label>Comparer profile (optional) <input value={comparer()} onInput={event => setComparer(event.currentTarget.value)} /></label><button disabled={busy() || importing()} onClick={importFile}>{board() ? 'Open or reload file' : 'Create board'}</button><Show when={importing()}><p role="status" class="hint">Importing… {imported()} {imported() === 1 ? 'item' : 'items'} registered so far.</p></Show><Show when={board()}>{current => <p>Board from <strong>{current().source}</strong>. The source file stays on your device.</p>}</Show></section>
    <Show when={error()}>{message => <p role="alert" class="error"><Show when={message().includes('not_granted')} fallback={message()}>Access not granted yet. Approve triage, rating and ranking in <a href={attitudesUrl()}>Attitudes</a>, then try again.</Show></p>}</Show>
    <Show when={board()}>{current => <>
      <nav class="toolbar"><label>Lens <select value={population()} onChange={event => { setPopulation(event.currentTarget.value as Population); void run(async () => { await call<null>('set-lens', { board: boardId(), lens: lens() }); await refresh(); }); }}><option value="both">People and agents</option><option value="people">People only</option><option value="agents">Agents only</option></select></label><button disabled={busy()} onClick={copy}>Copy linked order</button></nav>
      <section class="grid"><div class="panel"><h2>Order</h2><p class="hint">Rating scores become draft priors. Confirm them in Attitudes to affect the order.</p><ol class="order"><For each={current().order}>{row => <li><LinkBack link={item(row.subject)?.link}><Subject id={row.subject} title={row.title} /></LinkBack><span class="tag">{row.certainty}</span><small>{row.comparisons} comparisons</small></li>}</For></ol><Show when={current()['comparer-profile']}><button disabled={busy()} onClick={() => run(async () => { const pair = await call<string>('run-comparer', { board: boardId(), lens: lens() }); addPair(pair); await refresh(); })}>Run comparer</button><button disabled={busy()} onClick={runPairs}>Run up to 20 pairs</button><For each={pendingPairs()}>{pair => <button disabled={busy()} onClick={() => run(async () => { await completePair(pair); await refresh(); })}>Complete comparer: {pair}</button>}</For></Show><Show when={current().order.length > 1}><div class="compare"><h3>Compare the first two</h3><button disabled={busy()} onClick={() => compare(current().order[0].subject, current().order[1].subject, 'a')}>Prefer first</button><button disabled={busy()} onClick={() => compare(current().order[0].subject, current().order[1].subject, 'b')}>Prefer second</button><button disabled={busy()} onClick={() => compare(current().order[0].subject, current().order[1].subject, 'equal')}>Equal</button></div></Show></div>
      <div class="panel"><h2>Rating</h2><label>Add dimension <input value={dimensionName()} onInput={event => setDimensionName(event.currentTarget.value)} /></label><button disabled={busy() || !dimensionName().trim()} onClick={() => run(async () => { await call<string>('add-dimension', { board: boardId(), name: dimensionName(), direction: 'value', weight: 1000 }); setDimensionName(''); await refresh(); })}>Add</button><Show when={current()['rater-profile']}><button disabled={busy()} onClick={() => run(async () => { for (const entry of activeItems()) for (const dimension of current().dimensions.filter(rateable)) await runRater(entry.subject, dimension.id); await refresh(); })}>Run raters for all items</button></Show><div class="items"><For each={activeItems()}>{entry => <article id={`item-${entry.subject}`}><LinkBack link={entry.link}><Subject id={entry.subject} title={entry.title} /></LinkBack><p>{entry.body}</p><p><strong>{rating(entry.subject)?.quadrant ?? 'Unrated'}</strong> · Score {rating(entry.subject)?.score?.toFixed(2) ?? '—'}</p><For each={current().dimensions.filter(rateable)}>{dimension => <label>{dimension.name} <select aria-label={`${entry.title}: ${dimension.name}`} onChange={event => { if (event.currentTarget.value) void rate(entry.subject, dimension.id, Number(event.currentTarget.value)); }}><option value="">Rate…</option><For each={[1,2,3,4,5,6,7,8,9]}>{value => <option value={value * 1000}>{value}</option>}</For></select></label>}</For><Show when={current()['rater-profile']}><button disabled={busy()} onClick={() => run(async () => { for (const dimension of current().dimensions.filter(rateable)) await runRater(entry.subject, dimension.id); await refresh(); })}>Run rater</button><Show when={pendingRaters().some(item => item.subject === entry.subject)}><button disabled={busy()} onClick={() => run(async () => { await completeRaters(entry.subject); await refresh(); })}>Complete rater</button></Show></Show></article>}</For></div><Show when={current().items.some(entry => entry.gone)}><h3>Gone from source</h3><ul><For each={current().items.filter(entry => entry.gone)}>{entry => <li>{entry.title}</li>}</For></ul></Show></div></section>
      <section class="panel" aria-label="Top, tested"><h2>Top, tested</h2><Show when={current()['test-issue']}>{issue => <p role="alert" class="error"><Show when={issue().includes('not_granted')} fallback={issue()}>Approve deliberation's access to triage items in <a href={attitudesUrl()}>Attitudes</a></Show></p>}</Show><ul class="tested"><For each={current().tested}>{row => <li><strong>{item$(row.subject)?.title ?? row.subject}</strong> <span>{row.answer === null ? 'no answer yet' : `answer ${(row.answer / 1000).toFixed(2)}`}</span><Show when={row['holds-up'] !== null}><span> holds up draft {((row['holds-up'] as number) / 1000).toFixed(1)}</span></Show> <small>{row.question}</small> <a href={deliberationUrl()}>Open in Deliberation</a></li>}</For></ul><p class="hint">The "holds up" draft counts once confirmed in Attitudes.</p><button disabled={busy()} onClick={() => run(async () => { try { await call<null>('test-top', { board: boardId() }); } finally { await refresh(); } })}>Test the top again</button></section>
      <section class="panel" aria-label="Worklist"><h2>Worklist</h2><ol class="work"><For each={current().work}>{work => <li><button onClick={() => document.getElementById(`item-${work.subject}`)?.scrollIntoView()}>{work.need}: {item(work.subject)?.title ?? work.subject}<Show when={work.other}>{other => <> ↔ {item(other())?.title ?? other()}</>}</Show></button><p>{work.reason}</p><small>{work.source} · priority {(work.priority / 1000).toFixed(2)}</small><Show when={work.source === 'deliberation'}><p><strong>crux</strong></p><a href={deliberationUrl()}>Open in Deliberation</a></Show><Show when={work.source === 'deliberation' ? null : work.other}>{other => <div class="compare"><button disabled={busy()} onClick={() => compare(work.subject, other(), 'a')}>Prefer {item(work.subject)?.title ?? work.subject}</button><button disabled={busy()} onClick={() => compare(work.subject, other(), 'b')}>Prefer {item(other())?.title ?? other()}</button><button disabled={busy()} onClick={() => compare(work.subject, other(), 'equal')}>Equal</button></div>}</Show></li>}</For></ol></section>
      <p class="hint">Your ratings and comparisons are drafts until confirmed in <a href={attitudesUrl()}>Attitudes</a>. Enable chosen roles there before running them.</p>
    </>}</Show>
  </main>;
}
