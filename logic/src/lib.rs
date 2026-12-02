//! The triage board composition, owned by design/TECHNICAL.md sections 2–5.
#![expect(unsafe_code, reason = "wit-bindgen generates component ABI exports")]
wit_bindgen::generate!({ path: "../wit", world: "triage", generate_all });

mod ranking_adapter;
mod source;

use exports::mods::ranking::changes as ranking_changes;
use exports::mods::rating::changes;
use exports::mods::triage::api;
use mods::attitudes::api as attitudes;
use mods::ranking::api as ranking;
use mods::rating::api as rating;
use mods::triage::changes as triage_changes;
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use watane::host::state;

#[derive(Clone, Serialize, Deserialize)]
struct Item {
    key: String,
    subject: String,
    title: String,
    body: String,
    link: String,
    gone: bool,
}
#[derive(Clone, Serialize, Deserialize)]
struct Board {
    id: String,
    source: String,
    space: String,
    scale: String,
    ranking: String,
    items: Vec<Item>,
    rater_profile: Option<String>,
    comparer_profile: Option<String>,
    #[serde(default = "default_population")]
    population: String,
    #[serde(default)]
    lens_selected: bool,
    #[serde(default)]
    bridged: BTreeMap<String, u32>,
    #[serde(default)]
    registered: Vec<String>,
    #[serde(default)]
    pending: Vec<source::Entry>,
    #[serde(default)]
    active_keys: Vec<String>,
}
fn default_population() -> String {
    "both".into()
}
fn population(name: &str) -> api::Population {
    match name {
        "people" => api::Population::People,
        "agents" => api::Population::Agents,
        _ => api::Population::Both,
    }
}
fn population_name(value: &api::Population) -> &'static str {
    match value {
        api::Population::People => "people",
        api::Population::Agents => "agents",
        api::Population::Both => "both",
    }
}
fn boards() -> Result<Vec<Board>, String> {
    state::get("boards").map_or(Ok(Vec::new()), |bytes| {
        serde_json::from_slice(&bytes).map_err(|_| "invalid_state".into())
    })
}
fn save(boards: &[Board]) -> Result<(), String> {
    let bytes = serde_json::to_vec(boards).map_err(|_| "encode_error".to_string())?;
    state::put("boards", &bytes);
    Ok(())
}
fn board(id: &str) -> Result<Board, String> {
    boards()?
        .into_iter()
        .find(|board| board.id == id)
        .ok_or("board_missing".into())
}
fn update(board: Board) -> Result<(), String> {
    let mut list = boards()?;
    if let Some(old) = list.iter_mut().find(|old| old.id == board.id) {
        *old = board;
    } else {
        list.push(board);
    }
    save(&list)
}
fn rating_lens(lens: &api::Lens) -> rating::Lens {
    rating::Lens {
        population: match lens.population {
            api::Population::People => rating::Population::People,
            api::Population::Agents => rating::Population::Agents,
            api::Population::Both => rating::Population::Both,
        },
        basis: rating::BasisFilter::Both,
    }
}
fn ranking_lens(lens: &api::Lens) -> ranking::Lens {
    ranking::Lens {
        voices: match lens.population {
            api::Population::People => vec!["people".into()],
            api::Population::Agents => vec!["agents".into()],
            api::Population::Both => vec![],
        },
        basis: "both".into(),
        weights: vec![],
    }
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
fn import_entries(board: &mut Board, markdown: &str) -> Result<(), String> {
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
            ranking_adapter::add(&board.ranking, &next.added)?;
            rating::add(&board.scale, &next.added)?;
        }
        remove_from_providers(board, &next.removed)?;
        board.items = next.items;
        board.pending.clear();
        board.active_keys = board
            .items
            .iter()
            .filter(|item| !item.gone)
            .map(|item| item.key.clone())
            .collect();
        update(board.clone())?;
        return <Mod as api::Guest>::bridge(
            board.id.clone(),
            api::Lens {
                population: population(&board.population),
            },
        );
    }
    board.active_keys = entries.iter().map(|entry| entry.key.clone()).collect();
    board.pending = entries;
    update(board.clone())?;
    advance_import(board)
}
/// Removes each subject from rating and ranking. A first open that one provider refused can leave
/// a subject in only the other, so `entry_missing` counts as already absent (TECHNICAL 7, R3.1).
fn remove_from_providers(board: &Board, subjects: &[String]) -> Result<(), String> {
    remove_each(
        subjects,
        |one| rating::remove(&board.scale, one),
        |one| ranking_adapter::remove(&board.ranking, one),
    )
}
fn remove_each(
    subjects: &[String],
    mut from_rating: impl FnMut(&[String]) -> Result<(), String>,
    mut from_ranking: impl FnMut(&[String]) -> Result<(), String>,
) -> Result<(), String> {
    let absent = |result: Result<(), String>| match result {
        Err(error) if error != "entry_missing" => Err(error),
        _ => Ok(()),
    };
    for subject in subjects {
        let one = std::slice::from_ref(subject);
        absent(from_rating(one))?;
        absent(from_ranking(one))?;
    }
    Ok(())
}
fn advance_import(board: &mut Board) -> Result<(), String> {
    let entries: Vec<_> = board.pending.iter().take(1).cloned().collect();
    // Save each allocation before another provider is called. A failed grant can
    // then resume with the same subject instead of allocating an orphan.
    let mut known = board.items.clone();
    for entry in &entries {
        if !known.iter().any(|item| item.key == entry.key) {
            let subject =
                attitudes::subject(&board.space, ITEM_KIND, &entry.title, &entry.body, &[])?;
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
        ranking_adapter::add(&board.ranking, &to_register)?;
        rating::add(&board.scale, &to_register)?;
        board.registered.extend(to_register.iter().cloned());
    }
    for entry in &entries {
        if let Some(item) = known.iter_mut().find(|item| item.key == entry.key) {
            if item.gone {
                ranking_adapter::add(&board.ranking, std::slice::from_ref(&item.subject))?;
                rating::add(&board.scale, std::slice::from_ref(&item.subject))?;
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
            .filter(|item| !item.gone && !board.active_keys.contains(&item.key))
            .map(|item| item.subject.clone())
            .collect();
        remove_from_providers(board, &removed)?;
        for item in &mut board.items {
            if !board.active_keys.contains(&item.key) {
                item.gone = true;
            }
        }
    }
    update(board.clone())?;
    if !complete {
        return Ok(());
    }
    <Mod as api::Guest>::bridge(
        board.id.clone(),
        api::Lens {
            population: population(&board.population),
        },
    )
}
/// Names the dimension in a rating work reason, so one item's rows per dimension differ.
fn rating_reason(names: &BTreeMap<String, String>, dimension: &str, reason: String) -> String {
    names
        .get(dimension)
        .map_or(reason.clone(), |name| format!("{name}: {reason}"))
}
fn merged_work(
    board: &Board,
    lens: &api::Lens,
    places: &BTreeMap<String, usize>,
    names: &BTreeMap<String, String>,
) -> Result<Vec<api::Work>, String> {
    let mut work = Vec::new();
    for item in rating::worklist(&board.scale, rating_lens(lens), None)? {
        work.push(api::Work {
            subject: item.subject,
            other: None,
            need: item.need,
            reason: rating_reason(names, &item.dimension, item.reason),
            priority: item.priority,
            source: "rating".into(),
        });
    }
    for pair in ranking::next_pairs(&board.ranking, &ranking_lens(lens), "self", 4)? {
        work.push(api::Work {
            subject: pair.a,
            other: Some(pair.b),
            need: pair.need,
            reason: pair.reason,
            priority: normalize_ranking_priority(pair.priority),
            source: "ranking".into(),
        });
    }
    work.sort_by(|a, b| {
        b.priority
            .cmp(&a.priority)
            .then_with(|| {
                places
                    .get(&a.subject)
                    .copied()
                    .unwrap_or(usize::MAX)
                    .cmp(&places.get(&b.subject).copied().unwrap_or(usize::MAX))
            })
            .then(a.subject.cmp(&b.subject))
    });
    Ok(work)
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
fn prior_milli(score: f64, override_value: Option<u32>) -> u32 {
    match override_value {
        Some(value) => ((value.saturating_add(4)) / 9).min(1000),
        None => (score * 1000.0 / 9.0).round().clamp(0.0, 1000.0) as u32,
    }
}

const ITEM_KIND: &str = "local/triage#triage.item";

struct Mod;
impl changes::Guest for Mod {
    fn scores_changed(scale: String) {
        if let Ok(boards) = boards() {
            for board in boards.into_iter().filter(|board| board.scale == scale) {
                let _ = <Mod as api::Guest>::bridge(
                    board.id.clone(),
                    api::Lens {
                        population: population(&board.population),
                    },
                );
                triage_changes::board_changed(&board.id);
            }
        }
    }
}
impl ranking_changes::Guest for Mod {
    fn order_changed(ranking: String) {
        if let Ok(boards) = boards() {
            for board in boards.into_iter().filter(|board| board.ranking == ranking) {
                triage_changes::board_changed(&board.id);
            }
        }
    }
}
impl api::Guest for Mod {
    fn open_board(
        space: String,
        source: String,
        markdown: String,
        rater_profile: Option<String>,
        comparer_profile: Option<String>,
    ) -> Result<String, String> {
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
        if let Ok(mut existing) = board(&id) {
            import_entries(&mut existing, &markdown)?;
            return Ok(id);
        }
        attitudes::declare(&[], &[ITEM_KIND.into()])?;
        let frame = rating::Frame {
            title: format!("Triage: {source}"),
            purpose: "Rate work by importance and urgency".into(),
            open_entries: true,
            preset: Some("eisenhower".into()),
            archived: false,
            muted: vec![],
        };
        let existing_scale = rating::scales(&space, false).ok().and_then(|scales| {
            scales
                .into_iter()
                .find(|row| row.frame.title == frame.title)
        });
        let scale = if let Some(row) = existing_scale {
            let scale = row.id;
            // A retry can reuse a scale whose preset write stopped at a grant.
            let dimensions = rating::get(&scale)?.dimensions;
            for name in ["importance", "urgency"] {
                if !dimensions
                    .iter()
                    .any(|dim| dim.name == name && !dim.dropped)
                {
                    rating::set_dim(
                        &scale,
                        &rating::Dimension {
                            id: String::new(),
                            name: name.into(),
                            description: String::new(),
                            low: "low".into(),
                            high: "high".into(),
                            direction: rating::Direction::Value,
                            weight: 1000,
                            dropped: false,
                        },
                    )?;
                }
            }
            scale
        } else {
            rating::open_scale(&space, &frame, &[])?
        };
        rating::allow_kind(&scale, ITEM_KIND)?;
        if let Some(profile) = &rater_profile {
            for dimension in rating::get(&scale)?.dimensions {
                let name = rater_role(&dimension.name);
                rating::configure_role(&scale, &name, profile, &dimension.id, false)?;
            }
        }
        let ranking = ranking_adapter::open(
            &space,
            &format!("Triage: {source}"),
            comparer_profile.as_deref(),
        )?;
        let mut board = Board {
            id: id.clone(),
            source,
            space,
            scale,
            ranking,
            items: vec![],
            rater_profile,
            comparer_profile,
            population: "both".into(),
            lens_selected: false,
            bridged: BTreeMap::new(),
            registered: Vec::new(),
            pending: Vec::new(),
            active_keys: Vec::new(),
        };
        update(board.clone())?;
        import_entries(&mut board, &markdown)?;
        Ok(id)
    }
    fn reload(board: String, markdown: String) -> Result<(), String> {
        import_entries(&mut self::board(&board)?, &markdown)
    }
    fn continue_import(board: String) -> Result<bool, String> {
        let mut board = self::board(&board)?;
        if !board.pending.is_empty() {
            advance_import(&mut board)?;
        }
        Ok(board.pending.is_empty())
    }
    fn get(board: String, lens: api::Lens) -> Result<api::BoardView, String> {
        let board = self::board(&board)?;
        let dimensions: Vec<_> = rating::get(&board.scale)?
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
        let ratings = rating::scores(&board.scale, rating_lens(&lens))?
            .into_iter()
            .map(|row| api::Rating {
                subject: row.subject,
                score: row.score,
                quadrant: row.quadrant,
            })
            .collect();
        let order_rows: Vec<_> = ranking::standings(&board.ranking, &ranking_lens(&lens), 0)?
            .into_iter()
            .filter(|row| row.fused_milli.is_some())
            .collect();
        let places: BTreeMap<_, _> = order_rows
            .iter()
            .enumerate()
            .map(|(index, row)| (row.subject.clone(), index))
            .collect();
        let order = order_rows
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
        let work = merged_work(&board, &lens, &places, &names)?;
        Ok(api::BoardView {
            id: board.id,
            source: board.source,
            space: board.space,
            scale: board.scale,
            ranking: board.ranking,
            items: board
                .items
                .into_iter()
                .map(|item| api::Item {
                    subject: item.subject,
                    title: item.title,
                    body: item.body,
                    link: item.link,
                    gone: item.gone,
                })
                .collect(),
            dimensions,
            ratings,
            order,
            work,
            rater_profile: board.rater_profile,
            comparer_profile: board.comparer_profile,
            population: population(&board.population),
            import_pending: board.pending.len() as u32,
        })
    }
    fn set_lens(board: String, lens: api::Lens) -> Result<(), String> {
        let mut board = self::board(&board)?;
        board.population = population_name(&lens.population).into();
        board.lens_selected = true;
        update(board.clone())?;
        Self::bridge(board.id, lens)
    }
    fn bridge(board: String, lens: api::Lens) -> Result<(), String> {
        let mut board = self::board(&board)?;
        for row in rating::scores(&board.scale, rating_lens(&lens))? {
            if let Some(score) = row.score {
                let milli = prior_milli(score, row.override_value);
                let key = row.subject.clone();
                if board.bridged.get(&key) == Some(&milli) {
                    continue;
                }
                let previous = board.bridged.insert(key.clone(), milli);
                update(board.clone())?;
                if let Err(error) =
                    ranking_adapter::draft_prior(&board.ranking, &row.subject, milli, &board.scale)
                {
                    if let Some(value) = previous {
                        board.bridged.insert(key, value);
                    } else {
                        board.bridged.remove(&key);
                    }
                    update(board)?;
                    return Err(error);
                }
            }
        }
        Ok(())
    }
    fn rate(board: String, subject: String, dimension: String, milli: u32) -> Result<(), String> {
        let mut board = self::board(&board)?;
        rating::rate(
            &board.scale,
            &subject,
            &dimension,
            rating::RatingValue::Milli(milli),
            "opinion",
            true,
            Some("triage page"),
        )?;
        if board.population == "both" && !board.lens_selected {
            board.population = "people".into();
            update(board)?;
        }
        Ok(())
    }
    fn prefer(board: String, a: String, b: String, choice: String) -> Result<(), String> {
        let board = self::board(&board)?;
        ranking::prefer(&board.ranking, &a, &b, &choice, "opinion", "draft")?;
        Ok(())
    }
    fn add_dimension(
        board: String,
        name: String,
        direction: String,
        weight: u32,
    ) -> Result<String, String> {
        let board = self::board(&board)?;
        let direction = match direction.as_str() {
            "value" => rating::Direction::Value,
            "cost" => rating::Direction::Cost,
            "factor" => rating::Direction::Factor,
            _ => return Err("invalid_direction".into()),
        };
        let id = rating::set_dim(
            &board.scale,
            &rating::Dimension {
                id: String::new(),
                name: name.clone(),
                description: String::new(),
                low: "low".into(),
                high: "high".into(),
                direction,
                weight,
                dropped: false,
            },
        )?;
        if let Some(profile) = board.rater_profile {
            rating::configure_role(&board.scale, &rater_role(&name), &profile, &id, false)?;
        }
        Ok(id)
    }
    fn run_rater(board: String, subject: String, dimension: String) -> Result<String, String> {
        let board = self::board(&board)?;
        board.rater_profile.ok_or("rater_disabled")?;
        let view = rating::get(&board.scale)?;
        let dim = view
            .dimensions
            .iter()
            .find(|item| item.id == dimension)
            .ok_or("dimension_missing")?;
        rating::run_role(&board.scale, &rater_role(&dim.name), &subject, &dimension)
    }
    fn complete_rater(board: String, subject: String, dimension: String) -> Result<String, String> {
        let board = self::board(&board)?;
        board.rater_profile.ok_or("rater_disabled")?;
        let view = rating::get(&board.scale)?;
        let dim = view
            .dimensions
            .iter()
            .find(|item| item.id == dimension)
            .ok_or("dimension_missing")?;
        rating::complete_role(&board.scale, &rater_role(&dim.name), &subject, &dimension)
    }
    fn run_comparer(board: String, lens: api::Lens) -> Result<String, String> {
        let board = self::board(&board)?;
        let profile = board.comparer_profile.ok_or("comparer_disabled")?;
        let rank_lens = ranking_lens(&lens);
        let taker = format!("agent:local/ranking/comparer-{profile}/{profile}");
        let pair = ranking::next_pairs(&board.ranking, &rank_lens, &taker, 1)?
            .into_iter()
            .next()
            .ok_or("no_pair")?;
        ranking::run_role(
            &board.ranking,
            &format!("comparer-{profile}"),
            &profile,
            &rank_lens,
        )?;
        Ok(pair.id)
    }
    fn complete_comparer(board: String, pair: String) -> Result<String, String> {
        let board = self::board(&board)?;
        let profile = board.comparer_profile.ok_or("comparer_disabled")?;
        ranking::complete_role(&board.ranking, &format!("comparer-{profile}"), &pair)
    }
    fn copy_order(board: String, lens: api::Lens) -> Result<String, String> {
        let view = Self::get(board, lens)?;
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
}
export!(Mod);

#[cfg(test)]
mod bridge_tests {
    use super::*;
    #[test]
    fn ac1_reload_keeps_subjects_and_marks_removed_items_gone() {
        let first = source::parse("plan.md", "# Alpha\nold\n# Beta").expect("first");
        let initial =
            reconcile(&[], first, |entry| Ok(format!("item:{}", entry.key))).expect("reconcile");
        assert_eq!(initial.added.len(), 2);
        let initial = initial.items;
        let second = source::parse("plan.md", "# Alpha\nnew\n# Gamma").expect("second");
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
        let first = source::parse("plan.md", "# Alpha").expect("first");
        let initial = reconcile(&[], first, |_| Ok("item:1".into()))
            .expect("initial")
            .items;
        let removed = reconcile(
            &initial,
            source::parse("plan.md", "# Beta").expect("second"),
            |_| Ok("item:2".into()),
        )
        .expect("removed");
        let back = reconcile(
            &removed.items,
            source::parse("plan.md", "# Alpha").expect("third"),
            |_| Ok("unused".into()),
        )
        .expect("back");
        assert_eq!(back.items[0].subject, "item:1");
        assert_eq!(back.added, vec!["item:1"]);
        assert!(!back.items[0].gone);
    }
    #[test]
    fn s285_ac1_entry_missing_in_one_provider_still_removes_from_the_other() {
        let subjects = vec!["item:1".to_string(), "item:2".to_string()];
        let mut ranking_removed = Vec::new();
        remove_each(
            &subjects,
            |_| Err("entry_missing".into()),
            |one| {
                ranking_removed.extend_from_slice(one);
                Ok(())
            },
        )
        .expect("entry_missing is absent");
        assert_eq!(ranking_removed, subjects);
        let mut rating_removed = Vec::new();
        remove_each(
            &subjects,
            |one| {
                rating_removed.extend_from_slice(one);
                Ok(())
            },
            |_| Err("entry_missing".into()),
        )
        .expect("entry_missing is absent");
        assert_eq!(rating_removed, subjects);
    }
    #[test]
    fn s285_ac1_other_removal_errors_are_returned() {
        let subjects = vec!["item:1".to_string()];
        assert_eq!(
            remove_each(&subjects, |_| Ok(()), |_| Err("not_granted".into())),
            Err("not_granted".into())
        );
        assert_eq!(
            remove_each(&subjects, |_| Err("not_granted".into()), |_| Ok(())),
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
    #[test]
    fn ac3_rating_score_and_override_map_to_prior_per_mille() {
        assert_eq!(prior_milli(9.0, None), 1000);
        assert_eq!(prior_milli(4.5, None), 500);
        assert_eq!(prior_milli(2.0, Some(8000)), 889);
    }
}
