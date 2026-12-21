//! Bounded agent proposal parsing, owned by design/TECHNICAL.md section 4.

use serde::Deserialize;

#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ProposalText {
    pub title: String,
    pub body: String,
}

fn invisible_title_character(ch: char) -> bool {
    matches!(ch as u32,
        0x00ad | 0x061c | 0x06dd | 0x070f | 0x08e2 | 0x180e | 0xfeff | 0x110bd | 0x110cd | 0xe0001
        | 0x0600..=0x0605 | 0x0890..=0x0891 | 0x200b..=0x200f | 0x202a..=0x202e
        | 0x2060..=0x2064 | 0x2066..=0x206f | 0xfff9..=0xfffb | 0x13430..=0x13440
        | 0x1bca0..=0x1bca3 | 0x1d173..=0x1d17a | 0xe0020..=0xe007f
        | 0x115f..=0x1160 | 0x3164 | 0xffa0 | 0x2800)
}

pub fn parse(answer: &str) -> Result<Vec<ProposalText>, String> {
    if answer.len() > 32_768 {
        return Err("proposal_answer_too_large".into());
    }
    let text = answer.trim();
    let text = text
        .strip_prefix("```json\n")
        .and_then(|fenced| fenced.strip_suffix("\n```"))
        .unwrap_or(text);
    let mut rows: Vec<ProposalText> =
        serde_json::from_str(text).map_err(|_| "invalid_proposal_answer")?;
    if rows.is_empty() || rows.len() > 5 {
        return Err("invalid_proposal_count".into());
    }
    if rows.iter().any(|row| {
        row.title.trim().is_empty()
            || row.title.chars().count() > 200
            || row.body.chars().count() > 4096
            || row.body.len() > 8192
            || row
                .title
                .chars()
                .any(|ch| ch.is_control() || invisible_title_character(ch))
    }) {
        return Err("invalid_proposal_entry".into());
    }
    for row in &mut rows {
        row.title = row.title.trim().to_owned();
    }
    Ok(rows)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn adv_s616_body_over_store_bound_is_rejected() {
        let body = "\u{20ac}".repeat(4000);
        let answer = format!(
            "[{{\"title\":\"First ok\",\"body\":\"x\"}},{{\"title\":\"Second\",\"body\":\"{body}\"}}]"
        );
        assert!(answer.len() <= 32_768 && body.len() > 8192);
        assert!(
            parse(&answer).is_err(),
            "an answer attitudes will refuse must be refused before any subject"
        );
    }

    #[test]
    fn adv_s616_invisible_title() {
        for title in [
            "\u{200b}",
            "\u{2060}\u{200d}",
            "\u{feff}",
            "\u{3164}",
            "\u{202e}",
        ] {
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

    #[test]
    fn s616_full_parse_bounds_and_fenced_json() {
        assert!(parse("[]").is_err());
        let six = (0..6)
            .map(|_| r#"{"title":"A","body":"B"}"#)
            .collect::<Vec<_>>()
            .join(",");
        assert!(parse(&format!("[{six}]")).is_err());
        assert!(
            parse(&format!(
                r#"[{{"title":"{}","body":"B"}}]"#,
                "T".repeat(201)
            ))
            .is_err()
        );
        assert!(parse(r#"[{"title":"A\nB","body":"B"}]"#).is_err());
        assert!(parse(r#"[{"title":"  ","body":"B"}]"#).is_err());
        assert!(
            parse(&format!(
                r#"[{{"title":"A","body":"{}"}}]"#,
                "x".repeat(32_769)
            ))
            .is_err()
        );
        assert_eq!(
            parse("```json\n[{\"title\":\"A\",\"body\":\"B\"}]\n```")
                .unwrap()
                .len(),
            1
        );
    }

    #[test]
    fn s616_r2_trims_title_before_allocating_a_subject() {
        let rows = parse("[{\"title\":\" One\\u00a0\",\"body\":\"B\"}]").unwrap();
        assert_eq!(rows[0].title, "One");
    }
}
