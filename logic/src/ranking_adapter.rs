//! The C3 boundary for board ranking, owned by design/TECHNICAL.md sections 2 and 5.
use crate::mods::ranking::api as ranking;

const STATED_PRIOR: &str = "stated";

pub async fn open(space: &str, title: &str, comparer: Option<&str>) -> Result<String, String> {
    open_with(
        ranking::open_ranking,
        ranking::choose_prior,
        space,
        title,
        comparer,
    )
    .await
}

async fn open_with<Open, Choose, OF, CF>(
    open_ranking: Open,
    choose_prior: Choose,
    space: &str,
    title: &str,
    comparer: Option<&str>,
) -> Result<String, String>
where
    Open: FnOnce(String, ranking::Frame) -> OF,
    Choose: FnOnce(String, String) -> CF,
    OF: Future<Output = Result<String, String>>,
    CF: Future<Output = Result<(), String>>,
{
    let id = open_ranking(space.to_owned(), frame(title, comparer)).await?;
    choose_prior(id.clone(), STATED_PRIOR.into()).await?;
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

/// A mod may see the person's review queue only when C3 grants the opener that scoped read.
pub async fn review_questions(id: &str) -> Result<(Vec<ranking::Pair>, bool), String> {
    review_with(ranking::next_pairs, id).await
}

async fn review_with<Next, F>(next: Next, id: &str) -> Result<(Vec<ranking::Pair>, bool), String>
where
    Next: FnOnce(String, ranking::Lens, String, u32) -> F,
    F: Future<Output = Result<Vec<ranking::Pair>, String>>,
{
    let lens = ranking::Lens {
        voices: vec!["people-first".into()],
        basis: "both".into(),
        weights: vec![],
    };
    match next(id.into(), lens, "self".into(), 100).await {
        Ok(rows) => Ok((
            rows.into_iter()
                .filter(|row| row.need == "review")
                .collect(),
            false,
        )),
        Err(error) if error == "self_read_unavailable" => Ok((vec![], true)),
        Err(error) => Err(error),
    }
}

fn prior_args(scale: &str) -> (String, String, String) {
    (
        "rating score".into(),
        format!("rating scores@1 {scale}"),
        "draft".into(),
    )
}

pub async fn draft_prior(id: &str, subject: &str, milli: u32, scale: &str) -> Result<(), String> {
    send_prior(ranking::prior, id, subject, milli, scale).await
}

async fn send_prior<Prior, PF>(
    prior: Prior,
    id: &str,
    subject: &str,
    milli: u32,
    scale: &str,
) -> Result<(), String>
where
    Prior: FnOnce(String, String, u32, String, String, String) -> PF,
    PF: Future<Output = Result<String, String>>,
{
    let (label, source, mode) = prior_args(scale);
    prior(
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
    use crate::run_ready;

    // F-AGT-3: refusal hides only the ranking questions, and a future scoped read shows them.
    #[test]
    fn s618_ac4_review_refused_and_allowed() {
        let refused = run_ready(review_with(
            |id, lens, taker, count| {
                assert_eq!(id, "ranking:1");
                assert_eq!(lens.voices, ["people-first"]);
                assert_eq!(taker, "self");
                assert_eq!(count, 100);
                std::future::ready(Err("self_read_unavailable".into()))
            },
            "ranking:1",
        ));
        assert!(matches!(refused, Ok((rows, true)) if rows.is_empty()));
        let rows = vec![
            ranking::Pair {
                id: "pair:1".into(),
                a: "a".into(),
                b: "b".into(),
                need: "review".into(),
                reason: "pin".into(),
                priority: 600,
            },
            ranking::Pair {
                id: "pair:2".into(),
                a: "b".into(),
                b: "c".into(),
                need: "cover".into(),
                reason: "".into(),
                priority: 500,
            },
        ];
        let allowed = run_ready(review_with(
            |_, _, _, _| std::future::ready(Ok(rows)),
            "ranking:1",
        ));
        assert!(matches!(allowed, Ok((rows, false)) if rows.len() == 1 && rows[0].reason == "pin"));
    }

    // F-TOP-4 (part): checks the prior sent to ranking carries label "rating score", source
    // "rating scores@1 <scale>" and mode draft; not that ranking stores the draft.
    #[test]
    fn ac1_score_to_prior_provenance_f_top_4() {
        let mut calls = Vec::new();
        run_ready(send_prior(
            |id, subject, milli, label, source, mode| {
                calls.push((id, subject, milli, label, source, mode));
                std::future::ready(Ok("draft:1".into()))
            },
            "ranking:7",
            "item:1",
            600,
            "scale:7",
        ))
        .expect("prior");
        assert_eq!(
            calls,
            [(
                "ranking:7".into(),
                "item:1".into(),
                600,
                "rating score".into(),
                "rating scores@1 scale:7".into(),
                "draft".into()
            )]
        );
    }

    #[test]
    fn ac3_send_prior_accepts_one_use_sender() {
        let owned = String::from("draft:1");
        let sent = run_ready(send_prior(
            move |_, _, _, _, _, _| std::future::ready(Ok(owned)),
            "ranking:1",
            "item:1",
            600,
            "scale:7",
        ));
        assert_eq!(sent, Ok(()));
    }

    // F-TOP-4 (part): checks open asks ranking for stated prior mode; not ranking's counting.
    #[test]
    fn ac1_open_chooses_stated_priors_f_top_4() {
        let mut calls = Vec::new();
        let id = run_ready(open_with(
            |_, _| std::future::ready(Ok("ranking:7".into())),
            |id, mode| {
                calls.push((id, mode));
                std::future::ready(Ok(()))
            },
            "space",
            "board",
            None,
        ))
        .expect("open");
        assert_eq!(id, "ranking:7");
        assert_eq!(calls, [("ranking:7".into(), "stated".into())]);
    }
}
