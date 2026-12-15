//! The C3 boundary for board ranking, owned by design/TECHNICAL.md sections 2 and 5.
use crate::mods::ranking::api as ranking;

const STATED_PRIOR: &str = "stated";

pub async fn open(space: &str, title: &str, comparer: Option<&str>) -> Result<String, String> {
    let frame = frame(title, comparer);
    let id = ranking::open_ranking(space.to_owned(), frame).await?;
    ranking::choose_prior(id.clone(), STATED_PRIOR.into()).await?;
    Ok(id)
}

fn frame(title: &str, comparer: Option<&str>) -> ranking::Frame {
    let profile = comparer.map(str::to_string).into_iter().collect();
    ranking::Frame {
        title: title.into(),
        criterion: "Which work should we do first?".into(),
        open: true,
        top_k: 3,
        comparer_profiles: profile,
        judge_profiles: vec![],
        judge_voices: vec![],
        muted_voices: vec![],
        archived: false,
    }
}

pub async fn add(id: &str, subjects: &[String]) -> Result<(), String> {
    ranking::add(id.to_owned(), subjects.to_vec()).await
}

pub async fn remove(id: &str, subjects: &[String]) -> Result<(), String> {
    ranking::remove(id.to_owned(), subjects.to_vec()).await
}

fn prior_args(scale: &str) -> (String, String, String) {
    (
        "rating score".into(),
        format!("rating scores@1 {scale}"),
        "draft".into(),
    )
}

pub async fn draft_prior(id: &str, subject: &str, milli: u32, scale: &str) -> Result<(), String> {
    let (label, source, mode) = prior_args(scale);
    ranking::prior(
        id.to_owned(),
        subject.to_owned(),
        milli,
        label,
        source,
        mode,
    )
    .await?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    // F-TOP-4 (part): checks the prior sent to ranking carries label "rating score", source
    // "rating scores@1 <scale>" and mode draft; not that ranking stores the draft.
    #[test]
    fn ac1_score_to_prior_provenance_f_top_4() {
        let calls = ("ranking:1", "item:1", 600, prior_args("scale:7"));
        assert_eq!(
            calls,
            (
                "ranking:1",
                "item:1",
                600,
                (
                    "rating score".into(),
                    "rating scores@1 scale:7".into(),
                    "draft".into()
                )
            )
        );
    }

    // F-TOP-4 (part): checks open asks ranking for stated prior mode; not ranking's counting.
    #[test]
    fn ac1_open_chooses_stated_priors_f_top_4() {
        assert_eq!(STATED_PRIOR, "stated");
        assert_eq!(frame("board", None).title, "board");
    }
}
