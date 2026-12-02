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

pub fn parse(source: &str, markdown: &str) -> Result<Vec<Entry>, String> {
    if markdown.len() > 1_048_576 {
        return Err("source_too_large".into());
    }
    let mut entries: Vec<Entry> = Vec::new();
    let mut seen: BTreeMap<String, u32> = BTreeMap::new();
    let mut fenced = false;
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
            let raw = if heading {
                &trimmed[heading_depth + 1..]
            } else if number {
                let at = trimmed.find(". ").ok_or("invalid_entry")?;
                &trimmed[at + 2..]
            } else {
                &trimmed[2..]
            };
            let title = raw.trim();
            if title.is_empty() {
                continue;
            }
            let occurrence = seen.entry(title.to_lowercase()).or_default();
            *occurrence += 1;
            let key = hash(&format!("{}:{title}:{}", hash(source), occurrence));
            entries.push(Entry {
                key,
                title: title.into(),
                body: String::new(),
                link: link(source, line_number + 1),
            });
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
        let first = parse("plan.md", "# Alpha\nbody\n- Beta\nmore").expect("source");
        let second = parse("plan.md", "# Alpha\nchanged\n- Beta\nmore\n- Gamma").expect("source");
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
    fn ac1_encodes_source_path_in_link() {
        assert_eq!(link("factory/My Plan.md", 3), "factory/My%20Plan.md#L3");
    }
    #[test]
    fn ac1_rejects_large_source() {
        assert_eq!(
            parse("p", &"x".repeat(1_048_577)),
            Err("source_too_large".into())
        );
    }
}
