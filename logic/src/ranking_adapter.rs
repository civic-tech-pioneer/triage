//! The C3 boundary for board ranking, owned by design/TECHNICAL.md sections 2 and 5.
use crate::mods::ranking::api as ranking;

pub fn open(space: &str, title: &str, comparer: Option<&str>) -> Result<String, String> {
    let profile = comparer.map(str::to_string).into_iter().collect();
    let frame = ranking::Frame {
        title: title.into(),
        criterion: "Which work should we do first?".into(),
        open: true,
        top_k: 3,
        comparer_profiles: profile,
        judge_profiles: vec![],
        judge_voices: vec![],
        muted_voices: vec![],
        archived: false,
    };
    let id = ranking::open_ranking(space, &frame)?;
    ranking::choose_prior(&id, "stated")?;
    Ok(id)
}

pub fn add(id: &str, subjects: &[String]) -> Result<(), String> {
    ranking::add(id, subjects)
}

pub fn remove(id: &str, subjects: &[String]) -> Result<(), String> {
    ranking::remove(id, subjects)
}

fn prior_args(scale: &str) -> (&'static str, String, &'static str) {
    ("rating score", format!("rating scores@1 {scale}"), "draft")
}

pub fn draft_prior(id: &str, subject: &str, milli: u32, scale: &str) -> Result<(), String> {
    let (label, source, mode) = prior_args(scale);
    ranking::prior(id, subject, milli, label, &source, mode)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    // F-TOP-4 (part): checks the scale appears in score-to-prior provenance; provider draft persistence is outside this unit test.
    #[test]
    fn ac1_score_to_prior_provenance_f_top_4() {
        assert_eq!(
            prior_args("scale:7"),
            ("rating score", "rating scores@1 scale:7".into(), "draft")
        );
    }
}
