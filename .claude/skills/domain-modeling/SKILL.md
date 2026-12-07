---
name: domain-modeling
description: Build and sharpen the project's domain model. Use when discussing domain terminology, editing the spec glossary, or recording or editing a decision (ADR).
---

# Domain Modeling

Actively build and sharpen the project's domain model as you design: challenge terms, invent edge-case scenarios, and write the glossary and decisions down the moment they crystallise. (Merely *reading* the glossary for vocabulary is not this skill; this skill is for changing the model.)

The model lives in the specification; read [CONVENTIONS.md](../CONVENTIONS.md) for the formats: terms in `spec/chapters/glossary.rst`, decisions as `.. dec::` needs in `spec/chapters/decisions.rst`. The spec is human-maintained: write what the owner states or confirms in the session, and propose the rest.

## During the session

### Challenge against the glossary

When the user uses a term that conflicts with the glossary, call it out immediately. "Your glossary defines 'cancellation' as X, but you seem to mean Y. Which is it?"

### Sharpen fuzzy language

When the user uses vague or overloaded terms, propose a precise canonical term. "You're saying 'account': do you mean the Customer or the User? Those are different things."

### Discuss concrete scenarios

Stress-test domain relationships with specific scenarios. Invent scenarios that probe edge cases and force precision about the boundaries between concepts.

### Cross-reference with the spec and code

When the user states how something works, check whether the use cases, requirements and code agree. Surface contradictions: "REQ-ORD-CANCEL-WHOLE says entire orders are cancelled, but you just said partial cancellation is possible. Which is right?"

### Update the glossary inline

When the user settles a term, add or change it in `glossary.rst` right then; don't batch. Rules:

- **Be opinionated.** Pick the best word for a concept; name the rejected ones in the definition ("Avoid: purchase, transaction").
- **Keep definitions tight.** One or two sentences. Define what it IS, not what it does.
- **Reference other terms** with `` :term:`Order` `` inside a definition.
- **Domain terms only.** General programming concepts don't belong, even if the project uses them heavily.

### Offer decisions sparingly

Offer a decision record only when all three are true:

1. **Hard to reverse**: changing your mind later is costly
2. **Surprising without context**: a future reader will wonder "why did they do it this way?"
3. **The result of a real trade-off**: there were genuine alternatives and one was picked for specific reasons

Qualifying examples: architectural shape, integration patterns, technology choices with lock-in, boundary and scope decisions (the explicit no-s too), deliberate deviations from the obvious path, constraints not visible in the code, non-obvious rejected alternatives.

Write it as a `.. dec::` need with status `proposed`, unless the owner explicitly accepted it in the session. When a decision changes, supersede the old one (status `superseded`, linked from the new one's Alternatives); IDs are never reused.
