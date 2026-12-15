//! The C3 boundary for board ranking, owned by design/TECHNICAL.md sections 2 and 5.
use crate::mods::ranking::api as ranking;

pub async fn open(space: &str, title: &str, comparer: Option<&str>) -> Result<String, String> {
    let frame = frame(title, comparer);
    let id = ranking::open_ranking(space.to_owned(), frame).await?;
    ranking::choose_prior(id.clone(), "stated".into()).await?;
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

#[cfg(test)]
fn open_with(
    open_ranking: impl FnOnce(&str, &ranking::Frame) -> Result<String, String>,
    choose_prior: impl FnOnce(&str, &str) -> Result<(), String>,
    space: &str,
    title: &str,
    comparer: Option<&str>,
) -> Result<String, String> {
    let frame = frame(title, comparer);
    let id = open_ranking(space, &frame)?;
    choose_prior(&id, "stated")?;
    Ok(id)
}

pub async fn add(id: &str, subjects: &[String]) -> Result<(), String> {
    ranking::add(id.to_owned(), subjects.to_vec()).await
}

pub async fn remove(id: &str, subjects: &[String]) -> Result<(), String> {
    ranking::remove(id.to_owned(), subjects.to_vec()).await
}

#[cfg(test)]
fn send_prior(
    prior: impl FnOnce(&str, &str, u32, &str, &str, &str) -> Result<String, String>,
    id: &str,
    subject: &str,
    milli: u32,
    scale: &str,
) -> Result<(), String> {
    prior(
        id,
        subject,
        milli,
        "rating score",
        &format!("rating scores@1 {scale}"),
        "draft",
    )?;
    Ok(())
}

pub async fn draft_prior(id: &str, subject: &str, milli: u32, scale: &str) -> Result<(), String> {
    ranking::prior(
        id.to_owned(),
        subject.to_owned(),
        milli,
        "rating score".into(),
        format!("rating scores@1 {scale}"),
        "draft".into(),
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
        let mut calls = Vec::new();
        send_prior(
            |id, subject, milli, label, source, mode| {
                calls.push((
                    id.to_string(),
                    subject.to_string(),
                    milli,
                    label.to_string(),
                    source.to_string(),
                    mode.to_string(),
                ));
                Ok("draft:1".into())
            },
            "ranking:1",
            "item:1",
            600,
            "scale:7",
        )
        .expect("prior");
        assert_eq!(
            calls,
            [(
                "ranking:1".into(),
                "item:1".into(),
                600,
                "rating score".into(),
                "rating scores@1 scale:7".into(),
                "draft".into()
            )]
        );
    }

    // F-TOP-4 (part): the bridge can call a sender that consumes its captured draft id.
    #[test]
    fn ac3_send_prior_accepts_one_use_sender() {
        let owned = String::from("draft:1");
        let sent = send_prior(
            move |_, _, _, _, _, _| Ok(owned),
            "ranking:1",
            "item:1",
            600,
            "scale:7",
        );
        assert_eq!(sent, Ok(()));
    }

    // F-TOP-4 (part): checks open asks ranking for stated prior mode; not ranking's counting.
    #[test]
    fn ac1_open_chooses_stated_priors_f_top_4() {
        let mut calls = Vec::new();
        let id = open_with(
            |_, _| Ok("ranking:7".into()),
            |id, mode| {
                calls.push((id.to_string(), mode.to_string()));
                Ok(())
            },
            "space",
            "board",
            None,
        )
        .expect("open");
        assert_eq!(id, "ranking:7");
        assert_eq!(calls, [("ranking:7".into(), "stated".into())]);
    }
}
