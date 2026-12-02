# Design change log

## 2026-12-02: D-SBR interim score-to-prior bridge

Deputy decision D-SBR: "until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change."

- F-TOP-4 clarified (interim, deputy decision): score-to-prior values are confirmed drafts.
- TECHNICAL section 2 clarified (interim, deputy decision): bridge drafts through C3 with score provenance.
- TECHNICAL Q1 settled for the interim: confirmed priors remain under the people-only lens.
- Future signed agent voice deferred to D-AUTH.

## 2026-12-02: S285 upkeep records

From the S275 r3 review (P3.1, R3.1), recorded by the S285 build team.

- TECHNICAL section 7 (known limit, S275 decision): the initial lens leaves "both" only on a rating made through `triage.api.rate`; a rating made on rating's own page does not change it. This narrows F-AGT-2 until triage can observe those ratings.
- TECHNICAL section 7: R3.1 fixed; removal tolerates `entry_missing` per subject.
- TECHNICAL sections 3, 4 and 5 clarified: worklist reasons name the dimension, titles are plain text with keys on the raw text, links back, the batch comparer's claim handling.
