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

/// Ranking owns the canonical comparer voice, including its publisher identity.
pub async fn comparer_voice(id: &str, profile: &str) -> Result<String, String> {
    comparer_voice_with(ranking::role_voice, id, profile).await
}

pub fn comparer_role(profile: &str) -> String {
    format!("comparer-{profile}")
}

async fn comparer_voice_with<Voice, VF>(
    voice: Voice,
    id: &str,
    profile: &str,
) -> Result<String, String>
where
    Voice: FnOnce(String, String, String) -> VF,
    VF: Future<Output = Result<String, String>>,
{
    voice(id.into(), comparer_role(profile), profile.into())
        .await
        .map_err(|error| format!("ranking_role_voice_unavailable: {error}"))
}

pub async fn agent_set(id: &str) -> Result<ranking::AgentSetSnapshot, String> {
    ranking::agent_set(id.to_owned()).await
}

pub async fn replace_agent_set(
    id: &str,
    priors: Vec<ranking::AgentPrior>,
    preferences: Vec<ranking::AgentPreference>,
) -> Result<ranking::AgentSetResult, String> {
    ranking::replace_agent_set(id.to_owned(), priors, preferences).await
}

pub async fn order_version(id: &str) -> Result<String, String> {
    ranking::order_version(id.to_owned())
        .await
        .map(|version| version.to_string())
}

pub const BRIDGE_VOICE: &str = "agent";

#[cfg(test)]
fn prior_args(scale: &str) -> (String, String, String) {
    (
        "rating score".into(),
        format!("rating scores@1 {scale}"),
        BRIDGE_VOICE.into(),
    )
}

#[cfg(test)]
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
    let (label, source, voice) = prior_args(scale);
    prior(
        id.to_owned(),
        subject.to_owned(),
        milli,
        label,
        source,
        voice,
    )
    .await?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::run_ready;

    // F-TOP-4: a carried prior uses triage's own voice and names its rating source.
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
                BRIDGE_VOICE.into()
            )]
        );
    }

    // F-RNK-1: the provider, including a different publisher, supplies its voice.
    #[test]
    fn s652_ac2_uses_ranking_comparer_voice() {
        let mut asked = Vec::new();
        let voice = run_ready(comparer_voice_with(
            |ranking, role, profile| {
                asked.push((ranking, role, profile));
                std::future::ready(Ok("agent:other/ranking/comparer-careful/careful".into()))
            },
            "rank:1",
            "careful",
        ))
        .expect("voice");
        assert_eq!(
            asked,
            [("rank:1".into(), "comparer-careful".into(), "careful".into())]
        );
        assert_eq!(voice, "agent:other/ranking/comparer-careful/careful");
    }

    #[test]
    fn s652_ac2_old_ranking_refuses_without_a_guessed_voice() {
        let result = run_ready(comparer_voice_with(
            |_, _, _| std::future::ready(Err("no_function".into())),
            "rank:1",
            "careful",
        ));
        assert_eq!(
            result,
            Err("ranking_role_voice_unavailable: no_function".into())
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
