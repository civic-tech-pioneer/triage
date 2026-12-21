//! Bounded agent proposal parsing, owned by design/TECHNICAL.md section 4.

use serde::Deserialize;

#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ProposalText {
    pub title: String,
    pub body: String,
}

pub fn parse(answer: &str) -> Result<Vec<ProposalText>, String> {
    if answer.len() > 32_768 {
        return Err("proposal_answer_too_large".into());
    }
    let rows: Vec<ProposalText> =
        serde_json::from_str(answer).map_err(|_| "invalid_proposal_answer")?;
    if rows.is_empty() || rows.len() > 5 {
        return Err("invalid_proposal_count".into());
    }
    if rows.iter().any(|row| {
        row.title.trim().is_empty()
            || row.title.chars().count() > 200
            || row.body.chars().count() > 4096
            || row.title.chars().any(char::is_control)
    }) {
        return Err("invalid_proposal_entry".into());
    }
    Ok(rows)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn adv_s616_body_over_store_bound_passes_parse() {
        let body = "\u{20ac}".repeat(4000);
        let answer = format!("[{{\"title\":\"First ok\",\"body\":\"x\"}},{{\"title\":\"Second\",\"body\":\"{body}\"}}]");
        assert!(answer.len() <= 32_768 && body.len() > 8192);
        assert!(parse(&answer).is_err(), "an answer attitudes will refuse must be refused before any subject");
    }

    #[test]
    fn adv_s616_invisible_title() {
        for title in ["\u{200b}", "\u{2060}\u{200d}", "\u{feff}", "\u{3164}", "\u{202e}"] {
            let answer = format!("[{{\"title\":\"{title}\",\"body\":\"hidden work\"}}]");
            assert!(parse(&answer).is_err(), "invisible title {title} accepted");
        }
    }

    #[test]
    fn ac4_f_itm_5_rejects_malformed_and_oversized_answers() {
        parse("[{\"title\":\"A\",\"body\":\"B\"}]").expect("valid proposal");
        assert!(parse("[{\"title\":\"\",\"body\":\"B\"}]").is_err());
        assert!(parse("[{\"title\":\"A\",\"body\":\"B\",\"subject\":\"other\"}]").is_err());
        assert!(
            parse(&format!(
                "[{{\"title\":\"A\",\"body\":\"{}\"}}]",
                "a".repeat(4097)
            ))
            .is_err()
        );
    }
}
