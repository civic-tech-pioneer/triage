//! The C4 boundary for testing the top, owned by design/TECHNICAL.md sections 2 and 3.
use crate::mods::deliberation::api as deliberation;
use std::collections::BTreeMap;

/// The one position each item's deliberation weighs (F-TOP-1).
pub const POSITION: &str = "This is among the most important work now.";

/// The roles a board may name for its deliberations (F-AGT-1).
pub const ROLES: [&str; 2] = ["proposer", "judge"];

/// The full lens: the bridge carries the deliberation's whole answer to the person, who confirms it.
fn lens() -> deliberation::Lens {
    deliberation::Lens {
        voices: deliberation::Voices::Both,
        basis: deliberation::Bases::Both,
        dropped: vec![],
    }
}

/// Opens (or, C4's `open` being idempotent per subject, finds) the item's deliberation.
pub async fn open(space: &str, item: &str) -> Result<String, String> {
    let question = deliberation::open(
        space.to_owned(),
        Some(item.to_owned()),
        None,
        vec![POSITION.to_string()],
    )
    .await?;
    Ok(question)
}

/// A tested Judge row waits until Jev's impression appears. This reads C4's
/// question scoped state; it does not inspect Attitudes roles.
pub async fn question_roots(space: &str) -> Result<BTreeMap<String, Vec<String>>, String> {
    Ok(deliberation::list(space.to_owned())
        .await?
        .into_iter()
        .map(|row| (row.id, row.roots))
        .collect())
}

pub async fn judge_waiting(space: &str, question: &str, roots: &[String]) -> Result<bool, String> {
    for root in roots {
        let detail = deliberation::inspect_question(
            space.to_owned(),
            question.to_owned(),
            root.clone(),
            lens(),
        )
        .await?;
        if detail
            .entries
            .iter()
            .any(|entry| entry.kind.ends_with("deliberation.impression"))
        {
            return Ok(false);
        }
    }
    Ok(true)
}

/// Names the roles the board chose: `proposer` runs the proposer, `judge` the Jev judge.
pub async fn govern(space: &str, question: &str, roles: &[String]) -> Result<(), String> {
    let (proposers, judges) = governance(roles);
    deliberation::govern(
        space.to_owned(),
        question.to_owned(),
        None,
        Some(proposers),
        Some(judges),
        None,
    )
    .await
}

fn governance(roles: &[String]) -> (Vec<String>, Vec<String>) {
    let chosen = |name: &str| roles.iter().any(|role| role == name);
    let proposers = if chosen("proposer") {
        vec!["proposer".to_string()]
    } else {
        vec![]
    };
    let judges = if chosen("judge") {
        vec!["jev".to_string()]
    } else {
        vec![]
    };
    (proposers, judges)
}

/// The first root's credence in per-mille, or none before the deliberation has a root.
pub async fn answer(space: &str, question: &str) -> Result<Option<u16>, String> {
    Ok(
        deliberation::answer(space.to_owned(), question.to_owned(), lens(), None)
            .await?
            .first()
            .map(|root| root.per_mille),
    )
}

/// One crux of a deliberation: its node's text and its value of information.
pub struct Crux {
    pub text: String,
    pub voi: f64,
}

pub async fn cruxes(space: &str, question: &str) -> Result<Vec<Crux>, String> {
    let cruxes = deliberation::cruxes(space.to_owned(), question.to_owned(), lens()).await?;
    if cruxes.is_empty() {
        return Ok(vec![]);
    }
    let nodes = deliberation::map(space.to_owned(), question.to_owned(), lens())
        .await?
        .nodes;
    Ok(cruxes
        .into_iter()
        .map(|crux| Crux {
            text: nodes
                .iter()
                .find(|node| node.id == crux.node)
                .map_or(crux.node.clone(), |node| node.text.clone()),
            voi: crux.voi,
        })
        .collect())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn ac2_roles_map_to_c4_proposers_and_judges() {
        let both = governance(&["proposer".into(), "judge".into()]);
        assert_eq!(both, (vec!["proposer".into()], vec!["jev".into()]));
        assert_eq!(governance(&[]), (vec![], vec![]));
        assert_eq!(
            governance(&["judge".into()]),
            (vec![], vec!["jev".to_string()])
        );
    }
}
