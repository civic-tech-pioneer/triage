//! Markdown plan entry extraction, owned by design/TECHNICAL.md section 4.
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Entry {
    pub key: String,
    pub title: String,
    pub body: String,
    pub link: String,
}

pub fn hash(text: &str) -> String {
    let value = text
        .bytes()
        .fold(14_695_981_039_346_656_037_u64, |hash, byte| {
            (hash ^ u64::from(byte)).wrapping_mul(1_099_511_628_211)
        });
    format!("{value:016x}")
}

pub fn link(source: &str, line: usize) -> String {
    let mut encoded = String::new();
    for ch in source.chars() {
        if matches!(ch, ' ' | '<' | '>' | '(' | ')' | '[' | ']' | '#' | '\\') {
            encoded.push_str(&format!("%{:02X}", ch as u32));
        } else {
            encoded.push(ch);
        }
    }
    format!("{encoded}#L{line}")
}

/// The title as a person reads it: link and image text kept, their targets, emphasis, code
/// marks and a heading's closing hashes dropped (design/TECHNICAL.md section 4).
pub fn plain_title(raw: &str) -> String {
    let raw = raw.trim_end_matches('#').trim_end();
    let chars: Vec<char> = raw.chars().collect();
    let mut out = String::new();
    let mut index = 0;
    while index < chars.len() {
        let ch = chars[index];
        let before = index.checked_sub(1).map(|at| chars[at]);
        let after = chars.get(index + 1).copied();
        match ch {
            '\\' if after.is_some_and(|next| next.is_ascii_punctuation()) => {
                out.push(chars[index + 1]);
                index += 2;
                continue;
            }
            '!' if after == Some('[') => {}
            '[' | '`' => {}
            ']' if after == Some('(') => {
                let close = chars[index..].iter().position(|next| *next == ')');
                index += close.map_or(1, |at| at + 1);
                continue;
            }
            ']' => {}
            '*' | '~' => {}
            '_' if !(before.is_some_and(char::is_alphanumeric)
                && after.is_some_and(char::is_alphanumeric)) => {}
            _ => out.push(ch),
        }
        index += 1;
    }
    out.split_whitespace().collect::<Vec<_>>().join(" ")
}

pub fn parse(source: &str, markdown: &str) -> Result<Vec<Entry>, String> {
    if markdown.len() > 1_048_576 {
        return Err("source_too_large".into());
    }
    let mut entries: Vec<Entry> = Vec::new();
    let mut seen: BTreeMap<String, u32> = BTreeMap::new();
    let mut fenced = false;
    let mut before_entries = true;
    for (line_number, line) in markdown.lines().enumerate() {
        let trimmed = line.trim_end();
        if trimmed.trim_start().starts_with("```") || trimmed.trim_start().starts_with("~~~") {
            fenced = !fenced;
            continue;
        }
        if fenced {
            continue;
        }
        let heading_depth = trimmed.bytes().take_while(|byte| *byte == b'#').count();
        let heading = (1..=6).contains(&heading_depth)
            && trimmed.as_bytes().get(heading_depth) == Some(&b' ');
        let list =
            trimmed.starts_with("- ") || trimmed.starts_with("* ") || trimmed.starts_with("+ ");
        let number = trimmed.find(". ").is_some_and(|at| {
            at > 0 && at < 4 && trimmed[..at].bytes().all(|b| b.is_ascii_digit())
        });
        if heading || list || number {
            // The first level-one heading labels the document, rather than a work entry.
            if before_entries && heading && heading_depth == 1 {
                before_entries = false;
                // Count the title so later same-text entries keep their keys across reloads (F-ITM-2).
                *seen.entry(trimmed[2..].trim().to_lowercase()).or_default() += 1;
                continue;
            }
            let raw = if heading {
                &trimmed[heading_depth + 1..]
            } else if number {
                let at = trimmed.find(". ").ok_or("invalid_entry")?;
                &trimmed[at + 2..]
            } else {
                &trimmed[2..]
            };
            // The key stays on the raw text, so boards made before plain titles keep their subjects.
            let title = raw.trim();
            let plain = plain_title(title);
            if plain.is_empty() {
                continue;
            }
            let occurrence = seen.entry(title.to_lowercase()).or_default();
            *occurrence += 1;
            let key = hash(&format!("{}:{title}:{}", hash(source), occurrence));
            entries.push(Entry {
                key,
                title: plain,
                body: String::new(),
                link: link(source, line_number + 1),
            });
            before_entries = false;
        } else if let Some(last) = entries.last_mut()
            && !trimmed.trim().is_empty()
        {
            if !last.body.is_empty() {
                last.body.push('\n');
            }
            last.body.push_str(trimmed.trim());
        }
    }
    Ok(entries)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn ac1_entries_and_stable_keys() {
        let first = parse("plan.md", "## Alpha\nbody\n- Beta\nmore").expect("source");
        let second = parse("plan.md", "## Alpha\nchanged\n- Beta\nmore\n- Gamma").expect("source");
        assert_eq!(first.len(), 2);
        assert_eq!(first[0].key, second[0].key);
        assert_eq!(first[1].key, second[1].key);
        assert_eq!(first[0].body, "body");
        assert_eq!(first[1].link, "plan.md#L3");
    }
    #[test]
    fn ac1_skips_nested_and_fenced_entries() {
        let entries =
            parse("plan.md", "- Top\n  - Nested\n```\n- Code\n```\n## Section").expect("source");
        assert_eq!(entries.len(), 2);
    }
    #[test]
    fn s285_ac4_titles_are_plain_text() {
        let entries = parse(
            "plan.md",
            "## **Fix** the [lights](https://x.org) `now`\n## Ship ##\n- a_b and _c_ ~~d~~ ![e](f.png) \\*g\\*",
        )
        .expect("source");
        let titles: Vec<_> = entries.iter().map(|entry| entry.title.as_str()).collect();
        assert_eq!(titles, ["Fix the lights now", "Ship", "a_b and c d e *g*"]);
    }
    #[test]
    fn s285_ac4_markup_only_entries_are_not_items() {
        assert!(
            parse("plan.md", "# **\n- ```\n- ` `")
                .expect("source")
                .is_empty()
        );
    }
    #[test]
    fn s285_ac4_key_stays_on_the_raw_title() {
        let entry = &parse("plan.md", "## **Alpha**").expect("source")[0];
        assert_eq!(entry.key, hash(&format!("{}:**Alpha**:1", hash("plan.md"))));
    }
    #[test]
    fn ac1_encodes_source_path_in_link() {
        assert_eq!(link("factory/My Plan.md", 3), "factory/My%20Plan.md#L3");
    }
    #[test]
    fn s323_ac1_f_itm_1_document_title_is_not_an_item() {
        let entries = parse("plan.md", "# Plan\n\n## First task\n- Second task").expect("source");
        let titles: Vec<_> = entries.iter().map(|entry| entry.title.as_str()).collect();
        assert_eq!(titles, ["First task", "Second task"]); // F-ITM-1: entries become items, the document title does not.
    }
    #[test]
    fn s333_ac1_f_itm_2_skipped_title_keeps_later_key() {
        // F-ITM-2: a pre-S323 entry named like the title keeps its second occurrence key.
        let entries = parse("plan.md", "# Tasks\n## Tasks").expect("source");
        assert_eq!(
            entries[0].key,
            hash(&format!("{}:Tasks:2", hash("plan.md")))
        );
    }
    #[test]
    fn regress_s323_only_first_h1_is_title() {
        // F-ITM-1: only the first level-one heading is the title; later ones stay entries.
        let titles: Vec<_> = parse("plan.md", "# Plan\n# Alpha\nbody\n# Beta")
            .expect("source")
            .into_iter()
            .map(|entry| entry.title)
            .collect();
        assert_eq!(titles, ["Alpha", "Beta"]);
    }
    #[test]
    fn regress_s323_h1_after_entry_is_an_item() {
        // F-ITM-1: a level-one heading after an entry remains work.
        let titles: Vec<_> = parse("plan.md", "- Alpha\n# Beta")
            .expect("source")
            .into_iter()
            .map(|entry| entry.title)
            .collect();
        assert_eq!(titles, ["Alpha", "Beta"]);
    }
    #[test]
    fn ac1_rejects_large_source() {
        assert_eq!(
            parse("p", &"x".repeat(1_048_577)),
            Err("source_too_large".into())
        );
    }
}
