/** Picked markdown plans and the composed board, owned by design/TECHNICAL.md section 5. */
import { createMemo, createSignal, For, Show, onCleanup, onMount, type JSX } from 'solid-js';
import { createStore, reconcile } from 'solid-js/store';
import { AuthorVoice, LensSwitch } from './kit';
import { makeRefreshQueue } from './refreshQueue';

type Result<T> = { ok: T } | { err: string };
type Watane = { call: (name: string, args: unknown) => Promise<Result<unknown>>; on: (handler: (event: { type: string; function?: string; args?: { scale?: string } }) => void) => void };
declare global { interface Window { watane: Watane } }
const HOLDS_UP = 'holds up';
const formatPart = (value: number): string => Number(value.toFixed(1)).toString();
const formatScore = (score: number | null | undefined): string => score == null ? '—' : score.toFixed(1);
type Population = 'people' | 'agents' | 'both' | 'people-first';
type Basis = 'opinion' | 'assessment' | 'both';
type ItemStatus = { value: string; by: string; at: number };
type Blocker = { blocker: string; blocked: string; by: string; at: number };
type Item = { status?: ItemStatus | null; 'set-back'?: ItemStatus | null; subject: string; title: string; body: string; link: string; gone: boolean; proposed?: boolean; 'made-on-board'?: boolean };
type Dimension = { id: string; name: string };
type Rating = { subject: string; 'own-value'?: number | null; 'unlocked-value'?: number | null; score: number | null; quadrant: string | null; cost?: number | null; missing?: string[] };
type RatingDetail = { subject: string; dimension: string; author: string; voice: string; basis: string; state: string; value: number | null; source: string };
type Ordered = { subject: string; title: string; 'score-milli': number; certainty: string; comparisons: number };
type Work = { subject: string; other: string | null; need: string; reason: string; priority: number; source: string };
type BoardRef = { id: string; space: string; source: string };
type Tested = { subject: string; question: string; answer: number | null; 'holds-up': number | null; 'judge-waiting': boolean };
type Proposal = { subject: string; title: string; body: string; status: string };
type Carried = { subject: string; kind: string; source: string };
export type Board = { id: string; source: string; space: string; scale: string; ranking: string; items: Item[]; blockers?: Blocker[]; proposals?: Proposal[]; dimensions: Dimension[]; ratings: Rating[]; order: Ordered[]; work: Work[]; 'rater-profile': string | null; 'comparer-profile': string | null; population: Population; basis?: Basis; 'import-pending': number; tested: Tested[]; 'test-issue': string | null; 'deliberation-roles': string[]; carried?: Carried[]; 'legacy-confirmed'?: number; 'legacy-holds'?: number; 'legacy-pending'?: boolean; 'legacy-updating'?: boolean; 'legacy-issue'?: string | null; 'triage-voice'?: string; 'agent-set-omitted'?: number; 'order-version'?: string };
const call = async <T,>(name: string, args: unknown): Promise<T> => {
  const result = await window.watane.call(`api.${name}`, args);
  if ('err' in result) throw new Error(result.err);
  return result.ok as T;
};
const failureCode = (reason: unknown): string => reason instanceof Error ? reason.message : String(reason);
const hostCode = (reason: unknown): string | undefined => reason instanceof Error && 'code' in reason && typeof reason.code === 'string' ? reason.code : undefined;
const isConflict = (reason: unknown): boolean => failureCode(reason) === 'conflict' || hostCode(reason) === 'conflict';
export const readMarkdown = async (file: File): Promise<string> => {
  if (file.size > 1_000_000) throw new Error('Markdown file exceeds the 1,000,000 byte call limit');
  return file.text();
};
type OpenArgs = { space: string; source: string; markdown: string; 'rater-profile': string | null; 'comparer-profile': string | null; 'deliberation-roles': string[] };
/** A Create board that waits for approvals, kept so a page reload can still make it (#71); false when the browser refuses. */
const PENDING_OPEN = 'triage-pending-open';
const keepOpen = (args: OpenArgs | null): boolean => {
  try { if (args) localStorage.setItem(PENDING_OPEN, JSON.stringify(args)); else localStorage.removeItem(PENDING_OPEN); return true; }
  catch { return false; }
};
const keptOpen = (): OpenArgs | null => {
  try { const kept = JSON.parse(localStorage.getItem(PENDING_OPEN) ?? 'null') as OpenArgs | null; return kept && typeof kept.space === 'string' && typeof kept.markdown === 'string' ? kept : null; }
  catch { return null; }
};
export const checkSourceCallSize = (args: unknown): void => {
  if (new TextEncoder().encode(JSON.stringify(args)).length > 1_000_000) throw new Error('Markdown call exceeds the 1,000,000 byte call limit');
};
/** A link back to the source: a web address opens in a new tab; a file on the device shows its place as text. */
export function LinkBack(props: { link: string | undefined; children: JSX.Element }) {
  return <Show when={props.link && /^https?:\/\//.test(props.link) ? props.link : undefined} fallback={<span class="link-back">{props.children}<Show when={props.link}>{link => <small> {link()}</small>}</Show></span>}>{href => <a href={href()} target="_blank" rel="noopener noreferrer">{props.children}</a>}</Show>;
}
/** An item's title as a person reads it: the subject id stays out of sight (#17). */
function Title(props: { text: string }) { return <span class="kit-subject"><strong>{props.text}</strong></span>; }
const CLIPBOARD_REFUSED = 'The browser did not let the page copy the order. Allow clipboard access for this page, then try again.';
const rateable = (dimension: Dimension) => dimension.name !== HOLDS_UP;
const missingScore = (row: Rating | undefined): string => (row?.missing ?? []).map(side => side === 'cost' ? 'effort' : side).join(' and ');
export const isTriageRatingVoice = (voice: string, own: string | undefined): boolean =>
  !!own && /^agent:[^/:]+\/triage$/.test(own) && /^agent:[^/:]+\/rating(?:\/[^/:]+)*\/for:[^/:]+\/triage$/.test(voice) && voice.endsWith(`/for:${own.slice('agent:'.length)}`);
export const isCarriedAnswerSource = (rowSource: string, question: string, own: string | undefined): boolean =>
  !!own && /^agent:[^/:]+\/triage$/.test(own) && rowSource === `caller:${own.slice('agent:'.length)}; deliberation answer@1 ${question}`;
export default function App() {
  const [board, setBoard] = createSignal<Board | null>(null);
  const [stableOrder, setStableOrder] = createStore<Ordered[]>([]);
  const [stableUnplaced, setStableUnplaced] = createStore<Item[]>([]);
  const [boardId, setBoardId] = createSignal(localStorage.getItem('triage-board') ?? '');
  const [boards, setBoards] = createSignal<BoardRef[]>([]);
  const [space, setSpace] = createSignal('default');
  const [file, setFile] = createSignal<File | null>(null);
  const [sourceLabel, setSourceLabel] = createSignal('');
  const [population, setPopulation] = createSignal<Population>('both');
  const [basis, setBasis] = createSignal<Basis>('both');
  const [rater, setRater] = createSignal('');
  const [comparer, setComparer] = createSignal('');
  const [dimensionName, setDimensionName] = createSignal('');
  const [scoreChoice, setScoreChoice] = createSignal<Record<string, string>>({});
  const [proposalProfile, setProposalProfile] = createSignal('');
  const [proposalPrompt, setProposalPrompt] = createSignal('');
  const [proposalKey, setProposalKey] = createSignal('');
  const [newTitle, setNewTitle] = createSignal('');
  const [newBody, setNewBody] = createSignal('');
  const [newLink, setNewLink] = createSignal('');
  const [addError, setAddError] = createSignal('');
  const [addSuccess, setAddSuccess] = createSignal('');
  let pendingAdd: { board: string; title: string; body: string; link: string } | null = null;
  const [compareA, setCompareA] = createSignal('');
  const [compareB, setCompareB] = createSignal('');
  const [openDetail, setOpenDetail] = createSignal('');
  const [openBlocker, setOpenBlocker] = createSignal('');
  const [pickedBlocker, setPickedBlocker] = createSignal<Record<string, string>>({});
  const [blockerNotice, setBlockerNotice] = createSignal<{ subject: string; text: string; error: boolean } | null>(null);
  const [detailRows, setDetailRows] = createSignal<RatingDetail[]>([]);
  const [detailLoading, setDetailLoading] = createSignal(false);
  const [movement, setMovement] = createSignal<Record<string, number>>({});
  let previousOrder: string[] = [];
  let movementTimer: ReturnType<typeof setTimeout> | undefined;
  let detailRequest = 0;
  const [error, setError] = createSignal('');
  const [retryRead, setRetryRead] = createSignal(false);
  const [busy, setBusy] = createSignal(false);
  const [importing, setImporting] = createSignal(false);
  const [grantWait, setGrantWait] = createSignal<string | null>(keptOpen()?.space ?? null);
  const [openKept, setOpenKept] = createSignal(true); // false: the browser refused to keep the pending Create board
  let pendingOpen: OpenArgs | null = keptOpen();
  let fileInput: HTMLInputElement | undefined;
  const [progress, setProgress] = createSignal('');
  const [orderNotice, setOrderNotice] = createSignal<{ subject: string; text: string } | null>(null);
  const [ratingNotice, setRatingNotice] = createSignal<{ subject: string; text: string } | null>(null);
  const [legacyNotice, setLegacyNotice] = createSignal('');
  const legacyUpdating = createMemo(() => !!board()?.['legacy-updating']);
  const legacyNoteCount = () => Number(legacyUpdating()) + Number(!!board()?.['legacy-confirmed']) + Number(!!board()?.['legacy-holds']) + Number(!!board()?.['legacy-pending']);
  const showActionNotice = (kind: 'order' | 'rating', subject: string, message: string) => {
    (kind === 'order' ? setOrderNotice : setRatingNotice)({ subject, text: message });
    requestAnimationFrame(() => document.getElementById(`${kind}-draft-${subject}`)?.scrollIntoView?.({ block: 'nearest' }));
  };
  let shownBoard = '';
  let focusVersion = 0;
  let ownStatusPending = '';
  const countFocus = () => { focusVersion++; };
  document.addEventListener('focusin', countFocus, true);
  document.addEventListener('pointerdown', countFocus, true);
  let lensInFlight = false;
  let errorOrigin: 'action' | 'refresh' | null = null;
  const failedTestTop = { current: false as false | 'err' | 'host' };
  let eventRefreshTimer: ReturnType<typeof setTimeout> | undefined;
  let versionPoll: ReturnType<typeof setInterval> | undefined;
  let lastOrderVersion = '';
  let versionReadRunning = false;
  let returned = false;
  let disposed = false;
  const siblingUrl = (host: string) => { const url = new URL(window.location.href); url.hostname = url.hostname.replace(/^[^.]+/, host); url.pathname = '/'; url.search = ''; url.hash = ''; return url.toString(); };
  const attitudesUrl = () => siblingUrl('attitudes');
  const attitudesSpaceUrl = () => { const url = new URL(attitudesUrl()); url.searchParams.set('space', space()); return url.toString(); };
  const attitudesDraftsUrl = () => { const url = new URL(attitudesUrl()); url.searchParams.set('space', board()?.space ?? space()); url.hash = 'drafts'; return url.toString(); };
  const ratingUrl = () => siblingUrl('rating');
  const carriedUrl = (value: Carried) => value.kind === 'deliberation' ? deliberationQuestionUrl(value.source) : ratingUrl();
  const carriedFor = (subject: string) => board()?.carried?.filter(value => value.subject === subject) ?? [];
  const actionRefusal = (reason: unknown, provider: 'Ranking' | 'Rating') => failureCode(reason) === 'self_state_not_granted' ? `${provider} can't state as you yet. Allow it on Attitudes, then try again.` : null;
  const legacyBlocker = () => { const issue = board()?.['legacy-issue']; if (!issue) return null; const [provider, code] = issue.split(': ', 2); return { provider, permission: ['not_granted', 'self_state_not_granted', 'creator_only'].some(value => code?.includes(value)) }; };
  const deliberationUrl = () => siblingUrl('deliberation');
  const deliberationQuestionUrl = (question: string) => { const url = new URL(deliberationUrl()); url.searchParams.set('space', board()?.space ?? space()); url.searchParams.set('question', question); return url.toString(); };
  const [proposer, setProposer] = createSignal(true);
  const [judge, setJudge] = createSignal(true);
  const roles = () => [...(proposer() ? ['proposer'] : []), ...(judge() ? ['judge'] : [])];
  const shownTarget = () => board()?.space === space() && board()?.source === sourceLabel();
  const item$ = (subject: string) => board()?.items.find(entry => entry.subject === subject);
  const lens = () => ({ population: population(), basis: basis() });
  const captureFocus = () => {
    const active = document.activeElement as HTMLElement | null;
    const row = active?.closest<HTMLElement>('.order li[data-subject]');
    const rows = Array.from(document.querySelectorAll<HTMLElement>('.order li[data-subject]'));
    const index = rows.findIndex(item => item === row);
    const pill = active?.closest<HTMLElement>('[data-remove-blocker]');
    const pills = row ? Array.from(row.querySelectorAll<HTMLElement>('[data-remove-blocker]')) : [];
    return {
      version: focusVersion,
      subject: row?.dataset.subject,
      neighbour: index < 0 ? undefined : rows[index + 1]?.dataset.subject ?? rows[index - 1]?.dataset.subject,
      field: active?.dataset.persistFocus,
      status: active?.dataset.statusSubject === row?.dataset.subject,
      pill: pill?.dataset.removeBlocker,
      pillIndex: pill ? pills.indexOf(pill) : -1,
      summary: active?.matches('.blocker-toggle'),
      blockerSelect: active?.matches('[data-blocker-subject]'),
      add: active?.matches('.blocker-add'),
      ratings: active?.matches('.rating-detail-toggle'),
      label: active?.getAttribute('aria-label'),
    };
  };
  const focusAfterRefresh = (focus: ReturnType<typeof captureFocus>, ownAction?: 'status' | 'blocker') => {
    const restore = () => {
      const active = document.activeElement as HTMLElement;
      if (focus.version !== focusVersion || (active !== document.body && !(ownAction === 'blocker' && focus.add && active.matches('.blocker-add')))) return;
      if (focus.field) { document.querySelector<HTMLElement>(`[data-persist-focus="${focus.field}"]`)?.focus(); return; }
      if (!focus.subject) return;
      const rows = Array.from(document.querySelectorAll<HTMLElement>('.order li[data-subject]'));
      const current = rows.find(row => row.dataset.subject === focus.subject);
      if (current) {
        if (focus.pill) {
          const pills = Array.from(current.querySelectorAll<HTMLElement>('[data-remove-blocker]'));
          const same = pills.find(node => node.dataset.removeBlocker === focus.pill);
          const select = current.querySelector<HTMLSelectElement>('[data-blocker-subject]');
          if (same) same.focus();
          else ((ownAction === 'blocker' ? pills[focus.pillIndex] : undefined) ?? (select?.value ? current.querySelector<HTMLElement>('.blocker-toggle') : select))?.focus();
        } else if (focus.status) current.querySelector<HTMLElement>('[data-status-subject]')?.focus();
        else if (focus.summary) current.querySelector<HTMLElement>('.blocker-toggle')?.focus();
        else if (focus.add || focus.blockerSelect) current.querySelector<HTMLElement>('[data-blocker-subject]')?.focus();
        else if (focus.ratings) current.querySelector<HTMLElement>('.rating-detail-toggle')?.focus();
        else if (focus.label) Array.from(current.querySelectorAll<HTMLElement>('[aria-label]')).find(node => node.getAttribute('aria-label') === focus.label)?.focus();
        return;
      }
      const next = rows.find(row => row.dataset.subject === focus.neighbour);
      if (next) { if (ownAction === 'status') next.querySelector<HTMLElement>('[data-status-subject]')?.focus(); else { next.tabIndex = -1; next.focus(); } }
      else document.querySelector<HTMLElement>('.done-items summary')?.focus();
    };
    if (ownAction === 'blocker') queueMicrotask(restore);
    else setTimeout(restore, 0);
  };
  const readAndShow = async (id: string) => { if (id) { const requestedPopulation = population(); let next = await call<Board>('get', { board: id, lens: lens() }); if (boardId() !== id) return; if (!lensInFlight && requestedPopulation === population() && next.population && next.population !== population()) { setPopulation(next.population); next = await call<Board>('get', { board: id, lens: lens() }); if (boardId() !== id) return; } if (!lensInFlight && next.basis && next.basis !== basis()) { setBasis(next.basis); next = await call<Board>('get', { board: id, lens: lens() }); if (boardId() !== id) return; } if (next.id !== shownBoard) { shownBoard = next.id; setSpace(next.space); setSourceLabel(next.source); } if (next.id !== board()?.id || shownTarget()) { setProposer(next['deliberation-roles'].includes('proposer')); setJudge(next['deliberation-roles'].includes('judge')); } const focus = captureFocus(); const oldPositions = new Map(Array.from(document.querySelectorAll<HTMLElement>('.order li[data-subject]')).map(element => [element.dataset.subject ?? '', element.getBoundingClientRect().top])); const order = next.order.map(row => row.subject); if ((focus.subject && focus.subject !== ownStatusPending) || focus.field) focusAfterRefresh(focus); const movedSubjects = new Set<string>(); if (previousOrder.length) { const moved: Record<string, number> = {}; order.forEach((subject, index) => { const before = previousOrder.indexOf(subject); if (before >= 0 && before !== index) { moved[subject] = before - index; movedSubjects.add(subject); } }); if (Object.keys(moved).length) { setMovement(moved); clearTimeout(movementTimer); movementTimer = setTimeout(() => setMovement({}), 1500); } } previousOrder = order; const placed = new Set(order); setStableOrder(reconcile(next.order, { key: 'subject' })); setStableUnplaced(reconcile(next.items.filter(item => !item.gone && item.status?.value !== 'done' && !placed.has(item.subject)), { key: 'subject' })); setBoard(next); if (next['order-version']) lastOrderVersion = next['order-version']; if (openDetail()) { const subject = openDetail(); if (next.items.some(item => item.subject === subject && !item.gone)) void loadDetail(subject); else { setOpenDetail(''); setDetailRows([]); setDetailLoading(false); detailRequest++; } } queueMicrotask(() => { if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return; for (const element of Array.from(document.querySelectorAll<HTMLElement>('.order li[data-subject]'))) { const subject = element.dataset.subject ?? ''; if (!movedSubjects.has(subject)) continue; const before = oldPositions.get(subject); if (before === undefined) continue; const delta = before - element.getBoundingClientRect().top; if (delta && element.animate) element.animate([{ transform: `translateY(${delta}px)` }, { transform: 'translateY(0)' }], { duration: 1500, easing: 'ease-out' }); } }); } };
  // Host 0.2.0 rejects overlapping reads when a provider updates its index during a read.
  const refreshQueue = makeRefreshQueue(readAndShow);
  const refresh = (id = boardId()): Promise<void> => refreshQueue.refresh(id).then(() => {
    if (pendingAdd && pendingAdd.board === id) {
      const { title, body, link } = pendingAdd;
      if (board()?.id === id && board()?.items.some(item => item['made-on-board'] && !item.gone && item.title === title && item.body === body && item.link === link)) {
        pendingAdd = null;
        setAddError('');
        setAddSuccess(`Added “${title}”.`);
        if (newTitle().trim() === title && newBody() === body && newLink().trim() === link) {
          setNewTitle(''); setNewBody(''); setNewLink('');
        }
      }
    } else if (!pendingAdd) setAddError('');
  });
  const errorMessage = (reason: unknown, fromTestTop = false, isBatch = false) => { const code = failureCode(reason); return isConflict(reason) ? 'The board is busy. Try again in a moment.' : code === 'session-limit' ? `Board ${board()?.source ?? boardId()} is blocked by the live-session limit. Start this ${isBatch ? 'batch' : 'turn'} again later.` : code === 'refused' ? 'The role turn was refused. Enable the role and check its profile in Attitudes, then try again.' : code.startsWith('ranking_role_voice_unavailable:') ? 'Ranking is too old for this board. Update Ranking, then try the comparer again.' : code.includes('Import is incomplete') ? 'Import is incomplete. Reload this page to continue it.' : code.includes(CLIPBOARD_REFUSED) ? CLIPBOARD_REFUSED : (fromTestTop && ((reason instanceof Error && 'code' in reason && reason.code === 'trap') || code.includes('provider deliberation is disabled or unavailable') || code.includes('deliberation_unavailable'))) ? 'Deliberation is unavailable right now. Try testing the top again later.' : code.includes('role_conflict') ? 'This role or rating scale is already set up differently in this home, possibly in another space. For a new board, use the profile Attitudes lists for that role in Rater profile, or leave it empty. For a new dimension, give it another name.' : code.includes('too many page calls') ? 'The board is busy. Wait a moment, then try again.' : String(reason); };
  const proposalError = (reason: unknown) => {
    const code = failureCode(reason);
    if (code === 'invalid_proposal_answer' || code === 'invalid_proposal_count' || code === 'invalid_proposal_entry' || code === 'proposal_answer_too_large') return 'The agent answer was not a valid proposal list. Ask again, perhaps with a narrower request.';
    if (code === 'invalid_proposal_request') return 'Enter a proposer profile and a request of at most 8,192 bytes.';
    if (code === 'not_granted') return 'Approve triage proposals in Attitudes, then ask again.';
    if (code.startsWith('role_turn:not-allowed:')) return 'This proposer profile is not allowed. Check its role in Attitudes, then try again.';
    if (code.startsWith('role_turn:refused:')) return 'The proposal turn was refused. Enable the proposer role in Attitudes, then try again.';
    if (code.startsWith('role_turn:unavailable:')) return 'The proposal service is unavailable. Ask again later.';
    if (code.startsWith('role_turn:failed:')) return 'The proposal turn failed. Ask again.';
    if (code.startsWith('role_turn:unreadable:')) return 'The proposal answer could not be read. Ask again.';
    return errorMessage(reason);
  };
  const mayReuseProposalTurn = (code: string) => code === 'not_granted' || code === 'conflict';
  const checkVersion = async () => {
    const id = boardId();
    if (!id || versionReadRunning || document.hidden) return;
    versionReadRunning = true;
    try {
      const mark = await call<string>('order-version', { board: id });
      if (id !== boardId()) return;
      if (lastOrderVersion && mark !== lastOrderVersion) scheduleEventRefresh();
      lastOrderVersion = mark;
    } catch { /* the next read retries */ }
    finally { versionReadRunning = false; }
  };
  const run = async (action: () => Promise<void>, source: 'test-top' | 'other' = 'other', isBatch = false) => { setOrderNotice(null); setRatingNotice(null); setBusy(true); if (source === 'test-top') failedTestTop.current = false; try { await action(); errorOrigin = null; failedTestTop.current = false; setError(''); setRetryRead(false); } catch (reason) { errorOrigin = 'action'; if (source !== 'test-top') failedTestTop.current = false; if (!isBatch) setProgress(''); setRetryRead(isConflict(reason) && !!boardId()); setError(errorMessage(reason, source === 'test-top', isBatch)); } finally { setBusy(false); await checkVersion(); } };
  const importBatches = async (id: string, active: () => boolean): Promise<boolean> => {
    for (let attempts = 0; attempts < 1024; attempts++) {
      if (!active()) return false;
      try {
        const complete = await call<boolean>('continue-import', { board: id });
        if (!active()) return false;
        if (complete === true) return true;
      } catch (reason) {
        if (!active()) return false;
        if (!isConflict(reason)) throw reason;
        // A failed state commit drops its transaction; retry from the latest board state once.
        const complete = await call<boolean>('continue-import', { board: id });
        if (!active()) return false;
        if (complete === true) return true;
      }
    }
    throw new Error('Import is incomplete. Reload this page to continue it.');
  };
  const finishImport = async (id = boardId()) => {
    setImporting(true);
    try { await importBatches(id, () => true); }
    finally { setImporting(false); }
  };
  const openRequested = async (args: OpenArgs, retry = false) => {
    let id: string;
    try { id = await call<string>('open-board', args); setGrantWait(null); pendingOpen = null; keepOpen(null); }
    catch (reason) { if (String(reason).includes('not_granted')) { pendingOpen = args; setGrantWait(args.space); setOpenKept(keepOpen(args)); } else { pendingOpen = null; keepOpen(null); } throw reason; }
    setBoardId(id); localStorage.setItem('triage-board', id);
    pendingAdd = null; setAddError(''); setAddSuccess('');
    if (!boards().some(known => known.id === id)) setBoards([...boards(), { id, space: args.space, source: args.source }]);
    await finishImport(id);
    await refresh(id);
    if (retry) {
      setRater(args['rater-profile'] ?? '');
      setComparer(args['comparer-profile'] ?? '');
      setProposer(args['deliberation-roles'].includes('proposer'));
      setJudge(args['deliberation-roles'].includes('judge'));
      setFile(null);
      if (fileInput) fileInput.value = '';
    }
  };
  const importFile = () => run(async () => {
    const picked = file(); if (!picked) throw new Error('Choose a source file');
    const markdown = await readMarkdown(picked);
    if (board()?.space === space() && board()?.source === (sourceLabel() || picked.name)) {
      const args = { board: boardId(), markdown }; checkSourceCallSize(args); await call<null>('reload', args);
    } else {
      const args = { space: space(), source: sourceLabel() || picked.name, markdown, 'rater-profile': rater() || null, 'comparer-profile': comparer() || null, 'deliberation-roles': roles() }; checkSourceCallSize(args);
      await openRequested(args);
      return;
    }
    await finishImport(boardId()); // reload registers the first item itself
    await refresh();
  });
  const stateOnBoard = async (provider: 'Ranking' | 'Rating', kind: 'order' | 'rating', subject: string, action: () => Promise<unknown>) => {
    try { await action(); }
    catch (reason) { await refresh().catch(() => undefined); const message = actionRefusal(reason, provider); if (message) { showActionNotice(kind, subject, message); return; } throw reason; }
    await refresh(); showActionNotice(kind, subject, 'Counted.');
  };
  const rate = (subject: string, dimension: string, milli: number) => run(() => stateOnBoard('Rating', 'rating', subject, () => call<string>('rate', { board: boardId(), subject, dimension, milli }).catch(reason => {
    const key = `${subject}/${dimension}`;
    setScoreChoice(previous => { if (previous[key] !== String(milli)) return previous; const { [key]: _ignored, ...rest } = previous; return rest; });
    throw reason;
  })));
  const compare = (a: string, b: string, choice: string) => run(() => stateOnBoard('Ranking', 'order', a, () => call<string>('prefer', { board: boardId(), a, b, choice })));
  // Each awaited comparer turn releases its claim before the next turn starts.
  const runPairs = () => batch(async () => {
    let compared = 0; let none = false;
    const skipped: string[] = [];
    const skippedSummary = () => skipped.length ? ` Skipped ${skipped.length} held ${skipped.length === 1 ? 'pair' : 'pairs'}.` : '';
    for (let attempted = 0; attempted < 20; attempted++) {
      setProgress(`Comparing pair ${attempted + 1} of up to 20…`);
      try { await call<string>('run-comparer', { board: boardId(), lens: lens(), skip: skipped }); compared++; }
      catch (reason) {
        none = failureCode(reason) === 'no-pair';
        if (none) break;
        const held = failureCode(reason).match(/^claim-held:(\S+)$/);
        if (held) { skipped.push(held[1]); continue; } // F-AGT-4
        if (failureCode(reason) === 'session-limit') setProgress(`Compared ${compared} ${compared === 1 ? 'pair' : 'pairs'}.${skippedSummary()}`);
        throw reason;
      }
    }
    setProgress(compared === 0 && none ? `No pairs left to compare.${skippedSummary()}` : `Compared ${compared} ${compared === 1 ? 'pair' : 'pairs'}.${none ? ' No more pairs left.' : ''}${skippedSummary()}`);
    await refresh();
  });
  /** A batch run reports its progress; a failed batch leaves no stale count behind (#19, #21). */
  const batch = (action: () => Promise<void>) => run(async () => { setProgress(''); try { await action(); } catch (reason) { if (failureCode(reason) !== 'session-limit') setProgress(''); throw reason; } }, 'other', true);
  const runRater = (subject: string, dimension: string) => call<string>('run-rater', { board: boardId(), subject, dimension });
  const runAllRaters = () => batch(async () => {
    const jobs = activeItems().flatMap(entry => board()!.dimensions.filter(rateable).map(dimension => ({ subject: entry.subject, dimension: dimension.id })));
    let completed = 0; let skipped = 0;
    const skippedSummary = () => skipped ? ` Skipped ${skipped} held ${skipped === 1 ? 'rater' : 'raters'}.` : '';
    for (const [index, job] of jobs.entries()) {
      setProgress(`Running raters: ${index + 1} of ${jobs.length}…`);
      try { await runRater(job.subject, job.dimension); completed++; }
      catch (reason) { if (failureCode(reason) === 'claim-held') { skipped++; continue; } if (failureCode(reason) === 'session-limit') setProgress(`Ran ${completed} ${completed === 1 ? 'rater' : 'raters'}.${skippedSummary()}`); throw reason; } // F-AGT-4
    }
    setProgress(`Ran ${completed} ${completed === 1 ? 'rater' : 'raters'}.${skippedSummary()}`);
    await refresh();
  });
  const runUntilPlaced = () => batch(async () => {
    const runBoardId = boardId();
    const jobs = activeItems().flatMap(entry => board()!.dimensions.filter(rateable).map(dimension => ({ subject: entry.subject, dimension: dimension.id })));
    let rated = 0;
    let compared = 0;
    let heldRaters = 0;
    const heldPairs: string[] = [];
    const summary = () => `Ran ${rated} ${rated === 1 ? 'rater' : 'raters'} and compared ${compared} ${compared === 1 ? 'pair' : 'pairs'}.` +
      (heldRaters ? ` Skipped ${heldRaters} held ${heldRaters === 1 ? 'rater' : 'raters'}.` : '') +
      (heldPairs.length ? ` Skipped ${heldPairs.length} held ${heldPairs.length === 1 ? 'pair' : 'pairs'}.` : '');
    for (const [index, job] of jobs.entries()) {
      setProgress(`Running raters: ${index + 1} of ${jobs.length}…`);
      try { await call<string>('run-rater', { board: runBoardId, subject: job.subject, dimension: job.dimension }); rated++; }
      catch (reason) {
        if (failureCode(reason) === 'claim-held') { heldRaters++; continue; }
        if (failureCode(reason) === 'session-limit') setProgress(summary());
        throw reason;
      }
    }
    if (board()?.['comparer-profile']) {
      for (;;) {
        setProgress(`Comparing pair ${compared + heldPairs.length + 1}…`);
        try { await call<string>('run-comparer', { board: runBoardId, lens: lens(), skip: [...heldPairs] }); compared++; }
        catch (reason) {
          if (failureCode(reason) === 'no-pair') break;
          const held = failureCode(reason).match(/^claim-held:(\S+)$/);
          if (held) { heldPairs.push(held[1]); continue; }
          if (failureCode(reason) === 'session-limit') setProgress(summary());
          throw reason;
        }
      }
    }
    await refresh(runBoardId);
    const remaining = unplaced().length;
    setProgress(`${summary()} ${remaining === 0 && heldRaters === 0 && heldPairs.length === 0 ? 'Every item is placed.' : remaining > 0 ? `${remaining} ${remaining === 1 ? 'item is' : 'items are'} not placed yet. Start this run again later.` : 'Some jobs were held. Start this run again later.'}`);
  });
  const copy = () => run(async () => {
    const text = await call<string>('copy-order', { board: boardId(), lens: lens() });
    try { await navigator.clipboard.writeText(text); }
    catch { throw new Error(CLIPBOARD_REFUSED); }
  });
  // A refused Create board waits for the approvals in Attitudes, then tries again when the person returns.
  const retryAfterGrant = () => { if (grantWait() !== null && !busy() && !importing() && document.visibilityState !== 'hidden') { setGrantWait(null); const args = pendingOpen; if (args) { void run(() => openRequested(args, true)); return true; } } return false; };
  const comeBack = () => {
    if (document.visibilityState === 'hidden') { returned = false; return; }
    if (returned) return;
    const retriedOpen = retryAfterGrant();
    if (!boardId() || busy() || importing() || (!pendingAdd && !error().includes('not_granted'))) {
      if (retriedOpen || (boardId() && !busy() && !importing())) returned = true;
      scheduleEventRefresh();
      return;
    }
    returned = true;
    const id = boardId();
    void importBatches(id, () => boardId() === id && !disposed).then(async completed => {
      if (completed && boardId() === id) {
        await refresh(id);
        if (boardId() !== id) return;
        const kept = pendingAdd;
        if (kept && kept.board === id) {
          await call<string>('add-item', kept);
          if (boardId() === id) await refresh(id);
        }
        if (error().includes('not_granted')) { errorOrigin = null; setError(''); }
      }
    }).catch(reason => {
      returned = false;
      if (failureCode(reason) !== 'not_granted' && errorOrigin !== 'action') {
        errorOrigin = 'refresh'; setError(errorMessage(reason));
      }
    });
  };
  const leftPage = () => { returned = false; };
  const scheduleEventRefresh = () => {
    if (disposed || eventRefreshTimer !== undefined) return;
    eventRefreshTimer = setTimeout(() => {
      eventRefreshTimer = undefined;
      void refresh().then(() => { if ((board()?.['test-issue'] && failedTestTop.current === 'err') || errorOrigin === 'refresh' || retryRead()) { errorOrigin = null; failedTestTop.current = false; setError(''); setRetryRead(false); } }).catch(reason => { if (errorOrigin !== 'action') { errorOrigin = 'refresh'; setError(errorMessage(reason)); } });
    }, 50);
  };
  const showBoard = (id: string) => { setBoardId(id); try { localStorage.setItem('triage-board', id); } catch { /* this visit still shows it */ } };
  const findBoards = async () => {
    let known: unknown;
    try { known = await call<unknown>('list-boards', {}); } catch { return; } // an older logic: the form alone
    if (!Array.isArray(known)) return;
    setBoards(known);
    const newest = known[known.length - 1];
    if (newest && !boardId()) showBoard(newest.id);
  };
  const switchBoard = (id: string) => { if (!busy()) void run(async () => { setProposalKey(''); setScoreChoice({}); setLegacyNotice(''); pendingAdd = null; setAddError(''); setAddSuccess(''); showBoard(id); await finishImport(id); await refresh(id); }); };
  onMount(() => {
    window.addEventListener('focus', comeBack);
    window.addEventListener('blur', leftPage);
    document.addEventListener('visibilitychange', comeBack);
    window.watane.on(event => { if (!importing() && ((event.type === 'event' && event.function === 'board-changed') || event.type === 'changed')) scheduleEventRefresh(); });
    versionPoll = setInterval(() => { void checkVersion(); }, 5000);
    // A reload is the person coming back: a kept Create board is tried again once the old board is shown.
    // Mod windows keep no storage once closed, so the page asks the logic which boards it holds:
    // a kept board stays shown, else the newest; the Board choice switches between them.
    void run(async () => { await findBoards(); if (boardId()) await finishImport(); await refresh(); const kept = pendingOpen; if (kept && grantWait() !== null) { setGrantWait(null); await openRequested(kept, true); } });
  });
  onCleanup(() => { disposed = true; refreshQueue.dispose(); window.removeEventListener('focus', comeBack); window.removeEventListener('blur', leftPage); document.removeEventListener('visibilitychange', comeBack); document.removeEventListener('focusin', countFocus, true); document.removeEventListener('pointerdown', countFocus, true); clearTimeout(eventRefreshTimer); clearInterval(versionPoll); });
  const activeItems = () => board()?.items.filter(item => !item.gone && item.status?.value !== 'done') ?? [];
  const doneItems = () => board()?.items.filter(item => !item.gone && item.status?.value === 'done') ?? [];
  const overviewItems = () => {
    const active = activeItems();
    const bySubject = new Map(active.map(entry => [entry.subject, entry]));
    const placed = board()?.order.flatMap(row => { const entry = bySubject.get(row.subject); return entry ? [entry] : []; }) ?? [];
    const seen = new Set(placed.map(entry => entry.subject));
    return [...placed, ...active.filter(entry => !seen.has(entry.subject))];
  };
  const blockersFor = (subject: string) => board()?.blockers?.filter(row => row.blocked === subject) ?? [];
  const unlocksFor = (subject: string) => board()?.blockers?.filter(row => row.blocker === subject) ?? [];
  const wouldCycle = (blocker: string, blocked: string) => {
    const seen = new Set<string>();
    const pending = [blocked];
    while (pending.length) {
      const current = pending.pop()!;
      if (current === blocker) return true;
      if (seen.has(current)) continue;
      seen.add(current);
      for (const row of board()?.blockers ?? []) if (row.blocker === current) pending.push(row.blocked);
    }
    return false;
  };
  const blockerSummary = (subject: string) => {
    const rows = blockersFor(subject);
    const first = rows[0] && item$(rows[0].blocker)?.title;
    return first ? `blocked by ${first}${rows.length > 2 ? ` +${rows.length - 1}` : rows.length === 2 ? `, ${item$(rows[1].blocker)?.title ?? 'another item'}` : ''}` : '';
  };
  const blockerName = (subject: string) => item$(subject)?.title ?? 'that item';
  const blockerChoices = (subject: string) => activeItems().filter(entry => entry.subject !== subject && !blockersFor(subject).some(row => row.blocker === entry.subject) && !wouldCycle(entry.subject, subject));
  const validBlockerPick = (subject: string) => blockerChoices(subject).some(entry => entry.subject === pickedBlocker()[subject]);
  const blockerRefusal = (code: string) => {
    if (code === 'conflict') return 'Someone changed the blockers at the same moment. Try again.';
    if (code.startsWith('item_not_on_board:')) return `${blockerName(code.slice('item_not_on_board:'.length))} is no longer on this board.`;
    if (code.startsWith('item_done:')) return `${blockerName(code.slice('item_done:'.length))} is done. Set it back before adding a blocker.`;
    if (code.startsWith('blocker_limit:1024:')) {
      const hidden = Number(code.slice('blocker_limit:1024:'.length));
      if (hidden === 0) return 'This board has reached its limit of 1024 blockers. Remove an existing blocker before adding another.';
      return `This board has reached its limit of 1024 blockers. ${hidden} ${hidden === 1 ? 'relation is hidden while an item is' : 'relations are hidden while items are'} done or gone. Remove a blocker to make room; an allowed caller can remove a hidden relation, or set its item back and remove it here.`;
    }
    if (code.startsWith('blocker_cycle:')) {
      const [path, hidden] = code.slice('blocker_cycle:'.length).split(';hidden:');
      const names = path.split(' -> ').map(blockerName).join(' → ');
      const reason = hidden?.match(/^(.*?) -> (.*?):(done|gone):(.+)$/);
      return `That makes a circle: ${names}.${reason ? ` ${blockerName(reason[1])} blocks ${blockerName(reason[2])} is hidden while ${blockerName(reason[4])} is ${reason[3]}.` : ''}`;
    }
    return `Could not change blocker: ${code}`;
  };
  const setBlocker = async (blocker: string, blocked: string, present: boolean) => {
    const focus = captureFocus();
    try {
      await call<null>('set-blocker', { board: boardId(), blocker, blocked, present });
      setBlockerNotice({ subject: blocked, text: present ? 'Blocker added.' : 'Blocker removed.', error: false });
      await refresh();
      if (present) setPickedBlocker(choices => ({ ...choices, [blocked]: '' }));
      focusAfterRefresh(focus, 'blocker');
    } catch (reason) {
      const code = failureCode(reason);
      setBlockerNotice({ subject: blocked, text: blockerRefusal(code), error: true });
    }
  };
  const BlockerControl = (props: { subject: string }) => <details class="blocker-control" open={openBlocker() === props.subject}>
    <summary class="blocker-toggle" onClick={event => { event.preventDefault(); setOpenBlocker(openBlocker() === props.subject ? '' : props.subject); }}>Blocked by…</summary>
    <Show when={openBlocker() === props.subject}><div class="blocker-editor">
      <div class="blocker-picker"><label>Choose blocker <select data-blocker-subject={props.subject} aria-label={`Blocked by for ${item$(props.subject)?.title ?? 'item'}`} value={pickedBlocker()[props.subject] ?? ''} onChange={event => setPickedBlocker(choices => ({ ...choices, [props.subject]: event.currentTarget.value }))} onKeyDown={event => { if (event.key === 'Enter' && validBlockerPick(props.subject) && event.currentTarget.value === pickedBlocker()[props.subject]) { event.preventDefault(); void setBlocker(event.currentTarget.value, props.subject, true); } }}><option value="" selected={!validBlockerPick(props.subject)}>Choose an item</option><For each={blockerChoices(props.subject)}>{entry => <option value={entry.subject} selected={entry.subject === pickedBlocker()[props.subject]}>{entry.title}</option>}</For></select></label><button type="button" class="blocker-add" disabled={!validBlockerPick(props.subject)} onClick={() => { const chosen = pickedBlocker()[props.subject]; if (validBlockerPick(props.subject)) void setBlocker(chosen, props.subject, true); }}>Add</button></div>
      <div class="blocker-pills"><For each={blockersFor(props.subject)}>{row => <span class="tag blocker-pill">{item$(row.blocker)?.title ?? row.blocker} <button type="button" data-remove-blocker={row.blocker} aria-label={`Remove ${item$(row.blocker)?.title ?? row.blocker} as blocker of ${item$(props.subject)?.title ?? 'item'}`} onClick={() => void setBlocker(row.blocker, props.subject, false)}>Remove</button></span>}</For></div>
      <Show when={blockerNotice()?.subject === props.subject ? blockerNotice() : null}>{notice => <p role={notice().error ? 'alert' : 'status'} class="blocker-notice">{notice().text}</p>}</Show>
    </div></Show>
  </details>;
  const BlockerSummary = (props: { subject: string }) => <Show when={Boolean(blockerSummary(props.subject) || unlocksFor(props.subject).length)}><small class="blocker-summary"><Show when={blockerSummary(props.subject)}>{summary => <span>{summary()}</span>}</Show><Show when={blockerSummary(props.subject) && unlocksFor(props.subject).length}>{' '}</Show><Show when={unlocksFor(props.subject).length}>{count => <span>unlocks {count()}</span>}</Show></small></Show>;
  const statusLabel = (value: string | undefined) => ({ none: 'No status', 'start-requested': 'Start requested', 'in-progress': 'In progress', done: 'Done' }[value ?? 'none'] ?? 'No status');
  const statusBy = (status: ItemStatus | null | undefined) => {
    if (!status) return '';
    const who = status.by === 'page' ? 'you' : status.by.startsWith('agent:') ? `agent ${status.by.slice(6)}` : status.by;
    const when = new Date(status.at).toLocaleString(undefined, { dateStyle: 'short', timeStyle: 'short' });
    return `${status.value === 'none' ? 'set back by' : 'by'} ${who}, ${when}`;
  };
  const setStatus = (subject: string, value: string) => {
    const focus = captureFocus();
    const rows = Array.from(document.querySelectorAll<HTMLElement>('.order li[data-subject]'));
    const index = rows.findIndex(row => row.dataset.subject === subject);
    focus.subject = subject;
    focus.status = true;
    focus.neighbour = index < 0 ? undefined : rows[index + 1]?.dataset.subject ?? rows[index - 1]?.dataset.subject;
    ownStatusPending = subject;
    return run(async () => {
      try {
        await call<null>('set-status', { board: boardId(), subject, status: value });
        await refresh();
        focusAfterRefresh(focus, 'status');
      } finally { ownStatusPending = ''; }
    });
  };
  function StatusControl(props: { subject: string }) {
    const entry = () => item(props.subject);
    return <Show when={entry()?.status?.value && entry()?.status?.value !== 'none'} fallback={<input type="button" class="start-work" value="Start work" data-status-subject={props.subject} disabled={busy()} onClick={() => void setStatus(props.subject, 'start-requested')} />}>
      <select class="status-choice status-pill" data-status-subject={props.subject} aria-label={`Status for ${entry()?.title ?? 'item'}`} value={entry()?.status?.value ?? 'none'} disabled={busy()} onChange={event => void setStatus(props.subject, event.currentTarget.value)}><option value="none">No status</option><option value="start-requested">Start requested</option><option value="in-progress">In progress</option><option value="done">Done</option></select>
    </Show>;
  }
  const addItem = async () => {
    const title = newTitle().trim();
    if (!title || busy()) return;
    const body = newBody();
    const link = newLink().trim();
    setBusy(true);
    setAddError('');
    setAddSuccess('');
    setError('');
    let added = false;
    try {
      await call<string>('add-item', { board: boardId(), title, body, link });
      setNewTitle(''); setNewBody(''); setNewLink('');
      pendingAdd = null;
      setAddSuccess(`Added “${title}”.`);
      added = true;
    } catch (reason) {
      const code = failureCode(reason);
      if (code === 'not_granted') pendingAdd = { board: boardId(), title, body, link };
      setAddError(code === 'not_granted'
        ? 'Approve triage, rating and ranking for this space in Attitudes. Triage will add this item when access is back.'
        : code === 'invalid_item'
          ? 'Check the item: enter a title of up to 200 characters without control or invisible characters, a body of up to 4,096 characters and 8,192 UTF-8 bytes, and an optional link starting with http:// or https:// (up to 2,048 UTF-8 bytes, with no whitespace or control characters).'
          : errorMessage(reason));
    } finally { setBusy(false); }
    if (added) await run(refresh);
  };
  const requestProposals = () => run(async () => {
    const key = proposalKey() || crypto.randomUUID();
    setProposalKey(key);
    let count: number;
    try { count = await call<number>('propose', { board: boardId(), profile: proposalProfile().trim(), prompt: proposalPrompt().trim(), key }); }
    catch (reason) { if (!mayReuseProposalTurn(failureCode(reason)) && !isConflict(reason)) setProposalKey(''); throw new Error(proposalError(reason)); }
    setProposalKey('');
    setProgress(`${count} ${count === 1 ? 'proposal is' : 'proposals are'} ready for your review in Attitudes.`);
    await refresh();
  });
  const item = (subject: string) => board()?.items.find(entry => entry.subject === subject);
  const itemLabel = (subject: string, title: string) => item(subject)?.proposed && (board()?.items.filter(entry => !entry.gone && entry.title === title).length ?? 0) > 1 ? `${title} (proposed)` : title;
  const ORDER_DRAG = 'application/x-triage-order-subject';
  const orderSubjects = () => [...(board()?.order.map(row => row.subject) ?? []), ...unplaced().map(row => row.subject)];
  const moveItem = (subject: string, destination: number) => void run(async () => {
    const active = document.activeElement as HTMLElement | null;
    const focusedControl = active?.closest('li')?.dataset.subject === subject ? active?.getAttribute('aria-label') : null;
    const subjects = orderSubjects().filter(id => id !== subject);
    if (destination < 0 || destination > subjects.length) return;
    const before = subjects[destination - 1] ?? '';
    const after = subjects[destination] ?? '';
    await stateOnBoard('Ranking', 'order', subject, () => call<null>('move-item', { board: boardId(), subject, before, after }));
    if (focusedControl?.startsWith('Move ')) requestAnimationFrame(() => {
      const row = Array.from(document.querySelectorAll<HTMLLIElement>('.order li')).find(row => row.dataset.subject === subject);
      const inputs = Array.from(row?.querySelectorAll<HTMLInputElement>('input') ?? []);
      const target = inputs.find(input => input.getAttribute('aria-label') === focusedControl && !input.disabled) ?? row?.querySelector<HTMLInputElement>('.move-handle');
      target?.focus({ preventScroll: true });
    });
  });
  const pinItem = (subject: string, pinned: boolean) => void run(async () => {
    await stateOnBoard('Ranking', 'order', subject, () => call<null>('pin', { board: boardId(), subject, pinned }));
  });
  const orderDrop = (event: DragEvent & { currentTarget: HTMLElement }, target: string) => {
    const dragged = event.dataTransfer?.getData(ORDER_DRAG);
    if (dragged && dragged !== target) {
      event.preventDefault();
      moveItem(dragged, orderSubjects().indexOf(target));
    }
  };
  const orderControls = (subject: string, title: string) => <div class="order-controls"><input type="button" class="move-handle" value="↕" draggable="true" aria-label={`Move ${title}; use arrow keys or drag`} onDragStart={event => event.dataTransfer?.setData(ORDER_DRAG, subject)} onKeyDown={event => { if (event.key === 'ArrowUp' || event.key === 'ArrowDown') { event.preventDefault(); moveItem(subject, orderSubjects().indexOf(subject) + (event.key === 'ArrowUp' ? -1 : 1)); } }} /><input type="button" value="↑" disabled={busy() || orderSubjects().indexOf(subject) === 0} onClick={() => moveItem(subject, orderSubjects().indexOf(subject) - 1)} aria-label={`Move ${title} up`} /><input type="button" value="↓" disabled={busy() || orderSubjects().indexOf(subject) === orderSubjects().length - 1} onClick={() => moveItem(subject, orderSubjects().indexOf(subject) + 1)} aria-label={`Move ${title} down`} /><input type="button" value="Pin" aria-label={`Pin ${title}`} disabled={busy()} onClick={() => pinItem(subject, true)} /><input type="button" value="Unpin" aria-label={`Unpin ${title}`} disabled={busy()} onClick={() => pinItem(subject, false)} /></div>;
  const rating = (subject: string) => board()?.ratings.find(entry => entry.subject === subject);
  /** Active items ranking has not placed yet, in source order: the order lists them after the placed ones (#22). */
  const unplaced = () => activeItems().filter(entry => !board()?.order.some(row => row.subject === entry.subject));
  const loadDetail = async (subject: string) => {
    const request = ++detailRequest;
    try {
      const rows = await call<RatingDetail[]>('inspect-ratings', { board: boardId(), subject });
      if (openDetail() === subject && detailRequest === request) setDetailRows(rows);
    } catch (reason) {
      if (openDetail() === subject && detailRequest === request) { errorOrigin = 'action'; failedTestTop.current = false; setError(errorMessage(reason)); }
    } finally {
      if (openDetail() === subject && detailRequest === request) setDetailLoading(false);
    }
  };
  const showDetail = (subject: string) => {
    if (openDetail() === subject) { setOpenDetail(''); setDetailRows([]); detailRequest++; return; }
    setOpenDetail(subject);
    setDetailRows([]);
    setDetailLoading(true);
    void loadDetail(subject);
  };
  const carriedLink = (value: Carried) => value.kind === 'rating score'
    ? <a href={`#ratings-${value.subject}`} onClick={event => { event.preventDefault(); if (openDetail() !== value.subject) showDetail(value.subject); requestAnimationFrame(() => document.getElementById(`ratings-${value.subject}`)?.scrollIntoView?.({ block: 'nearest' })); }}>from triage: {value.kind}</a>
    : <a href={carriedUrl(value)}>from triage: {value.kind}</a>;
  const detailDimensions = () => [...new Set(detailRows().map(row => row.dimension))];
  const detailTable = () => <Show when={!detailLoading()} fallback="Loading ratings…"><Show when={detailRows().length} fallback={<p>No ratings yet</p>}><For each={detailDimensions()}>{(dimension, index) => <section class="dimension-detail" aria-labelledby={`rating-dimension-${index()}`}><h3 id={`rating-dimension-${index()}`}>{item(openDetail())?.title ?? 'Item'}: {dimension}</h3><div class="kit-table-scroll"><table aria-labelledby={`rating-dimension-${index()}`}><thead><tr><th>Value</th><th>Author and voice</th><th>Basis</th><th>State</th><th>Provenance</th></tr></thead><tbody><For each={detailRows().filter(row => row.dimension === dimension)}>{row => <tr><td data-label="Value">{row.value === null ? 'Declined' : (row.value / 1000).toFixed(1)}</td><td data-label="Author and voice"><AuthorVoice author={row.author} voice={row.voice} /></td><td data-label="Basis">{row.basis}</td><td data-label="State">{row.state}</td><td data-label="Provenance"><Show when={isTriageRatingVoice(row.voice, board()?.['triage-voice']) && carriedFor(row.subject).find(value => value.kind === "deliberation" && isCarriedAnswerSource(row.source, value.source, board()?.['triage-voice']))} fallback={row.source}>{value => <a href={carriedUrl(value())}>from triage: deliberation</a>}</Show></td></tr>}</For></tbody></table></div></section>}</For></Show></Show>;
  onCleanup(() => clearTimeout(movementTimer));
  return <main class="shell">
    <header><p class="eyebrow">Collective capabilities / triage</p><h1>Triage a plan</h1><p>Bring work in from a markdown file, then rate and rank it together.</p></header>
    <section class="panel" aria-label="Source"><h2>Source</h2><Show when={boards().length > 1}><label>Board <select value={boardId()} disabled={busy()} onChange={event => void switchBoard(event.currentTarget.value)}><For each={boards()}>{known => <option value={known.id}>{known.source} ({known.space})</option>}</For></select></label></Show><p class="hint">Approve triage, rating and ranking access in <a href={attitudesUrl()}>Attitudes</a> when prompted.</p><label>Space <input value={space()} onInput={event => setSpace(event.currentTarget.value)} /></label><label>Source file <input ref={fileInput} type="file" accept=".md,.json,text/markdown,text/plain,application/json" onChange={event => { const picked = event.currentTarget.files?.[0] ?? null; setFile(picked); if (picked && !sourceLabel()) setSourceLabel(picked.name); }} /></label><label>Source label <input value={sourceLabel()} onInput={event => setSourceLabel(event.currentTarget.value)} placeholder="factory/PLAN.md" /></label><p class="hint">Choose a markdown or exported target-work file. Give a markdown file's web address as the label to make each item link back to it.</p><label><input type="checkbox" checked={shownTarget() ? board()!['deliberation-roles'].includes('proposer') : proposer()} disabled={shownTarget()} onChange={event => setProposer(event.currentTarget.checked)} /> Proposer explores</label><label><input type="checkbox" checked={shownTarget() ? board()!['deliberation-roles'].includes('judge') : judge()} disabled={shownTarget()} onChange={event => setJudge(event.currentTarget.checked)} /> Judge (Jev) weighs</label><label>Rater profile (optional) <input value={rater()} onInput={event => setRater(event.currentTarget.value)} /></label><label>Comparer profile (optional) <input value={comparer()} onInput={event => setComparer(event.currentTarget.value)} /></label><button disabled={busy() || importing()} onClick={importFile}>{board() ? 'Open or reload file' : 'Create board'}</button><p class="hint">The Judge choice is saved when a new board is created. The Proposer choice works the same way. Rank items or use Test the top to open its questions. Deliberation then declares judge-claim and judge-edge. Enable both roles for this space in <a href={attitudesSpaceUrl()}>Attitudes</a>. Jev will weigh the questions when the roles are on; no further click is needed.</p><Show when={importing()}><p role="status" class="hint">Importing… Processing the source.</p></Show><Show when={board()}>{current => <p>Board from <strong>{current().source}</strong>. The source file stays on your device.</p>}</Show></section>
    <Show when={error() && (!board()?.['test-issue'] || failedTestTop.current !== 'err') && !(pendingAdd && addError() && error().includes('not_granted')) ? error() : ''}>{message => <p role="alert" class="error"><Show when={message().includes('not_granted')} fallback={message()}><Show when={grantWait()} fallback={<>Access not granted yet. Approve triage, rating, ranking and deliberation in <a href={attitudesUrl()}>Attitudes</a>, then try again.</>}>{waiting => <>Approve triage, rating and ranking for space “{waiting()}” in <a href={attitudesUrl()}>Attitudes</a><Show when={openKept()} fallback={<>, then come back to this page without reloading it: this browser could not keep the request, so a reload loses it.</>}>. The board is made when you come back to this page.</Show></>}</Show></Show><Show when={retryRead()}><button disabled={busy()} onClick={() => void run(async () => { await finishImport(); await refresh(); })}>Refresh board</button></Show></p>}</Show>
    <Show when={board()}>{current => <>
      <nav class="toolbar"><LensSwitch voices={population()} basis={basis()} onChange={chosen => { setPopulation(chosen.voices); setBasis(chosen.basis); lensInFlight = true; void run(async () => { try { await call<null>('set-lens', { board: boardId(), lens: lens() }); } finally { lensInFlight = false; await refresh(); } }); }} /><button disabled={busy()} onClick={copy}>Copy linked order</button></nav>
      <Show when={progress()}><p role="status" class="hint">{progress()}</p></Show>
      <Show when={current()['legacy-updating'] || current()['legacy-confirmed'] || current()['legacy-holds'] || current()['legacy-pending']}><details class="legacy-notices" open={legacyUpdating()}>
        <Show when={legacyNoteCount() > 0}><summary>Older board: {legacyNoteCount()} {legacyNoteCount() === 1 ? 'note' : 'notes'}</summary></Show>
        <Show when={current()['legacy-updating']}><p role="status" class="hint">Updating this older board’s values is not finished. <Show when={legacyBlocker()} fallback="Triage will try again when you open it.">{blocker => <>{blocker().provider} can't update them yet. Triage will try again when you open it. <Show when={blocker().permission}>Check access in <a href={attitudesSpaceUrl()}>Attitudes</a>.</Show></>}</Show></p></Show>
        <Show when={current()['legacy-confirmed']}><p class="hint">{current()['legacy-confirmed']} earlier score {current()['legacy-confirmed'] === 1 ? 'prior remains' : 'priors remain'} yours. <button disabled={busy()} onClick={() => run(async () => { try { await call<null>('use-triage-values', { board: boardId() }); } catch (reason) { const message = actionRefusal(reason, 'Ranking'); if (!message) throw reason; setLegacyNotice(message); return; } setLegacyNotice('Triage is using its current score values.'); await refresh(); })}>Use triage's current values</button></p></Show>
        <Show when={current()['legacy-holds']}><p class="hint">{current()['legacy-holds']} earlier “holds up” {current()['legacy-holds'] === 1 ? 'value remains' : 'values remain'} yours. Review in <a href={attitudesSpaceUrl()}>Attitudes</a>.</p></Show>
        <Show when={current()['legacy-pending']}><p class="hint">Earlier drafts are still pending in <a href={attitudesDraftsUrl()}>Attitudes</a>.</p></Show>
      </details></Show>
      <Show when={legacyNotice()}>{notice => <p role="status" class="hint">{notice()} <Show when={notice().includes("can't state as you yet")}><a href={attitudesSpaceUrl()}>Open Attitudes for this space</a>.</Show></p>}</Show>
      <section class="panel add-item" aria-label="Add item">
        <h2>Add item</h2>
        <p class="hint">Add work directly to this board. It stays here when you reload the source.</p>
        <form noValidate onSubmit={event => { event.preventDefault(); void addItem(); }}>
          <label>Title <input data-persist-focus="new-title" value={newTitle()} maxLength={200} required onInput={event => { setNewTitle(event.currentTarget.value); setAddSuccess(''); }} /></label>
          <label>Body (optional) <textarea data-persist-focus="new-body" value={newBody()} onInput={event => { setNewBody(event.currentTarget.value); setAddSuccess(''); }} /></label>
          <label>Link (optional) <input data-persist-focus="new-link" type="url" value={newLink()} onInput={event => { setNewLink(event.currentTarget.value); setAddSuccess(''); }} /></label>
          <button type="submit" disabled={busy() || !newTitle().trim()}>Add item</button>
        </form>
        <Show when={addError()}>{message => <p role="alert" class="error">{message()}</p>}</Show>
        <Show when={addSuccess()}>{message => <p role="status">{message()}</p>}</Show>
      </section>
      <section class="panel overview" aria-label="Item overview">
        <h2>Item overview</h2>
        <Show when={(current()['agent-set-omitted'] ?? 0) > 0}><p class="hint">{current()['agent-set-omitted']} score priors exceed Ranking’s 1024 prior limit and are left out of the order.</p></Show>
        <Show when={!current().dimensions.some(dimension => dimension.name === 'effort') && (current().blockers?.length ?? 0) > 0}><p class="hint">Unlocked value needs effort scores. This older board keeps its current order.</p></Show>
        <div class="kit-table-scroll overview-scroll">
          <table><thead><tr><th>Item</th><th>Status</th><th>Place</th><th>Sureness</th><th>Quadrant</th><Show when={current().dimensions.some(dimension => dimension.name === 'effort')}><th>Effort</th></Show><th>{current().dimensions.some(dimension => dimension.name === 'effort') ? 'Value ÷ effort' : 'Score'}</th></tr></thead>
            <tbody><For each={overviewItems()}>{entry => {
              const position = () => current().order.findIndex(row => row.subject === entry.subject);
              const standing = () => current().order[position()];
              const score = () => rating(entry.subject);
              return <tr>
                <td class="overview-title"><LinkBack link={entry.link}><Title text={entry.title} /></LinkBack><Show when={entry['made-on-board']}><small class="board-made">Made on board</small></Show><BlockerSummary subject={entry.subject} /></td>
                <td><span class="tag status-pill">{statusLabel(entry.status?.value)}</span><small>{statusBy(entry.status ?? entry['set-back'])}</small></td>
                <td>{position() < 0 ? '—' : position() + 1}</td>
                <td>{standing()?.certainty ?? <span class="tag">not placed yet</span>}</td>
                <td><span class="tag">{score()?.quadrant ?? 'Unrated'}</span></td>
                <Show when={current().dimensions.some(dimension => dimension.name === 'effort')}><td><span class="tag">Effort {formatScore(score()?.cost)}</span></td></Show>
                <td><span class="tag">{current().dimensions.some(dimension => dimension.name === 'effort') ? 'Value ÷ effort' : 'Score'} {formatScore(score()?.score)}</span><Show when={(score()?.['unlocked-value'] ?? 0) > 0}><small class="unlocked-parts">value {formatPart(score()?.['own-value'] ?? 0)} + unlocks {formatPart(score()?.['unlocked-value'] ?? 0)}</small></Show><Show when={missingScore(score())}>{missing => <small>Missing {missing()}</small>}</Show></td>
              </tr>;
            }}</For></tbody>
          </table>
        </div>
        <Show when={doneItems().length}>{count => <details class="done-items"><summary>Done ({count()})</summary><ul><For each={doneItems().map(entry => entry.subject)}>{subject => <li><Title text={item(subject)?.title ?? 'Item'} /> <span class="tag status-pill">Done</span><small>{statusBy(item(subject)?.status)}</small><select class="status-choice status-pill" data-status-subject={subject} aria-label={`Set back ${item(subject)?.title ?? 'item'}`} value="done" disabled={busy()} onChange={event => void setStatus(subject, event.currentTarget.value)}><option value="done">Set back…</option><option value="none">No status</option><option value="start-requested">Start requested</option><option value="in-progress">In progress</option></select></li>}</For></ul></details>}</Show>
      </section>
      <section class="panel" aria-label="Proposals"><h2>Proposals</h2><p class="hint">Ask a permitted agent for new work. Review each draft in Attitudes; only what you confirm joins the order.</p><label>Proposal profile <input value={proposalProfile()} onInput={event => { setProposalKey(''); setProposalProfile(event.currentTarget.value); }} /></label><label>What work should the agent suggest? <textarea value={proposalPrompt()} onInput={event => { setProposalKey(''); setProposalPrompt(event.currentTarget.value); }} /></label><button disabled={busy() || !proposalProfile().trim() || !proposalPrompt().trim()} onClick={requestProposals}>Ask for proposals</button><ul class="proposals"><For each={current().proposals ?? []}>{proposal => <li><strong>{proposal.title}</strong><p>{proposal.body}</p><Show when={proposal.status === 'pending'} fallback={<small>Not sent for review. Approve triage proposals in Attitudes, then return to retry.</small>}><small>Waiting for your decision</small><a href={attitudesDraftsUrl()}>Accept or drop in Attitudes</a></Show></li>}</For></ul></section>
<section class="grid"><div class="panel"><h2>Order</h2><Show when={unplaced().length}>{count => <p class="hint">{count()} {count() === 1 ? 'item' : 'items'} not placed yet: compare {count() === 1 ? 'it' : 'them'}, or score {count() === 1 ? 'it' : 'them'} on the board. <a href={ratingUrl()}>Open Rating</a>.</p>}</Show><ol class="order"><For each={stableOrder}>{row => <li data-subject={row.subject} class={movement()[row.subject] ? "moved" : ""} onDragOver={event => { if (event.dataTransfer?.types.includes(ORDER_DRAG)) event.preventDefault(); }} onDrop={event => orderDrop(event, row.subject)}><div class="order-heading"><LinkBack link={item(row.subject)?.link}><Title text={itemLabel(row.subject, row.title)} /></LinkBack>{orderControls(row.subject, row.title)}<StatusControl subject={row.subject} /></div><BlockerSummary subject={row.subject} /><Show when={openDetail() === row.subject}><BlockerControl subject={row.subject} /></Show><Show when={orderNotice()?.subject === row.subject}><p id={`order-draft-${row.subject}`} role="status" class="draft-notice">{orderNotice()?.text} <Show when={orderNotice()?.text.includes("can't")}><a href={attitudesSpaceUrl()}>Attitudes</a></Show></p></Show><span class="tag">{row.certainty}</span><For each={carriedFor(row.subject)}>{value => <small>{carriedLink(value)}</small>}</For><small>{row.comparisons} {row.comparisons === 1 ? "comparison" : "comparisons"}</small><Show when={movement()[row.subject]}>{distance => <small role="status">Moved {distance() > 0 ? "up" : "down"} {Math.abs(distance())} {Math.abs(distance()) === 1 ? "place" : "places"}</small>}</Show><button id={`ratings-${row.subject}`} class="rating-detail-toggle" aria-expanded={openDetail() === row.subject} onClick={() => showDetail(row.subject)}>Ratings for {row.title}</button><Show when={openDetail() === row.subject}><div class="row-detail">{detailTable()}</div></Show></li>}</For><For each={stableUnplaced}>{entry => <li class="unplaced" data-subject={entry.subject} onDragOver={event => { if (event.dataTransfer?.types.includes(ORDER_DRAG)) event.preventDefault(); }} onDrop={event => orderDrop(event, entry.subject)}><div class="order-heading"><LinkBack link={entry.link}><Title text={itemLabel(entry.subject, entry.title)} /></LinkBack>{orderControls(entry.subject, entry.title)}<StatusControl subject={entry.subject} /></div><BlockerSummary subject={entry.subject} /><Show when={openDetail() === entry.subject}><BlockerControl subject={entry.subject} /></Show><Show when={orderNotice()?.subject === entry.subject}><p id={`order-draft-${entry.subject}`} role="status" class="draft-notice">{orderNotice()?.text} <Show when={orderNotice()?.text.includes("can't")}><a href={attitudesSpaceUrl()}>Attitudes</a></Show></p></Show><span class="tag">not placed yet</span><For each={carriedFor(entry.subject)}>{value => <small>{carriedLink(value)}</small>}</For><button id={`ratings-${entry.subject}`} class="rating-detail-toggle" aria-expanded={openDetail() === entry.subject} onClick={() => showDetail(entry.subject)}>Ratings for {entry.title}</button><Show when={openDetail() === entry.subject}><div class="row-detail">{detailTable()}</div></Show></li>}</For></ol><Show when={current()['comparer-profile']}><button disabled={busy()} onClick={() => run(async () => { await call<string>('run-comparer', { board: boardId(), lens: lens(), skip: [] }); await refresh(); })}>Run comparer</button><button disabled={busy()} onClick={runPairs}>Run up to 20 pairs</button></Show><Show when={activeItems().length > 1}><div class="compare"><h3>Compare two items</h3><label>First item <select aria-label="First item" value={compareA()} onChange={event => setCompareA(event.currentTarget.value)}><option value="">Choose an item</option><For each={activeItems()}>{entry => <option value={entry.subject}>{itemLabel(entry.subject, entry.title)}</option>}</For></select></label><label>Second item <select aria-label="Second item" value={compareB()} onChange={event => setCompareB(event.currentTarget.value)}><option value="">Choose an item</option><For each={activeItems()}>{entry => <option value={entry.subject}>{itemLabel(entry.subject, entry.title)}</option>}</For></select></label><div><button disabled={busy() || !compareA() || !compareB() || compareA() === compareB()} aria-label={`Prefer first: ${activeItems().find(item => item.subject === compareA())?.title ?? "first item"} and ${activeItems().find(item => item.subject === compareB())?.title ?? "second item"}`} onClick={() => compare(compareA(), compareB(), 'a')}>Prefer first</button><button disabled={busy() || !compareA() || !compareB() || compareA() === compareB()} aria-label={`Prefer second: ${activeItems().find(item => item.subject === compareA())?.title ?? "first item"} and ${activeItems().find(item => item.subject === compareB())?.title ?? "second item"}`} onClick={() => compare(compareA(), compareB(), 'b')}>Prefer second</button><button disabled={busy() || !compareA() || !compareB() || compareA() === compareB()} aria-label={`Equal: ${activeItems().find(item => item.subject === compareA())?.title ?? "first item"} and ${activeItems().find(item => item.subject === compareB())?.title ?? "second item"}`} onClick={() => compare(compareA(), compareB(), 'equal')}>Equal</button></div></div></Show></div>
      <div class="panel"><h2>Rating</h2><label>Add dimension <input value={dimensionName()} onInput={event => setDimensionName(event.currentTarget.value)} /></label><button disabled={busy() || !dimensionName().trim()} onClick={() => run(async () => { await call<string>('add-dimension', { board: boardId(), name: dimensionName(), direction: 'value', weight: 1000 }); setDimensionName(''); await refresh(); })}>Add</button><Show when={current()['rater-profile']}><button disabled={busy()} onClick={runAllRaters}>Run raters for all items</button></Show><Show when={current()['rater-profile'] && current()['comparer-profile']}><button disabled={busy()} onClick={runUntilPlaced}>Run until placed</button></Show><div class="items"><For each={activeItems()}>{entry => <article id={`item-${entry.subject}`}><LinkBack link={entry.link}><Title text={entry.title} /></LinkBack><p>{entry.body}</p><div class="carried-values"><For each={carriedFor(entry.subject)}>{value => <small>{carriedLink(value)}</small>}</For></div><Show when={ratingNotice()?.subject === entry.subject}><p id={`rating-draft-${entry.subject}`} role="status" class="draft-notice">{ratingNotice()?.text} <Show when={ratingNotice()?.text.includes("can't")}><a href={attitudesSpaceUrl()}>Attitudes</a></Show></p></Show><Show when={current().dimensions.some(dimension => dimension.name === 'effort')} fallback={<p><strong>{rating(entry.subject)?.quadrant ?? 'Unrated'}</strong> · Score {formatScore(rating(entry.subject)?.score)}</p>}><p class="rating-badges"><span class="tag"><strong>{rating(entry.subject)?.quadrant ?? 'Unrated'}</strong></span><Show when={current().dimensions.some(dimension => dimension.name === 'effort')}><span class="tag">Effort {formatScore(rating(entry.subject)?.cost)}</span></Show><span class="tag">{current().dimensions.some(dimension => dimension.name === 'effort') ? 'Value ÷ effort' : 'Score'} {formatScore(rating(entry.subject)?.score)}</span><Show when={missingScore(rating(entry.subject))}>{missing => <span class="tag">Missing {missing()}</span>}</Show></p></Show><For each={current().dimensions.filter(rateable)}>{dimension => <label>{dimension.name} <select aria-label={`${entry.title}: ${dimension.name}`} value={scoreChoice()[`${entry.subject}/${dimension.id}`] ?? ''} onChange={event => { const choice = event.currentTarget.value; setScoreChoice(previous => ({ ...previous, [`${entry.subject}/${dimension.id}`]: choice })); if (choice) void rate(entry.subject, dimension.id, Number(choice)); }}><option value="">Rate…</option><For each={[1,2,3,4,5,6,7,8,9]}>{value => <option value={value * 1000}>{value}</option>}</For></select></label>}</For><Show when={current()['rater-profile']}><button disabled={busy()} onClick={() => run(async () => { for (const dimension of current().dimensions.filter(rateable)) { try { await runRater(entry.subject, dimension.id); } catch (reason) { if (failureCode(reason) !== 'claim-held') throw reason; } } await refresh(); })}>Run rater</button></Show></article>}</For></div><Show when={current().items.some(entry => entry.gone)}><h3>Gone from source</h3><ul><For each={current().items.filter(entry => entry.gone)}>{entry => <li>{entry.title}</li>}</For></ul></Show></div></section>
      <section class="panel" aria-label="Top, tested"><h2>Top, tested</h2><Show when={error() && failedTestTop.current === 'host' ? null : current()['test-issue']}>{issue => <p role={error() && failedTestTop.current !== 'err' ? undefined : 'alert'} class="error"><Show when={issue().includes('not_granted')} fallback={errorMessage(issue(), true)}>Approve deliberation's access to triage items in <a href={attitudesUrl()}>Attitudes</a>, then try again.</Show></p>}</Show><ul class="tested"><For each={current().tested}>{row => <li><strong>{item$(row.subject)?.title ?? 'Unknown item'}</strong> <span>{row.answer === null ? 'no answer yet' : `answer ${(row.answer / 1000).toFixed(2)}`}</span><Show when={row['holds-up'] !== null}><span> holds up {((row['holds-up'] as number) / 1000).toFixed(1)}</span></Show> <a href={deliberationQuestionUrl(row.question)}>Open in Deliberation</a><Show when={row['judge-waiting']}><small class="judge-waiting">Waiting for Jev. Enable judge-claim and judge-edge for this space in <a href={attitudesSpaceUrl()}>Attitudes</a>; no further click is needed.</small></Show></li>}</For></ul><button disabled={busy()} onClick={() => run(async () => { try { const result = await window.watane.call('api.test-top', { board: boardId() }); if ('err' in result) { failedTestTop.current = 'err'; throw new Error(result.err); } } catch (reason) { if (failedTestTop.current !== 'err') failedTestTop.current = 'host'; await refresh().catch(() => undefined); if (failedTestTop.current === 'err' && String(reason).includes('not_granted') && board()?.['test-issue']?.includes('not_granted')) return; throw reason; } await refresh(); }, 'test-top')}>{current().tested.length || current()['test-issue'] ? 'Test the top again' : 'Test the top'}</button></section>
      <section class="panel" aria-label="Worklist"><h2>Worklist</h2><ol class="work"><For each={current().work}>{work => <li><button onClick={() => document.getElementById(`item-${work.subject}`)?.scrollIntoView()}>{work.need}: {item(work.subject)?.title ?? 'Unknown item'}<Show when={work.other}>{other => <> ↔ {item(other())?.title ?? 'Unknown item'}</>}</Show></button><p>{work.reason}</p><small>{work.source} · priority {(work.priority / 1000).toFixed(2)}</small><Show when={work.source === 'deliberation'}><p><strong>crux</strong></p><Show when={current().tested.find(row => row.subject === work.subject)} fallback={<a href={deliberationUrl()}>Open in Deliberation</a>}>{tested => <a href={deliberationQuestionUrl(tested().question)}>Open in Deliberation</a>}</Show></Show><Show when={work.source === 'deliberation' ? null : work.other}>{other => <div class="compare"><button disabled={busy() || !item(work.subject) || !item(other())} aria-label={`Prefer ${item(work.subject)?.title ?? 'Unknown item'} over ${item(other())?.title ?? 'Unknown item'}`} onClick={() => compare(work.subject, other(), 'a')}>Prefer {item(work.subject)?.title ?? 'Unknown item'}</button><button disabled={busy() || !item(work.subject) || !item(other())} aria-label={`Prefer ${item(other())?.title ?? 'Unknown item'} over ${item(work.subject)?.title ?? 'Unknown item'}`} onClick={() => compare(work.subject, other(), 'b')}>Prefer {item(other())?.title ?? 'Unknown item'}</button><button disabled={busy() || !item(work.subject) || !item(other())} aria-label={`Equal: ${item(work.subject)?.title ?? 'Unknown item'} and ${item(other())?.title ?? 'Unknown item'}`} onClick={() => compare(work.subject, other(), 'equal')}>Equal</button></div>}</Show></li>}</For></ol></section>
      <p class="hint">Enable chosen roles in <a href={attitudesUrl()}>Attitudes</a> before running them.</p>
    </>}</Show>
  </main>;
}
