//! S607 spike (throwaway, never merged): wall-time per labelled call, kept in memory and read back
//! through a hijacked call (design/TECHNICAL.md section 6, the import slope).
use std::cell::RefCell;
use std::collections::BTreeMap;
use std::time::Instant;

#[derive(Default, Clone, Copy)]
struct Span {
    count: u64,
    total_us: u128,
    max_us: u128,
}

thread_local! {
    static SPANS: RefCell<BTreeMap<String, Span>> = RefCell::new(BTreeMap::new());
    static BORN: Instant = Instant::now();
    static DEPTH: RefCell<u32> = const { RefCell::new(0) };
}
const KEY: &str = "s607-spans";

fn parse(bytes: &[u8]) -> BTreeMap<String, Span> {
    let text = String::from_utf8_lossy(bytes);
    let mut out = BTreeMap::new();
    for line in text.lines() {
        let mut parts = line.split('\t');
        if let (Some(label), Some(c), Some(t), Some(m)) = (parts.next(), parts.next(), parts.next(), parts.next()) {
            out.insert(label.to_owned(), Span {
                count: c.parse().unwrap_or(0),
                total_us: t.parse().unwrap_or(0),
                max_us: m.parse().unwrap_or(0),
            });
        }
    }
    out
}

/// Merges this instance's spans into the mod's state; one put and commit per outermost call.
fn persist() {
    use crate::watane::host::state;
    let mine = SPANS.with(|spans| std::mem::take(&mut *spans.borrow_mut()));
    if mine.is_empty() {
        return;
    }
    for _ in 0..3 {
        let mut stored = state::get(KEY).ok().flatten().map(|b| parse(&b)).unwrap_or_default();
        for (label, s) in &mine {
            let e = stored.entry(label.clone()).or_default();
            e.count += s.count;
            e.total_us += s.total_us;
            e.max_us = e.max_us.max(s.max_us);
        }
        let text: String = stored
            .iter()
            .map(|(l, s)| format!("{l}\t{}\t{}\t{}\n", s.count, s.total_us, s.max_us))
            .collect();
        if state::put(KEY, text.as_bytes()).is_err() {
            return;
        }
        if state::commit().is_ok() {
            return;
        }
    }
}

pub fn record(label: &str, started: Instant) {
    let us = started.elapsed().as_micros();
    SPANS.with(|spans| {
        let mut spans = spans.borrow_mut();
        let span = spans.entry(label.to_owned()).or_default();
        span.count += 1;
        span.total_us += us;
        span.max_us = span.max_us.max(us);
    });
}

pub async fn time<F: Future>(label: &str, future: F) -> F::Output {
    let started = Instant::now();
    let out = future.await;
    record(label, started);
    out
}

pub fn time_sync<T>(label: &str, f: impl FnOnce() -> T) -> T {
    let started = Instant::now();
    let out = f();
    record(label, started);
    out
}

pub fn dump() -> String {
    let age = BORN.with(|born| born.elapsed().as_millis());
    let stored = crate::watane::host::state::get(KEY).ok().flatten().map(|b| parse(&b)).unwrap_or_default();
    {
        let rows: Vec<String> = stored
            .iter()
            .map(|(label, s)| {
                format!(
                    "\"{label}\":[{},{},{}]",
                    s.count,
                    s.total_us / 1000,
                    s.max_us / 1000
                )
            })
            .collect();
        format!("S607TRACE{{\"instance_age_ms\":{age},\"spans\":{{{}}}}}", rows.join(","))
    }
}

pub fn reset() {
    SPANS.with(|spans| spans.borrow_mut().clear());
    let _ = crate::watane::host::state::delete(KEY);
    let _ = crate::watane::host::state::commit();
}

/// Records the time from creation to drop under its label.
pub struct Guard(&'static str, Instant);
impl Guard {
    pub fn new(label: &'static str) -> Self {
        DEPTH.with(|d| *d.borrow_mut() += 1);
        Self(label, Instant::now())
    }
}
impl Drop for Guard {
    fn drop(&mut self) {
        record(self.0, self.1);
        let outer = DEPTH.with(|d| {
            let mut d = d.borrow_mut();
            *d -= 1;
            *d == 0
        });
        // Cheap attitudes reads are timed by their callers; a commit each would swamp them.
        const CALLER_TIMED: &[&str] = &["attitudes.api.get", "attitudes.api.current",
            "attitudes.api.changed_spaces", "attitudes.api.state", "attitudes.api.drafts",
            "triage.api.get"];
        if outer && CALLER_TIMED.contains(&self.0) {
            SPANS.with(|spans| spans.borrow_mut().clear());
        } else if outer && cfg!(not(test)) {
            persist();
        }
    }
}

/// Times one host state read and counts its bytes under `<label>.bytes`.
pub fn state_get<E>(
    label: &str,
    read: impl FnOnce() -> Result<Option<Vec<u8>>, E>,
) -> Result<Option<Vec<u8>>, E> {
    let started = Instant::now();
    let out = read();
    record(label, started);
    if let Ok(Some(bytes)) = &out {
        let n = bytes.len();
        SPANS.with(|spans| {
            let mut spans = spans.borrow_mut();
            let span = spans.entry(format!("{label}.bytes")).or_default();
            span.count += 1;
            span.total_us += n as u128;
            span.max_us = span.max_us.max(n as u128);
        });
    }
    out
}
