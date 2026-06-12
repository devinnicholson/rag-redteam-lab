# Static Demo

Open `demo.html` directly in a browser. It is a self-contained mock dashboard for rehearsing the five-minute RAG red-team demo without running a dev server or connecting to cloud services.

The traces are frozen sample data. They demonstrate the dashboard contract: claim, retrieved evidence, answer/citations, defense toggles, metrics, provider block state, and content filter state. The scenario rail covers clean baseline, poisoned baseline, provider content-filter block, Prompt Shields, and full defense.

The local controls are pure browser JavaScript: scenario shortcuts, previous/next, auto-play, and an evidence lens for all, cited, or flagged sources.

Do not add secrets, live endpoint URLs, analytics, or external dependencies to this static artifact.
