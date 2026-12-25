# Cursor re-identification audit

118 people, 236 sessions, 30038 movements. Split: meta.

Raw cursor data links 58% of sessions to the right person (68.0 times chance). With `resynth:{"duration":"quantise","intervalMs":50,"intervalJitterMs":2}` and an attacker that knows it, 6% (7.0 times chance).

| Stage | Whole sessions linked | 20-movement windows linked | EER (20 moves) | Chance |
| --- | --- | --- | --- | --- |
| raw | 57.6% (118) | 49.8% | 0.129 | 0.8% |
| filtered, filter-aware attacker | 5.9% (118) | 4.9% | 0.329 | 0.8% |
