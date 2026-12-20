page import s: 0 spaces 4.43, 4 spaces 6.85, 16 spaces 18.41

### triage (calls x / total ms / max ms)
| call | 0 spaces | 4 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|---|
| `triage.api.open-board` | 1x / 3387 / 3387 | 1x / 4856 / 4856 | 1x / 13134 / 13134 | +9747 | 3387.0 -> 13134.0 |
| `triage.import_entries` | 1x / 3265 / 3265 | 1x / 4212 / 4212 | 1x / 9817 / 9817 | +6552 | 3265.0 -> 9817.0 |
| `triage.advance_import` | 1x / 3264 / 3264 | 1x / 4212 / 4212 | 1x / 9815 / 9815 | +6551 | 3264.0 -> 9815.0 |
| `rating.add` | 1x / 2468 / 2468 | 1x / 3091 / 3091 | 1x / 7096 / 7096 | +4628 | 2468.0 -> 7096.0 |
| `triage.open_scale` | 1x / 81 / 81 | 1x / 507 / 507 | 1x / 2596 / 2596 | +2515 | 81.0 -> 2596.0 |
| `triage.ranking_adapter.add` | 1x / 567 / 567 | 1x / 778 / 778 | 1x / 2096 / 2096 | +1529 | 567.0 -> 2096.0 |
| `ranking.add` | 1x / 567 / 567 | 1x / 778 / 778 | 1x / 2096 / 2096 | +1529 | 567.0 -> 2096.0 |
| `rating.allow_kind` | 1x / 26 / 26 | 1x / 237 / 237 | 1x / 1266 / 1266 | +1240 | 26.0 -> 1266.0 |
| `rating.open_scale` | 1x / 39 / 39 | 1x / 252 / 252 | 1x / 1222 / 1222 | +1183 | 39.0 -> 1222.0 |
| `attitudes.declare` | 1x / 5 / 5 | 1x / 91 / 91 | 1x / 587 / 587 | +582 | 5.0 -> 587.0 |
| `triage.after_import` | 1x / 88 / 88 | 1x / 156 / 156 | 1x / 315 / 315 | +227 | 88.0 -> 315.0 |
| `triage.api.bridge` | 1x / 71 / 71 | 1x / 133 / 133 | 1x / 276 / 276 | +205 | 71.0 -> 276.0 |
| `rating.scores` | 1x / 71 / 71 | 1x / 132 / 132 | 1x / 274 / 274 | +203 | 71.0 -> 274.0 |
| `attitudes.subject` | 30x / 131 / 5 | 30x / 169 / 6 | 30x / 274 / 11 | +143 | 4.4 -> 9.1 |
| `triage.ranking_adapter.open` | 1x / 34 / 34 | 1x / 43 / 43 | 1x / 129 / 129 | +95 | 34.0 -> 129.0 |
| `rating.scales` | 1x / 14 / 14 | 1x / 17 / 17 | 1x / 108 / 108 | +94 | 14.0 -> 108.0 |

### attitudes (calls x / total ms / max ms)
| call | 0 spaces | 4 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|---|
| `host.get.access.bytes` | 333x / 1034 / 3 | 333x / 3516 / 10 | 333x / 9980 / 29 | +8946 | 3.1 -> 30.0 |
| `host.get.space.bytes` | 104x / 3043 / 55 | 134x / 5220 / 75 | 212x / 11049 / 76 | +8006 | 29.3 -> 52.1 |
| `attitudes.api.declare` | 3x / 13 / 5 | 3x / 275 / 97 | 3x / 1415 / 586 | +1402 | 4.3 -> 471.7 |
| `host.get.space` | 104x / 332 / 9 | 134x / 452 / 8 | 212x / 1259 / 14 | +927 | 3.2 -> 5.9 |
| `attitudes.api.subject` | 98x / 838 / 19 | 98x / 910 / 23 | 98x / 1659 / 44 | +821 | 8.6 -> 16.9 |
| `host.get.access` | 333x / 109 / 0 | 333x / 289 / 1 | 333x / 910 / 5 | +801 | 0.3 -> 2.7 |
| `attitudes.decode_state` | 5974x / 44 / 0 | 5989x / 52 / 2 | 6028x / 110 / 1 | +66 | 0.0 -> 0.0 |
| `host.get.subject.bytes` | 5439x / 1225 / 0 | 5439x / 1245 / 0 | 5439x / 1257 / 0 | +32 | 0.2 -> 0.2 |
| `host.get.subject` | 5537x / 138 / 0 | 5537x / 113 / 1 | 5537x / 133 / 1 | -5 | 0.0 -> 0.0 |

### rating (calls x / total ms / max ms)
| call | 0 spaces | 4 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|---|
| `rating-to-attitudes.get` | 1910x / 1360 / 5 | 1930x / 2555 / 7 | 1982x / 6913 / 16 | +5553 | 0.7 -> 3.5 |
| `rating.api.add` | 1x / 2466 / 2466 | 1x / 3090 / 3090 | 1x / 7095 / 7095 | +4629 | 2466.0 -> 7095.0 |
| `rating-to-attitudes.current` | 137x / 896 / 13 | 157x / 1174 / 15 | 209x / 3542 / 601 | +2646 | 6.5 -> 16.9 |
| `rating.api.get` | 13x / 505 / 84 | 13x / 967 / 154 | 13x / 2090 / 344 | +1585 | 38.8 -> 160.8 |
| `rating.api.allow_kind` | 1x / 25 / 25 | 1x / 236 / 236 | 1x / 1265 / 1265 | +1240 | 25.0 -> 1265.0 |
| `rating.api.worklist` | 4x / 180 / 75 | 4x / 333 / 148 | 4x / 1378 / 676 | +1198 | 45.0 -> 344.5 |
| `rating.api.cells` | 4x / 180 / 75 | 4x / 333 / 148 | 4x / 1378 / 676 | +1198 | 45.0 -> 344.5 |
| `rating.api.open_scale` | 1x / 38 / 38 | 1x / 251 / 251 | 1x / 1221 / 1221 | +1183 | 38.0 -> 1221.0 |
| `rating-to-attitudes.declare` | 2x / 10 / 5 | 2x / 186 / 98 | 2x / 836 / 447 | +826 | 5.0 -> 418.0 |
| `rating.api.scores` | 5x / 283 / 106 | 5x / 500 / 176 | 5x / 1023 / 334 | +740 | 56.6 -> 204.6 |
| `rating.changes.changed` | 89x / 157 / 29 | 89x / 272 / 57 | 89x / 640 / 71 | +483 | 1.8 -> 7.2 |
| `rating-to-attitudes.changed_spaces` | 89x / 65 / 1 | 89x / 127 / 2 | 89x / 375 / 5 | +310 | 0.7 -> 4.2 |
| `rating-to-attitudes.state` | 34x / 456 / 19 | 34x / 443 / 30 | 34x / 748 / 33 | +292 | 13.4 -> 22.0 |
| `rating-to-attitudes.subject` | 33x / 469 / 20 | 33x / 432 / 22 | 33x / 743 / 46 | +274 | 14.2 -> 22.5 |
| `rating.api.scales` | 1x / 13 / 13 | 1x / 15 / 15 | 1x / 106 / 106 | +93 | 13.0 -> 106.0 |

### ranking (calls x / total ms / max ms)
| call | 0 spaces | 4 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|---|
| `ranking.changes.changed` | 89x / 251 / 22 | 89x / 740 / 52 | 89x / 2792 / 81 | +2541 | 2.8 -> 31.4 |
| `ranking.api.add` | 1x / 566 / 566 | 1x / 777 / 777 | 1x / 2095 / 2095 | +1529 | 566.0 -> 2095.0 |
| `ranking-to-attitudes.subject` | 35x / 317 / 12 | 35x / 372 / 24 | 35x / 721 / 30 | +404 | 9.1 -> 20.6 |
| `ranking-to-attitudes.state` | 32x / 262 / 11 | 32x / 293 / 12 | 32x / 625 / 30 | +363 | 8.2 -> 19.5 |
| `ranking.api.next_pairs` | 4x / 105 / 70 | 4x / 195 / 122 | 4x / 446 / 220 | +341 | 26.2 -> 111.5 |
| `ranking-to-attitudes.changed_spaces` | 89x / 69 / 1 | 89x / 126 / 2 | 89x / 342 / 5 | +273 | 0.8 -> 3.8 |
| `ranking-to-attitudes.current` | 28x / 135 / 7 | 28x / 206 / 14 | 28x / 314 / 19 | +179 | 4.8 -> 11.2 |
| `ranking.api.standings` | 5x / 48 / 14 | 5x / 85 / 25 | 5x / 148 / 37 | +100 | 9.6 -> 29.6 |
| `ranking-to-attitudes.get` | 33x / 26 / 1 | 33x / 43 / 1 | 33x / 121 / 5 | +95 | 0.8 -> 3.7 |

### deliberation (calls x / total ms / max ms)
| call | 0 spaces | 4 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|---|
| `deliberation.attitudeschanged.changed` | 90x / 95 / 3 | 90x / 143 / 2 | 90x / 380 / 7 | +285 | 1.1 -> 4.2 |
| `deliberation-to-attitudes.changed_spaces` | 90x / 64 / 1 | 90x / 118 / 2 | 90x / 335 / 5 | +271 | 0.7 -> 3.7 |
