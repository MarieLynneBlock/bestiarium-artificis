---
name: card-authoring
description: Create, edit or review an agent card or skill card; turn an existing agent definition or SKILL.md into a card; or write a card picture prompt.
---

# Card authoring

Use the fields and commands in [README.md](../../../README.md),
[new-agent.yaml](../../../templates/new-agent.yaml) and
[new-skill.yaml](../../../templates/new-skill.yaml). Check `deck.yaml` for
valid classes, elements and slots, and `build.py` for validation limits.

## Workflow

1. If given a real agent definition or SKILL.md, read it and extract its facts.
   Never invent its tools, triggers or permissions. List missing facts and ask
   for those required to make an accurate card; do not present guesses as facts.
2. Otherwise, in one message, ask only what is unknown: what triggers it, what
   it may touch, how it fails, and what it must never do. Do not invent answers.
   For an existing card, use its contents and the user's request as context.
3. For a new card, coin its name first (see Quality), then run
   `uv run build.py new <agent|skill> "<name>"` and fill in the scaffold. Edit an existing card in place; do not create a duplicate.
   For review, report findings without changing the card unless asked. For a
   picture-prompt-only request, do not create or edit a card. Never edit `dist/`.
4. Run `uv run build.py`. Fix every error and each warning, or explain why a
   warning should stay. A missing picture is expected before artwork exists.
   For a review or prompt-only request, report issues rather than changing
   unrelated cards.
5. Write the Midjourney prompt using the appropriate README pattern verbatim,
   changing only bracketed parts. Keep the Pangolint image URL placeholder if
   no reference URL was supplied; do not invent one.
6. Report the card path, open questions, and any made-up values. Say that the
   name is coined and offer two alternatives. Label power
   values as illustrative unless the user supplied measurements. Distinguish
   illustrative game choices, such as class, autonomy and costs, and fictional
   artwork from operational facts; they do not grant permissions.

## Quality

- Give every new card a coined, one-word name, never a plain label or the name
  of the tool, agent definition or SKILL.md it comes from. Agents are creatures
  named by blending the animal and the job: Pangolint, Specstork, Weavertest.
  Skills are objects, never creatures, named by blending the object in the
  picture and the job: Proofscale for an MLflow skill drawn as a balance.
- Keep the name pronounceable and within the name limit in `build.py`. Name
  the real tool in `summary` or `load_when`, so the card still says what it
  wraps. Do not rename an existing card unless asked.
- Give each agent three moves. The last costs `human` and says what it does
  when unsure. Tools, moves and guardrail must agree: no move may need an
  unlisted tool or break the guardrail.
- Write the guardrail as `can X, can never Y`, where Y is a real temptation
  for that agent. Good: `can write tests, can never edit production code`.
  Bad: `can help, can never do harm`.
- Make `weak` and `watch_out` specific failures. Good: `Legacy code where
  the bug became the spec`. Bad: `complex tasks` or `may make mistakes`.
- Use the fewest sensible cost elements. Do not remove `check` or `human` to
  fit the slot limit; cut a move's scope or an action instead. Reconcile this
  with the three-move rule.
- Use British English and plain developer language, without marketing copy or
  em dashes. Never include real customer, patient or employee data.
