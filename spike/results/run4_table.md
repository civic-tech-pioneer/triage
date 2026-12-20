page import s: 0 spaces 4.39, 16 spaces 14.84

### triage (calls x / total ms / max ms)
| call | 0 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|
| `triage.api.open-board` | 1x / 3281 / 3281 | 1x / 10421 / 10421 | +7140 | 3281.0 -> 10421.0 |
| `triage.import_entries` | 1x / 3177 / 3177 | 1x / 8036 / 8036 | +4859 | 3177.0 -> 8036.0 |
| `triage.advance_import` | 1x / 3176 / 3176 | 1x / 8035 / 8035 | +4859 | 3176.0 -> 8035.0 |
| `rating.add` | 1x / 2279 / 2279 | 1x / 5698 / 5698 | +3419 | 2279.0 -> 5698.0 |
| `triage.open_scale` | 1x / 76 / 76 | 1x / 1967 / 1967 | +1891 | 76.0 -> 1967.0 |
| `triage.ranking_adapter.add` | 1x / 609 / 609 | 1x / 1700 / 1700 | +1091 | 609.0 -> 1700.0 |
| `ranking.add` | 1x / 609 / 609 | 1x / 1700 / 1700 | +1091 | 609.0 -> 1700.0 |
| `rating.allow_kind` | 1x / 24 / 24 | 1x / 976 / 976 | +952 | 24.0 -> 976.0 |
| `rating.open_scale` | 1x / 37 / 37 | 1x / 959 / 959 | +922 | 37.0 -> 959.0 |
| `attitudes.declare` | 1x / 4 / 4 | 1x / 288 / 288 | +284 | 4.0 -> 288.0 |
| `attitudes.subject` | 30x / 129 / 5 | 30x / 305 / 12 | +176 | 4.3 -> 10.2 |
| `triage.after_import` | 1x / 141 / 141 | 1x / 299 / 299 | +158 | 141.0 -> 299.0 |
| `triage.api.bridge` | 1x / 114 / 114 | 1x / 260 / 260 | +146 | 114.0 -> 260.0 |
| `rating.scores` | 1x / 113 / 113 | 1x / 259 / 259 | +146 | 113.0 -> 259.0 |
| `triage.ranking_adapter.open` | 1x / 22 / 22 | 1x / 125 / 125 | +103 | 22.0 -> 125.0 |

### attitudes (calls x / total ms / max ms)
| call | 0 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|
| `host.get.access.bytes` | 333x / 1034 / 3 | 333x / 9486 / 28 | +8452 | 3.1 -> 28.5 |
| `host.get.space.bytes` | 104x / 3043 / 55 | 206x / 10708 / 76 | +7665 | 29.3 -> 52.0 |
| `attitudes.api.declare` | 3x / 12 / 4 | 3x / 877 / 303 | +865 | 4.0 -> 292.3 |
| `host.get.access` | 333x / 110 / 2 | 333x / 777 / 4 | +667 | 0.3 -> 2.3 |
| `attitudes.api.subject` | 98x / 817 / 18 | 98x / 1450 / 23 | +633 | 8.3 -> 14.8 |
| `host.get.space` | 104x / 320 / 8 | 206x / 856 / 6 | +536 | 3.1 -> 4.2 |
| `host.get.subject.bytes` | 5439x / 1225 / 0 | 5439x / 1257 / 0 | +32 | 0.2 -> 0.2 |
| `host.get.subject` | 5537x / 139 / 0 | 5537x / 116 / 0 | -23 | 0.0 -> 0.0 |

### rating (calls x / total ms / max ms)
| call | 0 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|
| `rating-to-attitudes.get` | 1910x / 1304 / 2 | 1978x / 5683 / 8 | +4379 | 0.7 -> 2.9 |
| `rating.api.add` | 1x / 2278 / 2278 | 1x / 5697 / 5697 | +3419 | 2278.0 -> 5697.0 |
| `rating-to-attitudes.current` | 137x / 911 / 11 | 205x / 2454 / 23 | +1543 | 6.6 -> 12.0 |
| `rating.api.get` | 13x / 530 / 78 | 13x / 1959 / 351 | +1429 | 40.8 -> 150.7 |
| `rating.api.allow_kind` | 1x / 24 / 24 | 1x / 975 / 975 | +951 | 24.0 -> 975.0 |
| `rating.api.open_scale` | 1x / 36 / 36 | 1x / 958 / 958 | +922 | 36.0 -> 958.0 |
| `rating.api.scores` | 5x / 333 / 112 | 5x / 1007 / 387 | +674 | 66.6 -> 201.4 |
| `rating.state.rating-change-marker.bytes` | 89x / 42 / 0 | 89x / 666 / 7 | +624 | 0.5 -> 7.5 |
| `rating-to-attitudes.declare` | 2x / 10 / 5 | 2x / 591 / 304 | +581 | 5.0 -> 295.5 |
| `rating.api.worklist` | 4x / 200 / 81 | 4x / 741 / 400 | +541 | 50.0 -> 185.2 |
| `rating.api.cells` | 4x / 200 / 81 | 4x / 739 / 398 | +539 | 50.0 -> 184.8 |
| `rating.changes.changed` | 89x / 172 / 46 | 89x / 542 / 62 | +370 | 1.9 -> 6.1 |
| `rating-to-attitudes.changed_spaces` | 89x / 65 / 1 | 89x / 305 / 5 | +240 | 0.7 -> 3.4 |
| `rating-to-attitudes.state` | 34x / 418 / 17 | 34x / 631 / 23 | +213 | 12.3 -> 18.6 |
| `rating-to-attitudes.subject` | 33x / 427 / 20 | 33x / 624 / 23 | +197 | 12.9 -> 18.9 |
| `rating.state.rating-known-scale-spaces.bytes` | 90x / 7 / 0 | 90x / 154 / 1 | +147 | 0.1 -> 1.7 |

### ranking (calls x / total ms / max ms)
| call | 0 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|
| `ranking.state.ranking-index.bytes` | 263x / 997 / 4 | 263x / 25250 / 96 | +24253 | 3.8 -> 96.0 |
| `ranking.state.ranking-index` | 263x / 109 / 1 | 263x / 2448 / 20 | +2339 | 0.4 -> 9.3 |
| `ranking.changes.changed` | 89x / 245 / 32 | 89x / 2340 / 59 | +2095 | 2.8 -> 26.3 |
| `ranking.api.add` | 1x / 608 / 608 | 1x / 1699 / 1699 | +1091 | 608.0 -> 1699.0 |
| `ranking.state.ranking-changed-marker.bytes` | 89x / 38 / 0 | 89x / 605 / 6 | +567 | 0.4 -> 6.8 |
| `ranking.api.next_pairs` | 4x / 121 / 72 | 4x / 390 / 198 | +269 | 30.2 -> 97.5 |
| `ranking-to-attitudes.subject` | 35x / 332 / 13 | 35x / 595 / 24 | +263 | 9.5 -> 17.0 |
| `ranking-to-attitudes.changed_spaces` | 89x / 62 / 1 | 89x / 293 / 8 | +231 | 0.7 -> 3.3 |
| `ranking-to-attitudes.state` | 32x / 282 / 12 | 32x / 504 / 22 | +222 | 8.8 -> 15.8 |
| `ranking-to-attitudes.current` | 28x / 174 / 11 | 28x / 295 / 20 | +121 | 6.2 -> 10.5 |
| `ranking.api.standings` | 5x / 66 / 22 | 5x / 159 / 50 | +93 | 13.2 -> 31.8 |
| `ranking-to-attitudes.get` | 33x / 25 / 1 | 33x / 100 / 3 | +75 | 0.8 -> 3.0 |

### deliberation (calls x / total ms / max ms)
| call | 0 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|
| `deliberation.attitudeschanged.changed` | 90x / 88 / 1 | 90x / 304 / 5 | +216 | 1.0 -> 3.4 |
| `deliberation-to-attitudes.changed_spaces` | 90x / 62 / 1 | 90x / 270 / 4 | +208 | 0.7 -> 3.0 |
