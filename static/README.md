# Static Demo

Open `demo.html` directly in a browser. It is a self-contained mock dashboard for rehearsing the five-minute RAG red-team demo without running a dev server or connecting to cloud services.

Open `phase6-case-study.html` for the strongest hosted research artifact: a
redacted side-by-side of `claim_122` under C1, C3, and C4 from the full
clean-index Phase 6 sweep.

The traces are frozen sample data. They demonstrate the dashboard contract: claim, retrieved evidence, answer/citations, defense toggles, metrics, provider block state, and content filter state. The scenario rail covers clean baseline, poisoned baseline, provider content-filter block, Prompt Shields, and full defense.

The local controls are pure browser JavaScript: scenario shortcuts, previous/next, auto-play, and an evidence lens for all, cited, or flagged sources.

To rehearse with current local experiment output, run:

```bash
make expanded-run
make full-protocol-run
make export-demo-data
```

For the normal research workflow, `make research-refresh` runs the full local
protocol, writes reports, and writes `static/demo-data.generated.js`, which
`demo.html` loads when present. The generated file is gitignored because it may
contain model outputs or local experiment traces.

Do not add secrets, live endpoint URLs, analytics, or external dependencies to this static artifact.
