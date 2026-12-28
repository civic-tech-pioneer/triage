//! The triage board composition, owned by design/TECHNICAL.md sections 2–5.
#![expect(unsafe_code, reason = "wit-bindgen generates component ABI exports")]
wit_bindgen::generate!({ path: "../wit", world: "triage", generate_all });

mod deliberation_adapter;
mod proposals;
mod ranking_adapter;
mod source;

use exports::mods::deliberation::changes as deliberation_changes;
use exports::mods::ranking::changes as ranking_changes;
use exports::mods::rating::changes;
use exports::mods::triage::api;
use mods::agent::sessions;
use mods::attitudes::api as attitudes;
use mods::ranking::api as ranking;
use mods::rating::api as rating;
use mods::triage::changes as triage_changes;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet, VecDeque};
use wasi::clocks::{monotonic_clock, system_clock};
use watane::host::{caller, state};

#[derive(Clone, PartialEq, Eq, Serialize, Deserialize)]
struct Item {
    key: String,
    subject: String,
    title: String,
    body: String,
    link: String,
    gone: bool,
}
#[derive(Clone, Serialize, Deserialize)]
struct Proposal {
    key: String,
    index: usize,
    subject: String,
    title: String,
    body: String,
    draft_id: Option<String>,
}
#[derive(Clone, Serialize, Deserialize, Debug, PartialEq, Eq)]
struct ItemStatus {
    value: String,
    by: String,
    at: u64,
}
#[derive(Clone, Serialize, Deserialize, Debug, PartialEq, Eq)]
struct Blocker {
    blocker: String,
    blocked: String,
    by: String,
    at: u64,
}

#[derive(Clone, Default, Serialize, Deserialize)]
struct Board {
    #[serde(skip)]
    statuses: BTreeMap<String, ItemStatus>,
    #[serde(skip)]
    blockers: BTreeMap<(String, String), Blocker>,
    id: String,
    source: String,
    space: String,
    scale: String,
    ranking: String,
    items: Vec<Item>,
    #[serde(default)]
    proposals: Vec<Proposal>,
    rater_profile: Option<String>,
    comparer_profile: Option<String>,
    #[serde(default = "default_population")]
    population: String,
    #[serde(default = "default_basis")]
    basis: String,
    #[serde(default)]
    bridged: BTreeMap<String, u32>,
    /// Statements recorded before calling Ranking, but not yet confirmed by its reply.
    #[serde(default)]
    pending_priors: BTreeSet<String>,
    #[serde(default)]
    preferred_blockers: BTreeSet<(String, String)>,
    #[serde(default)]
    pending_preferences: BTreeSet<(String, String)>,
    #[serde(default)]
    bridge_parts: BTreeMap<String, (u64, u64)>,
    /// The ratio shown with the parts accepted by Ranking, not a fresh display calculation.
    #[serde(default)]
    bridge_display: BTreeMap<String, f64>,
    #[serde(default)]
    direct_bridges: bool,
    #[serde(default)]
    legacy_scanned: bool,
    #[serde(default)]
    legacy_cleared: bool,
    #[serde(default)]
    legacy_priors: Vec<String>,
    #[serde(default)]
    legacy_holds: Vec<String>,
    #[serde(default)]
    legacy_pending: bool,
    #[serde(default)]
    legacy_issue: Option<String>,
    #[serde(default)]
    effort_scale: bool,
    #[serde(default)]
    registered: Vec<String>,
    #[serde(default)]
    pending: Vec<source::Entry>,
    #[serde(default)]
    active_keys: Vec<String>,
    #[serde(default)]
    deliberation_roles: Vec<String>,
    /// Each tested item's deliberation question; an entry is never removed (F-TOP-3).
    #[serde(default)]
    questions: BTreeMap<String, String>,
    /// The items whose question is open but whose roles C4 has not yet accepted; each test-top
    /// retries them (F-TOP-1).
    #[serde(default)]
    ungoverned: BTreeSet<String>,
    #[serde(default)]
    answers: BTreeMap<String, u16>,
    /// The "holds up" milli last stated per item (TECHNICAL 2).
    #[serde(default)]
    held: BTreeMap<String, u32>,
    #[serde(default)]
    holds_up: Option<String>,
    #[serde(default)]
    test_issue: Option<String>,
}
fn default_population() -> String {
    "people-first".into()
}
fn default_basis() -> String {
    "both".into()
}
fn population(name: &str) -> api::Population {
    match name {
        "people-first" => api::Population::PeopleFirst,
        "people" => api::Population::People,
        "agents" => api::Population::Agents,
        _ => api::Population::Both,
    }
}
fn population_name(value: &api::Population) -> &'static str {
    match value {
        api::Population::PeopleFirst => "people-first",
        api::Population::People => "people",
        api::Population::Agents => "agents",
        api::Population::Both => "both",
    }
}
/// A standing is placed by a score, or under people first by a sure place or the person's place.
fn placed(
    fused_milli: Option<u32>,
    certainty: &str,
    places: &[ranking::AuthorPlace],
    lens: &api::Lens,
) -> bool {
    fused_milli.is_some()
        || (lens.population == api::Population::PeopleFirst
            && (certainty == "sure"
                || places
                    .iter()
                    .any(|place| place.voice == "self" && place.place > 0)))
}

fn require_page() -> Result<(), String> {
    if caller::identity().map_err(|_| "caller_not_page")? == "page" {
        Ok(())
    } else {
        Err("caller_not_page".into())
    }
}
#[derive(Clone, PartialEq, Eq, Serialize, Deserialize)]
struct BoardHeader {
    id: String,
    source: String,
    space: String,
    scale: String,
    ranking: String,
}

impl From<&Board> for BoardHeader {
    fn from(board: &Board) -> Self {
        Self {
            id: board.id.clone(),
            source: board.source.clone(),
            space: board.space.clone(),
            scale: board.scale.clone(),
            ranking: board.ranking.clone(),
        }
    }
}

trait BoardStore {
    fn get(&mut self, key: &str) -> Result<Option<Vec<u8>>, String>;
    fn put(&mut self, key: &str, value: &[u8]) -> Result<(), String>;
    fn commit(&mut self) -> Result<(), String>;
}

struct HostBoardStore;

impl BoardStore for HostBoardStore {
    fn get(&mut self, key: &str) -> Result<Option<Vec<u8>>, String> {
        state::get(key).map_err(|_| "state_unavailable".into())
    }

    fn put(&mut self, key: &str, value: &[u8]) -> Result<(), String> {
        state::put(key, value).map_err(|_| "state_unavailable".into())
    }

    fn commit(&mut self) -> Result<(), String> {
        state::commit().map_err(commit_error)
    }
}

fn status_key(id: &str) -> String {
    format!("board-status:{id}")
}

fn statuses_in(
    store: &mut impl BoardStore,
    id: &str,
) -> Result<BTreeMap<String, ItemStatus>, String> {
    store
        .get(&status_key(id))?
        .map_or(Ok(BTreeMap::new()), |bytes| {
            serde_json::from_slice(&bytes).map_err(|_| "invalid_state".into())
        })
}

fn blocker_key(id: &str) -> String {
    format!("board-blockers:{id}")
}

fn blockers_in(
    store: &mut impl BoardStore,
    id: &str,
) -> Result<BTreeMap<(String, String), Blocker>, String> {
    let rows: Vec<Blocker> = store
        .get(&blocker_key(id))?
        .map_or(Ok(Vec::new()), |bytes| {
            serde_json::from_slice(&bytes).map_err(|_| "invalid_state".to_string())
        })?;
    Ok(rows
        .into_iter()
        .map(|row| ((row.blocker.clone(), row.blocked.clone()), row))
        .collect())
}

fn active_blockers(board: &Board) -> Vec<Blocker> {
    board
        .blockers
        .values()
        .filter(|row| {
            item_on_board(board, &row.blocker)
                && item_on_board(board, &row.blocked)
                && !done(board, &row.blocker)
                && !done(board, &row.blocked)
        })
        .cloned()
        .collect()
}

#[cfg(test)]
fn blocked_by(board: &Board, subject: &str) -> Vec<String> {
    active_blockers(board)
        .into_iter()
        .filter(|row| row.blocked == subject)
        .map(|row| row.blocker)
        .collect()
}

fn cycle_from(
    rows: &BTreeMap<(String, String), Blocker>,
    start: &str,
    goal: &str,
) -> Option<Vec<String>> {
    let mut edges: BTreeMap<&str, Vec<&str>> = BTreeMap::new();
    for (from, to) in rows.keys() {
        edges.entry(from).or_default().push(to);
    }
    let mut parents: BTreeMap<&str, Option<&str>> = BTreeMap::new();
    parents.insert(start, None);
    let mut queue = VecDeque::from([start]);
    while let Some(node) = queue.pop_front() {
        if node == goal {
            let mut path = Vec::new();
            let mut current = Some(node);
            while let Some(part) = current {
                path.push(part.to_string());
                current = *parents.get(part)?;
            }
            path.reverse();
            return Some(path);
        }
        for &next in edges.get(node).into_iter().flatten() {
            if !parents.contains_key(next) {
                parents.insert(next, Some(node));
                queue.push_back(next);
            }
        }
    }
    None
}

fn hidden_reason<'a>(board: &Board, row: &'a Blocker) -> Option<(&'static str, &'a str)> {
    for subject in [&row.blocker, &row.blocked] {
        if let Some(item) = board.items.iter().find(|item| item.subject == *subject)
            && item.gone
        {
            return Some(("gone", subject));
        }
        if done(board, subject) {
            return Some(("done", subject));
        }
    }
    None
}

fn write_blocker_in(
    store: &mut impl BoardStore,
    board: &Board,
    blocker: &str,
    blocked: &str,
    present: bool,
    by: &str,
    at: u64,
) -> Result<(), String> {
    let mut rows = blockers_in(store, &board.id)?;
    let key = (blocker.to_string(), blocked.to_string());
    if present {
        if rows.contains_key(&key)
            && (!item_on_board(board, blocker)
                || !item_on_board(board, blocked)
                || done(board, blocker)
                || done(board, blocked))
        {
            return Ok(());
        }
        if !item_on_board(board, blocker) {
            return Err(format!("item_not_on_board:{blocker}"));
        }
        if !item_on_board(board, blocked) {
            return Err(format!("item_not_on_board:{blocked}"));
        }
        if done(board, blocker) {
            return Err(format!("item_done:{blocker}"));
        }
        if done(board, blocked) {
            return Err(format!("item_done:{blocked}"));
        }
        if rows.len() >= 1024 && !rows.contains_key(&key) {
            let hidden = rows
                .values()
                .filter(|row| hidden_reason(board, row).is_some())
                .count();
            return Err(format!("blocker_limit:1024:{hidden}"));
        }
        let path = if blocker == blocked {
            Some(vec![blocked.to_string()])
        } else {
            cycle_from(&rows, blocked, blocker)
        };
        if let Some(path) = path {
            let ids = std::iter::once(blocker)
                .chain(path.iter().map(String::as_str))
                .collect::<Vec<_>>()
                .join(" -> ");
            let hidden = path
                .windows(2)
                .find_map(|edge| {
                    rows.get(&(edge[0].clone(), edge[1].clone()))
                        .and_then(|row| {
                            hidden_reason(board, row).map(|(reason, subject)| {
                                format!(
                                    ";hidden:{} -> {}:{reason}:{subject}",
                                    row.blocker, row.blocked
                                )
                            })
                        })
                })
                .unwrap_or_default();
            return Err(format!("blocker_cycle:{ids}{hidden}"));
        }
        rows.insert(
            key,
            Blocker {
                blocker: blocker.into(),
                blocked: blocked.into(),
                by: by.into(),
                at,
            },
        );
    } else {
        rows.remove(&key);
    }
    store.put(
        &blocker_key(&board.id),
        &serde_json::to_vec(&rows.into_values().collect::<Vec<_>>()).map_err(|_| "encode_error")?,
    )?;
    store.commit()
}

fn status_on<'a>(board: &'a Board, subject: &str) -> Option<&'a ItemStatus> {
    board.statuses.get(subject)
}

fn done(board: &Board, subject: &str) -> bool {
    status_on(board, subject).is_some_and(|status| status.value == "done")
}

fn write_status_in(
    store: &mut impl BoardStore,
    board: &Board,
    subject: &str,
    status: ItemStatus,
) -> Result<(), String> {
    if !board
        .items
        .iter()
        .any(|item| item.subject == subject && visible_item(board, item))
    {
        return Err("item_not_on_board".into());
    }
    if !matches!(
        status.value.as_str(),
        "none" | "start-requested" | "in-progress" | "done"
    ) {
        return Err("unknown_status".into());
    }
    let mut statuses = statuses_in(store, &board.id)?;
    statuses.insert(subject.into(), status);
    store.put(
        &status_key(&board.id),
        &serde_json::to_vec(&statuses).map_err(|_| "encode_error")?,
    )?;
    store.commit()
}

fn board_key(id: &str) -> String {
    format!("board-state:{id}")
}

fn index_in(store: &mut impl BoardStore) -> Result<Option<Vec<BoardHeader>>, String> {
    store
        .get("board-index")?
        .map(|bytes| serde_json::from_slice(&bytes).map_err(|_| "invalid_state".into()))
        .transpose()
}

fn legacy_boards_in(store: &mut impl BoardStore) -> Result<Vec<Board>, String> {
    store.get("boards")?.map_or(Ok(Vec::new()), |bytes| {
        serde_json::from_slice(&bytes).map_err(|_| "invalid_state".into())
    })
}

fn board_headers_in(store: &mut impl BoardStore) -> Result<Vec<BoardHeader>, String> {
    index_in(store)?.map_or_else(
        || {
            Ok(legacy_boards_in(store)?
                .iter()
                .map(BoardHeader::from)
                .collect())
        },
        Ok,
    )
}

fn board_headers() -> Result<Vec<BoardHeader>, String> {
    board_headers_in(&mut HostBoardStore)
}
fn commit_error(error: state::StateError) -> String {
    match error {
        state::StateError::Conflict => "conflict".into(),
        state::StateError::Refused(_) => "state_unavailable".into(),
    }
}
fn board_in(store: &mut impl BoardStore, id: &str) -> Result<Board, String> {
    if let Some(index) = index_in(store)? {
        if !index.iter().any(|entry| entry.id == id) {
            return Err("board_missing".into());
        }
        let bytes = store.get(&board_key(id))?.ok_or("invalid_state")?;
        let mut board: Board = serde_json::from_slice(&bytes).map_err(|_| "invalid_state")?;
        board.statuses = statuses_in(store, id)?;
        board.blockers = blockers_in(store, id)?;
        return Ok(board);
    }
    let mut board = legacy_boards_in(store)?
        .into_iter()
        .find(|board| board.id == id)
        .ok_or("board_missing")?;
    board.statuses = statuses_in(store, id)?;
    board.blockers = blockers_in(store, id)?;
    Ok(board)
}

fn board(id: &str) -> Result<Board, String> {
    board_in(&mut HostBoardStore, id)
}

fn update_in(store: &mut impl BoardStore, board: Board) -> Result<(), String> {
    let mut list = if let Some(mut index) = index_in(store)? {
        if let Some(header) = index.iter_mut().find(|entry| entry.id == board.id) {
            let next = BoardHeader::from(&board);
            let changed = *header != next;
            if changed {
                *header = next;
            }
            store.put(
                &board_key(&board.id),
                &serde_json::to_vec(&board).map_err(|_| "encode_error")?,
            )?;
            if changed {
                store.put(
                    "board-index",
                    &serde_json::to_vec(&index).map_err(|_| "encode_error")?,
                )?;
            }
            return store.commit();
        }
        index
    } else {
        let mut legacy = legacy_boards_in(store)?;
        if let Some(old) = legacy.iter_mut().find(|old| old.id == board.id) {
            *old = board.clone();
        } else {
            legacy.push(board.clone());
        }
        for existing in &legacy {
            store.put(
                &board_key(&existing.id),
                &serde_json::to_vec(existing).map_err(|_| "encode_error")?,
            )?;
        }
        let headers: Vec<_> = legacy.iter().map(BoardHeader::from).collect();
        store.put(
            "board-index",
            &serde_json::to_vec(&headers).map_err(|_| "encode_error")?,
        )?;
        return store.commit();
    };
    list.push(BoardHeader::from(&board));
    store.put(
        &board_key(&board.id),
        &serde_json::to_vec(&board).map_err(|_| "encode_error")?,
    )?;
    store.put(
        "board-index",
        &serde_json::to_vec(&list).map_err(|_| "encode_error")?,
    )?;
    store.commit()
}

fn update(board: Board) -> Result<(), String> {
    update_in(&mut HostBoardStore, board)
}
fn save_import_fields_in(
    store: &mut impl BoardStore,
    written: &Board,
    previous: &Board,
) -> Result<(), String> {
    for attempt in 0..3 {
        let mut current = board_in(store, &written.id)?;
        if current.items == written.items
            && current.active_keys == written.active_keys
            && current.pending == written.pending
            && current.registered == written.registered
        {
            return Ok(());
        }
        if current.items != previous.items
            || current.active_keys != previous.active_keys
            || current.pending != previous.pending
            || current.registered != previous.registered
        {
            return Err("conflict".into());
        }
        current.items = written.items.clone();
        current.active_keys = written.active_keys.clone();
        current.pending = written.pending.clone();
        current.registered = written.registered.clone();
        match update_in(store, current) {
            Err(error) if error == "conflict" && attempt < 2 => continue,
            result => return result,
        }
    }
    Err("conflict".into())
}
fn save_import_fields(written: &Board, previous: &Board) -> Result<(), String> {
    save_import_fields_in(&mut HostBoardStore, written, previous)
}
fn save_proposal_fields_in(
    store: &mut impl BoardStore,
    written: &Board,
    previous: &Board,
) -> Result<(), String> {
    for attempt in 0..3 {
        let mut current = board_in(store, &written.id)?;
        for row in &written.proposals {
            let old = previous
                .proposals
                .iter()
                .find(|old| old.key == row.key && old.index == row.index);
            if old.is_some_and(|old| old.draft_id == row.draft_id) {
                continue;
            }
            if let Some(saved) = current
                .proposals
                .iter_mut()
                .find(|saved| saved.key == row.key && saved.index == row.index)
            {
                if saved.subject != row.subject {
                    return Err("conflict".into());
                }
                saved.draft_id = row.draft_id.clone();
            } else {
                current.proposals.push(row.clone());
            }
        }
        match update_in(store, current) {
            Err(error) if error == "conflict" && attempt < 2 => continue,
            result => return result,
        }
    }
    Err("conflict".into())
}
fn save_proposal_fields(written: &Board, previous: &Board) -> Result<(), String> {
    save_proposal_fields_in(&mut HostBoardStore, written, previous)
}
fn save_legacy_fields_in(store: &mut impl BoardStore, written: &Board) -> Result<(), String> {
    for attempt in 0..3 {
        let mut current = board_in(store, &written.id)?;
        current.legacy_priors = written.legacy_priors.clone();
        current.legacy_holds = written.legacy_holds.clone();
        current.legacy_pending = written.legacy_pending;
        match update_in(store, current) {
            Err(error) if error == "conflict" && attempt < 2 => continue,
            result => return result,
        }
    }
    Err("conflict".into())
}
fn save_legacy_fields(written: &Board) -> Result<(), String> {
    save_legacy_fields_in(&mut HostBoardStore, written)
}
// A provider callback can finish after a reload. Save only the top-test fields it changed;
// its earlier snapshot must never put removed source items back on the board.
fn save_top_state_in(
    store: &mut impl BoardStore,
    written: &Board,
    previous: &Board,
) -> Result<(), String> {
    if written.questions == previous.questions
        && written.ungoverned == previous.ungoverned
        && written.answers == previous.answers
        && written.held == previous.held
        && written.holds_up == previous.holds_up
    {
        return Ok(());
    }
    let mut current = board_in(store, &written.id)?;
    let original = current.clone();
    for (subject, question) in &written.questions {
        if previous.questions.get(subject) != Some(question) && item_on_board(&current, subject) {
            current.questions.insert(subject.clone(), question.clone());
        }
    }
    for subject in written.ungoverned.difference(&previous.ungoverned) {
        if item_on_board(&current, subject) {
            current.ungoverned.insert(subject.clone());
        }
    }
    for subject in previous.ungoverned.difference(&written.ungoverned) {
        current.ungoverned.remove(subject);
    }
    for (subject, answer) in &written.answers {
        if previous.answers.get(subject) != Some(answer) && item_on_board(&current, subject) {
            current.answers.insert(subject.clone(), *answer);
        }
    }
    for (subject, milli) in &written.held {
        if previous.held.get(subject) != Some(milli) && item_on_board(&current, subject) {
            current.held.insert(subject.clone(), *milli);
        }
    }
    if written.holds_up != previous.holds_up {
        current.holds_up = written.holds_up.clone();
    }
    if current.questions == original.questions
        && current.ungoverned == original.ungoverned
        && current.answers == original.answers
        && current.held == original.held
        && current.holds_up == original.holds_up
    {
        return Ok(());
    }
    update_in(store, current)
}
fn save_top_state(written: &Board, previous: &Board) -> Result<(), String> {
    save_top_state_in(&mut HostBoardStore, written, previous)
}
fn rating_lens(lens: &api::Lens) -> rating::Lens {
    rating::Lens {
        population: match lens.population {
            api::Population::PeopleFirst => rating::Population::PeopleFirst,
            api::Population::People => rating::Population::People,
            api::Population::Agents => rating::Population::Agents,
            api::Population::Both => rating::Population::Both,
        },
        basis: match lens.basis.as_deref() {
            Some("opinion") => rating::BasisFilter::Opinions,
            Some("assessment") => rating::BasisFilter::Assessments,
            _ => rating::BasisFilter::Both,
        },
    }
}
fn ranking_lens(lens: &api::Lens) -> ranking::Lens {
    ranking::Lens {
        voices: match lens.population {
            api::Population::PeopleFirst => vec!["people-first".into()],
            api::Population::People => vec!["people".into()],
            api::Population::Agents => vec!["agents".into()],
            api::Population::Both => vec![],
        },
        basis: match lens.basis.as_deref() {
            Some("opinion") => "opinions",
            Some("assessment") => "assessments",
            _ => "both",
        }
        .into(),
        weights: vec![],
    }
}
fn legacy_lens() -> ranking::Lens {
    ranking_lens(&api::Lens {
        population: api::Population::Both,
        basis: Some("both".into()),
    })
}
struct Reconciled {
    items: Vec<Item>,
    added: Vec<String>,
    removed: Vec<String>,
}
fn reconcile(
    previous: &[Item],
    entries: Vec<source::Entry>,
    mut create: impl FnMut(&source::Entry) -> Result<String, String>,
) -> Result<Reconciled, String> {
    let by_key: BTreeMap<_, _> = previous.iter().map(|item| (&item.key, item)).collect();
    let mut next = Vec::new();
    let mut added = Vec::new();
    for entry in entries {
        if let Some(item) = by_key.get(&entry.key) {
            let mut item = (*item).clone();
            if item.gone {
                added.push(item.subject.clone());
            }
            item.title = entry.title;
            item.body = entry.body;
            item.link = entry.link;
            item.gone = false;
            next.push(item);
        } else {
            let subject = create(&entry)?;
            added.push(subject.clone());
            next.push(Item {
                key: entry.key,
                subject,
                title: entry.title,
                body: entry.body,
                link: entry.link,
                gone: false,
            });
        }
    }
    let mut removed = Vec::new();
    for item in previous {
        if !next.iter().any(|entry| entry.key == item.key) {
            let mut gone = item.clone();
            if item.key.starts_with("proposal:") || item.key.starts_with("board:") {
                next.push(gone);
                continue;
            }
            if !gone.gone {
                removed.push(gone.subject.clone());
            }
            gone.gone = true;
            next.push(gone);
        }
    }
    Ok(Reconciled {
        items: next,
        added,
        removed,
    })
}
async fn import_entries(board: &mut Board, markdown: &str) -> Result<(), String> {
    let entries = source::parse(&board.source, markdown)?;
    if entries.is_empty() {
        return Err("no_items".into());
    }
    if entries.iter().all(|entry| {
        board
            .items
            .iter()
            .any(|item| item.key == entry.key && board.registered.contains(&item.subject))
    }) {
        let next = reconcile(&board.items, entries, |_| Err("allocation_missing".into()))?;
        if !next.added.is_empty() {
            add_to_providers(board, &next.added).await?;
        }
        let before_retract = board.clone();
        retract_removed_priors(board, &next.removed).await?;
        if !next.removed.is_empty() {
            save_bridge_cache(board, &before_retract)?;
        }
        let before_remove = board.clone();
        remove_from_providers(board, &next.removed).await?;
        board.items = next.items;
        board.pending.clear();
        board.active_keys = board
            .items
            .iter()
            .filter(|item| !item.gone)
            .map(|item| item.key.clone())
            .collect();
        save_import_fields(board, &before_remove)?;
        return after_import(&board.id).await;
    }
    board.active_keys = entries.iter().map(|entry| entry.key.clone()).collect();
    board.pending = entries;
    update(board.clone())?;
    advance_import(board).await
}
/// Removes each subject from rating and ranking. A first open that one provider refused can leave
/// a subject in only the other, so `entry_missing` counts as already absent (TECHNICAL 7, R3.1).
async fn remove_from_providers(board: &Board, subjects: &[String]) -> Result<(), String> {
    let scale = board.scale.clone();
    let ranking = board.ranking.clone();
    remove_each(
        subjects,
        |subject| rating::remove(scale.clone(), vec![subject]),
        |subject| {
            let ranking = ranking.clone();
            async move { ranking_adapter::remove(&ranking, &[subject]).await }
        },
    )
    .await
}
fn absent(result: Result<(), String>) -> Result<(), String> {
    match result {
        Err(error) if error != "entry_missing" => Err(error),
        _ => Ok(()),
    }
}
async fn remove_each<FR, FK, RF, KF>(
    subjects: &[String],
    mut from_rating: FR,
    mut from_ranking: FK,
) -> Result<(), String>
where
    FR: FnMut(String) -> RF,
    FK: FnMut(String) -> KF,
    RF: Future<Output = Result<(), String>>,
    KF: Future<Output = Result<(), String>>,
{
    for subject in subjects {
        absent(from_rating(subject.clone()).await)?;
        absent(from_ranking(subject.clone()).await)?;
    }
    Ok(())
}
fn removed_from_source(item: &Item, active_keys: &[String]) -> bool {
    !item.key.starts_with("proposal:")
        && !item.key.starts_with("board:")
        && !active_keys.contains(&item.key)
}

fn visible_item(board: &Board, item: &Item) -> bool {
    !item.key.starts_with("board:") || board.registered.contains(&item.subject)
}

fn item_on_board(board: &Board, subject: &str) -> bool {
    board
        .items
        .iter()
        .any(|item| item.subject == subject && !item.gone && visible_item(board, item))
}

/// A refused board item stays private until both providers have accepted it.
async fn register_board_items(board: &mut Board) -> Result<(), String> {
    let pending: Vec<_> = board
        .items
        .iter()
        .filter(|item| item.key.starts_with("board:") && !board.registered.contains(&item.subject))
        .map(|item| item.subject.clone())
        .collect();
    for subject in pending {
        add_to_providers(board, std::slice::from_ref(&subject)).await?;
        *board = self::board(&board.id)?;
        if !board.registered.contains(&subject) {
            board.registered.push(subject);
            update(board.clone())?;
        }
    }
    Ok(())
}

fn validate_board_item(title: &str, body: &str, link: &str) -> Result<String, String> {
    let encoded = serde_json::to_string(&vec![serde_json::json!({"title": title, "body": body})])
        .map_err(|_| "invalid_item")?;
    let parsed = proposals::parse(&encoded).map_err(|_| "invalid_item")?;
    if link.len() > 2048
        || (!link.is_empty()
            && (!(link.starts_with("https://") || link.starts_with("http://"))
                || link.chars().any(|ch| ch.is_control() || ch.is_whitespace())
                || link.split("//").nth(1).is_none_or(str::is_empty)))
    {
        return Err("invalid_item".into());
    }
    Ok(parsed[0].title.clone())
}

async fn advance_import(board: &mut Board) -> Result<(), String> {
    let entries: Vec<_> = board.pending.iter().take(30).cloned().collect();
    // Save each allocation before another provider is called. A failed grant can
    // then resume with the same subject instead of allocating an orphan.
    let mut known = board.items.clone();
    for entry in &entries {
        if !known.iter().any(|item| item.key == entry.key) {
            let subject = attitudes::subject(
                board.space.clone(),
                ITEM_KIND.into(),
                entry.title.clone(),
                entry.body.clone(),
                vec![],
            )
            .await?;
            known.push(Item {
                key: entry.key.clone(),
                subject,
                title: entry.title.clone(),
                body: entry.body.clone(),
                link: entry.link.clone(),
                gone: false,
            });
            board.items = known.clone();
            update(board.clone())?;
        }
    }
    let to_register: Vec<_> = known
        .iter()
        .filter(|item| entries.iter().any(|entry| entry.key == item.key))
        .filter(|item| !board.registered.contains(&item.subject))
        .map(|item| item.subject.clone())
        .collect();
    if !to_register.is_empty() {
        register_pending(
            &mut board.registered,
            &to_register,
            ranking_adapter::add(&board.ranking, &to_register),
            rating::add(board.scale.to_owned(), to_register.to_owned()),
        )
        .await?;
    }
    for entry in &entries {
        if let Some(item) = known.iter_mut().find(|item| item.key == entry.key) {
            if item.gone {
                add_to_providers(board, std::slice::from_ref(&item.subject)).await?;
            }
            item.title = entry.title.clone();
            item.body = entry.body.clone();
            item.link = entry.link.clone();
            item.gone = false;
        }
    }
    board.items = known;
    board.pending.drain(..entries.len());
    let complete = board.pending.is_empty();
    if complete {
        let removed: Vec<_> = board
            .items
            .iter()
            .filter(|item| !item.gone && removed_from_source(item, &board.active_keys))
            .map(|item| item.subject.clone())
            .collect();
        retract_removed_priors(board, &removed).await?;
        if !removed.is_empty() {
            update(board.clone())?;
        }
        remove_from_providers(board, &removed).await?;
        for item in &mut board.items {
            if removed_from_source(item, &board.active_keys) {
                item.gone = true;
            }
        }
    }
    update(board.clone())?;
    if !complete {
        return Ok(());
    }
    after_import(&board.id).await
}
async fn retract_removed_priors(board: &mut Board, removed: &[String]) -> Result<(), String> {
    // Ranking refuses a prior retract once the entry is removed. Only priors triage stated are
    // retracted; the caller saves before removal so a retried import can resume safely.
    for subject in removed {
        if !board.bridged.contains_key(subject) {
            continue;
        }
        retract_unscored_prior(&mut board.bridged, subject, || {
            ranking_adapter::retract_prior(&board.ranking, subject)
        })
        .await?;
        board.pending_priors.remove(subject);
        board.bridge_parts.remove(subject);
        board.bridge_display.remove(subject);
    }
    // Ranking will refuse a preference retract after either endpoint leaves its entries.
    for (blocker, blocked) in preferences_touching_removed(&board.preferred_blockers, removed) {
        absent(ranking_adapter::retract_blocker(&board.ranking, &blocker, &blocked).await)?;
        board
            .pending_preferences
            .remove(&(blocker.clone(), blocked.clone()));
        board.preferred_blockers.remove(&(blocker, blocked));
    }
    Ok(())
}

fn preferences_touching_removed(
    preferred: &BTreeSet<(String, String)>,
    removed: &[String],
) -> Vec<(String, String)> {
    preferred
        .iter()
        .filter(|(blocker, blocked)| removed.contains(blocker) || removed.contains(blocked))
        .cloned()
        .collect()
}
/// Bridges the scores, then tests the top. A refused deliberation never fails the import: it is
/// kept as the board's `test-issue`, and `test-top` retries it.
async fn after_import(id: &str) -> Result<(), String> {
    let board = board(id)?;
    bridge_scores(&board.id, &board_lens(&board), false).await?;
    let _ = background_test_top(id).await;
    Ok(())
}
/// Internal score-to-prior path used by imports and rating events as well as the page export.
fn provider_issue(provider: &str, error: String, name_provider: bool) -> String {
    if name_provider {
        format!("{provider}: {error}")
    } else {
        error
    }
}
async fn bridge_scores(id: &str, lens: &api::Lens, name_provider: bool) -> Result<(), String> {
    bridge_scores_scope(id, lens, name_provider, None).await
}
async fn bridge_rate_subject(id: &str, lens: &api::Lens, subject: &str) -> Result<(), String> {
    bridge_scores_scope(id, lens, false, Some(subject)).await
}
async fn bridge_scores_scope(
    id: &str,
    lens: &api::Lens,
    name_provider: bool,
    only_subject: Option<&str>,
) -> Result<(), String> {
    for attempt in 0..12 {
        match bridge_scores_once(id, lens, name_provider, only_subject).await {
            Err(error) if error == "conflict" && attempt < 11 => {
                monotonic_clock::wait_for(20_000_000).await;
            }
            result => return result,
        }
    }
    Err("conflict".into())
}

async fn bridge_scores_once(
    id: &str,
    lens: &api::Lens,
    name_provider: bool,
    only_subject: Option<&str>,
) -> Result<(), String> {
    let board = self::board(id)?;
    let scores = rating::scores(board.scale.to_owned(), rating_lens(lens))
        .await
        .map_err(|error| provider_issue("Rating", error, name_provider))?;
    // A score event may have started before a status or relation call committed. Use the
    // state after the provider read so that its late reply cannot restore an old graph.
    let mut board = self::board(id)?;
    let work = scoped_bridge_work(&board, &scores, only_subject);
    let before = board.clone();
    record_bridge_intent(&mut board, &work);
    if !same_bridge_cache(&before, &board) {
        save_bridge_cache(&board, &before)?;
    }
    let intent = board.clone();
    let result = if only_subject.is_some() {
        apply_carried_priors(&mut board, &work, name_provider).await
    } else {
        apply_bridge(&mut board, &work, name_provider).await
    };
    if !same_bridge_cache(&intent, &board) {
        save_bridge_cache(&board, &intent)?;
    }
    result
}

fn same_bridge_cache(left: &Board, right: &Board) -> bool {
    left.bridged == right.bridged
        && left.pending_priors == right.pending_priors
        && left.bridge_parts == right.bridge_parts
        && left.bridge_display == right.bridge_display
        && left.preferred_blockers == right.preferred_blockers
        && left.pending_preferences == right.pending_preferences
}

fn save_bridge_cache(written: &Board, previous: &Board) -> Result<(), String> {
    save_bridge_cache_in(&mut HostBoardStore, written, previous)
}

fn save_bridge_cache_in(
    store: &mut impl BoardStore,
    written: &Board,
    previous: &Board,
) -> Result<(), String> {
    // Ranking emits its own change events during the batch. Retry only the one cache save,
    // preserving other board fields that those events may have changed.
    for attempt in 0..3 {
        let mut current = board_in(store, &written.id)?;
        if current.statuses != written.statuses
            || current.blockers != written.blockers
            || current.items != written.items
            || current.active_keys != written.active_keys
            || !same_bridge_cache(&current, previous)
        {
            repair_conflicted_bridge_result_in(store, written, previous)?;
            return Err("conflict".into());
        }
        current.bridged = written.bridged.clone();
        current.pending_priors = written.pending_priors.clone();
        current.bridge_parts = written.bridge_parts.clone();
        current.bridge_display = written.bridge_display.clone();
        current.preferred_blockers = written.preferred_blockers.clone();
        current.pending_preferences = written.pending_preferences.clone();
        match update_in(store, current) {
            Err(error) if error == "conflict" && attempt < 2 => continue,
            Err(error) if error == "conflict" => {
                repair_conflicted_bridge_result_in(store, written, previous)?;
                return Err(error);
            }
            result => return result,
        }
    }
    Err("conflict".into())
}

/// A Ranking call can land after another pass has saved a newer cache. Record the successful
/// call against that newer cache before retrying, so no accepted statement is silently lost.
fn repair_conflicted_bridge_result_in(
    store: &mut impl BoardStore,
    written: &Board,
    previous: &Board,
) -> Result<(), String> {
    let stated_priors: Vec<_> = previous
        .pending_priors
        .difference(&written.pending_priors)
        .filter(|subject| written.bridged.contains_key(*subject))
        .cloned()
        .collect();
    let retracted_priors: Vec<_> = previous
        .bridged
        .keys()
        .filter(|subject| !written.bridged.contains_key(*subject))
        .cloned()
        .collect();
    let stated_preferences: Vec<_> = previous
        .pending_preferences
        .difference(&written.pending_preferences)
        .filter(|pair| written.preferred_blockers.contains(*pair))
        .cloned()
        .collect();
    let retracted_preferences: Vec<_> = previous
        .preferred_blockers
        .difference(&written.preferred_blockers)
        .cloned()
        .collect();
    if stated_priors.is_empty()
        && retracted_priors.is_empty()
        && stated_preferences.is_empty()
        && retracted_preferences.is_empty()
    {
        return Ok(());
    }
    for attempt in 0..3 {
        let mut current = board_in(store, &written.id)?;
        let before = current.clone();
        for subject in &stated_priors {
            let stated = written.bridged[subject];
            match current.bridged.get(subject) {
                Some(wanted) if *wanted != stated => {
                    current.pending_priors.insert(subject.clone());
                }
                None => {
                    // This pass planted a prior after the item left. Keep it for retract.
                    current.bridged.insert(subject.clone(), stated);
                }
                _ => {}
            }
        }
        for subject in &retracted_priors {
            if current.bridged.contains_key(subject) {
                current.pending_priors.insert(subject.clone());
            }
        }
        let wanted: BTreeSet<_> = active_blockers(&current)
            .into_iter()
            .map(|row| (row.blocker, row.blocked))
            .collect();
        for pair in &stated_preferences {
            current.preferred_blockers.insert(pair.clone());
            if wanted.contains(pair) {
                current.pending_preferences.insert(pair.clone());
            } else {
                // The next pass sees an unwanted recorded preference and retracts it.
                current.pending_preferences.remove(pair);
            }
        }
        for pair in &retracted_preferences {
            if wanted.contains(pair) {
                current.preferred_blockers.insert(pair.clone());
                current.pending_preferences.insert(pair.clone());
            } else {
                current.preferred_blockers.remove(pair);
                current.pending_preferences.remove(pair);
            }
        }
        if same_bridge_cache(&current, &before) {
            return Ok(());
        }
        match update_in(store, current) {
            Err(error) if error == "conflict" && attempt < 2 => continue,
            result => return result,
        }
    }
    Err("conflict".into())
}

struct BridgeWork {
    carried: Vec<(String, CarriedPrior)>,
    scored: BTreeSet<String>,
    wanted: BTreeSet<(String, String)>,
}

fn scoped_bridge_work(
    board: &Board,
    scores: &[rating::ScoreRow],
    only_subject: Option<&str>,
) -> BridgeWork {
    let mut work = bridge_work(board, scores);
    if let Some(subject) = only_subject {
        work.carried.retain(|(key, _)| key == subject);
        work.wanted.clear();
    }
    work
}

fn bridge_work(board: &Board, scores: &[rating::ScoreRow]) -> BridgeWork {
    let active = active_blockers(board);
    let links: Vec<_> = active
        .iter()
        .map(|row| (row.blocker.as_str(), row.blocked.as_str()))
        .collect();
    let graph = blocker_graph(&links);
    let values: BTreeMap<&str, u64> = scores
        .iter()
        .filter(|row| {
            row.score.is_some() && item_on_board(board, &row.subject) && !done(board, &row.subject)
        })
        .filter_map(|row| {
            row.value
                .map(|value| (row.subject.as_str(), score_milli(value)))
        })
        .collect();
    let scored: BTreeSet<_> = scores
        .iter()
        .filter(|row| {
            row.score.is_some() && item_on_board(board, &row.subject) && !done(board, &row.subject)
        })
        .map(|row| row.subject.clone())
        .collect();
    let mut carried_rows = Vec::new();
    for row in scores {
        if !item_on_board(board, &row.subject) || done(board, &row.subject) {
            continue;
        }
        if let Some(score) = row.score {
            let reachable = if board.effort_scale {
                unlocked_value(&row.subject, &graph, &values)
            } else {
                0
            };
            let carried = carried_prior(
                score,
                row.override_value,
                row.value,
                row.factor,
                row.cost,
                reachable,
                board.effort_scale,
            );
            carried_rows.push((row.subject.clone(), carried));
        }
    }
    BridgeWork {
        carried: carried_rows,
        scored,
        wanted: active
            .into_iter()
            .map(|row| (row.blocker, row.blocked))
            .collect(),
    }
}

fn record_bridge_intent(board: &mut Board, work: &BridgeWork) {
    for (subject, carried) in &work.carried {
        if needs_prior(board, subject, carried.milli) {
            board.bridged.insert(subject.clone(), carried.milli);
            board.pending_priors.insert(subject.clone());
        }
    }
    if board.effort_scale {
        for pair in work
            .wanted
            .difference(&board.preferred_blockers)
            .cloned()
            .collect::<Vec<_>>()
        {
            board.preferred_blockers.insert(pair.clone());
            board.pending_preferences.insert(pair);
        }
    }
}

fn record_unchanged(board: &mut Board, key: &str, carried: &CarriedPrior) {
    if board.effort_scale {
        board
            .bridge_parts
            .insert(key.into(), (carried.own, carried.unlocked));
        board.bridge_display.insert(key.into(), carried.score);
    }
}

async fn apply_bridge(
    board: &mut Board,
    work: &BridgeWork,
    name_provider: bool,
) -> Result<(), String> {
    apply_carried_priors(board, work, name_provider).await?;
    for subject in board
        .bridged
        .keys()
        .filter(|subject| !work.scored.contains(*subject))
        .cloned()
        .collect::<Vec<_>>()
    {
        retract_unscored_prior(&mut board.bridged, &subject, || {
            ranking_adapter::retract_prior(&board.ranking, &subject)
        })
        .await
        .map_err(|error| provider_issue("Ranking", error, name_provider))?;
        board.pending_priors.remove(&subject);
        board.bridge_parts.remove(&subject);
        board.bridge_display.remove(&subject);
    }
    if board.effort_scale {
        for (blocker, blocked) in board
            .preferred_blockers
            .difference(&work.wanted)
            .cloned()
            .collect::<Vec<_>>()
        {
            absent(ranking_adapter::retract_blocker(&board.ranking, &blocker, &blocked).await)
                .map_err(|error| provider_issue("Ranking", error, name_provider))?;
            board
                .pending_preferences
                .remove(&(blocker.clone(), blocked.clone()));
            board.preferred_blockers.remove(&(blocker, blocked));
        }
        for (blocker, blocked) in work
            .wanted
            .intersection(&board.pending_preferences)
            .cloned()
            .collect::<Vec<_>>()
        {
            ranking_adapter::state_blocker(&board.ranking, &blocker, &blocked)
                .await
                .map_err(|error| provider_issue("Ranking", error, name_provider))?;
            board.pending_preferences.remove(&(blocker, blocked));
        }
    }
    Ok(())
}
async fn apply_carried_priors(
    board: &mut Board,
    work: &BridgeWork,
    name_provider: bool,
) -> Result<(), String> {
    let ranking = board.ranking.clone();
    let scale = board.scale.clone();
    let effort = board.effort_scale;
    apply_carried_priors_with(
        board,
        work,
        name_provider,
        move |key, milli, own, unlocked| {
            let ranking = ranking.clone();
            let scale = scale.clone();
            async move {
                if effort && unlocked > 0 {
                    ranking_adapter::state_unlocked_prior(
                        &ranking, &key, milli, &scale, own, unlocked,
                    )
                    .await
                } else {
                    ranking_adapter::state_prior(&ranking, &key, milli, &scale).await
                }
            }
        },
    )
    .await
}
async fn apply_carried_priors_with<State, StateFuture>(
    board: &mut Board,
    work: &BridgeWork,
    name_provider: bool,
    mut state: State,
) -> Result<(), String>
where
    State: FnMut(String, u32, u64, u64) -> StateFuture,
    StateFuture: Future<Output = Result<(), String>>,
{
    for (key, carried) in &work.carried {
        if !board.pending_priors.contains(key) {
            // Kept boards already have this prior. Its number was accepted before this
            // cache existed. Ranking's source may lag while the milli stays unchanged.
            record_unchanged(board, key, carried);
            continue;
        }
        let result = state(key.clone(), carried.milli, carried.own, carried.unlocked).await;
        result.map_err(|error| provider_issue("Ranking", error, name_provider))?;
        board.pending_priors.remove(key);
        record_unchanged(board, key, carried);
    }
    Ok(())
}
async fn retract_unscored_prior<Retract, FutureResult>(
    bridged: &mut BTreeMap<String, u32>,
    subject: &str,
    retract: Retract,
) -> Result<(), String>
where
    Retract: FnOnce() -> FutureResult,
    FutureResult: Future<Output = Result<(), String>>,
{
    absent(retract().await)?;
    bridged.remove(subject);
    Ok(())
}
/// Old boards stored cache entries for drafts. Replay each saved value once as triage.
async fn migrate_bridges(board: &mut Board) -> Result<(), String> {
    if board.direct_bridges {
        return Ok(());
    }
    let self_mod = caller::self_identity().map_err(|_| "caller_unavailable".to_string())?;
    if !board.legacy_scanned {
        let mut priors = Vec::new();
        let mut holds = Vec::new();
        let mut pending = ranking::pending_drafts(board.ranking.clone())
            .await
            .map_err(|error| provider_issue("Ranking", error, true))?
            .iter()
            .any(|row| row.source == format!("{self_mod}: rating scores@1 {}", board.scale));
        let lens = legacy_lens();
        for item in board.items.iter().filter(|item| !item.gone) {
            for row in ranking::inspect(board.ranking.clone(), item.subject.clone(), lens.clone())
                .await
                .map_err(|error| provider_issue("Ranking", error, true))?
            {
                if row.voice == "self"
                    && row.author == "self"
                    && row.state == "stated"
                    && board.bridged.contains_key(&item.subject)
                    && old_prior_source(&row.value, &board.scale, &self_mod)
                {
                    priors.push(item.subject.clone());
                    break;
                }
            }
            if let Some(dimension) = &board.holds_up {
                for row in rating::inspect(
                    board.scale.clone(),
                    item.subject.clone(),
                    Some(dimension.clone()),
                )
                .await
                .map_err(|error| provider_issue("Rating", error, true))?
                {
                    if row.state == "draft"
                        && board.questions.get(&item.subject).is_some_and(|question| {
                            old_pending_hold_source(&row.source, &self_mod, question)
                        })
                    {
                        pending = true;
                    }
                    if row.voice == "self"
                        && row.author == "self"
                        && row.state == "stated"
                        && board.held.contains_key(&item.subject)
                        && board.questions.contains_key(&item.subject)
                        && old_hold_source(&row.source)
                    {
                        holds.push(item.subject.clone());
                        break;
                    }
                }
            }
        }
        record_legacy_scan(board, priors, holds, pending);
        update(board.clone())?;
    }
    if !board.legacy_cleared {
        clear_legacy_cache(board);
        update(board.clone())?;
    }
    bridge_scores(&board.id, &board_lens(board), true).await?;
    *board = self::board(&board.id)?;
    for (subject, answer) in board.answers.clone() {
        let milli = holds_up_milli(answer);
        if !needs_hold_replay(board, &subject, milli) {
            continue;
        }
        let Some(question) = board.questions.get(&subject).cloned() else {
            continue;
        };
        let dimension = holds_up_dimension(board)
            .await
            .map_err(|error| provider_issue("Rating", error, true))?;
        send_holds_up(
            rating::rate_as,
            board.scale.clone(),
            subject.clone(),
            dimension,
            milli,
            &question,
        )
        .await
        .map_err(|error| provider_issue("Rating", error, true))?;
        board.held.insert(subject, milli);
        update(board.clone())?;
    }
    board.direct_bridges = true;
    board.legacy_issue = None;
    update(board.clone())
}
fn record_legacy_scan(board: &mut Board, priors: Vec<String>, holds: Vec<String>, pending: bool) {
    board.legacy_priors = priors;
    board.legacy_holds = holds;
    board.legacy_pending = pending;
    board.legacy_scanned = true;
}
fn clear_legacy_cache(board: &mut Board) {
    if !board.legacy_cleared {
        board.bridged.clear();
        board.held.clear();
        board.legacy_cleared = true;
    }
}
fn needs_hold_replay(board: &Board, subject: &str, milli: u32) -> bool {
    board.held.get(subject) != Some(&milli)
}
fn legacy_targets(board: &Board, recorded: &[String]) -> BTreeSet<String> {
    let mut subjects: BTreeSet<_> = recorded.iter().cloned().collect();
    if board.legacy_pending {
        subjects.extend(
            board
                .items
                .iter()
                .filter(|item| item_on_board(board, &item.subject))
                .map(|item| item.subject.clone()),
        );
    }
    subjects
}
fn old_pending_hold_source(source: &str, self_mod: &str, question: &str) -> bool {
    source == format!("caller:{self_mod}; deliberation answer@1 {question}")
}
async fn legacy_pending_now(board: &Board, self_mod: &str) -> Result<bool, String> {
    let ranking_pending = ranking::pending_drafts(board.ranking.clone())
        .await?
        .iter()
        .any(|row| row.source == format!("{self_mod}: rating scores@1 {}", board.scale));
    if ranking_pending {
        return Ok(true);
    }
    if let Some(dimension) = &board.holds_up {
        for (subject, question) in &board.questions {
            if rating::inspect(
                board.scale.clone(),
                subject.clone(),
                Some(dimension.clone()),
            )
            .await?
            .iter()
            .any(|row| {
                row.state == "draft" && old_pending_hold_source(&row.source, self_mod, question)
            }) {
                return Ok(true);
            }
        }
    }
    Ok(false)
}
async fn refresh_legacy_pending(board: &mut Board) -> Result<(), String> {
    if !board.legacy_pending {
        return Ok(());
    }
    let self_mod = caller::self_identity().map_err(|_| "caller_unavailable".to_string())?;
    let pending = legacy_pending_now(board, &self_mod).await?;
    if !pending {
        refresh_legacy(board).await?;
    }
    Ok(())
}
async fn refresh_legacy(board: &mut Board) -> Result<(), String> {
    if board.legacy_priors.is_empty() && board.legacy_holds.is_empty() && !board.legacy_pending {
        return Ok(());
    }
    let mut priors = Vec::new();
    let self_mod = caller::self_identity().map_err(|_| "caller_unavailable".to_string())?;
    let lens = legacy_lens();
    for subject in legacy_targets(board, &board.legacy_priors) {
        if ranking::inspect(board.ranking.clone(), subject.clone(), lens.clone())
            .await?
            .iter()
            .any(|row| {
                row.voice == "self"
                    && row.author == "self"
                    && row.state == "stated"
                    && old_prior_source(&row.value, &board.scale, &self_mod)
            })
        {
            priors.push(subject);
        }
    }
    let mut holds = Vec::new();
    if let Some(dimension) = &board.holds_up {
        for subject in legacy_targets(board, &board.legacy_holds) {
            if rating::inspect(
                board.scale.clone(),
                subject.clone(),
                Some(dimension.clone()),
            )
            .await?
            .iter()
            .any(|row| {
                row.voice == "self"
                    && row.author == "self"
                    && row.state == "stated"
                    && board.answers.contains_key(&subject)
                    && board.questions.contains_key(&subject)
                    && old_hold_source(&row.source)
            }) {
                holds.push(subject);
            }
        }
    }
    let pending = if board.legacy_pending {
        legacy_pending_now(board, &self_mod).await?
    } else {
        false
    };
    if priors != board.legacy_priors
        || holds != board.legacy_holds
        || pending != board.legacy_pending
    {
        board.legacy_priors = priors;
        board.legacy_holds = holds;
        board.legacy_pending = pending;
        save_legacy_fields(board)?;
    }
    Ok(())
}
fn old_prior_source(value: &[u8], scale: &str, self_mod: &str) -> bool {
    serde_json::from_slice::<serde_json::Value>(value)
        .ok()
        .is_some_and(|value| {
            value["source"]
                .as_str()
                .is_some_and(|source| source == format!("{self_mod}: rating scores@1 {scale}"))
        })
}
fn old_hold_source(source: &str) -> bool {
    source.starts_with("agent-assisted:")
}
/// The items of the top that have no deliberation yet, in order (F-TOP-1). An item that left the
/// top keeps its question, so on re-entry it is not opened again (F-TOP-3).
fn entering_top(order: &[String], questions: &BTreeMap<String, String>) -> Vec<String> {
    order
        .iter()
        .take(TOP)
        .filter(|subject| !questions.contains_key(*subject))
        .cloned()
        .collect()
}
/// The answer-to-rating bridge: an answer of `p` per mille rates "holds up" `1000 + 8 · p` milli.
fn holds_up_milli(per_mille: u16) -> u32 {
    1000 + 8 * u32::from(per_mille.min(1000))
}
/// A crux's priority in per-mille: C4's value of information is at most 2 per root (TECHNICAL 3).
fn crux_priority(voi: f64) -> u32 {
    if voi.is_finite() {
        (voi * 500.0).round().clamp(0.0, 1000.0) as u32
    } else {
        0
    }
}
#[cfg(test)]
mod s610_tests {
    use super::*;

    // F-OUT-3: the read lists placed items first and preserves active unplaced items.
    #[test]
    fn ac1_f_out_3_read_order_matches_page_order() {
        let board = Board {
            items: vec![
                Item {
                    key: "a".into(),
                    subject: "a".into(),
                    title: "Alpha".into(),
                    body: "private".into(),
                    link: "https://example.test/a".into(),
                    gone: false,
                },
                Item {
                    key: "b".into(),
                    subject: "b".into(),
                    title: "Beta".into(),
                    body: "private".into(),
                    link: "https://example.test/b".into(),
                    gone: false,
                },
                Item {
                    key: "c".into(),
                    subject: "c".into(),
                    title: "Gone".into(),
                    body: "private".into(),
                    link: "https://example.test/c".into(),
                    gone: true,
                },
            ],
            ..Board::default()
        };
        let rows = order_entries(&board, &[("b".into(), "sure".into())]);
        assert_eq!(rows.len(), 2);
        assert_eq!(
            (&rows[0].title, rows[0].place),
            (&"Beta".to_string(), Some(1))
        );
        assert_eq!(
            (&rows[1].title, rows[1].place),
            (&"Alpha".to_string(), None)
        );
        assert_eq!(rows[1].sureness, "not placed yet");
        assert_eq!(rows[0].link, "https://example.test/b");
    }

    #[test]
    fn read_order_keeps_standings_order_and_default_sureness() {
        let item = |key: &str, gone| Item {
            key: key.into(),
            subject: key.into(),
            title: key.to_uppercase(),
            body: String::new(),
            link: format!("l/{key}"),
            gone,
        };
        let board = Board {
            items: vec![
                item("a", false),
                item("b", false),
                item("c", false),
                item("g", true),
            ],
            ..Board::default()
        };
        let placed: Vec<(String, String)> = [
            ("c", ""),
            ("x", "sure"),
            ("g", "sure"),
            ("a", "sure"),
            ("c", "sure"),
        ]
        .into_iter()
        .map(|(s, c)| (s.into(), c.into()))
        .collect();
        let rows = order_entries(&board, &placed);
        let got: Vec<_> = rows
            .iter()
            .map(|r| {
                (
                    r.title.as_str(),
                    r.link.as_str(),
                    r.place,
                    r.sureness.as_str(),
                )
            })
            .collect();
        assert_eq!(
            got,
            [
                ("C", "l/c", Some(1), "likely"),
                ("A", "l/a", Some(2), "sure"),
                ("B", "l/b", None, "not placed yet")
            ]
        );
    }

    #[test]
    fn board_lens_uses_saved_population() {
        let fresh = Board {
            population: default_population(),
            ..Board::default()
        };
        assert!(matches!(
            board_lens(&fresh).population,
            api::Population::PeopleFirst
        )); // F-AGT-2
        assert_eq!(ranking_lens(&board_lens(&fresh)).voices, ["people-first"]);
        assert!(matches!(
            rating_lens(&board_lens(&fresh)).population,
            rating::Population::PeopleFirst
        ));
        let mut board = Board {
            population: "people".into(),
            ..Board::default()
        };
        assert!(matches!(
            board_lens(&board).population,
            api::Population::People
        ));
        board.population = "agents".into();
        assert!(matches!(
            board_lens(&board).population,
            api::Population::Agents
        ));
        board.population = "both".into();
        assert!(matches!(
            board_lens(&board).population,
            api::Population::Both
        ));
    }

    #[test]
    fn s618_ac1_move_states_two_new_neighbours_f_agt_2() {
        let order = vec!["a".into(), "b".into(), "c".into(), "d".into()];
        assert_eq!(
            move_relations(&order, "d", "a", "b"),
            Ok(vec![("a".into(), "d".into()), ("d".into(), "b".into())])
        );
        assert_eq!(
            move_relations(&order, "d", "", "a"),
            Ok(vec![("d".into(), "a".into())])
        );
        assert_eq!(
            move_relations(&order, "d", "a", "c"),
            Err("invalid_move".into())
        );
        assert_eq!(
            move_relations(
                &["a".into(), "c".into(), "b".into(), "d".into()],
                "a",
                "b",
                "c"
            ),
            Err("invalid_move".into())
        );
        assert_eq!(
            move_relations(&order, "d", "c", "a"),
            Err("invalid_move".into())
        );
        assert_eq!(
            move_relations(&order, "x", "", "a"),
            Err("invalid_move".into())
        );
        assert_eq!(
            move_relations(&order, "a", "d", ""),
            Ok(vec![("d".into(), "a".into())])
        );
        assert_eq!(
            move_relations(&order, "b", "", ""),
            Err("invalid_move".into())
        );
    }

    #[test]
    fn s618_r2_f2_1_scored_sure_or_personal_places_are_placed() {
        let people_first = api::Lens {
            population: api::Population::PeopleFirst,
            basis: None,
        };
        let both = api::Lens {
            population: api::Population::Both,
            basis: None,
        };
        let own = ranking::AuthorPlace {
            voice: "self".into(),
            place: 2,
            tier: String::new(),
        };
        let agent = ranking::AuthorPlace {
            voice: "agent:other".into(),
            place: 1,
            tier: String::new(),
        };
        assert!(!placed(None, "", &[], &people_first));
        assert!(placed(None, "sure", &[], &people_first));
        assert!(placed(None, "", std::slice::from_ref(&own), &people_first));
        assert!(!placed(None, "", &[agent], &people_first));
        assert!(!placed(None, "", std::slice::from_ref(&own), &both));
        assert!(!placed(None, "sure", &[], &both));
        assert!(placed(Some(0), "", &[], &both));
        assert_eq!(
            population_name(&api::Population::PeopleFirst),
            "people-first"
        );
    }

    #[test]
    fn s618_r1_p1_2_basis_reaches_both_providers() {
        let opinions = api::Lens {
            population: api::Population::PeopleFirst,
            basis: Some("opinion".into()),
        };
        assert!(matches!(
            rating_lens(&opinions).basis,
            rating::BasisFilter::Opinions
        ));
        assert_eq!(ranking_lens(&opinions).basis, "opinions");
    }
}

#[cfg(test)]
mod s621_tests {
    use super::*;

    #[test]
    fn ac2_invalid_board_item_fields_are_refused() {
        assert_eq!(
            validate_board_item("  ", "", ""),
            Err("invalid_item".into())
        );
        assert_eq!(
            validate_board_item(&"x".repeat(201), "", ""),
            Err("invalid_item".into())
        );
        assert_eq!(
            validate_board_item("Ok", &"x".repeat(4097), ""),
            Err("invalid_item".into())
        );
        assert_eq!(
            validate_board_item("Ok", "", "javascript:alert(1)"),
            Err("invalid_item".into())
        );
        assert_eq!(
            validate_board_item(" Ok ", "", "https://example.test/x"),
            Ok("Ok".into())
        );
    }

    #[test]
    fn ac3_reload_keeps_board_made_item_active() {
        let made = Item {
            key: "board:item:2".into(),
            subject: "item:2".into(),
            title: "Made".into(),
            body: "".into(),
            link: "".into(),
            gone: false,
        };
        let next = reconcile(&[made], vec![], |_| Err("unexpected".into())).expect("reconcile");
        assert!(!next.items[0].gone);
        assert!(next.removed.is_empty());
    }

    #[test]
    fn ac4_read_order_lists_board_made_item() {
        let board = Board {
            items: vec![Item {
                key: "board:item:2".into(),
                subject: "item:2".into(),
                title: "Made".into(),
                body: "".into(),
                link: "https://example.test".into(),
                gone: false,
            }],
            registered: vec!["item:2".into()],
            ..Board::default()
        };
        let rows = order_entries(&board, &[("item:2".into(), "sure".into())]);
        assert_eq!(
            (
                rows[0].title.as_str(),
                rows[0].link.as_str(),
                rows[0].place,
                rows[0].sureness.as_str()
            ),
            ("Made", "https://example.test", Some(1), "sure")
        );
    }

    #[test]
    fn r1_1_refused_board_item_is_hidden_until_registered() {
        let board = Board {
            items: vec![Item {
                key: "board:item:2".into(),
                subject: "item:2".into(),
                title: "Pending".into(),
                body: "".into(),
                link: "".into(),
                gone: false,
            }],
            ..Board::default()
        };
        assert!(order_entries(&board, &[]).is_empty());
        assert!(!visible_item(&board, &board.items[0]));
        assert!(!item_on_board(&board, "item:2")); // S623 AC1 F-ITM-7
        let ready = Board {
            registered: vec!["item:2".into()],
            ..board
        };
        assert_eq!(order_entries(&ready, &[])[0].title, "Pending");
        assert!(item_on_board(&ready, "item:2")); // S623 AC1 F-ITM-7
        assert!(!item_on_board(&ready, "item:other"));
    }

    #[test]
    fn ac5_older_board_decodes() {
        let board: Board = serde_json::from_str(r#"{"id":"board:old","source":"old.md","space":"s","scale":"scale:1","ranking":"ranking:1","items":[{"key":"source:a","subject":"item:1","title":"Old","body":"","link":"","gone":false}],"rater_profile":null,"comparer_profile":null}"#).expect("old board");
        assert_eq!(board.items[0].title, "Old");
        assert!(!board.items[0].key.starts_with("board:"));
    }
}

/// The active board rows in standings order, followed by unplaced items (TECHNICAL 9.1).
fn order_entries(board: &Board, placed: &[(String, String)]) -> Vec<api::OrderEntry> {
    let mut blockers_by_item: BTreeMap<String, Vec<String>> = BTreeMap::new();
    for row in active_blockers(board) {
        blockers_by_item
            .entry(row.blocked)
            .or_default()
            .push(row.blocker);
    }
    let active: BTreeMap<_, _> = board
        .items
        .iter()
        .filter(|item| !item.gone && !done(board, &item.subject) && visible_item(board, item))
        .map(|item| (item.subject.as_str(), item))
        .collect();
    let mut seen = BTreeSet::new();
    let mut entries = Vec::new();
    for (subject, sureness) in placed {
        if let Some(item) = active.get(subject.as_str())
            && seen.insert(subject.as_str())
        {
            entries.push(api::OrderEntry {
                subject: item.subject.clone(),
                blocked_by: blockers_by_item.get(subject).cloned().unwrap_or_default(),
                status: status_on(board, subject)
                    .filter(|status| status.value != "none")
                    .map(|status| status.value.clone()),
                title: item.title.clone(),
                link: item.link.clone(),
                place: Some(entries.len() as u32 + 1),
                sureness: if sureness.is_empty() {
                    "likely".into()
                } else {
                    sureness.clone()
                },
            });
        }
    }
    for item in board
        .items
        .iter()
        .filter(|item| !item.gone && !done(board, &item.subject) && visible_item(board, item))
    {
        if !seen.contains(item.subject.as_str()) {
            entries.push(api::OrderEntry {
                subject: item.subject.clone(),
                blocked_by: blockers_by_item
                    .get(&item.subject)
                    .cloned()
                    .unwrap_or_default(),
                status: status_on(board, &item.subject)
                    .filter(|status| status.value != "none")
                    .map(|status| status.value.clone()),
                title: item.title.clone(),
                link: item.link.clone(),
                place: None,
                sureness: "not placed yet".into(),
            });
        }
    }
    entries
}

/// The board's saved lens for provider reads (TECHNICAL 9.1).
fn board_lens(board: &Board) -> api::Lens {
    api::Lens {
        population: population(&board.population),
        basis: Some(if board.basis.is_empty() {
            default_basis()
        } else {
            board.basis.clone()
        }),
    }
}
/// A board drag states only its two new neighbour relations (F-AGT-2).
fn move_relations(
    order: &[String],
    subject: &str,
    before: &str,
    after: &str,
) -> Result<Vec<(String, String)>, String> {
    if !order.iter().any(|item| item == subject) {
        return Err("invalid_move".into());
    }
    let remaining: Vec<_> = order
        .iter()
        .filter(|item| item.as_str() != subject)
        .collect();
    let position = if before.is_empty() {
        0
    } else {
        remaining
            .iter()
            .position(|item| item.as_str() == before)
            .ok_or("invalid_move")?
            + 1
    };
    if before == after
        || remaining
            .get(position)
            .map(|item| item.as_str())
            .unwrap_or("")
            != after
    {
        return Err("invalid_move".into());
    }
    let mut relations = Vec::new();
    if !before.is_empty() {
        relations.push((before.into(), subject.into()));
    }
    if !after.is_empty() {
        relations.push((subject.into(), after.into()));
    }
    Ok(relations)
}
/// The board's order under its own lens: the subjects with a fused score, first to last.
async fn board_order(board: &Board) -> Result<Vec<String>, String> {
    let lens = board_lens(board);
    let standings =
        ranking::standings(board.ranking.to_owned(), ranking_lens(&lens).to_owned(), 0).await?;
    let statuses = statuses_in(&mut HostBoardStore, &board.id)?;
    Ok(standings
        .into_iter()
        .filter(|row| placed(row.fused_milli, &row.certainty, &row.places, &lens))
        .filter(|row| {
            item_on_board(board, &row.subject)
                && !statuses
                    .get(&row.subject)
                    .is_some_and(|status| status.value == "done")
        })
        .map(|row| row.subject)
        .collect())
}
/// Retry a background test only when a whole-board commit conflicts. The status was already
/// stored, so this never makes set-status wait for the test or its judge.
async fn retry_top_conflicts<Run, RunFuture, Pause, PauseFuture>(
    run: Run,
    pause: Pause,
) -> Result<(), String>
where
    Run: FnMut() -> RunFuture,
    RunFuture: Future<Output = Result<(), String>>,
    Pause: FnMut() -> PauseFuture,
    PauseFuture: Future<Output = ()>,
{
    retry_conflicts(run, pause, 2).await
}

async fn retry_conflicts<Run, RunFuture, Pause, PauseFuture>(
    mut run: Run,
    mut pause: Pause,
    limit: usize,
) -> Result<(), String>
where
    Run: FnMut() -> RunFuture,
    RunFuture: Future<Output = Result<(), String>>,
    Pause: FnMut() -> PauseFuture,
    PauseFuture: Future<Output = ()>,
{
    let mut retries = 0;
    loop {
        match run().await {
            Err(reason) if reason == "conflict" && retries < limit => {
                retries += 1;
                pause().await;
            }
            result => return result,
        }
    }
}

/// Opens a deliberation for each item entering the top, then carries every tested item's answer
/// into "holds up". A refusal is kept as the board's `test-issue` and returned.
async fn test_top(id: &str) -> Result<(), String> {
    retry_conflicts(
        || test_top_with_issue(id, false),
        || monotonic_clock::wait_for(100_000_000),
        12,
    )
    .await
}
async fn background_test_top(id: &str) -> Result<(), String> {
    retry_conflicts(
        || test_top_with_issue(id, false),
        || monotonic_clock::wait_for(20_000_000),
        12,
    )
    .await
}
async fn test_top_with_issue(id: &str, record_conflict: bool) -> Result<(), String> {
    let mut board = board(id)?;
    let result = open_and_bridge(&mut board).await;
    if !record_conflict
        && result
            .as_ref()
            .err()
            .is_some_and(|error| error == "conflict")
    {
        return result;
    }
    let mut saved = self::board(id)?;
    let issue = result.as_ref().err().cloned();
    if saved.test_issue != issue {
        saved.test_issue = issue;
        update(saved)?;
    }
    result
}
async fn open_and_bridge(board: &mut Board) -> Result<(), String> {
    use std::cell::RefCell;
    let order = board_order(board).await?;
    let space = board.space.clone();
    let roles = board.deliberation_roles.clone();
    let previous = RefCell::new(board.clone());
    open_and_govern(
        board,
        &order,
        |subject| {
            let space = space.clone();
            async move { deliberation_adapter::open(&space, &subject).await }
        },
        |question| {
            let space = space.clone();
            let roles = roles.clone();
            async move { deliberation_adapter::govern(&space, &question, &roles).await }
        },
        |board| {
            save_top_state(board, &previous.borrow())?;
            *previous.borrow_mut() = board.clone();
            Ok(())
        },
    )
    .await?;
    *board = self::board(&board.id)?;
    let tested: Vec<_> = board.questions.keys().cloned().collect();
    for subject in tested {
        bridge_answer(board, &subject).await?;
        *board = self::board(&board.id)?;
    }
    Ok(())
}
/// A refused govern leaves its subject ungoverned for the next run (F-TOP-1).
async fn open_and_govern<Open, Govern, Save, OF, GF>(
    board: &mut Board,
    order: &[String],
    mut open: Open,
    mut govern: Govern,
    mut save: Save,
) -> Result<(), String>
where
    Open: FnMut(String) -> OF,
    Govern: FnMut(String) -> GF,
    Save: FnMut(&Board) -> Result<(), String>,
    OF: Future<Output = Result<String, String>>,
    GF: Future<Output = Result<(), String>>,
{
    for (subject, question) in govern_targets(board) {
        govern(question).await?;
        record_governed(board, &subject);
        save(board)?;
    }
    for subject in entering_top(order, &board.questions) {
        let question = open(subject.clone()).await?;
        record_open(board, subject.clone(), question.clone());
        save(board)?;
        govern(question).await?;
        record_governed(board, &subject);
        save(board)?;
    }
    Ok(())
}
fn record_open(board: &mut Board, subject: String, question: String) {
    board.questions.insert(subject.clone(), question);
    board.ungoverned.insert(subject);
}
fn govern_targets(board: &Board) -> Vec<(String, String)> {
    board
        .ungoverned
        .iter()
        .filter_map(|subject| {
            board
                .questions
                .get(subject)
                .map(|question| (subject.clone(), question.clone()))
        })
        .collect()
}
fn record_governed(board: &mut Board, subject: &str) {
    board.ungoverned.remove(subject);
}
fn holds_up_args(
    question: &str,
    milli: u32,
) -> (rating::RatingValue, String, String, Option<String>) {
    (
        rating::RatingValue::Milli(milli),
        "assessment".into(),
        ranking_adapter::BRIDGE_VOICE.into(),
        Some(format!("deliberation answer@1 {question}")),
    )
}
async fn send_holds_up<Rate, RF>(
    rate: Rate,
    scale: String,
    subject: String,
    dimension: String,
    milli: u32,
    question: &str,
) -> Result<(), String>
where
    Rate: FnOnce(String, String, String, rating::RatingValue, String, String, Option<String>) -> RF,
    RF: Future<Output = Result<String, String>>,
{
    let (value, basis, voice, source) = holds_up_args(question, milli);
    rate(scale, subject, dimension, value, basis, voice, source).await?;
    Ok(())
}

/// Reads one tested item's answer and states its "holds up" rating in triage's voice.
async fn bridge_answer(board: &mut Board, subject: &str) -> Result<(), String> {
    let previous = board.clone();
    let Some(question) = board.questions.get(subject).cloned() else {
        return Ok(());
    };
    let Some(per_mille) = deliberation_adapter::answer(&board.space, &question).await? else {
        return Ok(());
    };
    if !item_on_board(&self::board(&board.id)?, subject) {
        return Ok(());
    }
    board.answers.insert(subject.to_string(), per_mille);
    save_top_state(board, &previous)?;
    let milli = holds_up_milli(per_mille);
    if board.held.get(subject) != Some(&milli) {
        let dimension = holds_up_dimension(board).await?;
        send_holds_up(
            rating::rate_as,
            board.scale.clone(),
            subject.to_owned(),
            dimension,
            milli,
            &question,
        )
        .await?;
        board.held.insert(subject.to_string(), milli);
    }
    if !item_on_board(&self::board(&board.id)?, subject) {
        return Ok(());
    }
    save_top_state(board, &previous)
}
/// The scale's "holds up" dimension, made the first time a deliberation answers.
async fn holds_up_dimension(board: &mut Board) -> Result<String, String> {
    if let Some(id) = &board.holds_up {
        ensure_bridge_judge(&board.scale, id).await?;
        return Ok(id.clone());
    }
    let existing = rating::get(board.scale.to_owned())
        .await?
        .dimensions
        .into_iter()
        .find(|dim| dim.name == HOLDS_UP && !dim.dropped);
    let id =
        match existing {
            Some(dim) => dim.id,
            None => rating::set_dim(
                board.scale.to_owned(),
                rating::Dimension {
                    id: String::new(),
                    name: HOLDS_UP.into(),
                    description:
                        "The item's deliberation answer: is this among the most important work now?"
                            .into(),
                    low: "doubted".into(),
                    high: "holds up".into(),
                    direction: rating::Direction::Value,
                    weight: 1000,
                    dropped: false,
                },
            )
            .await?,
        };
    ensure_bridge_judge(&board.scale, &id).await?;
    let previous = board.clone();
    board.holds_up = Some(id.clone());
    save_top_state(board, &previous)?;
    Ok(id)
}
async fn ensure_bridge_judge(scale: &str, dimension: &str) -> Result<(), String> {
    let self_mod = caller::self_identity().map_err(|_| "caller_unavailable".to_string())?;
    let judges = rating::agent_judges(scale.into()).await?;
    if !judges
        .iter()
        .any(|judge| judge.mod_ == self_mod && judge.dimension == dimension)
    {
        rating::configure_agent_judge(scale.into(), self_mod, dimension.into(), true).await?;
    }
    Ok(())
}
/// Names the dimension in a rating work reason, so one item's rows per dimension differ.
fn rating_reason(names: &BTreeMap<String, String>, dimension: &str, reason: String) -> String {
    names
        .get(dimension)
        .map_or(reason.clone(), |name| format!("{name}: {reason}"))
}
async fn merged_work(
    board: &Board,
    lens: &api::Lens,
    places: &BTreeMap<String, usize>,
    names: &BTreeMap<String, String>,
) -> Result<Vec<api::Work>, String> {
    let mut work = Vec::new();
    for item in rating::worklist(board.scale.to_owned(), rating_lens(lens), None).await? {
        if names
            .get(&item.dimension)
            .is_some_and(|name| name == HOLDS_UP)
        {
            continue;
        }
        work.push(api::Work {
            subject: item.subject,
            other: None,
            need: item.need,
            reason: rating_reason(names, &item.dimension, item.reason),
            priority: item.priority,
            source: "rating".into(),
        });
    }
    for pair in ranking::next_pairs(
        board.ranking.clone(),
        ranking_lens(lens),
        "triage".into(),
        4,
    )
    .await?
    {
        if pair.need == "review" {
            continue;
        }
        work.push(api::Work {
            subject: pair.a,
            other: Some(pair.b),
            need: pair.need,
            reason: pair.reason,
            priority: normalize_ranking_priority(pair.priority),
            source: "ranking".into(),
        });
    }
    for (subject, question) in &board.questions {
        for crux in deliberation_adapter::cruxes(&board.space, question).await? {
            work.push(api::Work {
                subject: subject.clone(),
                other: None,
                need: "crux".into(),
                reason: crux.text,
                priority: crux_priority(crux.voi),
                source: "deliberation".into(),
            });
        }
    }
    sort_work(&mut work, places);
    Ok(work)
}
/// The group of a work row: the disagreements, close pairs and cruxes of F-AGT-3 first (0), then
/// the coverage rows of rating (`rate`) and ranking (`cover`) (1).
fn work_group(row: &api::Work) -> u8 {
    match (row.source.as_str(), row.need.as_str()) {
        ("rating", "rate") | ("ranking", "cover") => 1,
        _ => 0,
    }
}
/// Orders the merged worklist by group, then priority, then place in the order (TECHNICAL 3).
fn sort_work(work: &mut [api::Work], places: &BTreeMap<String, usize>) {
    let place = |subject: &str| places.get(subject).copied().unwrap_or(usize::MAX);
    work.sort_by(|a, b| {
        work_group(a)
            .cmp(&work_group(b))
            .then(b.priority.cmp(&a.priority))
            .then_with(|| place(&a.subject).cmp(&place(&b.subject)))
            .then(a.subject.cmp(&b.subject))
    });
}
fn rater_role(name: &str) -> String {
    let candidate = format!("rater-{name}");
    if candidate.len() <= 64
        && candidate
            .bytes()
            .all(|byte| byte.is_ascii_alphanumeric() || matches!(byte, b'-' | b'_' | b'.'))
    {
        candidate
    } else {
        format!("rater-{}", source::hash(name))
    }
}
fn markdown_label(title: &str) -> String {
    title
        .replace('\\', "\\\\")
        .replace('[', "\\[")
        .replace(']', "\\]")
}
fn normalize_ranking_priority(priority: u32) -> u32 {
    (priority.saturating_add(5) / 10).min(1000)
}
/// Rating's Eisenhower scale for a board, reused when an earlier attempt opened it, with the item
/// kind allowed and a rater role per dimension (TECHNICAL 4).
async fn open_scale(
    space: &str,
    source: &str,
    rater_profile: Option<&str>,
) -> Result<String, String> {
    let frame = rating::Frame {
        title: format!("Triage: {source}"),
        purpose: "Rate work by importance, urgency and effort".into(),
        open_entries: true,
        preset: Some("eisenhower".into()),
        archived: false,
        muted: vec![],
    };
    let existing_scale = rating::scales(space.to_owned(), false)
        .await
        .ok()
        .and_then(|scales| {
            scales
                .into_iter()
                .find(|row| row.frame.title == frame.title)
        });
    let scale = if let Some(row) = existing_scale {
        let scale = row.id;
        // A retry can reuse a scale whose preset write stopped at a grant.
        let dimensions = rating::get(scale.to_owned()).await?.dimensions;
        for (name, direction) in [
            ("importance", rating::Direction::Value),
            ("urgency", rating::Direction::Value),
            ("effort", rating::Direction::Cost),
        ] {
            if !dimensions
                .iter()
                .any(|dim| dim.name == name && !dim.dropped)
            {
                rating::set_dim(
                    scale.to_owned(),
                    rating::Dimension {
                        id: String::new(),
                        name: name.into(),
                        description: String::new(),
                        low: "low".into(),
                        high: "high".into(),
                        direction,
                        weight: 1000,
                        dropped: false,
                    }
                    .to_owned(),
                )
                .await?;
            }
        }
        scale
    } else {
        rating::open_scale(
            space.to_owned(),
            frame,
            vec![rating::Dimension {
                id: String::new(),
                name: "effort".into(),
                description: String::new(),
                low: "low".into(),
                high: "high".into(),
                direction: rating::Direction::Cost,
                weight: 1000,
                dropped: false,
            }],
        )
        .await?
    };
    rating::allow_kind(scale.clone(), ITEM_KIND.into()).await?;
    if let Some(profile) = rater_profile {
        for dimension in rating::get(scale.to_owned()).await?.dimensions {
            let name = rater_role(&dimension.name);
            rating::configure_role(
                scale.clone(),
                name,
                profile.to_owned(),
                dimension.id,
                dimension.name == "effort",
            )
            .await?;
        }
    }
    Ok(scale)
}
/// Both provider results have already been awaited, so the first failure wins (TECHNICAL 4).
fn first_error<A, B>(
    first: Result<A, String>,
    second: Result<B, String>,
) -> Result<(A, B), String> {
    Ok((first?, second?))
}
async fn both<A, B, F, G>(first: F, second: G) -> Result<(A, B), String>
where
    F: Future<Output = Result<A, String>>,
    G: Future<Output = Result<B, String>>,
{
    let first = first.await;
    let second = second.await;
    first_error(first, second)
}
/// Marks registration only after both provider results succeed; a refused item stays pending.
async fn register_pending<F, G>(
    registered: &mut Vec<String>,
    subjects: &[String],
    rank: F,
    rate: G,
) -> Result<(), String>
where
    F: Future<Output = Result<(), String>>,
    G: Future<Output = Result<(), String>>,
{
    both(rank, rate).await?;
    registered.extend(subjects.iter().cloned());
    Ok(())
}
/// Registers subjects with ranking and rating, both asked even when one refuses.
async fn add_to_providers(board: &Board, subjects: &[String]) -> Result<(), String> {
    both(
        ranking_adapter::add(&board.ranking, subjects),
        rating::add(board.scale.clone(), subjects.to_vec()),
    )
    .await
    .map(|_| ())
}
fn prior_milli(score: f64, override_value: Option<u32>) -> u32 {
    match override_value {
        Some(value) => ((value.saturating_add(4)) / 9).min(1000),
        None => (score * 1000.0 / 9.0).round().clamp(0.0, 1000.0) as u32,
    }
}

/// A ratio of one sits halfway; its reciprocal scores are symmetric around that midpoint.
fn effort_prior_milli(score: f64, override_value: Option<u32>) -> u32 {
    let ratio = override_value.map_or(score, |milli| f64::from(milli) / 1000.0);
    (1000.0 * ratio / (1.0 + ratio)).round().clamp(0.0, 1000.0) as u32
}

/// Build one adjacency map for a whole rating pass.
fn blocker_graph<'a>(links: &[(&'a str, &'a str)]) -> BTreeMap<&'a str, Vec<&'a str>> {
    let mut graph = BTreeMap::<&str, Vec<&str>>::new();
    for &(from, to) in links {
        graph.entry(from).or_default().push(to);
    }
    graph
}

/// Sum distinct reachable rated values using that pass's adjacency map.
fn unlocked_value(
    subject: &str,
    graph: &BTreeMap<&str, Vec<&str>>,
    values: &BTreeMap<&str, u64>,
) -> u64 {
    let mut seen = BTreeSet::new();
    let mut pending = vec![subject];
    while let Some(current) = pending.pop() {
        for &to in graph.get(current).into_iter().flatten() {
            if to != subject && seen.insert(to) {
                pending.push(to);
            }
        }
    }
    seen.into_iter()
        .filter_map(|item| values.get(item))
        .fold(0_u64, |sum, value| sum.saturating_add(*value))
}

fn score_milli(value: f64) -> u64 {
    (value * 1000.0).round().clamp(0.0, 9_000.0) as u64
}
fn own_display_value(recorded: Option<(u64, u64)>, value: Option<f64>) -> Option<f64> {
    recorded
        .map(|(own, _)| own)
        .or_else(|| value.map(score_milli))
        .map(|own| own as f64 / 1000.0)
}
fn accepted_parts_for_view(
    board: &Board,
    subject: &str,
    population: &api::Population,
    scored: bool,
) -> Option<(u64, u64)> {
    if board.effort_scale
        && *population != api::Population::People
        && !done(board, subject)
        && scored
    {
        board.bridge_parts.get(subject).copied()
    } else {
        None
    }
}
#[cfg(test)]
#[test]
fn s640_f_out_2_pending_prior_keeps_same_plain_own_value_precision() {
    let value = Some(6.333_333_333_333_333);
    assert_eq!(own_display_value(Some((6333, 0)), value), Some(6.333));
    assert_eq!(own_display_value(None, value), Some(6.333));
}

fn unlocked_prior(own: u64, unlocked: u64, cost: u64) -> u32 {
    let total = own.saturating_add(unlocked);
    let denominator = total.saturating_add(cost);
    if denominator == 0 {
        return 0;
    }
    ((total.saturating_mul(1000).saturating_add(denominator / 2)) / denominator).min(1000) as u32
}

struct CarriedPrior {
    own: u64,
    unlocked: u64,
    milli: u32,
    score: f64,
}

/// Compute the one value Ranking receives and the explanation recorded after it accepts it.
fn carried_prior(
    score: f64,
    override_value: Option<u32>,
    value: Option<f64>,
    factor: Option<f64>,
    cost: Option<f64>,
    reachable: u64,
    effort: bool,
) -> CarriedPrior {
    let own = value.map(score_milli).unwrap_or(0);
    let unlocked = if effort && override_value.is_none() {
        reachable
    } else {
        0
    };
    if !effort {
        return CarriedPrior {
            own,
            unlocked: 0,
            milli: prior_milli(score, override_value),
            score,
        };
    }
    if unlocked == 0 {
        return CarriedPrior {
            own,
            unlocked,
            milli: effort_prior_milli(score, override_value),
            score,
        };
    }
    let factor = factor.map(score_milli).unwrap_or(1000);
    let weighted = own
        .saturating_add(unlocked)
        .saturating_mul(factor)
        .saturating_add(500)
        / 1000;
    let cost = cost.map(score_milli).unwrap_or(1000);
    CarriedPrior {
        own,
        unlocked,
        milli: unlocked_prior(weighted, 0, cost),
        score: weighted as f64 / cost.max(1) as f64,
    }
}

fn needs_prior(board: &Board, subject: &str, milli: u32) -> bool {
    board.bridged.get(subject) != Some(&milli) || board.pending_priors.contains(subject)
}

#[cfg(test)]
mod s640_unlocked_tests {
    use super::*;

    #[test]
    fn p2_3_rate_waits_for_one_prior_with_zero_or_thirty_three_blockers() {
        use std::cell::Cell;
        for blocker_count in [0, 33] {
            let mut board = Board {
                effort_scale: true,
                ..Board::default()
            };
            let subjects: Vec<_> = std::iter::once("rated".to_string())
                .chain((0..blocker_count).map(|index| format!("blocker-{index}")))
                .collect();
            for subject in &subjects {
                board.items.push(Item {
                    key: subject.clone(),
                    subject: subject.clone(),
                    title: subject.clone(),
                    body: String::new(),
                    link: String::new(),
                    gone: false,
                });
            }
            for blocker in subjects.iter().skip(1) {
                board.blockers.insert(
                    (blocker.clone(), "rated".into()),
                    Blocker {
                        blocker: blocker.clone(),
                        blocked: "rated".into(),
                        by: "page".into(),
                        at: 1,
                    },
                );
            }
            let scores: Vec<_> = subjects
                .iter()
                .map(|subject| rating::ScoreRow {
                    subject: subject.clone(),
                    score: Some(3.0),
                    override_value: None,
                    place: None,
                    value: Some(9.0),
                    factor: None,
                    cost: Some(3.0),
                    parts: vec![],
                    missing: vec![],
                    splits: vec![],
                    divergences: vec![],
                    quadrant: None,
                    lens: rating_lens(&board_lens(&board)),
                })
                .collect();
            let work = scoped_bridge_work(&board, &scores, Some("rated"));
            record_bridge_intent(&mut board, &work);
            let ranking_calls = Cell::new(0);
            run_ready(apply_carried_priors_with(
                &mut board,
                &work,
                false,
                |_, _, _, _| {
                    ranking_calls.set(ranking_calls.get() + 1);
                    std::future::ready(Ok(()))
                },
            ))
            .unwrap();
            assert_eq!(ranking_calls.get(), 1, "blockers: {blocker_count}"); // F-RAT-1: the person's rate waits for its own prior only.
            assert!(work.wanted.is_empty());
        }
    }

    #[test]
    fn f_out_2_pending_prior_keeps_last_accepted_parts() {
        let old = carried_prior(3.0, None, Some(1.0), Some(1.0), Some(1.0), 9_000, true);
        let new = carried_prior(3.0, None, Some(1.0), Some(1.0), Some(1.0), 12_000, true);
        assert_ne!(old.milli, new.milli);
        let mut board = Board {
            effort_scale: true,
            ..Board::default()
        };
        board.bridged.insert("a".into(), old.milli);
        board
            .bridge_parts
            .insert("a".into(), (old.own, old.unlocked));
        board.bridge_display.insert("a".into(), old.score);
        let work = BridgeWork {
            carried: vec![("a".into(), new)],
            scored: BTreeSet::from(["a".into()]),
            wanted: BTreeSet::new(),
        };
        record_bridge_intent(&mut board, &work);
        assert_eq!(board.bridge_parts.get("a"), Some(&(old.own, old.unlocked))); // F-OUT-2
        assert_eq!(board.bridge_display.get("a"), Some(&old.score)); // F-RAT-2
        assert_eq!(
            accepted_parts_for_view(&board, "a", &api::Population::PeopleFirst, true),
            Some((old.own, old.unlocked))
        ); // F-OUT-2: a pending new prior still shows accepted parts.
        assert_eq!(
            accepted_parts_for_view(&board, "a", &api::Population::People, true),
            None
        ); // F-OUT-2: people only excludes the agent bridge.
        board.bridge_parts.clear();
        assert_eq!(
            accepted_parts_for_view(&board, "a", &api::Population::PeopleFirst, true),
            None
        ); // F-OUT-2: no accepted prior has no parts.
    }

    #[test]
    fn ac1_f_rnk_4_diamond_counts_a_descendant_once_per_blocker() {
        let links = [("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")];
        let values = BTreeMap::from([("a", 3000), ("b", 2000), ("c", 1000), ("d", 9000)]);
        let graph = blocker_graph(&links);
        assert_eq!(unlocked_value("a", &graph, &values), 12000); // F-RNK-4
        assert_eq!(unlocked_value("b", &graph, &values), 9000); // F-RNK-4
        let reversed = links.into_iter().rev().collect::<Vec<_>>();
        assert_eq!(
            unlocked_value("a", &blocker_graph(&reversed), &values),
            12000
        ); // F-RNK-4
    }

    #[test]
    fn ac2_f_rnk_4_inactive_or_unrated_descendants_add_zero() {
        let links = [("a", "b"), ("b", "c")];
        let values = BTreeMap::from([("a", 3000), ("b", 9000)]);
        assert_eq!(unlocked_value("a", &blocker_graph(&links), &values), 9000); // F-RNK-4
        assert_eq!(
            unlocked_value("a", &blocker_graph(&links[..1]), &values),
            9000
        ); // F-RNK-4
    }

    #[test]
    fn ac2_f_rnk_4_overridden_descendant_still_counts_its_rated_value() {
        let links = [("blocker", "overridden")];
        let values = BTreeMap::from([("blocker", 3000), ("overridden", 7000)]);
        let graph = blocker_graph(&links);
        assert_eq!(unlocked_value("blocker", &graph, &values), 7000); // F-RNK-4: the rated value, not the person's override, reaches the blocker.
        let own = carried_prior(3.0, None, Some(3.0), Some(1.0), Some(3.0), 7000, true);
        assert_eq!((own.unlocked, own.score), (7000, 10.0 / 3.0)); // F-RNK-4
        let mut board = Board {
            effort_scale: true,
            ..Board::default()
        };
        for subject in ["blocker", "overridden"] {
            board.items.push(Item {
                key: subject.into(),
                subject: subject.into(),
                title: subject.into(),
                body: String::new(),
                link: String::new(),
                gone: false,
            });
        }
        board.blockers.insert(
            ("blocker".into(), "overridden".into()),
            Blocker {
                blocker: "blocker".into(),
                blocked: "overridden".into(),
                by: "page".into(),
                at: 1,
            },
        );
        let row = |subject: &str, value: f64, override_value| rating::ScoreRow {
            subject: subject.into(),
            score: Some(value / 3.0),
            override_value,
            place: None,
            value: Some(value),
            factor: Some(1.0),
            cost: Some(3.0),
            parts: vec![],
            missing: vec![],
            splits: vec![],
            divergences: vec![],
            quadrant: None,
            lens: rating_lens(&board_lens(&board)),
        };
        let work = bridge_work(
            &board,
            &[
                row("blocker", 3.0, None),
                row("overridden", 7.0, Some(9000)),
            ],
        );
        assert_eq!(work.carried[0].1.unlocked, 7000); // F-RNK-4: the overridden row's rated 7, not its override 9, reaches its blocker.
    }

    #[test]
    fn same_milli_different_parts_still_explains_current_parts() {
        let old = carried_prior(100.0, None, Some(1.0), Some(1.0), Some(1.0), 99_000, true);
        let new = carried_prior(104.0, None, Some(1.0), Some(1.0), Some(1.0), 103_000, true);
        let mut board = Board {
            effort_scale: true,
            ..Board::default()
        };
        board.bridged.insert("a".into(), old.milli);
        board
            .bridge_parts
            .insert("a".into(), (old.own, old.unlocked));
        board.bridge_display.insert("a".into(), old.score);
        assert_eq!((old.milli, new.milli), (990, 990));
        assert!(!needs_prior(&board, "a", new.milli));
        record_unchanged(&mut board, "a", &new);
        assert_eq!(board.bridge_parts["a"], (new.own, new.unlocked)); // F-OUT-2
        assert_eq!(board.bridge_display["a"], new.score); // F-RAT-2
    }

    #[test]
    fn ac3_f_rnk_4_integer_prior_and_person_override() {
        assert_eq!(unlocked_prior(3000, 9000, 3000), 800); // F-RNK-4: 12 / 3
        assert_eq!(unlocked_prior(3000, 0, 3000), 500); // F-RNK-4: done descendant
        assert_eq!(unlocked_prior(2000, 0, 1000), 667); // F-RNK-4: nearest milli
        assert_eq!(effort_prior_milli(1.0, Some(3000)), 750); // F-RNK-4: override stays 3 / 1
        let override_part =
            carried_prior(3.0, Some(3000), Some(3.0), Some(1.0), Some(3.0), 9000, true);
        assert_eq!((override_part.unlocked, override_part.milli), (0, 750)); // F-RNK-4
        let missing_cost = carried_prior(3.0, None, Some(3.0), Some(1.0), None, 9000, true);
        assert_eq!((missing_cost.milli, missing_cost.score), (923, 12.0)); // F-RNK-4: cost defaults to one
        let factored = carried_prior(3.0, None, Some(3.0), Some(1.5), Some(3.0), 9000, true);
        assert_eq!((factored.milli, factored.score), (857, 6.0)); // F-RNK-4: (v+u) * f / c
    }

    #[test]
    fn ac4_f_rnk_4_40_items_100_relations_restate_only_touched_subjects() {
        let started = std::time::Instant::now();
        let ids = (0..40).map(|n| format!("item:{n}")).collect::<Vec<_>>();
        let mut edges = (0..20)
            .flat_map(|from| ((from + 1)..20).map(move |to| (from, to)))
            .take(99)
            .collect::<Vec<_>>();
        edges.push((38, 39));
        let values = ids
            .iter()
            .map(|id| (id.as_str(), 3000_u64))
            .collect::<BTreeMap<_, _>>();
        let links = edges
            .iter()
            .map(|(from, to)| (ids[*from].as_str(), ids[*to].as_str()))
            .collect::<Vec<_>>();
        let graph = blocker_graph(&links);
        let mut board = Board {
            effort_scale: true,
            ..Board::default()
        };
        for id in &ids {
            let unlocked = unlocked_value(id, &graph, &values);
            board.bridge_parts.insert(id.clone(), (3000, unlocked));
            board
                .bridged
                .insert(id.clone(), unlocked_prior(3000, unlocked, 3000));
        }
        let without_last = &links[..99];
        let changed_graph = blocker_graph(without_last);
        let calls = ids
            .iter()
            .filter(|id| {
                let unlocked = unlocked_value(id, &changed_graph, &values);
                needs_prior(&board, id, unlocked_prior(3000, unlocked, 3000))
            })
            .count();
        assert_eq!(calls, 1); // F-RNK-4: one changed relation restates only item:38.
        assert!(started.elapsed().as_secs_f64() < 2.0); // F-RNK-4: integer plan for 40/100.
        assert!(!needs_prior(&board, &ids[38], board.bridged[&ids[38]])); // F-RNK-4: same milli, new parts do not restate
    }

    #[test]
    fn ac5_f_rnk_4_retract_preferences_before_removed_entry_leaves_ranking() {
        let preferred = BTreeSet::from([
            ("a".into(), "b".into()),
            ("b".into(), "c".into()),
            ("d".into(), "e".into()),
        ]);
        assert_eq!(
            preferences_touching_removed(&preferred, &["b".into()]),
            [("a".into(), "b".into()), ("b".into(), "c".into())]
        ); // F-RNK-4
        assert_eq!(absent(Err("entry_missing".into())), Ok(())); // F-ITM-3: retry after a completed retract.
        assert_eq!(absent(Err("not_granted".into())), Err("not_granted".into()));
    }
}

const ITEM_KIND: &str = "local/triage#triage.item";
const PROPOSAL_KIND: &str = "local/triage#triage.proposal";

fn admit(status: Option<&str>, has_draft: bool, already_registered: bool) -> bool {
    has_draft && !already_registered && status == Some("confirmed")
}

#[cfg(test)]
mod s616_proposal_guards {
    use super::{
        Item, admit, proposal_turn_key, removed_from_source, unknown_when_refused, view_status,
    };

    #[test]
    fn only_a_confirmed_draft_enters_once() {
        assert!(admit(Some("confirmed"), true, false));
        for status in [None, Some("pending"), Some("declined"), Some("confirmed")] {
            assert!(!admit(status, false, false));
        }
        assert!(!admit(Some("confirmed"), true, true));
        assert!(!admit(Some("pending"), true, false));
        assert!(!admit(Some("declined"), true, false));
    }

    #[test]
    fn role_turn_retry_stays_on_its_board() {
        assert_eq!(
            proposal_turn_key("board:a", "retry"),
            proposal_turn_key("board:a", "retry")
        );
        assert_ne!(
            proposal_turn_key("board:a", "retry"),
            proposal_turn_key("board:b", "retry")
        );
    }

    #[test]
    fn advance_import_never_removes_an_accepted_proposal() {
        let item = Item {
            key: "proposal:item:7".into(),
            subject: "item:7".into(),
            title: "A".into(),
            body: "".into(),
            link: "".into(),
            gone: false,
        };
        assert!(!removed_from_source(&item, &[]));
        let imported = Item {
            key: "source:7".into(),
            ..item
        };
        assert!(removed_from_source(&imported, &[]));
        assert!(!removed_from_source(&imported, &["source:7".into()]));
    }

    #[test]
    fn refused_history_is_unknown_and_only_a_real_draft_can_be_pending() {
        assert!(unknown_when_refused("not_granted"));
        assert!(unknown_when_refused("not_declared"));
        assert!(!unknown_when_refused("subject_missing"));
        assert_eq!(view_status(None, None), "not-sent");
        assert_eq!(view_status(Some("draft:1"), None), "pending");
        assert_eq!(view_status(Some("draft:1"), Some("confirmed")), "confirmed");
        assert_eq!(view_status(Some("draft:1"), Some("declined")), "declined");
    }
}

fn proposal_role_failure(error: sessions::RoleError) -> String {
    match error {
        sessions::RoleError::NotAllowed(cause) => format!("role_turn:not-allowed:{cause}"),
        sessions::RoleError::Refused(cause) => format!("role_turn:refused:{cause}"),
        sessions::RoleError::Unavailable(cause) => format!("role_turn:unavailable:{cause}"),
        sessions::RoleError::Failed(cause) => format!("role_turn:failed:{cause}"),
        sessions::RoleError::Unreadable(cause) => format!("role_turn:unreadable:{cause}"),
    }
}

fn proposal_turn_key(board_id: &str, request_key: &str) -> String {
    format!("{board_id}:{request_key}")
}

fn unknown_when_refused(error: &str) -> bool {
    matches!(error, "not_granted" | "not_declared")
}

fn view_status<'a>(draft_id: Option<&str>, observed: Option<&'a str>) -> &'a str {
    observed.unwrap_or(if draft_id.is_some() {
        "pending"
    } else {
        "not-sent"
    })
}

async fn draft_proposal(space: &str, row: &Proposal) -> Result<String, String> {
    attitudes::draft(
        space.into(),
        row.subject.clone(),
        PROPOSAL_KIND.into(),
        vec![1],
        "opinion".into(),
        attitudes::SourceProvenance {
            source: format!("triage proposal: {}", row.key),
        },
        "agent:local/triage".into(),
    )
    .await
}

/// C1 history is authoritative: only the owner's confirmation admits a proposal.
async fn proposal_statuses(board: &Board) -> Result<BTreeMap<String, String>, String> {
    let subjects: Vec<_> = board
        .proposals
        .iter()
        .filter(|row| row.draft_id.is_some() && !board.registered.contains(&row.subject))
        .map(|row| row.subject.clone())
        .collect();
    if subjects.is_empty() {
        return Ok(BTreeMap::new());
    }
    let rows = attitudes::history(
        board.space.clone(),
        vec![PROPOSAL_KIND.into()],
        Some(subjects),
    )
    .await;
    let rows = match rows {
        Ok(rows) => rows,
        Err(error) if unknown_when_refused(&error) => return Ok(BTreeMap::new()),
        Err(error) => return Err(error),
    };
    Ok(rows
        .into_iter()
        .map(|row| (row.attitude.id, row.status))
        .collect())
}

async fn sync_proposals(mut board: Board) -> Result<(Board, Vec<api::Proposal>), String> {
    for index in 0..board.proposals.len() {
        if board.proposals[index].draft_id.is_none()
            && let Ok(id) = draft_proposal(&board.space, &board.proposals[index]).await
        {
            let previous = board.clone();
            board.proposals[index].draft_id = Some(id);
            save_proposal_fields(&board, &previous)?;
            board = self::board(&board.id)?;
        }
    }
    let statuses = proposal_statuses(&board).await?;
    let mut visible = Vec::new();
    for row in board.proposals.clone() {
        let status = view_status(
            row.draft_id.as_deref(),
            row.draft_id
                .as_ref()
                .and_then(|id| statuses.get(id))
                .map(String::as_str),
        );
        if admit(
            Some(status),
            row.draft_id.is_some(),
            board.registered.contains(&row.subject),
        ) {
            let previous = board.clone();
            add_to_providers(&board, std::slice::from_ref(&row.subject)).await?;
            board.items.push(Item {
                key: format!("proposal:{}", row.subject),
                subject: row.subject.clone(),
                title: row.title.clone(),
                body: row.body.clone(),
                link: String::new(),
                gone: false,
            });
            board.registered.push(row.subject.clone());
            save_import_fields(&board, &previous)?;
            board = self::board(&board.id)?;
        }
        if matches!(status, "pending" | "not-sent") && !board.registered.contains(&row.subject) {
            visible.push(api::Proposal {
                subject: row.subject,
                title: row.title,
                body: row.body,
                status: status.into(),
            });
        }
    }
    Ok((board, visible))
}
const HOLDS_UP: &str = "holds up";
const TOP: usize = 3;

fn rater_failure(failure: attitudes::RoleFailureDetailed) -> String {
    match failure {
        attitudes::RoleFailureDetailed::Refused => "refused",
        attitudes::RoleFailureDetailed::Unavailable => "unavailable",
        attitudes::RoleFailureDetailed::Failed => "failed",
        attitudes::RoleFailureDetailed::ClaimHeld => "claim-held",
        attitudes::RoleFailureDetailed::SessionLimit => "session-limit",
    }
    .into()
}

fn comparer_failure(failure: ranking::RoleFailure, pair: &str) -> String {
    match failure {
        ranking::RoleFailure::Refused => "refused".into(),
        ranking::RoleFailure::Unavailable => "unavailable".into(),
        ranking::RoleFailure::Failed => "failed".into(),
        ranking::RoleFailure::ClaimHeld => format!("claim-held:{pair}"),
        ranking::RoleFailure::SessionLimit => "session-limit".into(),
        ranking::RoleFailure::RoleNotInFrame => "role-not-in-frame".into(),
        ranking::RoleFailure::NoPair => "no-pair".into(),
    }
}

fn choose_pair(
    pairs: Vec<ranking::Pair>,
    skip: &[String],
    statuses: &BTreeMap<String, ItemStatus>,
) -> Result<ranking::Pair, String> {
    let active = |subject: &str| {
        !statuses
            .get(subject)
            .is_some_and(|status| status.value == "done")
    };
    pairs
        .into_iter()
        .find(|pair| !skip.contains(&pair.id) && active(&pair.a) && active(&pair.b))
        .ok_or_else(|| "no-pair".into())
}

#[derive(PartialEq)]
struct BridgeSnapshot {
    bridged: BTreeMap<String, u32>,
    pending_priors: BTreeSet<String>,
    parts: BTreeMap<String, (u64, u64)>,
    display: BTreeMap<String, f64>,
    preferences: BTreeSet<(String, String)>,
    pending_preferences: BTreeSet<(String, String)>,
    issue: Option<String>,
}

#[derive(PartialEq)]
struct BoardWorkSnapshot {
    bridge: BridgeSnapshot,
    questions: BTreeMap<String, String>,
    ungoverned: BTreeSet<String>,
    answers: BTreeMap<String, u16>,
    held: BTreeMap<String, u32>,
    test_issue: Option<String>,
    legacy_priors: Vec<String>,
    legacy_holds: Vec<String>,
    legacy_pending: bool,
}
fn board_work_snapshot(board: &Board) -> BoardWorkSnapshot {
    BoardWorkSnapshot {
        bridge: bridge_snapshot(board),
        questions: board.questions.clone(),
        ungoverned: board.ungoverned.clone(),
        answers: board.answers.clone(),
        held: board.held.clone(),
        test_issue: board.test_issue.clone(),
        legacy_priors: board.legacy_priors.clone(),
        legacy_holds: board.legacy_holds.clone(),
        legacy_pending: board.legacy_pending,
    }
}

fn bridge_snapshot(board: &Board) -> BridgeSnapshot {
    BridgeSnapshot {
        bridged: board.bridged.clone(),
        pending_priors: board.pending_priors.clone(),
        parts: board.bridge_parts.clone(),
        display: board.bridge_display.clone(),
        preferences: board.preferred_blockers.clone(),
        pending_preferences: board.pending_preferences.clone(),
        issue: board.legacy_issue.clone(),
    }
}

const WORK_BRIDGE: u8 = 1;
const WORK_TOP: u8 = 2;
const WORK_LEGACY: u8 = 4;
const WORK_NOTICE: u8 = 8;
const WORK_TOP_EARLY: u8 = 16;

/// One board worker owns provider follow-up. An event or tool call only queues its work.
async fn request_board_work(id: &str, work: u8, wait_for_own_pass: bool) -> Result<(), String> {
    request_board_work_with_lens(id, work, wait_for_own_pass, None).await
}

async fn request_board_work_with_lens(
    id: &str,
    work: u8,
    wait_for_own_pass: bool,
    lens: Option<api::Lens>,
) -> Result<(), String> {
    match claim_settle(id, work).await? {
        SettleClaim::Run(owner, first) => {
            if wait_for_own_pass {
                run_board_worker(id.to_string(), owner, first, lens, false).await?;
            } else {
                let id = id.to_string();
                drop(wit_bindgen::spawn_local(async move {
                    let _ = run_board_worker(id, owner, first, lens, true).await;
                }));
            }
        }
        SettleClaim::Wait => {
            if wait_for_own_pass {
                wait_for_board_pass(id.to_string(), lens, false).await?;
            } else {
                let id = id.to_string();
                // This task belongs to the first request during the pass. It supplies
                // the next pass with that request's own event-delivery budget.
                drop(wit_bindgen::spawn_local(async move {
                    let _ = wait_for_board_pass(id, lens, true).await;
                }));
            }
        }
        SettleClaim::Joined if wait_for_own_pass => {
            for _ in 0..300 {
                monotonic_clock::wait_for(20_000_000).await;
                match claim_settle(id, work).await? {
                    SettleClaim::Run(owner, first) => {
                        return run_board_worker(id.to_string(), owner, first, lens, false).await;
                    }
                    SettleClaim::Wait => {
                        return wait_for_board_pass(id.to_string(), lens, false).await;
                    }
                    SettleClaim::Joined => {}
                }
            }
            return Err("conflict".into());
        }
        SettleClaim::Joined => {}
    }
    Ok(())
}

async fn wait_for_board_pass(
    id: String,
    lens: Option<api::Lens>,
    debounce: bool,
) -> Result<(), String> {
    for _ in 0..300 {
        monotonic_clock::wait_for(20_000_000).await;
        if let Some((owner, work)) = claim_waiting_settle(&id).await? {
            return if work == 0 {
                Ok(())
            } else {
                run_board_worker(id, owner, work, lens, debounce).await
            };
        }
    }
    Err("conflict".into())
}

async fn run_board_worker(
    id: String,
    owner: u64,
    mut work: u8,
    lens: Option<api::Lens>,
    debounce: bool,
) -> Result<(), String> {
    use std::cell::Cell;
    use std::rc::Rc;
    let active_owner = Rc::new(Cell::new(owner));
    let weak = Rc::downgrade(&active_owner);
    let heartbeat_id = id.clone();
    drop(wit_bindgen::spawn_local(async move {
        loop {
            monotonic_clock::wait_for(1_000_000_000).await;
            let Some(active_owner) = weak.upgrade() else {
                break;
            };
            if touch_settle(&heartbeat_id, active_owner.get()).await != Ok(true) {
                break;
            }
        }
    }));
    if debounce {
        let first_at = now_millis();
        loop {
            monotonic_clock::wait_for(500_000_000).await;
            match absorb_settle(&id, owner).await {
                Ok(Some(0)) => break,
                Ok(Some(queued)) => work |= queued,
                _ => return Err("conflict".into()),
            }
            if debounce_due(first_at, now_millis()) {
                break;
            }
        }
    }
    let error = run_board_work_once(&id, work, lens).await;
    let finish = finish_settle(&id, owner).await;
    drop(active_owner);
    finish?;
    error.map_or(Ok(()), Err)
}

fn debounce_due(first_at: u64, now: u64) -> bool {
    now.saturating_sub(first_at) >= 2_000
}

fn now_millis() -> u64 {
    let now = system_clock::now();
    u64::try_from(now.seconds).unwrap_or(0) * 1000 + u64::from(now.nanoseconds / 1_000_000)
}

#[derive(Default, Serialize, Deserialize)]
struct SettleGate {
    /// Five-second lease, refreshed by the owner while a provider call is awaited.
    running_at: u64,
    /// Stable claim id so an expired worker cannot clear a newer worker's lease.
    #[serde(default)]
    owner: u64,
    /// One waiter owns requests arriving during the active pass.
    requested: bool,
    /// Work queued for that waiter; a debounce can absorb it into the active pass.
    #[serde(default)]
    work: u8,
}

fn settle_gate_key(id: &str) -> String {
    // Scheduling must never save an older whole-board snapshot over a concurrent source reload.
    format!("board-settle:{id}")
}

fn settle_gate_in(store: &mut impl BoardStore, id: &str) -> Result<SettleGate, String> {
    store
        .get(&settle_gate_key(id))?
        .map_or(Ok(SettleGate::default()), |bytes| {
            serde_json::from_slice(&bytes).map_err(|_| "invalid_state".into())
        })
}
fn settle_running(id: &str) -> Result<bool, String> {
    let gate = settle_gate_in(&mut HostBoardStore, id)?;
    Ok(gate.running_at != 0 && now_millis().saturating_sub(gate.running_at) < 5_000)
}
fn put_settle_gate(store: &mut impl BoardStore, id: &str, gate: &SettleGate) -> Result<(), String> {
    store.put(
        &settle_gate_key(id),
        &serde_json::to_vec(gate).map_err(|_| "encode_error")?,
    )?;
    store.commit()
}

async fn edit_settle_gate<T>(
    id: &str,
    mut edit: impl FnMut(&mut SettleGate) -> (T, bool),
) -> Result<T, String> {
    for attempt in 0..12 {
        let mut store = HostBoardStore;
        let mut gate = settle_gate_in(&mut store, id)?;
        let (value, changed) = edit(&mut gate);
        if !changed {
            return Ok(value);
        }
        match put_settle_gate(&mut store, id, &gate) {
            Ok(()) => return Ok(value),
            Err(error) if error == "conflict" && attempt < 11 => {
                monotonic_clock::wait_for(20_000_000).await;
            }
            Err(error) => return Err(error),
        }
    }
    Err("conflict".into())
}

#[derive(Debug, PartialEq, Eq)]
enum SettleClaim {
    Run(u64, u8),
    Wait,
    Joined,
}

fn claim_gate(gate: &mut SettleGate, now: u64, work: u8) -> (SettleClaim, bool) {
    if gate.running_at != 0 && now.saturating_sub(gate.running_at) < 5_000 {
        let first_waiter = !gate.requested;
        let changed = first_waiter || gate.work & work != work;
        gate.requested = true;
        gate.work |= work;
        return (
            if first_waiter {
                SettleClaim::Wait
            } else {
                SettleClaim::Joined
            },
            changed,
        );
    }
    if gate.running_at == 0 && gate.requested && now.saturating_sub(gate.owner) < 5_000 {
        let changed = gate.work & work != work;
        gate.work |= work;
        return (SettleClaim::Joined, changed);
    }
    gate.owner = now.max(gate.owner.saturating_add(1));
    gate.running_at = now;
    gate.requested = false;
    let first = gate.work | work;
    gate.work = 0;
    (SettleClaim::Run(gate.owner, first), true)
}
fn touch_gate(gate: &mut SettleGate, owner: u64, now: u64) -> (bool, bool) {
    if gate.owner != owner || gate.running_at == 0 {
        return (false, false);
    }
    gate.running_at = now;
    (true, true)
}
fn absorb_gate(gate: &mut SettleGate, owner: u64) -> (Option<u8>, bool) {
    if gate.owner != owner || gate.running_at == 0 {
        return (None, false);
    }
    if gate.work == 0 {
        return (Some(0), false);
    }
    let work = gate.work;
    gate.work = 0;
    (Some(work), true)
}
fn finish_gate(gate: &mut SettleGate, owner: u64, now: u64) -> ((), bool) {
    if gate.owner != owner || gate.running_at == 0 {
        // A newer worker claimed the expired lease. Its request and lease are its own.
        return ((), false);
    }
    gate.running_at = 0;
    if gate.requested {
        gate.owner = now.max(owner.saturating_add(1));
    } else {
        gate.owner = 0;
    }
    ((), true)
}
fn claim_waiting_gate(gate: &mut SettleGate, now: u64) -> (Option<(u64, u8)>, bool) {
    if gate.running_at != 0 || !gate.requested {
        return (None, false);
    }
    let work = gate.work;
    gate.owner = now.max(gate.owner.saturating_add(1));
    gate.requested = false;
    gate.work = 0;
    if work == 0 {
        gate.owner = 0;
    } else {
        gate.running_at = now;
    }
    (Some((gate.owner, work)), true)
}
async fn claim_settle(id: &str, work: u8) -> Result<SettleClaim, String> {
    edit_settle_gate(id, |gate| claim_gate(gate, now_millis(), work)).await
}
async fn claim_waiting_settle(id: &str) -> Result<Option<(u64, u8)>, String> {
    edit_settle_gate(id, |gate| claim_waiting_gate(gate, now_millis())).await
}
async fn finish_settle(id: &str, owner: u64) -> Result<(), String> {
    edit_settle_gate(id, |gate| finish_gate(gate, owner, now_millis())).await
}
async fn touch_settle(id: &str, owner: u64) -> Result<bool, String> {
    edit_settle_gate(id, |gate| touch_gate(gate, owner, now_millis())).await
}
async fn absorb_settle(id: &str, owner: u64) -> Result<Option<u8>, String> {
    edit_settle_gate(id, |gate| absorb_gate(gate, owner)).await
}

async fn run_board_work_once(id: &str, work: u8, lens: Option<api::Lens>) -> Option<String> {
    let before = self::board(id)
        .ok()
        .map(|board| board_work_snapshot(&board));
    let mut bridge_error = None;
    if work & WORK_TOP_EARLY != 0 {
        let _ = background_test_top(id).await;
    }
    if work & WORK_BRIDGE != 0 {
        let result = async {
            let current = self::board(id)?;
            bridge_scores(id, &lens.unwrap_or_else(|| board_lens(&current)), true).await
        }
        .await;
        bridge_error = result.err();
        let issue = bridge_error.clone().map(|error| {
            if error.contains(": ") {
                error
            } else {
                format!("Triage: {error}")
            }
        });
        let _ = retry_top_conflicts(
            || async {
                let mut board = self::board(id)?;
                if board.direct_bridges && board.legacy_issue != issue {
                    board.legacy_issue = issue.clone();
                    update(board)?;
                }
                Ok(())
            },
            || monotonic_clock::wait_for(20_000_000),
        )
        .await;
    }
    let after_bridge = self::board(id).ok().map(|board| bridge_snapshot(&board));
    let order_may_have_changed =
        before
            .as_ref()
            .zip(after_bridge.as_ref())
            .is_some_and(|(old, new)| {
                old.bridge.bridged != new.bridged || old.bridge.preferences != new.preferences
            });
    if work & WORK_TOP != 0 || order_may_have_changed {
        let _ = background_test_top(id).await;
    }
    if work & WORK_LEGACY != 0
        && let Ok(mut board) = self::board(id)
    {
        let _ = refresh_legacy(&mut board).await;
    }
    let after = self::board(id)
        .ok()
        .map(|board| board_work_snapshot(&board));
    if before != after || work & WORK_NOTICE != 0 {
        let _ = triage_changes::board_changed(id.to_string()).await;
    }
    bridge_error
}

struct Mod;
impl changes::Guest for Mod {
    async fn scores_changed(scale: String) -> Result<(), changes::Code> {
        if let Ok(boards) = board_headers() {
            for board in boards.into_iter().filter(|board| board.scale == scale) {
                let _ =
                    request_board_work(&board.id, WORK_BRIDGE | WORK_LEGACY | WORK_NOTICE, false)
                        .await;
            }
        }
        Ok(())
    }
}
impl ranking_changes::Guest for Mod {
    async fn order_changed(ranking: String) -> Result<(), ranking_changes::Code> {
        if let Ok(boards) = board_headers() {
            for board in boards.into_iter().filter(|board| board.ranking == ranking) {
                let _ = request_board_work(&board.id, WORK_TOP | WORK_LEGACY | WORK_NOTICE, false)
                    .await;
            }
        }
        Ok(())
    }
}
impl deliberation_changes::Guest for Mod {
    async fn changed(space: String, question: String) -> Result<(), deliberation_changes::Code> {
        if let Ok(boards) = board_headers() {
            for header in boards.into_iter().filter(|board| board.space == space) {
                let Ok(mut board) = self::board(&header.id) else {
                    continue;
                };
                let tested: Vec<_> = board
                    .questions
                    .iter()
                    .filter(|(_, asked)| **asked == question)
                    .map(|(subject, _)| subject.clone())
                    .collect();
                if tested.is_empty() {
                    continue;
                }
                let mut issue = None;
                for subject in tested {
                    if let Err(error) = bridge_answer(&mut board, &subject).await {
                        issue = Some(error);
                    }
                }
                if let Ok(mut saved) = self::board(&board.id) {
                    if issue.is_some() || saved.ungoverned.is_empty() {
                        saved.test_issue = issue;
                    }
                    let _ = update(saved);
                }
                let _ = triage_changes::board_changed(board.id.to_owned()).await;
            }
        }
        Ok(())
    }
}
impl api::Guest for Mod {
    async fn list_boards() -> Result<Vec<api::BoardRef>, String> {
        Ok(board_headers()?
            .into_iter()
            .map(|board| api::BoardRef {
                id: board.id,
                space: board.space,
                source: board.source,
            })
            .collect())
    }
    async fn open_board(
        space: String,
        source: String,
        markdown: String,
        rater_profile: Option<String>,
        comparer_profile: Option<String>,
        deliberation_roles: Vec<String>,
    ) -> Result<String, String> {
        require_page()?;
        if deliberation_roles
            .iter()
            .any(|role| !deliberation_adapter::ROLES.contains(&role.as_str()))
        {
            return Err("invalid_role".into());
        }
        if source.trim().is_empty() || space.trim().is_empty() {
            return Err("source_required".into());
        }
        if source.chars().any(char::is_control)
            || (source.contains(':')
                && !source.starts_with("https://")
                && !source.starts_with("http://"))
        {
            return Err("invalid_source".into());
        }
        if source::parse(&source, &markdown)?.is_empty() {
            return Err("no_items".into());
        }
        let id = format!("board:{}", source::hash(&format!("{space}:{source}")));
        if board(&id).is_ok() {
            retry_conflicts(
                || async { import_entries(&mut board(&id)?, &markdown).await },
                || monotonic_clock::wait_for(20_000_000),
                12,
            )
            .await?;
            return Ok(id);
        }
        attitudes::declare(
            vec![ITEM_KIND.into(), PROPOSAL_KIND.into()],
            vec![ITEM_KIND.into(), PROPOSAL_KIND.into()],
        )
        .await?;
        let (scale, ranking) = both(
            open_scale(&space, &source, rater_profile.as_deref()),
            ranking_adapter::open(
                &space,
                &format!("Triage: {source}"),
                comparer_profile.as_deref(),
            ),
        )
        .await?;
        let mut board = Board {
            statuses: BTreeMap::new(),
            blockers: BTreeMap::new(),
            id: id.clone(),
            source,
            space,
            scale,
            ranking,
            items: vec![],
            proposals: vec![],
            rater_profile,
            comparer_profile,
            population: "people-first".into(),
            basis: default_basis(),
            bridged: BTreeMap::new(),
            pending_priors: BTreeSet::new(),
            preferred_blockers: BTreeSet::new(),
            pending_preferences: BTreeSet::new(),
            bridge_parts: BTreeMap::new(),
            bridge_display: BTreeMap::new(),
            direct_bridges: true,
            legacy_scanned: true,
            legacy_cleared: true,
            legacy_priors: Vec::new(),
            legacy_holds: Vec::new(),
            legacy_pending: false,
            legacy_issue: None,
            effort_scale: true,
            registered: Vec::new(),
            pending: Vec::new(),
            active_keys: Vec::new(),
            deliberation_roles,
            questions: BTreeMap::new(),
            ungoverned: BTreeSet::new(),
            answers: BTreeMap::new(),
            held: BTreeMap::new(),
            holds_up: None,
            test_issue: None,
        };
        update(board.clone())?;
        import_entries(&mut board, &markdown).await?;
        Ok(id)
    }
    async fn inspect_ratings(
        board: String,
        subject: String,
    ) -> Result<Vec<api::RatingDetail>, String> {
        let board = self::board(&board)?;
        if !item_on_board(&board, &subject) {
            return Err("item_not_on_board".into());
        }
        let dimensions = rating::get(board.scale.to_owned()).await?.dimensions;
        let mut rows = Vec::new();
        for dimension in dimensions {
            for rating in rating::inspect(
                board.scale.clone(),
                subject.clone(),
                Some(dimension.id.clone()),
            )
            .await?
            {
                rows.push(api::RatingDetail {
                    subject: subject.clone(),
                    dimension: dimension.name.clone(),
                    author: rating.author,
                    voice: rating.voice,
                    basis: rating.basis,
                    state: rating.state,
                    value: rating.value,
                    source: rating.source,
                });
            }
        }
        Ok(rows)
    }
    async fn reload(board: String, markdown: String) -> Result<(), String> {
        require_page()?;
        retry_conflicts(
            || async { import_entries(&mut self::board(&board)?, &markdown).await },
            || monotonic_clock::wait_for(20_000_000),
            12,
        )
        .await
    }
    async fn add_item(
        board: String,
        title: String,
        body: String,
        link: String,
    ) -> Result<String, String> {
        require_page()?;
        let title = validate_board_item(&title, &body, &link)?;
        let mut board = self::board(&board)?;
        let retry = board
            .items
            .iter()
            .find(|item| {
                item.key.starts_with("board:")
                    && item.title == title
                    && item.body == body
                    && item.link == link
            })
            .map(|item| item.subject.clone());
        register_board_items(&mut board).await?;
        if let Some(subject) = retry {
            return Ok(subject);
        }
        let subject = attitudes::subject(
            board.space.clone(),
            ITEM_KIND.into(),
            title.clone(),
            body.clone(),
            vec![],
        )
        .await?;
        board.items.push(Item {
            key: format!("board:{subject}"),
            subject: subject.clone(),
            title,
            body,
            link,
            gone: false,
        });
        update(board.clone())?;
        register_board_items(&mut board).await?;
        // A newly unplaced item has no score or top to bridge yet.
        Ok(subject)
    }
    async fn continue_import(board: String) -> Result<bool, String> {
        require_page()?;
        let mut board = self::board(&board)?;
        if !board.pending.is_empty() {
            advance_import(&mut board).await?;
        }
        register_board_items(&mut board).await?;
        Ok(board.pending.is_empty())
    }
    async fn propose(
        board: String,
        profile: String,
        prompt: String,
        key: String,
    ) -> Result<u32, String> {
        if profile.is_empty()
            || profile.len() > 128
            || prompt.trim().is_empty()
            || prompt.len() > 8192
            || key.is_empty()
            || key.len() > 128
        {
            return Err("invalid_proposal_request".into());
        }
        let board_space = self::board(&board)?.space;
        // Existing boards predate this kind; declare it before spending an agent turn.
        attitudes::declare(
            vec![ITEM_KIND.into(), PROPOSAL_KIND.into()],
            vec![ITEM_KIND.into(), PROPOSAL_KIND.into()],
        )
        .await?;
        attitudes::history(board_space, vec![PROPOSAL_KIND.into()], Some(vec![]))
            .await
            .map_err(|error| {
                if unknown_when_refused(&error) {
                    "not_granted".into()
                } else {
                    error
                }
            })?;
        let answer = sessions::role_turn(proposal_turn_key(&board, &key), profile, prompt)
            .await
            .map_err(proposal_role_failure)?;
        let rows = proposals::parse(&answer.answer)?;
        let mut board = self::board(&board)?;
        for (index, row) in rows.iter().enumerate() {
            let existing = board
                .proposals
                .iter()
                .position(|old| old.key == key && old.index == index);
            let position = if let Some(position) = existing {
                position
            } else {
                let previous = board.clone();
                let subject = attitudes::subject(
                    board.space.clone(),
                    ITEM_KIND.into(),
                    row.title.clone(),
                    row.body.clone(),
                    vec![],
                )
                .await?;
                board.proposals.push(Proposal {
                    key: key.clone(),
                    index,
                    subject,
                    title: row.title.clone(),
                    body: row.body.clone(),
                    draft_id: None,
                });
                save_proposal_fields(&board, &previous)?;
                board = self::board(&board.id)?;
                board
                    .proposals
                    .iter()
                    .position(|saved| saved.key == key && saved.index == index)
                    .ok_or("invalid_state")?
            };
            if board.proposals[position].draft_id.is_none() {
                let previous = board.clone();
                let draft_id = draft_proposal(&board.space, &board.proposals[position]).await?;
                board.proposals[position].draft_id = Some(draft_id);
                save_proposal_fields(&board, &previous)?;
                board = self::board(&board.id)?;
            }
        }
        let _ = triage_changes::board_changed(board.id).await;
        Ok(rows.len() as u32)
    }
    async fn set_status(board: String, subject: String, status: String) -> Result<(), String> {
        let current = self::board(&board)?;
        let done_changed = done(&current, &subject) != (status == "done");
        let who = caller::who().map_err(|_| "caller_unavailable")?;
        let now = system_clock::now();
        let at =
            u64::try_from(now.seconds).unwrap_or(0) * 1000 + u64::from(now.nanoseconds / 1_000_000);
        write_status_in(
            &mut HostBoardStore,
            &current,
            &subject,
            ItemStatus {
                value: status,
                by: who,
                at,
            },
        )?;
        let work = if done_changed {
            WORK_BRIDGE | WORK_TOP_EARLY | WORK_LEGACY | WORK_NOTICE
        } else {
            WORK_NOTICE
        };
        let _ = request_board_work(&board, work, false).await;
        Ok(())
    }
    async fn set_blocker(
        board: String,
        blocker: String,
        blocked: String,
        present: bool,
    ) -> Result<(), String> {
        let current = self::board(&board)?;
        let who = caller::who().map_err(|_| "caller_unavailable")?;
        let now = system_clock::now();
        let at =
            u64::try_from(now.seconds).unwrap_or(0) * 1000 + u64::from(now.nanoseconds / 1_000_000);
        write_blocker_in(
            &mut HostBoardStore,
            &current,
            &blocker,
            &blocked,
            present,
            &who,
            at,
        )?;
        let work = if current.effort_scale {
            WORK_BRIDGE | WORK_NOTICE
        } else {
            WORK_NOTICE
        };
        let _ = request_board_work(&board, work, false).await;
        Ok(())
    }
    async fn get(board: String, lens: api::Lens) -> Result<api::BoardView, String> {
        let mut loaded = self::board(&board)?;
        // A kept board remains readable when an old value cannot yet be replayed.
        if let Err(error) = migrate_bridges(&mut loaded).await {
            let mut current = self::board(&board)?;
            current.legacy_issue = Some(
                if error.starts_with("Ranking: ") || error.starts_with("Rating: ") {
                    error
                } else {
                    format!("Triage: {error}")
                },
            );
            let _ = update(current);
        }
        let mut loaded = self::board(&board)?;
        if loaded.legacy_pending {
            let _ = refresh_legacy_pending(&mut loaded).await;
        }
        let loaded = self::board(&board)?;
        let (mut board, proposals) = sync_proposals(loaded).await?;
        let pending_board: BTreeSet<_> = board
            .items
            .iter()
            .filter(|item| item.key.starts_with("board:") && !visible_item(&board, item))
            .map(|item| item.subject.clone())
            .collect();
        let dimensions: Vec<_> = rating::get(board.scale.to_owned())
            .await?
            .dimensions
            .into_iter()
            .map(|dim| api::Dimension {
                id: dim.id,
                name: dim.name,
            })
            .collect();
        let names: BTreeMap<_, _> = dimensions
            .iter()
            .map(|dim| (dim.id.clone(), dim.name.clone()))
            .collect();
        let score_rows = rating::scores(board.scale.to_owned(), rating_lens(&lens)).await?;
        board.statuses = statuses_in(&mut HostBoardStore, &board.id)?;
        board.blockers = blockers_in(&mut HostBoardStore, &board.id)?;
        let wanted_blockers: BTreeSet<_> = active_blockers(&board)
            .into_iter()
            .map(|row| (row.blocker, row.blocked))
            .collect();
        let pending_bridge = board.effort_scale
            && board.direct_bridges
            && lens.population == population(&board.population)
            && lens.basis.as_deref().unwrap_or("both")
                == board_lens(&board).basis.as_deref().unwrap_or("both")
            && (board.legacy_issue.is_some()
                || wanted_blockers != board.preferred_blockers
                || !board.pending_priors.is_empty()
                || !board.pending_preferences.is_empty()
                || score_rows.iter().any(|row| {
                    row.score.is_some()
                        && item_on_board(&board, &row.subject)
                        && !done(&board, &row.subject)
                        && !board.bridge_parts.contains_key(&row.subject)
                }));
        let ratings = score_rows
            .iter()
            .filter(|row| !pending_board.contains(&row.subject))
            .map(|row| {
                // This is the last explanation accepted by Ranking. A pending bridge never
                // predicts an unlocked part from the current graph for display.
                let recorded = accepted_parts_for_view(
                    &board,
                    &row.subject,
                    &lens.population,
                    row.score.is_some(),
                );
                let unlocked = recorded.map_or(0.0, |(_, unlocked)| unlocked as f64 / 1000.0);
                api::Rating {
                    own_value: if board.effort_scale {
                        own_display_value(recorded, row.value)
                    } else {
                        None
                    },
                    unlocked_value: if board.effort_scale {
                        Some(unlocked)
                    } else {
                        None
                    },
                    subject: row.subject.clone(),
                    score: if unlocked > 0.0 {
                        board
                            .bridge_display
                            .get(&row.subject)
                            .copied()
                            .or(row.score)
                    } else {
                        row.score
                    },
                    quadrant: row.quadrant.clone(),
                    cost: row.cost,
                    missing: row.missing.clone(),
                }
            })
            .collect();
        let order_rows: Vec<_> =
            ranking::standings(board.ranking.to_owned(), ranking_lens(&lens).to_owned(), 0)
                .await?
                .into_iter()
                .filter(|row| {
                    !pending_board.contains(&row.subject)
                        && placed(row.fused_milli, &row.certainty, &row.places, &lens)
                })
                .collect();
        let places: BTreeMap<_, _> = order_rows
            .iter()
            .enumerate()
            .map(|(index, row)| (row.subject.clone(), index))
            .collect();
        let order: Vec<_> = order_rows
            .into_iter()
            .map(|row| {
                let title = board
                    .items
                    .iter()
                    .find(|item| item.subject == row.subject)
                    .map_or(row.title, |item| item.title.clone());
                api::Ordered {
                    subject: row.subject,
                    title,
                    score_milli: row.fused_milli.unwrap_or(0),
                    certainty: if row.certainty.is_empty() {
                        "likely".into()
                    } else {
                        row.certainty
                    },
                    comparisons: row.comparisons,
                }
            })
            .collect();
        let work: Vec<_> = merged_work(&board, &lens, &places, &names)
            .await?
            .into_iter()
            .filter(|row| {
                !pending_board.contains(&row.subject)
                    && row
                        .other
                        .as_ref()
                        .is_none_or(|other| !pending_board.contains(other))
            })
            .collect();
        let judge_board = board.deliberation_roles.iter().any(|role| role == "judge");
        // Waiting is advisory: a failed C4 read must not hide the rest of the board.
        let roots = if judge_board && !board.questions.is_empty() {
            deliberation_adapter::question_roots(&board.space)
                .await
                .ok()
        } else {
            None
        };
        let mut tested = Vec::new();
        for (subject, question) in &board.questions {
            if pending_board.contains(subject) {
                continue;
            }
            let judge_waiting = match roots.as_ref().and_then(|rows| rows.get(question)) {
                Some(nodes) => deliberation_adapter::judge_waiting(&board.space, question, nodes)
                    .await
                    .unwrap_or(false),
                None => false,
            };
            tested.push(api::Tested {
                subject: subject.clone(),
                question: question.clone(),
                answer: board.answers.get(subject).copied(),
                holds_up: board.held.get(subject).copied(),
                judge_waiting,
            });
        }
        let carried = board
            .bridged
            .keys()
            .map(|subject| api::CarriedValue {
                subject: subject.clone(),
                kind: "rating score".into(),
                source: board.scale.clone(),
            })
            .chain(board.held.keys().filter_map(|subject| {
                board
                    .questions
                    .get(subject)
                    .map(|question| api::CarriedValue {
                        subject: subject.clone(),
                        kind: "deliberation".into(),
                        source: question.clone(),
                    })
            }))
            .collect();
        let latest_statuses = statuses_in(&mut HostBoardStore, &board.id)?;
        board.statuses = latest_statuses.clone();
        board.blockers = blockers_in(&mut HostBoardStore, &board.id)?;
        let blockers = active_blockers(&board)
            .into_iter()
            .map(|row| api::Blocker {
                blocker: row.blocker,
                blocked: row.blocked,
                by: row.by,
                at: row.at,
            })
            .collect();
        let is_done = |subject: &str| {
            latest_statuses
                .get(subject)
                .is_some_and(|status| status.value == "done")
        };
        if pending_bridge && !settle_running(&board.id).unwrap_or(false) {
            let _ = request_board_work(&board.id, WORK_BRIDGE | WORK_TOP, false).await;
        }
        Ok(api::BoardView {
            id: board.id,
            source: board.source,
            space: board.space,
            scale: board.scale,
            ranking: board.ranking,
            blockers,
            items: board
                .items
                .into_iter()
                .filter(|item| {
                    !item.key.starts_with("board:") || !pending_board.contains(&item.subject)
                })
                .map(|item| api::Item {
                    status: latest_statuses
                        .get(&item.subject)
                        .filter(|status| status.value != "none")
                        .map(|status| api::ItemStatus {
                            value: status.value.clone(),
                            by: status.by.clone(),
                            at: status.at,
                        }),
                    set_back: latest_statuses
                        .get(&item.subject)
                        .filter(|status| status.value == "none")
                        .map(|status| api::ItemStatus {
                            value: status.value.clone(),
                            by: status.by.clone(),
                            at: status.at,
                        }),
                    subject: item.subject,
                    title: item.title,
                    body: item.body,
                    link: item.link,
                    gone: item.gone,
                    proposed: item.key.starts_with("proposal:"),
                    made_on_board: item.key.starts_with("board:"),
                })
                .collect(),
            proposals,
            dimensions,
            ratings,
            order: order
                .into_iter()
                .filter(|row| !is_done(&row.subject))
                .collect(),
            work: work
                .into_iter()
                .filter(|row: &api::Work| {
                    !is_done(&row.subject) && row.other.as_ref().is_none_or(|other| !is_done(other))
                })
                .collect(),
            rater_profile: board.rater_profile,
            comparer_profile: board.comparer_profile,
            population: population(&board.population),
            basis: board.basis,
            import_pending: board.pending.len() as u32,
            tested: tested
                .into_iter()
                .filter(|row| !is_done(&row.subject))
                .collect(),
            test_issue: board.test_issue,
            deliberation_roles: board.deliberation_roles,
            carried,
            legacy_confirmed: board.legacy_priors.len() as u32,
            legacy_holds: board.legacy_holds.len() as u32,
            legacy_pending: board.legacy_pending,
            legacy_updating: !board.direct_bridges,
            legacy_issue: board.legacy_issue,
            triage_voice: format!(
                "agent:{}",
                caller::self_identity().map_err(|_| "caller_unavailable".to_string())?
            ),
        })
    }
    async fn set_lens(board: String, lens: api::Lens) -> Result<(), String> {
        require_page()?;
        if !matches!(
            lens.basis.as_deref().unwrap_or("both"),
            "opinion" | "assessment" | "both"
        ) {
            return Err("invalid_lens_basis".into());
        }
        let mut board = self::board(&board)?;
        board.population = population_name(&lens.population).into();
        board.basis = lens.basis.clone().unwrap_or_else(default_basis);
        update(board.clone())?;
        request_board_work(&board.id, WORK_BRIDGE | WORK_TOP | WORK_NOTICE, true).await
    }
    async fn bridge(board: String, lens: api::Lens) -> Result<(), String> {
        require_page()?;
        request_board_work_with_lens(&board, WORK_BRIDGE | WORK_TOP, true, Some(lens)).await
    }
    async fn rate(
        board: String,
        subject: String,
        dimension: String,
        milli: u32,
    ) -> Result<(), String> {
        require_page()?;
        let board = self::board(&board)?;
        rating::rate_as(
            board.scale.to_owned(),
            subject.to_owned(),
            dimension.to_owned(),
            rating::RatingValue::Milli(milli),
            "opinion".into(),
            "self".into(),
            Some("triage page".into()),
        )
        .await?;
        // Only this item's prior is in the person's call. Items that unlock it are
        // restated by the later settle, as they are after a relation change.
        let result = bridge_rate_subject(&board.id, &board_lens(&board), &subject).await;
        if result.is_ok() {
            let _ =
                request_board_work(&board.id, WORK_BRIDGE | WORK_TOP | WORK_NOTICE, false).await;
        }
        result
    }
    async fn prefer(board: String, a: String, b: String, choice: String) -> Result<(), String> {
        require_page()?;
        let board = self::board(&board)?;
        ranking::prefer_as(
            board.ranking.clone(),
            a,
            b,
            choice,
            "opinion".into(),
            "self".into(),
        )
        .await?;
        Ok(())
    }
    async fn move_item(
        board: String,
        subject: String,
        before: String,
        after: String,
    ) -> Result<(), String> {
        require_page()?;
        let mut board = self::board(&board)?;
        let mut order = board_order(&board).await?;
        board.statuses = statuses_in(&mut HostBoardStore, &board.id)?;
        board.blockers = blockers_in(&mut HostBoardStore, &board.id)?;
        for item in board
            .items
            .iter()
            .filter(|item| !item.gone && !done(&board, &item.subject) && visible_item(&board, item))
        {
            if !order.contains(&item.subject) {
                order.push(item.subject.clone());
            }
        }
        let relations = move_relations(&order, &subject, &before, &after)?;
        for (higher, lower) in relations {
            ranking::prefer_as(
                board.ranking.clone(),
                higher,
                lower,
                "a".into(),
                "opinion".into(),
                "self".into(),
            )
            .await?;
        }
        Ok(())
    }
    async fn pin(board: String, subject: String, pinned: bool) -> Result<(), String> {
        require_page()?;
        let board = self::board(&board)?;
        if !item_on_board(&board, &subject) {
            return Err("item_not_on_board".into());
        }
        ranking::pin_as(board.ranking, subject, pinned, "self".into()).await?;
        Ok(())
    }
    async fn use_triage_values(board: String) -> Result<(), String> {
        require_page()?;
        let mut board = self::board(&board)?;
        let self_mod = caller::self_identity().map_err(|_| "caller_unavailable".to_string())?;
        let lens = legacy_lens();
        for subject in board.legacy_priors.clone() {
            let old = ranking::inspect(board.ranking.clone(), subject.clone(), lens.clone())
                .await?
                .iter()
                .any(|row| {
                    row.voice == "self"
                        && row.author == "self"
                        && row.state == "stated"
                        && old_prior_source(&row.value, &board.scale, &self_mod)
                });
            if old {
                absent(
                    ranking::retract_as(
                        board.ranking.clone(),
                        subject.clone(),
                        None,
                        "prior".into(),
                        "self".into(),
                    )
                    .await,
                )?;
            }
            board.legacy_priors.retain(|stored| stored != &subject);
            update(board.clone())?;
        }
        Ok(())
    }
    async fn add_dimension(
        board: String,
        name: String,
        direction: String,
        weight: u32,
    ) -> Result<String, String> {
        require_page()?;
        let board = self::board(&board)?;
        let direction = match direction.as_str() {
            "value" => rating::Direction::Value,
            "cost" => rating::Direction::Cost,
            "factor" => rating::Direction::Factor,
            _ => return Err("invalid_direction".into()),
        };
        let id = rating::set_dim(
            board.scale.to_owned(),
            rating::Dimension {
                id: String::new(),
                name: name.clone(),
                description: String::new(),
                low: "low".into(),
                high: "high".into(),
                direction,
                weight,
                dropped: false,
            },
        )
        .await?;
        if let Some(profile) = board.rater_profile {
            rating::configure_role(
                board.scale.to_owned(),
                rater_role(&name),
                profile.to_owned(),
                id.to_owned(),
                false,
            )
            .await?;
        }
        Ok(id)
    }
    async fn run_rater(
        board: String,
        subject: String,
        dimension: String,
    ) -> Result<String, String> {
        let board = self::board(&board)?;
        if done(&board, &subject) {
            return Err("item_done".into());
        }
        board.rater_profile.ok_or("rater_disabled")?;
        let view = rating::get(board.scale.to_owned()).await?;
        let dim = view
            .dimensions
            .iter()
            .find(|item| item.id == dimension)
            .ok_or("dimension_missing")?;
        rating::role_turn(
            board.scale.to_owned(),
            rater_role(&dim.name),
            subject.to_owned(),
            dimension.to_owned(),
        )
        .await
        .map_err(rater_failure)
    }
    async fn run_comparer(
        board: String,
        lens: api::Lens,
        skip: Vec<String>,
    ) -> Result<String, String> {
        let board = self::board(&board)?;
        let profile = board.comparer_profile.ok_or("comparer_disabled")?;
        let rank_lens = ranking_lens(&lens);
        let taker = format!("agent:local/ranking/comparer-{profile}/{profile}");
        let item_count = board.items.iter().filter(|item| !item.gone).count();
        let all_pairs = item_count.saturating_mul(item_count.saturating_sub(1)) / 2;
        let limit = u32::try_from(all_pairs).unwrap_or(u32::MAX).max(20);
        let mut count = 20u32;
        let pair = loop {
            let pairs = ranking::next_pairs(
                board.ranking.to_owned(),
                rank_lens.to_owned(),
                taker.to_owned(),
                count,
            )
            .await?;
            let exhausted = pairs.len() < count as usize;
            let statuses = statuses_in(&mut HostBoardStore, &board.id)?;
            match choose_pair(pairs, &skip, &statuses) {
                Ok(pair) => break pair,
                Err(reason) if reason == "no-pair" && !exhausted && count < limit => {
                    count = count.saturating_mul(2).min(limit);
                }
                Err(reason) => return Err(reason),
            }
        };
        ranking::role_turn(
            board.ranking.to_owned(),
            format!("comparer-{profile}"),
            profile.to_owned(),
            rank_lens.to_owned(),
            Some(pair.id.clone()),
        )
        .await
        .map_err(|failure| comparer_failure(failure, &pair.id))?;
        Ok(pair.id)
    }
    async fn test_top(board: String) -> Result<(), String> {
        require_page()?;
        test_top(&board).await?;
        let _ = triage_changes::board_changed(board.to_owned()).await;
        Ok(())
    }
    async fn copy_order(board: String, lens: api::Lens) -> Result<String, String> {
        let view = Self::get(board, lens).await?;
        let links: BTreeMap<_, _> = view
            .items
            .iter()
            .map(|item| (&item.subject, &item.link))
            .collect();
        Ok(view
            .order
            .iter()
            .enumerate()
            .map(|(index, item)| {
                format!(
                    "{}. [{}]({})",
                    index + 1,
                    markdown_label(&item.title),
                    links.get(&item.subject).map_or("", |link| link.as_str())
                )
            })
            .collect::<Vec<_>>()
            .join("\n"))
    }
    async fn read_order(board: String) -> Result<Vec<api::OrderEntry>, String> {
        let mut board = self::board(&board)?;
        let lens = board_lens(&board);
        // Both provider reads enforce the caller's space grants. No item leaves this call
        // until both succeed; this path performs no state or provider writes (F-OUT-3).
        // This rating read is the grant check required by TECHNICAL 9.1.
        rating::scores(board.scale.clone(), rating_lens(&lens)).await?;
        let standings = ranking::standings(board.ranking.clone(), ranking_lens(&lens), 0).await?;
        board.statuses = statuses_in(&mut HostBoardStore, &board.id)?;
        board.blockers = blockers_in(&mut HostBoardStore, &board.id)?;
        let placed: Vec<_> = standings
            .into_iter()
            .filter(|row| placed(row.fused_milli, &row.certainty, &row.places, &lens))
            .map(|row| (row.subject, row.certainty))
            .collect();
        Ok(order_entries(&board, &placed))
    }
}
export!(Mod);

#[cfg(test)]
fn run_ready<F: Future>(future: F) -> F::Output {
    let mut future = std::pin::pin!(future);
    let mut context = std::task::Context::from_waker(std::task::Waker::noop());
    match future.as_mut().poll(&mut context) {
        std::task::Poll::Ready(result) => result,
        std::task::Poll::Pending => panic!("the fake provider future must answer immediately"),
    }
}

#[cfg(test)]
#[test]
fn s629_ac4_f_top_4_old_confirmed_prior_keeps_its_value_source() {
    let value = br#"{"per_mille":500,"label":"rating score","source":"local/triage: rating scores@1 scale:7"}"#;
    assert!(old_prior_source(value, "scale:7", "local/triage"));
    assert!(!old_prior_source(value, "scale:8", "local/triage"));
}

#[cfg(test)]
#[test]
fn s629_ac2_f_top_4_confirmed_prior_counts_after_newer_draft() {
    // Person confirmed triage's 500; triage later drafted 600, never confirmed.
    let confirmed = br#"{"per_mille":500,"label":"rating score","source":"local/triage: rating scores@1 scale:7"}"#;
    assert!(old_prior_source(confirmed, "scale:7", "local/triage"));
}

#[cfg(test)]
#[test]
fn s629_f2_1_only_exact_self_source_and_scale_are_old_bridge_values() {
    let other = br#"{"per_mille":900,"source":"local/evil: rating scores@1 scale:7"}"#;
    let adjacent = br#"{"per_mille":500,"source":"local/triage: rating scores@1 scale:70"}"#;
    let own = br#"{"per_mille":500,"source":"local/triage: rating scores@1 scale:7"}"#;
    assert!(!old_prior_source(other, "scale:7", "local/triage"));
    assert!(!old_prior_source(adjacent, "scale:7", "local/triage"));
    assert!(old_prior_source(own, "scale:7", "local/triage"));
}

#[cfg(test)]
#[test]
fn s629_r2_1_refused_prior_is_retried_on_later_bridge() {
    let mut board = Board::default();
    let carried = carried_prior(1.0, None, Some(1.0), None, None, 0, false);
    let work = BridgeWork {
        carried: vec![("a".into(), carried)],
        scored: BTreeSet::from(["a".into()]),
        wanted: BTreeSet::new(),
    };
    record_bridge_intent(&mut board, &work);
    assert_eq!(board.bridged["a"], work.carried[0].1.milli);
    assert!(needs_prior(&board, "a", work.carried[0].1.milli)); // F-RNK-4: a refused or interrupted statement remains pending for retry.
    board.pending_priors.remove("a");
    assert!(!needs_prior(&board, "a", work.carried[0].1.milli));
}

#[cfg(test)]
#[test]
fn s629_r3_confirmed_old_hold_counts() {
    // Attitudes' confirm rewrites the stated copy's source to "agent-assisted:<draft id>"
    // (attitudes logic/src/lib.rs:3335); rating's inspect returns it unchanged.
    assert!(old_hold_source("agent-assisted:a:12"));
}

#[cfg(test)]
#[test]
fn s629_r4_pending_completion_rechecks_legacy_rows() {
    let refresh = include_str!("lib.rs")
        .split_once("async fn refresh_legacy_pending(")
        .expect("pending refresh")
        .1
        .split_once("async fn refresh_legacy(")
        .expect("pending refresh end")
        .0;
    assert!(refresh.contains("refresh_legacy(board).await?"));
    assert!(!refresh.contains("board.legacy_pending = false"));
}

#[cfg(test)]
#[test]
fn s629_r4_kept_sources_are_exact() {
    assert!(!old_hold_source(
        "caller:local/triage; deliberation answer@1 question:7"
    ));
    assert!(!old_hold_source("x agent-assisted:a:12"));
    assert!(!old_pending_hold_source(
        "agent-assisted:caller:local/triage; deliberation answer@1 question:7",
        "local/triage",
        "question:7"
    ));
}

#[cfg(test)]
#[test]
fn s629_p3_2_pending_hold_source_has_exact_caller_and_question() {
    assert!(old_pending_hold_source(
        "caller:local/triage; deliberation answer@1 question:7",
        "local/triage",
        "question:7"
    ));
    assert!(!old_pending_hold_source(
        "caller:local/evil; deliberation answer@1 question:7",
        "local/triage",
        "question:7"
    ));
    assert!(!old_pending_hold_source(
        "caller:local/triage; deliberation answer@1 question:70",
        "local/triage",
        "question:7"
    ));
}

#[cfg(test)]
#[test]
fn s629_p2_2_pending_board_rechecks_all_active_items() {
    let mut board = Board {
        items: (0..100)
            .map(|index| Item {
                key: format!("item:{index}"),
                subject: format!("item:{index}"),
                title: format!("Item {index}"),
                body: String::new(),
                link: String::new(),
                gone: false,
            })
            .collect(),
        ..Board::default()
    };
    board.items[99].gone = true;
    board.legacy_priors = vec!["item:0".into()];
    board.legacy_pending = true;
    assert_eq!(legacy_targets(&board, &board.legacy_priors).len(), 99);
    board.legacy_pending = false;
    assert_eq!(legacy_targets(&board, &board.legacy_priors).len(), 1);
}

#[cfg(test)]
#[test]
fn s629_p2_9_old_value_scan_always_includes_person_and_both_bases() {
    let lens = legacy_lens();
    assert!(lens.voices.is_empty());
    assert_eq!(lens.basis, "both");
}

#[cfg(test)]
#[test]
fn s629_p2_7_get_never_refreshes_completed_legacy_state() {
    let get = include_str!("lib.rs")
        .split_once("async fn get(board: String")
        .expect("get")
        .1
        .split_once("async fn set_lens")
        .expect("get end")
        .0;
    assert_eq!(get.matches("refresh_legacy(").count(), 0);
    assert_eq!(get.matches("refresh_legacy_pending(").count(), 1);
    assert!(get.contains(
        "if loaded.legacy_pending {\n            let _ = refresh_legacy_pending(&mut loaded).await;"
    ));
}

#[cfg(test)]
#[test]
fn s629_f1_2_removed_scored_item_does_not_block_retract() {
    let mut bridged = BTreeMap::from([("gone".to_string(), 600)]);
    let result = run_ready(retract_unscored_prior(&mut bridged, "gone", || {
        std::future::ready(Err("entry_missing".into()))
    }));
    assert_eq!(result, Ok(()));
    assert!(bridged.is_empty());
}

#[cfg(test)]
#[test]
fn s632_r2_r2_1_background_top_retries_only_conflicts_three_times() {
    use std::cell::Cell;
    let attempts = Cell::new(0);
    let pauses = Cell::new(0);
    let result = run_ready(retry_top_conflicts(
        || async {
            attempts.set(attempts.get() + 1);
            if attempts.get() < 3 {
                Err("conflict".into())
            } else {
                Ok(())
            }
        },
        || async {
            pauses.set(pauses.get() + 1);
        },
    ));
    assert_eq!(result, Ok(()));
    assert_eq!((attempts.get(), pauses.get()), (3, 2));
    attempts.set(0);
    pauses.set(0);
    let result = run_ready(retry_top_conflicts(
        || async {
            attempts.set(attempts.get() + 1);
            Err("refused".into())
        },
        || async {
            pauses.set(pauses.get() + 1);
        },
    ));
    assert_eq!(result, Err("refused".into()));
    assert_eq!((attempts.get(), pauses.get()), (1, 0));
    attempts.set(0);
    pauses.set(0);
    let result = run_ready(retry_top_conflicts(
        || async {
            attempts.set(attempts.get() + 1);
            Err("conflict".into())
        },
        || async {
            pauses.set(pauses.get() + 1);
        },
    ));
    assert_eq!(result, Err("conflict".into()));
    assert_eq!((attempts.get(), pauses.get()), (3, 2));
}

#[cfg(test)]
#[test]
fn s629_f1_4_scan_survives_partial_replay_and_hold_is_not_repeated() {
    let mut board = Board::default();
    board.bridged.insert("a".into(), 500);
    board.held.insert("a".into(), 5000);
    record_legacy_scan(&mut board, vec!["a".into()], vec!["a".into()], true);
    assert!(board.legacy_scanned);
    assert_eq!(board.legacy_priors, ["a"]);
    assert_eq!(board.bridged["a"], 500); // persisted scan precedes clearing
    clear_legacy_cache(&mut board);
    board.bridged.insert("a".into(), 600);
    board.held.insert("a".into(), 6000);
    clear_legacy_cache(&mut board); // a retry leaves completed writes alone
    assert_eq!(board.bridged["a"], 600);
    assert!(!needs_hold_replay(&board, "a", 6000));
    assert_eq!(board.legacy_holds, ["a"]);
}

#[cfg(test)]
mod s538_tests {
    use super::*;

    fn pair(id: &str) -> ranking::Pair {
        ranking::Pair {
            id: id.into(),
            a: "a".into(),
            b: "b".into(),
            need: "compare".into(),
            reason: String::new(),
            priority: 1,
        }
    }

    #[test]
    fn s538_p1_1_choose_first_unskipped_pair() {
        let pairs = vec![pair("p1"), pair("p2")];
        assert_eq!(
            choose_pair(pairs.clone(), &[], &BTreeMap::new())
                .expect("first")
                .id,
            "p1"
        );
        assert_eq!(
            choose_pair(pairs.clone(), &["p1".into()], &BTreeMap::new())
                .expect("second")
                .id,
            "p2"
        );
        assert_eq!(
            choose_pair(pairs, &["p1".into(), "p2".into()], &BTreeMap::new()).map(|p| p.id),
            Err("no-pair".into())
        );
    }

    #[test]
    fn s632_r1_f1_3_choose_pair_skips_done_on_either_side() {
        let mut second = pair("p2");
        second.a = "b".into();
        second.b = "c".into();
        let mut statuses = BTreeMap::new();
        statuses.insert(
            "a".into(),
            ItemStatus {
                value: "done".into(),
                by: "page".into(),
                at: 1,
            },
        );
        assert_eq!(
            choose_pair(vec![pair("p1"), second.clone()], &[], &statuses)
                .expect("active pair")
                .id,
            "p2"
        );
        statuses.insert(
            "c".into(),
            ItemStatus {
                value: "done".into(),
                by: "page".into(),
                at: 2,
            },
        );
        assert_eq!(
            choose_pair(vec![pair("p1"), second], &[], &statuses).map(|p| p.id),
            Err("no-pair".into())
        );
    }

    #[test]
    fn s538_ac2_f_agt_4_role_failures_keep_claim_and_session_distinct() {
        assert_eq!(
            rater_failure(attitudes::RoleFailureDetailed::ClaimHeld),
            "claim-held"
        );
        assert_eq!(
            rater_failure(attitudes::RoleFailureDetailed::SessionLimit),
            "session-limit"
        );
        assert_eq!(
            comparer_failure(ranking::RoleFailure::ClaimHeld, "pair:7"),
            "claim-held:pair:7"
        );
        assert_eq!(
            comparer_failure(ranking::RoleFailure::SessionLimit, "pair:7"),
            "session-limit"
        );
        for (failure, expected) in [
            (attitudes::RoleFailureDetailed::Refused, "refused"),
            (attitudes::RoleFailureDetailed::Unavailable, "unavailable"),
            (attitudes::RoleFailureDetailed::Failed, "failed"),
        ] {
            let code = rater_failure(failure);
            assert_eq!(code, expected);
            assert!(!code.contains("claim-held") && code != "session-limit");
        }
        for (failure, expected) in [
            (ranking::RoleFailure::Refused, "refused"),
            (ranking::RoleFailure::Unavailable, "unavailable"),
            (ranking::RoleFailure::Failed, "failed"),
            (ranking::RoleFailure::RoleNotInFrame, "role-not-in-frame"),
            (ranking::RoleFailure::NoPair, "no-pair"),
        ] {
            let code = comparer_failure(failure, "pair:7");
            assert_eq!(code, expected);
            assert!(!code.contains("claim-held") && code != "session-limit");
        }
    }
}

#[cfg(test)]
mod s547_commit_error_tests {
    use super::*;

    #[test]
    fn ac1_commit_conflict_has_distinct_code_f_itm_2() {
        assert_eq!(commit_error(state::StateError::Conflict), "conflict");
        assert_eq!(
            commit_error(state::StateError::Refused(
                watane::host::refusal::Code::Internal
            )),
            "state_unavailable"
        );
    }
}

#[cfg(test)]
mod s597_storage_tests {
    use super::*;

    #[test]
    fn f_itm_6_two_reads_registering_one_proposal_both_succeed() {
        let mut store = MemoryStore::default();
        update_in(&mut store, sample("two-gets")).unwrap();
        let previous = board_in(&mut store, "two-gets").unwrap();
        let mut written = previous.clone();
        written.items.push(Item {
            key: "proposal:p".into(),
            subject: "p".into(),
            title: "P".into(),
            body: String::new(),
            link: String::new(),
            gone: false,
        });
        written.registered.push("p".into());
        save_import_fields_in(&mut store, &written, &previous).unwrap();
        assert_eq!(
            save_import_fields_in(&mut store, &written, &previous),
            Ok(())
        );
    }

    #[derive(Default)]
    struct MemoryStore {
        values: BTreeMap<String, Vec<u8>>,
        writes: Vec<String>,
    }

    impl BoardStore for MemoryStore {
        fn get(&mut self, key: &str) -> Result<Option<Vec<u8>>, String> {
            Ok(self.values.get(key).cloned())
        }

        fn put(&mut self, key: &str, value: &[u8]) -> Result<(), String> {
            self.values.insert(key.into(), value.to_vec());
            self.writes.push(key.into());
            Ok(())
        }

        fn commit(&mut self) -> Result<(), String> {
            Ok(())
        }
    }

    fn sample(id: &str) -> Board {
        Board {
            id: id.into(),
            source: format!("{id}.md"),
            space: id.into(),
            scale: format!("scale:{id}"),
            ranking: format!("ranking:{id}"),
            ..Board::default()
        }
    }

    #[test]
    fn f_rnk_4_overlapping_bridges_repair_late_prior() {
        let mut store = MemoryStore::default();
        update_in(&mut store, sample("race")).unwrap();
        let work = |s: f64| BridgeWork {
            carried: vec![(
                "x".into(),
                carried_prior(s, None, None, None, None, 0, false),
            )],
            scored: BTreeSet::from(["x".into()]),
            wanted: BTreeSet::new(),
        };
        let (old, new) = (work(3.0), work(6.0));
        let a0 = board_in(&mut store, "race").unwrap();
        let mut a = a0.clone();
        record_bridge_intent(&mut a, &old);
        save_bridge_cache_in(&mut store, &a, &a0).unwrap();
        let ai = a.clone();
        let b0 = board_in(&mut store, "race").unwrap();
        let mut b = b0.clone();
        record_bridge_intent(&mut b, &new);
        save_bridge_cache_in(&mut store, &b, &b0).unwrap();
        let bi = b.clone();
        b.pending_priors.remove("x");
        save_bridge_cache_in(&mut store, &b, &bi).unwrap();
        a.pending_priors.remove("x"); // A's late state_prior(old) lands after B's
        assert_eq!(
            save_bridge_cache_in(&mut store, &a, &ai),
            Err("conflict".into())
        );
        let mut retry = board_in(&mut store, "race").unwrap();
        record_bridge_intent(&mut retry, &new);
        assert!(
            retry.pending_priors.contains("x"),
            "Ranking holds old milli; board says new accepted"
        ); // F-RNK-4
    }

    fn relation_board(id: &str) -> Board {
        let mut board = sample(id);
        board.effort_scale = true;
        for subject in ["a", "b"] {
            board.items.push(Item {
                key: subject.into(),
                subject: subject.into(),
                title: subject.into(),
                body: String::new(),
                link: String::new(),
                gone: false,
            });
        }
        board
    }

    #[test]
    fn f_rnk_4_late_stated_preference_is_kept_for_retract() {
        let mut store = MemoryStore::default();
        let pair = ("a".to_string(), "b".to_string());
        let mut board = relation_board("late-state");
        board.preferred_blockers.insert(pair.clone());
        board.pending_preferences.insert(pair.clone());
        update_in(&mut store, board).unwrap();
        let a0 = board_in(&mut store, "late-state").unwrap();
        let mut a = a0.clone();
        a.pending_preferences.remove(&pair); // A's Ranking state succeeds after B removes it.
        let mut b = a0.clone();
        b.preferred_blockers.remove(&pair);
        b.pending_preferences.remove(&pair);
        save_bridge_cache_in(&mut store, &b, &a0).unwrap();
        assert_eq!(
            save_bridge_cache_in(&mut store, &a, &a0),
            Err("conflict".into())
        );
        let saved = board_in(&mut store, "late-state").unwrap();
        assert!(saved.preferred_blockers.contains(&pair)); // F-RNK-4: next pass retracts the unwanted planted preference.
        assert!(!saved.pending_preferences.contains(&pair));
    }

    #[test]
    fn f_rnk_4_late_retracted_preference_is_pending_when_wanted_again() {
        let mut store = MemoryStore::default();
        let pair = ("a".to_string(), "b".to_string());
        let mut board = relation_board("late-retract");
        board.preferred_blockers.insert(pair.clone());
        update_in(&mut store, board).unwrap();
        let a0 = board_in(&mut store, "late-retract").unwrap();
        let mut a = a0.clone();
        a.preferred_blockers.remove(&pair); // A retracts after the relation returns.
        write_blocker_in(&mut store, &a0, "a", "b", true, "page", 1).unwrap();
        assert_eq!(
            save_bridge_cache_in(&mut store, &a, &a0),
            Err("conflict".into())
        );
        let saved = board_in(&mut store, "late-retract").unwrap();
        assert!(saved.preferred_blockers.contains(&pair));
        assert!(saved.pending_preferences.contains(&pair)); // F-RNK-4: next pass restates a preference that A retracted.
    }

    #[test]
    fn f_itm_6_f_rnk_4_late_whole_board_save_keeps_bridge_marks() {
        let mut store = MemoryStore::default();
        update_in(&mut store, sample("stale")).unwrap();
        let before = board_in(&mut store, "stale").unwrap();
        let mut bridge = before.clone();
        bridge.bridged.insert("x".into(), 600);
        bridge.pending_priors.insert("x".into());
        save_bridge_cache_in(&mut store, &bridge, &before).unwrap();
        let mut late_import = before.clone();
        late_import.active_keys.push("x".into());
        save_import_fields_in(&mut store, &late_import, &before).unwrap();
        assert!(
            board_in(&mut store, "stale")
                .unwrap()
                .pending_priors
                .contains("x")
        ); // F-ITM-2, F-RNK-4: reload preserves bridge intent.
        let mut late_proposal = before.clone();
        late_proposal.proposals.push(Proposal {
            key: "request".into(),
            index: 0,
            subject: "new".into(),
            title: "New".into(),
            body: String::new(),
            draft_id: Some("draft".into()),
        });
        save_proposal_fields_in(&mut store, &late_proposal, &before).unwrap();
        assert!(
            board_in(&mut store, "stale")
                .unwrap()
                .pending_priors
                .contains("x")
        ); // F-ITM-6, F-RNK-4: a late draft preserves bridge intent.
        let mut late_legacy = before;
        late_legacy.legacy_priors.push("old".into());
        save_legacy_fields_in(&mut store, &late_legacy).unwrap();
        assert!(
            board_in(&mut store, "stale")
                .unwrap()
                .pending_priors
                .contains("x")
        ); // F-ITM-6, F-RNK-4: a late scan preserves bridge intent.
    }

    #[test]
    fn s640_f_itm_2_late_top_save_cannot_restore_removed_source_item() {
        let mut store = MemoryStore::default();
        let mut before = sample("late-top");
        before.items.push(Item {
            key: "old".into(),
            subject: "old".into(),
            title: "Old".into(),
            body: String::new(),
            link: String::new(),
            gone: false,
        });
        before.active_keys.push("old".into());
        update_in(&mut store, before.clone()).unwrap();
        let mut removed = before.clone();
        removed.items[0].gone = true;
        removed.active_keys.clear();
        update_in(&mut store, removed).unwrap();
        let mut stale_top = before.clone();
        stale_top.questions.insert("old".into(), "question".into());
        save_top_state_in(&mut store, &stale_top, &before).unwrap();
        let saved = board_in(&mut store, "late-top").unwrap();
        assert!(saved.items[0].gone);
        assert!(saved.active_keys.is_empty());
        assert!(!saved.questions.contains_key("old")); // F-ITM-2: a late top open leaves no question for a removed item.
    }

    #[test]
    fn s640_f_top_1_unchanged_top_state_makes_no_board_write() {
        let mut store = MemoryStore::default();
        let mut initial = sample("quiet-top");
        initial.items.push(Item {
            key: "x".into(),
            subject: "x".into(),
            title: "X".into(),
            body: String::new(),
            link: String::new(),
            gone: false,
        });
        update_in(&mut store, initial).unwrap();
        let board = board_in(&mut store, "quiet-top").unwrap();
        store.writes.clear();
        save_top_state_in(&mut store, &board, &board).unwrap();
        assert!(store.writes.is_empty()); // F-TOP-1: an unchanged top does not wake another pass.
        let mut changed = board.clone();
        changed.questions.insert("x".into(), "q".into());
        save_top_state_in(&mut store, &changed, &board).unwrap();
        assert_eq!(store.writes, [board_key("quiet-top")]);
        store.writes.clear();
        save_top_state_in(&mut store, &changed, &board).unwrap();
        assert!(store.writes.is_empty()); // F-TOP-1: a repeated result does not write the board twice.
    }

    #[test]
    fn s640_p2_settle_gate_cannot_rewrite_items_during_reload() {
        let mut store = MemoryStore::default();
        let mut board = sample("first");
        board.items.push(Item {
            key: "a".into(),
            subject: "a".into(),
            title: "A".into(),
            body: String::new(),
            link: String::new(),
            gone: false,
        });
        update_in(&mut store, board).expect("board");
        let mut reloaded = board_in(&mut store, "first").expect("board");
        reloaded.items[0].gone = true;
        update_in(&mut store, reloaded).expect("reload");
        store.writes.clear();
        put_settle_gate(
            &mut store,
            "first",
            &SettleGate {
                running_at: 5,
                requested: true,
                ..SettleGate::default()
            },
        )
        .expect("settle");
        assert_eq!(store.writes, ["board-settle:first"]); // F-ITM-3: settle scheduling cannot restore a removed source item.
        assert!(board_in(&mut store, "first").expect("board").items[0].gone);
    }

    #[test]
    fn s640_p3_3_settle_gate_lease_expiry_recovers_a_cut_worker() {
        let mut gate = SettleGate::default();
        assert_eq!(
            claim_gate(&mut gate, 100, WORK_BRIDGE),
            (SettleClaim::Run(100, WORK_BRIDGE), true)
        );
        assert_eq!(
            claim_gate(&mut gate, 200, WORK_TOP),
            (SettleClaim::Wait, true)
        );
        assert!(gate.requested);
        assert_eq!(
            claim_gate(&mut gate, 5_100, WORK_NOTICE),
            (SettleClaim::Run(5_100, WORK_TOP | WORK_NOTICE), true)
        ); // F-RNK-4: a later read can recover after the lease.
        assert!(!gate.requested);
    }

    #[test]
    fn s640_p3_3_settle_gate_queues_one_rerun() {
        let mut gate = SettleGate::default();
        let owner = 100;
        assert_eq!(
            claim_gate(&mut gate, owner, WORK_BRIDGE).0,
            SettleClaim::Run(owner, WORK_BRIDGE)
        );
        assert_eq!(
            claim_gate(&mut gate, 200, WORK_TOP),
            (SettleClaim::Wait, true)
        );
        assert_eq!(
            claim_gate(&mut gate, 300, WORK_TOP),
            (SettleClaim::Joined, false)
        );
        assert_eq!(finish_gate(&mut gate, owner, 400), ((), true));
        assert_eq!(
            claim_waiting_gate(&mut gate, 401),
            (Some((401, WORK_TOP)), true)
        );
        assert!(!gate.requested);
        assert_eq!(finish_gate(&mut gate, 401, 500), ((), true));
        assert_eq!(gate.running_at, 0); // F-RNK-4: a burst adds one further pass.
    }

    #[test]
    fn s640_f_rnk_4_settle_gate_absorbs_debounced_requests() {
        let mut gate = SettleGate::default();
        let owner = 100;
        claim_gate(&mut gate, owner, WORK_BRIDGE);
        assert_eq!(
            claim_gate(&mut gate, 200, WORK_TOP),
            (SettleClaim::Wait, true)
        );
        assert_eq!(absorb_gate(&mut gate, owner), (Some(WORK_TOP), true));
        assert_eq!(absorb_gate(&mut gate, owner), (Some(0), false));
        assert_eq!(finish_gate(&mut gate, owner, 300), ((), true));
        assert_eq!(claim_waiting_gate(&mut gate, 301), (Some((0, 0)), true));
    }

    #[test]
    fn s640_p3_3_old_worker_cannot_finish_a_newer_lease() {
        let mut gate = SettleGate::default();
        let old = 100;
        claim_gate(&mut gate, old, WORK_BRIDGE);
        let new = 5_100;
        assert_eq!(
            claim_gate(&mut gate, new, WORK_TOP).0,
            SettleClaim::Run(new, WORK_TOP)
        );
        assert_eq!(finish_gate(&mut gate, old, 5_101), ((), false));
        assert_eq!(gate.owner, new); // F-RNK-4: an expired worker does not clear a newer lease.
        assert_eq!(finish_gate(&mut gate, new, 5_102), ((), true));
    }

    #[test]
    fn s640_r4b_debounce_starts_with_continuous_requests() {
        let first = 100;
        for now in [500, 900, 1_300, 1_700] {
            assert!(!debounce_due(first, now));
        }
        assert!(debounce_due(first, 2_100));
    }

    #[test]
    fn s640_r4b_person_order_change_during_pass_gets_top_and_page_notice() {
        let mut gate = SettleGate::default();
        claim_gate(&mut gate, 100, WORK_BRIDGE);
        let order_event = WORK_TOP | WORK_LEGACY | WORK_NOTICE;
        assert_eq!(claim_gate(&mut gate, 200, order_event), (SettleClaim::Wait, true));
        assert_eq!(finish_gate(&mut gate, 100, 300), ((), true));
        assert_eq!(claim_waiting_gate(&mut gate, 301), (Some((301, order_event)), true));
    }

    #[test]
    fn s640_r2b_intent_survives_cut_off_before_ranking_statements() {
        let mut store = MemoryStore::default();
        let board = Board {
            effort_scale: true,
            ..sample("intent")
        };
        update_in(&mut store, board).expect("board");
        let before = board_in(&mut store, "intent").expect("before");
        let pair = ("a".to_string(), "b".to_string());
        let carried = carried_prior(4.0, None, Some(3.0), Some(1.0), Some(3.0), 9000, true);
        let milli = carried.milli;
        let work = BridgeWork {
            carried: vec![("a".into(), carried)],
            scored: BTreeSet::from(["a".into()]),
            wanted: BTreeSet::from([pair.clone()]),
        };
        let mut planned = before.clone();
        record_bridge_intent(&mut planned, &work);
        save_bridge_cache_in(&mut store, &planned, &before).expect("intent save");
        drop(planned); // The task ends before either Ranking call.
        let mut resumed = board_in(&mut store, "intent").expect("reopen");
        assert!(resumed.pending_priors.contains("a")); // F-RNK-4: a saved unaccepted prior must be retried.
        assert!(resumed.pending_preferences.contains(&pair)); // F-RNK-4: a saved unaccepted preference must be retried.
        assert!(needs_prior(&resumed, "a", milli));
        record_bridge_intent(&mut resumed, &work);
        assert_eq!(
            resumed
                .pending_preferences
                .intersection(&work.wanted)
                .count(),
            1
        );
        assert!(!resumed.bridge_parts.contains_key("a")); // F-OUT-2: no accepted explanation is shown yet.
    }

    #[test]
    fn f_rnk_4_resume_after_priors_but_before_preferences() {
        use std::cell::Cell;
        let mut store = MemoryStore::default();
        let board = Board {
            effort_scale: true,
            ..sample("mid-batch")
        };
        update_in(&mut store, board).unwrap();
        let before = board_in(&mut store, "mid-batch").unwrap();
        let pair = ("a".to_string(), "b".to_string());
        let work = BridgeWork {
            carried: vec![(
                "a".into(),
                carried_prior(4.0, None, Some(3.0), Some(1.0), Some(3.0), 9000, true),
            )],
            scored: BTreeSet::from(["a".into()]),
            wanted: BTreeSet::from([pair.clone()]),
        };
        let mut interrupted = before.clone();
        record_bridge_intent(&mut interrupted, &work);
        save_bridge_cache_in(&mut store, &interrupted, &before).unwrap();
        let intent = interrupted.clone();
        let prior_calls = Cell::new(0);
        run_ready(apply_carried_priors_with(
            &mut interrupted,
            &work,
            false,
            |_, _, _, _| {
                prior_calls.set(prior_calls.get() + 1);
                std::future::ready(Ok(()))
            },
        ))
        .unwrap();
        save_bridge_cache_in(&mut store, &interrupted, &intent).unwrap();
        let resumed = board_in(&mut store, "mid-batch").unwrap();
        assert_eq!(prior_calls.get(), 1);
        assert!(!resumed.pending_priors.contains("a"));
        assert!(resumed.pending_preferences.contains(&pair)); // F-RNK-4: after a cut, the next bridge states the missing preference.
    }

    #[test]
    fn s636_ac1_ac2_f_itm_9_blockers_refuse_cycles_and_unknown_items() {
        let mut store = MemoryStore::default();
        let mut board = sample("first");
        for name in ["A", "B", "C"] {
            board.items.push(Item {
                key: name.into(),
                subject: name.into(),
                title: name.into(),
                body: String::new(),
                link: String::new(),
                gone: false,
            });
        }
        update_in(&mut store, board.clone()).expect("board");
        write_blocker_in(&mut store, &board, "A", "B", true, "page", 100).expect("first");
        write_blocker_in(&mut store, &board, "B", "C", true, "agent", 200).expect("second");
        let before = store.values.clone();
        assert_eq!(
            write_blocker_in(&mut store, &board, "C", "A", true, "page", 300),
            Err("blocker_cycle:C -> A -> B -> C".into())
        ); // F-ITM-9
        assert_eq!(
            write_blocker_in(&mut store, &board, "A", "A", true, "page", 300),
            Err("blocker_cycle:A -> A".into())
        ); // F-ITM-9
        assert_eq!(
            write_blocker_in(&mut store, &board, "A", "foreign", true, "page", 300),
            Err("item_not_on_board:foreign".into())
        ); // F-ITM-9
        assert_eq!(store.values, before);
        let restored = board_in(&mut store, "first").expect("restored");
        assert_eq!(blocked_by(&restored, "C"), vec!["B"]); // F-OUT-3
        assert_eq!(
            restored
                .blockers
                .get(&("B".into(), "C".into()))
                .map(|row| (row.by.as_str(), row.at)),
            Some(("agent", 200))
        );
        write_blocker_in(&mut store, &restored, "B", "C", false, "page", 400).expect("remove");
        assert!(blocked_by(&board_in(&mut store, "first").expect("restored"), "C").is_empty());
    }

    #[test]
    fn s636_ac3_f_itm_9_blocker_survives_stale_save_and_inactive_item() {
        let mut store = MemoryStore::default();
        let mut board = sample("first");
        for name in ["A", "B"] {
            board.items.push(Item {
                key: name.into(),
                subject: name.into(),
                title: name.into(),
                body: String::new(),
                link: String::new(),
                gone: false,
            });
        }
        update_in(&mut store, board.clone()).expect("board");
        write_blocker_in(&mut store, &board, "A", "B", true, "page", 100).expect("relation");
        update_in(&mut store, board.clone()).expect("stale board write");
        let mut restored = board_in(&mut store, "first").expect("restored");
        assert_eq!(blocked_by(&restored, "B"), vec!["A"]); // F-ITM-9
        write_status_in(
            &mut store,
            &restored,
            "A",
            ItemStatus {
                value: "done".into(),
                by: "page".into(),
                at: 200,
            },
        )
        .expect("done");
        restored = board_in(&mut store, "first").expect("restored");
        assert!(blocked_by(&restored, "B").is_empty());
        write_status_in(
            &mut store,
            &restored,
            "A",
            ItemStatus {
                value: "none".into(),
                by: "page".into(),
                at: 300,
            },
        )
        .expect("set back");
        restored = board_in(&mut store, "first").expect("restored");
        assert_eq!(blocked_by(&restored, "B"), vec!["A"]);
        restored.items[0].gone = true;
        assert!(blocked_by(&restored, "B").is_empty());
        restored.items[0].gone = false;
        assert_eq!(blocked_by(&restored, "B"), vec!["A"]);
    }

    #[test]
    fn adv_s636_diamonds_make_set_blocker_linear_f_itm_9() {
        let k = 20;
        let mut store = MemoryStore::default();
        let mut board = sample("first");
        let item = |n: &str| Item {
            key: n.into(),
            subject: n.into(),
            title: n.into(),
            body: String::new(),
            link: String::new(),
            gone: false,
        };
        board.items.push(item("X"));
        for i in 0..=k {
            for p in ["N", "L", "R"] {
                board.items.push(item(&format!("{p}{i}")));
            }
        }
        update_in(&mut store, board.clone()).expect("board");
        for i in 0..k {
            for (a, b) in [
                (format!("N{i}"), format!("L{i}")),
                (format!("N{i}"), format!("R{i}")),
                (format!("L{i}"), format!("N{}", i + 1)),
                (format!("R{i}"), format!("N{}", i + 1)),
            ] {
                write_blocker_in(&mut store, &board, &a, &b, true, "agent:x", 1).expect("diamond");
            }
        }
        let started = std::time::Instant::now();
        write_blocker_in(&mut store, &board, "X", "N0", true, "page", 2).expect("page relation");
        assert!(started.elapsed().as_secs() < 1);
    }

    #[test]
    fn s636_r1_1024_relations_cycle_check_stays_under_one_second() {
        let mut store = MemoryStore::default();
        let mut board = sample("first");
        for i in 0..=1024 {
            let name = format!("N{i}");
            board.items.push(Item {
                key: name.clone(),
                subject: name.clone(),
                title: name,
                body: String::new(),
                link: String::new(),
                gone: false,
            });
        }
        update_in(&mut store, board.clone()).expect("board");
        let rows: Vec<_> = (0..1024)
            .map(|i| Blocker {
                blocker: format!("N{i}"),
                blocked: format!("N{}", i + 1),
                by: "page".into(),
                at: 1,
            })
            .collect();
        store
            .put(
                &blocker_key("first"),
                &serde_json::to_vec(&rows).expect("rows"),
            )
            .expect("stored");
        let started = std::time::Instant::now();
        let rows = blockers_in(&mut store, "first").expect("blockers");
        assert_eq!(
            cycle_from(&rows, "N0", "N1024").as_ref().map(Vec::len),
            Some(1025)
        );
        assert!(started.elapsed().as_secs() < 1);
    }

    #[test]
    fn s636_r1_f_itm_9_remove_gone_and_refuse_done_with_hidden_reason() {
        let mut store = MemoryStore::default();
        let mut board = sample("first");
        for name in ["A", "B", "C"] {
            board.items.push(Item {
                key: name.into(),
                subject: name.into(),
                title: name.into(),
                body: String::new(),
                link: String::new(),
                gone: false,
            });
        }
        update_in(&mut store, board.clone()).expect("board");
        write_blocker_in(&mut store, &board, "A", "B", true, "page", 1).expect("first");
        write_blocker_in(&mut store, &board, "B", "C", true, "page", 1).expect("second");
        board.statuses.insert(
            "B".into(),
            ItemStatus {
                value: "done".into(),
                by: "page".into(),
                at: 2,
            },
        );
        assert_eq!(
            write_blocker_in(&mut store, &board, "B", "A", true, "page", 3),
            Err("item_done:B".into())
        ); // F-ITM-9
        assert_eq!(
            write_blocker_in(&mut store, &board, "C", "A", true, "page", 3),
            Err("blocker_cycle:C -> A -> B -> C;hidden:A -> B:done:B".into())
        ); // F-ITM-9
        board.items[0].gone = true;
        write_blocker_in(&mut store, &board, "A", "B", false, "page", 4).expect("remove gone"); // F-ITM-9
        assert_eq!(blockers_in(&mut store, "first").expect("blockers").len(), 1);
    }

    #[test]
    fn s636_r1_f_itm_9_limit_names_hidden_relations() {
        let mut store = MemoryStore::default();
        let mut board = sample("first");
        for i in 0..1024 {
            let name = format!("A{i}");
            board.items.push(Item {
                key: name.clone(),
                subject: name.clone(),
                title: name,
                body: String::new(),
                link: String::new(),
                gone: false,
            });
        }
        for name in ["B", "C"] {
            board.items.push(Item {
                key: name.into(),
                subject: name.into(),
                title: name.into(),
                body: String::new(),
                link: String::new(),
                gone: false,
            });
        }
        update_in(&mut store, board.clone()).expect("board");
        let rows: Vec<_> = (0..1024)
            .map(|i| Blocker {
                blocker: format!("A{i}"),
                blocked: "B".into(),
                by: "page".into(),
                at: 1,
            })
            .collect();
        store
            .put(
                &blocker_key("first"),
                &serde_json::to_vec(&rows).expect("rows"),
            )
            .expect("stored");
        board.items[1024].gone = true;
        assert_eq!(
            write_blocker_in(&mut store, &board, "C", "A0", true, "page", 2),
            Err("blocker_limit:1024:1024".into())
        ); // F-ITM-9
        board.items[0].gone = true;
        write_blocker_in(&mut store, &board, "A0", "B", false, "page", 3).expect("remove hidden");
        assert_eq!(
            blockers_in(&mut store, "first").expect("blockers").len(),
            1023
        );
    }

    #[test]
    fn adv_s636_read_order_cubic_in_blockers_f_out_3() {
        let mut board = sample("large");
        for i in 0..300 {
            let subject = format!("I{i}");
            board.items.push(Item {
                key: subject.clone(),
                subject: subject.clone(),
                title: subject,
                body: String::new(),
                link: String::new(),
                gone: false,
            });
        }
        'relations: for from in 0..300 {
            for to in (from + 1)..300 {
                let blocker = format!("I{from}");
                let blocked = format!("I{to}");
                board.blockers.insert(
                    (blocker.clone(), blocked.clone()),
                    Blocker {
                        blocker,
                        blocked,
                        by: "agent:builder".into(),
                        at: 1,
                    },
                );
                if board.blockers.len() == 1024 {
                    break 'relations;
                }
            }
        }
        let placed: Vec<_> = (0..300).map(|i| (format!("I{i}"), "sure".into())).collect();
        let rows = order_entries(&board, &placed);
        assert_eq!(rows.len(), 300); // F-OUT-3
    }

    #[test]
    fn s636_p2_1_read_order_lists_active_blockers_per_row() {
        let mut board = sample("order");
        for name in ["A", "B", "C", "D"] {
            board.items.push(Item {
                key: name.into(),
                subject: name.into(),
                title: name.into(),
                body: String::new(),
                link: String::new(),
                gone: false,
            });
        }
        for (blocker, blocked) in [("A", "C"), ("B", "C"), ("A", "B"), ("D", "B")] {
            board.blockers.insert(
                (blocker.into(), blocked.into()),
                Blocker {
                    blocker: blocker.into(),
                    blocked: blocked.into(),
                    by: "agent:builder".into(),
                    at: 1,
                },
            );
        }
        board.statuses.insert(
            "D".into(),
            ItemStatus {
                value: "done".into(),
                by: "agent:builder".into(),
                at: 2,
            },
        );
        let placed = vec![
            ("C".to_string(), "sure".to_string()),
            ("A".to_string(), "sure".to_string()),
        ];
        let rows: Vec<_> = order_entries(&board, &placed)
            .into_iter()
            .map(|row| (row.subject, row.blocked_by))
            .collect();
        assert_eq!(
            rows,
            vec![
                ("C".to_string(), vec!["A".to_string(), "B".to_string()]),
                ("A".to_string(), vec![]),
                ("B".to_string(), vec!["A".to_string()]),
            ]
        ); // F-OUT-3: placed and unplaced rows; a done blocker stays hidden
    }

    #[test]
    fn s632_ac4_f_itm_8_status_survives_stale_whole_board_save() {
        let mut store = MemoryStore::default();
        let mut original = sample("first");
        original.items.push(Item {
            key: "a".into(),
            subject: "item:a".into(),
            title: "A".into(),
            body: "".into(),
            link: "".into(),
            gone: false,
        });
        update_in(&mut store, original).expect("initial board");
        let initial = board_in(&mut store, "first").expect("read initial board");
        write_status_in(
            &mut store,
            &initial,
            "item:a",
            ItemStatus {
                value: "start-requested".into(),
                by: "page".into(),
                at: 1000,
            },
        )
        .expect("first status");
        let mut stale = board_in(&mut store, "first").expect("read before agent call");
        write_status_in(
            &mut store,
            &stale,
            "item:a",
            ItemStatus {
                value: "done".into(),
                by: "agent:builder".into(),
                at: 1234,
            },
        )
        .expect("agent status");
        stale.population = "agents".into();
        update_in(&mut store, stale).expect("old whole board save");
        let loaded = board_in(&mut store, "first").expect("read after save");
        assert_eq!(
            status_on(&loaded, "item:a").map(|row| row.value.as_str()),
            Some("done")
        );
        assert_eq!(loaded.population, "agents");
        assert!(order_entries(&loaded, &[("item:a".into(), "sure".into())]).is_empty());
        let mut gone = loaded.clone();
        gone.items[0].gone = true;
        update_in(&mut store, gone).expect("source reload removes item");
        let mut back = board_in(&mut store, "first").expect("load gone item");
        back.items[0].gone = false;
        update_in(&mut store, back).expect("source reload restores item");
        assert_eq!(
            status_on(&board_in(&mut store, "first").expect("restored"), "item:a")
                .map(|row| row.value.as_str()),
            Some("done")
        );
    }

    #[test]
    fn s632_ac1_f_itm_8_rejects_bad_subject_and_status_without_write() {
        let mut store = MemoryStore::default();
        let mut board = sample("first");
        board.items.push(Item {
            key: "a".into(),
            subject: "item:a".into(),
            title: "A".into(),
            body: "".into(),
            link: "".into(),
            gone: false,
        });
        update_in(&mut store, board.clone()).expect("board");
        let status = |value: &str| ItemStatus {
            value: value.into(),
            by: "page".into(),
            at: 10,
        };
        assert_eq!(
            write_status_in(&mut store, &board, "elsewhere", status("done")),
            Err("item_not_on_board".into())
        );
        assert_eq!(
            write_status_in(&mut store, &board, "item:a", status("blocked")),
            Err("unknown_status".into())
        );
        assert!(
            statuses_in(&mut store, "first")
                .expect("statuses")
                .is_empty()
        );
    }

    #[test]
    fn s632_r1_p1_5_gone_item_keeps_status_but_pending_board_item_is_refused() {
        let mut store = MemoryStore::default();
        let mut board = sample("first");
        board.items.push(Item {
            key: "source:a".into(),
            subject: "item:a".into(),
            title: "A".into(),
            body: "".into(),
            link: "".into(),
            gone: true,
        });
        board.items.push(Item {
            key: "board:p".into(),
            subject: "item:p".into(),
            title: "P".into(),
            body: "".into(),
            link: "".into(),
            gone: false,
        });
        update_in(&mut store, board.clone()).expect("board");
        let status = ItemStatus {
            value: "done".into(),
            by: "page".into(),
            at: 1,
        };
        assert_eq!(
            write_status_in(&mut store, &board, "item:a", status.clone()),
            Ok(())
        );
        assert_eq!(
            write_status_in(&mut store, &board, "item:p", status),
            Err("item_not_on_board".into())
        );
        assert_eq!(statuses_in(&mut store, "first").expect("statuses").len(), 1);
    }

    #[test]
    fn s632_r1_p1_3_set_back_is_null_in_read_order() {
        let mut store = MemoryStore::default();
        let mut board = sample("first");
        board.items.push(Item {
            key: "a".into(),
            subject: "item:a".into(),
            title: "A".into(),
            body: "".into(),
            link: "".into(),
            gone: false,
        });
        update_in(&mut store, board.clone()).expect("board");
        write_status_in(
            &mut store,
            &board,
            "item:a",
            ItemStatus {
                value: "none".into(),
                by: "page".into(),
                at: 42,
            },
        )
        .expect("set back");
        let loaded = board_in(&mut store, "first").expect("read board");
        let rows = order_entries(&loaded, &[("item:a".into(), "sure".into())]);
        assert_eq!(rows[0].status, None);
        assert_eq!(
            status_on(&loaded, "item:a").map(|status| status.at),
            Some(42)
        );
    }

    #[test]
    fn ac1_ac2_f_itm_2_migrates_legacy_then_updates_only_one_board() {
        let first = sample("first");
        let second = sample("second");
        let mut store = MemoryStore::default();
        let legacy = serde_json::to_vec(&vec![first.clone(), second.clone()]).expect("legacy");
        store.values.insert("boards".into(), legacy.clone());

        let mut changed = second.clone();
        changed.population = "people".into();
        update_in(&mut store, changed.clone()).expect("migration");
        assert_eq!(
            board_in(&mut store, "first").expect("first").source,
            first.source
        );
        assert_eq!(
            board_in(&mut store, "second").expect("second").population,
            "people"
        );
        assert_eq!(
            store.values["boards"], legacy,
            "the old value stays as a backup"
        );
        assert_eq!(
            store.writes,
            [
                board_key("first"),
                board_key("second"),
                "board-index".into()
            ]
        );

        store.writes.clear();
        changed.population = "agents".into();
        update_in(&mut store, changed).expect("board-local update");
        assert_eq!(store.writes, [board_key("second")]);
        assert_eq!(
            board_in(&mut store, "first").expect("other board").source,
            first.source
        );
    }

    #[test]
    fn ac1_f_itm_1_new_boards_extend_index_in_order() {
        let mut store = MemoryStore::default();
        update_in(&mut store, sample("first")).expect("first board");
        store.writes.clear();
        update_in(&mut store, sample("second")).expect("second board");
        let headers = board_headers_in(&mut store).expect("index");
        assert_eq!(
            headers
                .iter()
                .map(|board| board.id.as_str())
                .collect::<Vec<_>>(),
            ["first", "second"]
        );
        assert_eq!(store.writes, [board_key("second"), "board-index".into()]);
        assert_eq!(board_in(&mut store, "first").expect("first").space, "first");
    }

    #[test]
    fn s623_ac3_f_itm_1_existing_board_refreshes_its_header() {
        let mut store = MemoryStore::default();
        update_in(&mut store, sample("first")).expect("first board");
        store.writes.clear();
        let mut changed = sample("first");
        changed.source = "renamed.md".into();
        changed.scale = "scale:new".into();
        update_in(&mut store, changed).expect("update board");
        let headers = board_headers_in(&mut store).expect("headers");
        assert_eq!(headers[0].source, "renamed.md");
        assert_eq!(headers[0].scale, "scale:new");
        assert_eq!(store.writes, [board_key("first"), "board-index".into()]);
        store.writes.clear();
        let mut changed = board_in(&mut store, "first").expect("first board");
        changed.space = "new-space".into();
        update_in(&mut store, changed).expect("update space");
        let headers = board_headers_in(&mut store).expect("headers");
        assert_eq!(headers[0].space, "new-space");
        assert_eq!(headers[0].source, "renamed.md");
        assert_eq!(headers[0].scale, "scale:new");
        assert_eq!(store.writes, [board_key("first"), "board-index".into()]);
        store.writes.clear();
        let mut changed = board_in(&mut store, "first").expect("first board");
        changed.ranking = "ranking:new".into();
        update_in(&mut store, changed).expect("update ranking");
        let headers = board_headers_in(&mut store).expect("headers");
        assert_eq!(headers[0].ranking, "ranking:new");
        assert_eq!(headers[0].source, "renamed.md");
        assert_eq!(headers[0].scale, "scale:new");
        assert_eq!(headers[0].space, "new-space");
        assert_eq!(store.writes, [board_key("first"), "board-index".into()]);
    }
}

#[cfg(test)]
mod bridge_tests {
    use super::*;
    // F-TOP-4 (part): checks the holds-up rating triage sends is an assessment draft sourced
    // "deliberation answer@1 <question>"; not that rating stores it or Attitudes confirms it.
    #[test]
    fn ac2_answer_to_rating_provenance_f_top_4() {
        let mut calls = Vec::new();
        run_ready(send_holds_up(
            |scale, subject, dimension, value, basis, draft, source| {
                calls.push((scale, subject, dimension, value, basis, draft, source));
                std::future::ready(Ok("rating:1".into()))
            },
            "scale:1".into(),
            "item:1".into(),
            "holds-up:1".into(),
            4200,
            "question:7",
        ))
        .expect("rating");
        assert_eq!(calls.len(), 1);
        let (scale, subject, dimension, value, basis, draft, source) = &calls[0];
        assert_eq!(
            (scale.as_str(), subject.as_str(), dimension.as_str()),
            ("scale:1", "item:1", "holds-up:1")
        );
        assert!(matches!(value, rating::RatingValue::Milli(4200)));
        assert_eq!(
            (basis.as_str(), draft.as_str(), source.as_deref()),
            (
                "assessment",
                "agent",
                Some("deliberation answer@1 question:7")
            )
        );
    }
    #[test]
    // F-ITM-2: reload retains the subject, changes its body, and marks a removed item gone.
    fn ac1_reload_keeps_subjects_and_marks_removed_items_gone() {
        let first = source::parse("plan.md", "## Alpha\nold\n## Beta").expect("first");
        let initial =
            reconcile(&[], first, |entry| Ok(format!("item:{}", entry.key))).expect("reconcile");
        assert_eq!(initial.added.len(), 2);
        let initial = initial.items;
        let second = source::parse("plan.md", "## Alpha\nnew\n## Gamma").expect("second");
        let result = reconcile(&initial, second, |entry| Ok(format!("item:{}", entry.key)))
            .expect("reconcile");
        assert_eq!(result.added.len(), 1);
        assert_eq!(result.removed, vec![initial[1].subject.clone()]);
        assert_eq!(result.items[0].subject, initial[0].subject);
        assert_eq!(result.items[0].body, "new");
        assert!(result.items[2].gone);
    }
    #[test]
    fn ac1_reappearing_item_keeps_subject_and_rejoins_capabilities() {
        let first = source::parse("plan.md", "## Alpha").expect("first");
        let initial = reconcile(&[], first, |_| Ok("item:1".into()))
            .expect("initial")
            .items;
        let removed = reconcile(
            &initial,
            source::parse("plan.md", "## Beta").expect("second"),
            |_| Ok("item:2".into()),
        )
        .expect("removed");
        let back = reconcile(
            &removed.items,
            source::parse("plan.md", "## Alpha").expect("third"),
            |_| Ok("unused".into()),
        )
        .expect("back");
        assert_eq!(back.items[0].subject, "item:1");
        assert_eq!(back.added, vec!["item:1"]);
        assert!(!back.items[0].gone);
    }
    #[test]
    fn ac3_f_itm_2_reload_keeps_an_accepted_proposal_outside_the_source_keys() {
        let accepted = Item {
            key: "proposal:item:7".into(),
            subject: "item:7".into(),
            title: "Suggested work".into(),
            body: "Accepted by owner".into(),
            link: String::new(),
            gone: false,
        };
        let result = reconcile(
            std::slice::from_ref(&accepted),
            source::parse("plan.md", "## Source work").expect("source"),
            |_| Ok("item:8".into()),
        )
        .expect("reload");
        assert!(result.removed.is_empty());
        assert!(
            result
                .items
                .iter()
                .any(|row| row.subject == accepted.subject && !row.gone)
        );
    }
    #[test]
    fn s285_ac1_entry_missing_in_one_provider_still_removes_from_the_other() {
        let subjects = vec!["item:1".to_string(), "item:2".to_string()];
        let mut ranking_removed = Vec::new();
        run_ready(remove_each(
            &subjects,
            |_| std::future::ready(Err("entry_missing".into())),
            |subject| {
                ranking_removed.push(subject);
                std::future::ready(Ok(()))
            },
        ))
        .expect("entry_missing is absent");
        assert_eq!(ranking_removed, subjects);
        let mut rating_removed = Vec::new();
        run_ready(remove_each(
            &subjects,
            |subject| {
                rating_removed.push(subject);
                std::future::ready(Ok(()))
            },
            |_| std::future::ready(Err("entry_missing".into())),
        ))
        .expect("entry_missing is absent");
        assert_eq!(rating_removed, subjects);
    }
    #[test]
    fn s285_ac1_other_removal_errors_are_returned() {
        let subjects = vec!["item:1".to_string()];
        assert_eq!(
            run_ready(remove_each(
                &subjects,
                |_| std::future::ready(Ok(())),
                |_| std::future::ready(Err("not_granted".into()))
            )),
            Err("not_granted".into())
        );
        assert_eq!(
            run_ready(remove_each(
                &subjects,
                |_| std::future::ready(Err("not_granted".into())),
                |_| std::future::ready(Ok(()))
            )),
            Err("not_granted".into())
        );
    }
    #[test]
    fn s285_ac5_rating_reason_names_its_dimension() {
        let names = BTreeMap::from([("dim:1".to_string(), "importance".to_string())]);
        assert_eq!(
            rating_reason(&names, "dim:1", "disagreement".into()),
            "importance: disagreement"
        );
        assert_eq!(rating_reason(&names, "dim:9", "split".into()), "split");
    }
    #[test]
    fn ac2_rater_role_names_accept_new_dimension_words() {
        assert_eq!(rater_role("importance"), "rater-importance");
        assert!(rater_role("user impact").starts_with("rater-"));
        assert!(!rater_role("user impact").contains(' '));
    }
    #[test]
    fn ac5_copy_label_escapes_markdown_delimiters() {
        assert_eq!(markdown_label("[A]"), "\\[A\\]");
    }
    #[test]
    fn ac4_ranking_work_priority_is_normalized_to_per_mille() {
        assert_eq!(normalize_ranking_priority(10_000), 1000);
        assert_eq!(normalize_ranking_priority(1000), 100);
        assert_eq!(normalize_ranking_priority(500), 50);
    }
    fn subjects(names: &[&str]) -> Vec<String> {
        names.iter().map(|name| name.to_string()).collect()
    }
    #[test]
    fn s289_ac1_only_items_entering_the_top_are_opened() {
        let order = subjects(&["a", "b", "c", "d"]);
        let mut questions = BTreeMap::new();
        assert_eq!(entering_top(&order, &questions), subjects(&["a", "b", "c"]));
        for subject in ["a", "b", "c"] {
            questions.insert(subject.to_string(), format!("q-{subject}"));
        }
        assert!(entering_top(&order, &questions).is_empty());
        let changed = subjects(&["b", "d", "a", "c"]);
        assert_eq!(entering_top(&changed, &questions), subjects(&["d"]));
        let back = subjects(&["c", "a", "b", "d"]);
        questions.insert("d".into(), "q-d".into());
        assert!(entering_top(&back, &questions).is_empty());
    }
    #[test]
    fn s289_ac3_answer_maps_to_holds_up_milli() {
        assert_eq!(holds_up_milli(0), 1000);
        assert_eq!(holds_up_milli(400), 4200);
        assert_eq!(holds_up_milli(1000), 9000);
        assert_eq!(holds_up_milli(u16::MAX), 9000);
    }
    #[test]
    fn s289_ac5_crux_priority_is_half_the_voi_in_per_mille() {
        assert_eq!(crux_priority(2.0), 1000);
        assert_eq!(crux_priority(0.5), 250);
        assert_eq!(crux_priority(3.0), 1000);
        assert_eq!(crux_priority(f64::NAN), 0);
    }
    /// A 6-item board: the score is the mean of the item's base and, once tested, its "holds up"
    /// (rating leaves an unrated dimension out); the order is by score.
    #[test]
    // F-TOP-2: the doubted answer lowers the item and opens the successor.
    fn s289_ac4_a_doubted_item_leaves_the_top_and_the_top_settles() {
        let base = [
            ("a", 8.0),
            ("b", 7.6),
            ("c", 7.2),
            ("d", 7.0),
            ("e", 4.0),
            ("f", 3.0),
        ];
        let answer = |subject: &str| if subject == "b" { 400_u16 } else { 700 };
        let mut questions: BTreeMap<String, String> = BTreeMap::new();
        let mut held: BTreeMap<String, u32> = BTreeMap::new();
        let mut opened = Vec::new();
        let order = |held: &BTreeMap<String, u32>| {
            let mut rows: Vec<_> = base
                .iter()
                .map(|(subject, score)| {
                    let score = held
                        .get(*subject)
                        .map_or(*score, |milli| (score + f64::from(*milli) / 1000.0) / 2.0);
                    (subject.to_string(), score)
                })
                .collect();
            rows.sort_by(|x, y| y.1.total_cmp(&x.1));
            rows.into_iter().map(|row| row.0).collect::<Vec<_>>()
        };
        for _ in 0..6 {
            for subject in entering_top(&order(&held), &questions) {
                opened.push(subject.clone());
                questions.insert(subject.clone(), format!("q-{subject}"));
            }
            for subject in questions.keys() {
                held.insert(subject.clone(), holds_up_milli(answer(subject)));
            }
        }
        let top: Vec<_> = order(&held).into_iter().take(3).collect();
        assert!(!top.contains(&"b".to_string()), "b is doubted: {top:?}");
        assert_eq!(questions.get("b").map(String::as_str), Some("q-b"));
        assert!(opened.contains(&"d".to_string()));
        let mut unique = opened.clone();
        unique.sort();
        unique.dedup();
        assert_eq!(unique.len(), opened.len(), "one deliberation per item");
        assert!(!held.contains_key("e") && !held.contains_key("f"));
        assert!(entering_top(&order(&held), &questions).is_empty());
    }
    /// Regression from review r1 F1.1: a refused govern is retried by the next test-top for the
    /// same question, and only its success clears the issue; the question is opened once.
    #[test]
    fn regress_s289_r1_refused_govern_is_retried() {
        let mut board = Board::default();
        let order = subjects(&["a"]);
        let mut opened = Vec::new();
        let mut governed = Vec::new();
        let mut run = |board: &mut Board, granted: bool| {
            run_ready(open_and_govern(
                board,
                &order,
                |subject| {
                    opened.push(subject.clone());
                    std::future::ready(Ok(format!("q-{subject}")))
                },
                |question| {
                    governed.push(question);
                    std::future::ready(if granted {
                        Ok(())
                    } else {
                        Err("not_granted".to_string())
                    })
                },
                |_| Ok(()),
            ))
        };
        assert_eq!(run(&mut board, false), Err("not_granted".to_string()));
        assert_eq!(run(&mut board, true), Ok(()));
        assert_eq!(run(&mut board, true), Ok(()));
        assert_eq!(opened, subjects(&["a"]));
        assert_eq!(governed, subjects(&["q-a", "q-a"]));
    }
    #[test]
    fn r1_1_governs_each_question_before_opening_the_next() {
        use std::cell::RefCell;
        use std::rc::Rc;
        let trace = Rc::new(RefCell::new(Vec::new()));
        let opening = Rc::clone(&trace);
        let governing = Rc::clone(&trace);
        let mut board = Board::default();
        run_ready(open_and_govern(
            &mut board,
            &subjects(&["a", "b", "c"]),
            |subject| {
                opening.borrow_mut().push(format!("open:{subject}"));
                std::future::ready(Ok(format!("q-{subject}")))
            },
            |question| {
                governing.borrow_mut().push(format!("govern:{question}"));
                std::future::ready(Ok(()))
            },
            |_| Ok(()),
        ))
        .expect("open and govern");
        assert_eq!(
            *trace.borrow(),
            [
                "open:a",
                "govern:q-a",
                "open:b",
                "govern:q-b",
                "open:c",
                "govern:q-c"
            ]
        );
    }
    #[test]
    fn ac3_f_rnk_1_rating_score_and_override_map_to_prior_per_mille() {
        assert_eq!(prior_milli(9.0, None), 1000);
        // F-RNK-1: the rating score becomes the ranking prior.
        assert_eq!(prior_milli(4.5, None), 500);
        assert_eq!(prior_milli(2.0, Some(8000)), 889);
    }

    #[test]
    fn s620_ac2_equal_value_and_effort_is_midway() {
        assert_eq!(effort_prior_milli(1.0, None), 500); // F-RNK-1
        assert!(effort_prior_milli(2.0, None) > effort_prior_milli(0.5, None)); // F-RNK-1
        assert_eq!(prior_milli(4.5, None), 500); // F-RNK-1: kept board
    }

    #[test]
    fn s620_ac4_kept_board_defaults_to_its_saved_scale_and_bridge() {
        let mut kept = serde_json::to_value(Board::default()).expect("stored board");
        kept.as_object_mut()
            .expect("board object")
            .remove("effort_scale");
        let board: Board = serde_json::from_value(kept).expect("kept board");
        assert!(!board.effort_scale); // F-RAT-1: existing board's scale is not rewritten
        assert_eq!(prior_milli(6.0, None), 667); // F-RNK-1: old scores keep their mapping
    }
}

#[cfg(test)]
mod s294_tests {
    use super::*;
    use std::cell::Cell;

    #[test]
    fn s294_1_ac1_second_set_up_runs_after_the_first_is_refused() {
        let ranked = Cell::new(false);
        let result: Result<(String, String), String> =
            run_ready(both(async { Err("not_granted".into()) }, async {
                ranked.set(true);
                Ok("ranking:1".into())
            }));
        assert_eq!(result, Err("not_granted".into()));
        assert!(ranked.get(), "ranking must be called so it declares");
    }
    #[test]
    fn s294_1_ac2_first_error_wins_when_both_refuse() {
        let result: Result<((), ()), String> =
            run_ready(both(async { Err("not_granted".into()) }, async {
                Err("entry_missing".into())
            }));
        assert_eq!(result, Err("not_granted".into()));
        let result: Result<((), ()), String> =
            run_ready(both(async { Ok(()) }, async { Err("not_granted".into()) }));
        assert_eq!(result, Err("not_granted".into()));
    }
    #[test]
    fn s298_3_ac1_ranking_refusal_still_calls_rating_and_leaves_registration_pending() {
        let subjects = vec!["item:1".to_string()];
        let mut registered = Vec::new();
        let rating_called = Cell::new(false);
        let result = run_ready(register_pending(
            &mut registered,
            &subjects,
            async { Err("not_granted".into()) },
            async {
                rating_called.set(true);
                Ok(())
            },
        ));
        assert_eq!(result, Err("not_granted".to_string()));
        assert!(rating_called.get());
        assert!(registered.is_empty());
    }
    #[test]
    fn s294_1_ac3_both_values_when_both_succeed() {
        assert_eq!(
            run_ready(both(async { Ok::<_, String>(1) }, async {
                Ok::<_, String>(2)
            })),
            Ok((1, 2))
        );
    }
}

#[cfg(test)]
mod s294_worklist_tests {
    use super::*;

    fn row(subject: &str, need: &str, priority: u32, source: &str) -> api::Work {
        api::Work {
            subject: subject.into(),
            other: (source == "ranking").then(|| "item:z".into()),
            need: need.into(),
            reason: String::new(),
            priority,
            source: source.into(),
        }
    }
    fn needs(work: &[api::Work]) -> Vec<String> {
        work.iter()
            .map(|row| format!("{}:{}", row.need, row.subject))
            .collect()
    }
    #[test]
    fn s294_2_ac1_split_comes_before_cover_rows() {
        let mut work = vec![
            row("item:a", "rate", 1000, "rating"),
            row("item:b", "cover", 1000, "ranking"),
            row("item:c", "split", 700, "rating"),
        ];
        sort_work(&mut work, &BTreeMap::new());
        assert_eq!(needs(&work)[0], "split:item:c");
    }
    #[test]
    fn s294_2_ac2_close_pairs_and_cruxes_by_priority_before_cover() {
        let mut work = vec![
            row("item:a", "crux", 600, "deliberation"),
            row("item:b", "compare", 100, "ranking"),
            row("item:c", "cover", 1000, "ranking"),
            row("item:d", "divergence", 600, "rating"),
            row("item:e", "rate", 500, "rating"),
        ];
        sort_work(&mut work, &BTreeMap::new());
        assert_eq!(
            needs(&work),
            [
                "crux:item:a",
                "divergence:item:d",
                "compare:item:b",
                "cover:item:c",
                "rate:item:e"
            ]
        );
    }
    #[test]
    fn s294_2_ac3_within_a_group_priority_then_place_then_subject() {
        let places = BTreeMap::from([("item:b".to_string(), 0), ("item:a".to_string(), 1)]);
        let mut work = vec![
            row("item:c", "split", 700, "rating"),
            row("item:a", "split", 700, "rating"),
            row("item:b", "split", 700, "rating"),
            row("item:d", "split", 800, "rating"),
        ];
        sort_work(&mut work, &places);
        assert_eq!(
            needs(&work),
            [
                "split:item:d",
                "split:item:b",
                "split:item:a",
                "split:item:c"
            ]
        );
    }
}
