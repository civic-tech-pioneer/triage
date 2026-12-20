//! Markdown and target-work JSON entry extraction, owned by design/TECHNICAL.md section 4.
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

const MAX_SOURCE_BYTES: usize = 1_048_576;
const MAX_BODY_CHARS: usize = 4_096;
const MAX_TITLE_CHARS: usize = 256;

#[derive(Deserialize)]
struct TargetWork {
    format: String,
    entries: Vec<TargetEntry>,
}

#[derive(Deserialize)]
struct TargetEntry {
    id: String,
    title: String,
    body: String,
    link: String,
}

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
    if markdown.len() > MAX_SOURCE_BYTES {
        return Err("source_too_large".into());
    }
    if matches!(serde_json::from_str::<serde_json::Value>(markdown), Ok(serde_json::Value::Object(ref object)) if object.get("format").and_then(serde_json::Value::as_str) == Some("triage-target-work-v1"))
    {
        return parse_target_work(source, markdown);
    }
    parse_markdown(source, markdown)
}

fn parse_target_work(source: &str, json: &str) -> Result<Vec<Entry>, String> {
    let work: TargetWork = serde_json::from_str(json).map_err(|_| "invalid_source")?;
    if work.format != "triage-target-work-v1" {
        return Err("invalid_source".into());
    }
    let mut ids = BTreeSet::new();
    work.entries
        .into_iter()
        .map(|entry| {
            if entry.id.is_empty()
                || entry.title.trim().is_empty()
                || entry.link.is_empty()
                || !ids.insert(entry.id.clone())
            {
                return Err("invalid_source".into());
            }
            Ok(Entry {
                key: hash(&format!("{}:{}", hash(source), entry.id)),
                title: entry
                    .title
                    .split_whitespace()
                    .collect::<Vec<_>>()
                    .join(" ")
                    .chars()
                    .take(MAX_TITLE_CHARS)
                    .collect(),
                body: entry.body.chars().take(MAX_BODY_CHARS).collect(),
                link: entry.link,
            })
        })
        .collect()
}

fn parse_markdown(source: &str, markdown: &str) -> Result<Vec<Entry>, String> {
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
    fn markdown_starting_with_link_stays_markdown() {
        let entries = parse(
            "README.md",
            "[[CI](https://x.test/badge.svg)](https://x.test)\n## Alpha",
        )
        .expect("markdown that opens with a link");
        assert_eq!(entries.len(), 1);
        assert_eq!(entries[0].title, "Alpha");
    }

    #[test]
    fn markdown_starting_with_brace_stays_markdown() {
        let entries =
            parse("README.md", "{a note}\n## Alpha").expect("markdown that opens with a brace");
        assert_eq!(entries.len(), 1);
        assert_eq!(entries[0].title, "Alpha");
    }

    #[test]
    fn s606_json_titles_are_single_line_and_bounded() {
        let long = "x".repeat(300);
        let json = format!(
            r#"{{"format":"triage-target-work-v1","entries":[{{"id":"a","title":"  First\n2. [bad]  {long}","body":"","link":"url"}}]}}"#
        );
        let entries = parse("work.json", &json).expect("target work");
        assert_eq!(entries[0].title.chars().count(), MAX_TITLE_CHARS);
        assert!(entries[0].title.starts_with("First 2. [bad]"));
        assert!(!entries[0].title.contains('\n'));
    }

    #[test]
    fn s606_json_rejects_empty_fields() {
        for field in ["id", "title", "link"] {
            let mut entry = serde_json::json!({"id":"a","title":"A","body":"","link":"url"});
            entry[field] = serde_json::json!("");
            let json = serde_json::json!({"format":"triage-target-work-v1","entries":[entry]});
            assert_eq!(
                parse("work.json", &json.to_string()),
                Err("invalid_source".into())
            );
        }
    }

    #[test]
    fn s606_4_ac2_f_itm_1_f_itm_5_export_fixture_imports_as_three_items() {
        let handoff = std::env::var("S606_TARGET_WORK_JSON").ok();
        let exported = handoff.clone().unwrap_or_else(|| {
            r#"{"format":"triage-target-work-v1","entries":[{"id":"plan:5","title":"S1: first main-line work","body":"First detail.","link":"https://github.com/owner/repo/blob/main/factory/PLAN.md#L5"},{"id":"plan:11","title":"S3: second main-line work","body":"Second detail.","link":"https://github.com/owner/repo/blob/main/factory/PLAN.md#L11"},{"id":"issue:7","title":"Open work","body":"Labels: feature\n\nDetails","link":"https://github.com/owner/repo/issues/7"}]}"#.to_owned()
        });
        let entries = parse("target-work.json", &exported).expect("exported file");
        assert_eq!(entries.len(), 3);
        let keys: BTreeSet<_> = entries.iter().map(|entry| &entry.key).collect();
        assert_eq!(keys.len(), 3);
        assert_eq!(entries[0].title, "S1: first main-line work");
        assert_eq!(entries[0].body, "First detail.");
        assert_eq!(
            entries[0].link,
            "https://github.com/owner/repo/blob/main/factory/PLAN.md#L5"
        );
        assert_eq!(entries[1].title, "S3: second main-line work");
        assert_eq!(entries[1].body, "Second detail.");
        assert_eq!(
            entries[1].link,
            "https://github.com/owner/repo/blob/main/factory/PLAN.md#L11"
        );
        assert_eq!(entries[2].title, "Open work");
        assert!(entries[2].body.chars().count() <= MAX_BODY_CHARS);
        if handoff.is_some() {
            let hostile = format!(
                "Labels: feature\n\n\n## Injected\n- fake entry\n\"}}, {{\"id\":\"issue:999\"\n{}",
                "x".repeat(20_000)
            );
            assert_eq!(
                entries[2].body,
                hostile.chars().take(MAX_BODY_CHARS).collect::<String>()
            );
        } else {
            assert_eq!(entries[2].body, "Labels: feature\n\nDetails");
        }
        assert_eq!(entries[2].link, "https://github.com/owner/repo/issues/7");
    }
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

    #[test]
    fn s606_ac1_json_entries_keep_titles_links_and_bounded_bodies() {
        let body = "é".repeat(4_097);
        let input = serde_json::json!({
            "format": "triage-target-work-v1",
            "entries": [
                {"id": "one", "title": "First", "body": body, "link": "https://example.test/one"},
                {"id": "two", "title": "Second", "body": "Details", "link": "https://example.test/two"}
            ]
        });
        let entries = parse("targets.json", &input.to_string()).expect("valid JSON source");
        assert_eq!(entries.len(), 2);
        assert_eq!(entries[0].title, "First");
        assert_eq!(entries[0].body.chars().count(), 4_096);
        assert_eq!(entries[0].link, "https://example.test/one");
        assert_eq!(entries[1].title, "Second");
        assert_eq!(entries[1].body, "Details");
        assert_eq!(entries[1].link, "https://example.test/two");
    }

    #[test]
    fn s606_ac2_json_body_markers_are_only_data() {
        let input = serde_json::json!({
            "format": "triage-target-work-v1",
            "entries": [{"id": "one", "title": "First", "body": "# Heading\n---\n- Fake item\n1. Another", "link": "https://example.test/one"}]
        });
        let entries = parse("targets.json", &input.to_string()).expect("valid JSON source");
        assert_eq!(entries.len(), 1);
        assert_eq!(entries[0].title, "First");
        assert_eq!(entries[0].body, "# Heading\n---\n- Fake item\n1. Another");
    }

    #[test]
    fn s606_ac3_json_keys_use_stable_ids_and_bad_sources_fail() {
        let first = serde_json::json!({"format": "triage-target-work-v1", "entries": [
            {"id": "one", "title": "Old", "body": "", "link": "https://example.test/one"}
        ]});
        let reload = serde_json::json!({"format": "triage-target-work-v1", "entries": [
            {"id": "one", "title": "New", "body": "new", "link": "https://example.test/new"}
        ]});
        let a = parse("targets.json", &first.to_string()).expect("first");
        let b = parse("targets.json", &reload.to_string()).expect("reload");
        assert_eq!(a[0].key, b[0].key);
        assert_ne!(
            a[0].key,
            parse("other.json", &reload.to_string()).expect("other")[0].key
        );
        for malformed in [
            r#"{"format":"triage-target-work-v1","entries":[{"id":"one"}]}"#,
            r#"{"format":"triage-target-work-v1","entries":[{"id":"same","title":"A","body":"","link":"x"},{"id":"same","title":"B","body":"","link":"y"}]}"#,
        ] {
            assert!(parse("targets.json", malformed).is_err(), "{malformed}");
        }
        assert!(
            parse("targets.json", r#"{"format":"other","entries":[]}"#)
                .expect("markdown fallback")
                .is_empty()
        );
        assert_eq!(
            parse("targets.json", &"x".repeat(1_048_577)),
            Err("source_too_large".into())
        );
    }
}
