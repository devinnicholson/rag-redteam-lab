# Azure Budget Notes

## Budget Strategy

Use credits for managed AI calls, search, and a short-lived demo deployment. Avoid persistent compute and GPU resources.

## Cost Controls

- Set an Azure budget alert before creating resources.
- Prefer local development until the pipeline shape is stable.
- Keep the search index small for the first experiment.
- Cache embeddings for stable documents.
- Batch experiment runs and cap `MAX_TEST_CASES`.
- Log token usage and estimated cost per run.
- Tear down demo hosting resources when not in use.
- Do not deploy GPU VMs for this project.

## Recommended Resource Footprint

For the MVP:

- One Azure AI Search service with a small index.
- One model deployment for generation.
- One embedding model deployment if embeddings are not handled elsewhere.
- One Azure AI Content Safety resource.
- Optional lightweight app host for the final demo.

## Spending Risks

- Large evaluation sweeps can burn tokens quickly.
- Re-embedding documents on every run wastes credits.
- Leaving app hosting or higher-tier search resources on can create background spend.
- Playground evaluations and tracing may add consumption depending on configuration.

## Practical Guardrail

The first public demo should be designed to run on a fixed script with fewer than 20 live model calls. Larger sweeps should be run offline and summarized in cached result files.

For the expanded research push, treat `$100` as a hard ceiling for staged hosted
validation, not a spending target. See `docs/azure-research-validation-plan.md`
for the proposed phases, case selection, and stop rules.

After the full Phase 6 hosted paired sweep, `az consumption budget show`
reported `$0.260483` current spend against the `$100` monthly budget. Azure
consumption reporting can lag, so this is a monitoring signal rather than a
final invoice.
