---
name: openspec-plan-architecture
description: Plan the architecture of an OpenSpec change and record it in the project's docs, after openspec-propose and before openspec-apply-change. Covers how the change fits the existing code, interfaces between building blocks and to the outside, state machines and other central decisions, with diagrams. Use when the user wants to plan, design or document the architecture of a change, or says "openspec plan architecture" or "opsx architecture". Never edits code.
allowed-tools: Bash(openspec:*)
compatibility: Requires openspec CLI.
metadata:
  author: drehtuer
  version: "1.0"
  managed-by: ansible-github (openspec_skills); changes made in other repositories are overwritten
---

# Plan the architecture of an OpenSpec change

Decide how a proposed change fits into the system, and record the lasting part in the architecture document. Edit only
documentation and the change's planning artifacts, never code. Stop when the plan is ready for review; implementation
needs a new request.

Workflow: propose → **plan-architecture** → apply → verify-architecture → archive.

## What counts as architecture

- Building blocks (modules, libraries, services, hosts), their responsibilities, and which may depend on which
- Interfaces between building blocks and to the outside: APIs, protocols, file formats, shared storage, CLI, ports
- State machines, and flows that cross several building blocks
- Rules the whole code follows, such as threading, ownership of data, error handling or trust boundaries

**The test:** would the statement still be true after someone rewrote the inside of one building block? Or does another
building block, program or installation rely on it? If neither, it is an implementation detail and stays out. Private
classes, helper functions, library calls, UI details and configuration values usually fail this test.

Each fact has one home. Link to the others instead of repeating them:

| Content | Home |
| --- | --- |
| What the system does, seen from outside | `openspec/specs/` |
| How it is built | architecture document |
| Why this way, and what was rejected | the change's `design.md`, or the project's decision log if it has one |

## Steps

1. **Select the change.** Use the name given, or the one from the conversation, or the only active one. Otherwise run
   `openspec list --json` and ask. If the project has no OpenSpec root, say so and stop; do not create one. If the
   change lives in a store, add `--store <id>` to every openspec command.

2. **Read the plan.** Run `openspec instructions apply --change "<name>" --json`, and read every file in `contextFiles`.
   Follow the project's `context` and `rules` from `openspec/config.yaml` and its agent instructions; where they differ
   from this skill, they win. If the change has no proposal or specs yet, stop and suggest `openspec-propose`.

3. **Find the document.**
   - Use the existing architecture document, wherever it is and whatever its name (`docs/`, `doc/`, any case).
   - Otherwise create `docs/architecture.<ext>` in the dialect of the project's other documentation. OpenSpec's own
     Markdown files do not count as documentation here. If the README already describes the architecture, ask whether to
     move that part.
   - If the docs are built into a site with a navigation file, add a new page to it.

4. **Study the existing code** around the change: the building blocks it touches, their interfaces, who calls them, and
   patterns already used for the same problem. Reuse before adding. In a new project, look at the code the design wants
   to reuse, if you can reach it. Where the document already disagrees with the code, correct plain name errors in
   sections you edit anyway, and report the rest.

5. **Decide whether there is anything to do.** Many changes leave the architecture as it is. There is impact only if the
   change adds, removes or alters a building block, a dependency, a state or a rule for the whole code, or an interface
   in a way that its users have to adapt to or are meant to build on. Text shown to people, a new option in an existing
   pattern, or behaviour the spec already describes is no impact. If in doubt, it is none. Then write only the one-line
   `## Architecture` section from step 8, run the validation from step 9, report, and stop.

6. **Settle the decisions.** Work out which building blocks are new or changed, the dependencies between them, each
   interface, and each state machine. Take over what `design.md` has already decided. Ask the user about a choice that
   is still open, has a real alternative and is expensive to reverse; give the options, their consequences and your
   recommendation. Decide the rest yourself.

   Do not write a guess into the document as if it were settled:
   - A question that stays unanswered goes under `## Open Questions` in `design.md` with your proposal and the document
     section it affects. Leave the part that depends on it out of the document.
   - If a decision changes or fills a gap in what the system does, the specs come first. Record the gap as an open
     question and suggest `openspec-update-change`; do not edit specs here. The exact form of an interface, such as a
     field name or an error code, is not a gap.
   - Check facts about external systems and platforms against their documentation. If that is not possible, leave them
     out of the document, list them as unconfirmed under `## Open Questions`, and add a task that confirms them before
     anything builds on them.

7. **Update the document**, following the rules below. Describe the system as it will be after the change. Edit existing
   sections in place; never append a section per change. Mark what is planned with a one-line note, in the document's
   dialect, because the plan may be merged before the code:

   > Planned in change `<name>`, not verified against the code yet.

   - New document: one note under the title. New section: one note under its heading, which covers its subsections.
   - Small change to an existing section: end the note with what is planned, for example "...yet: `LightEngine`,
     `HueBridge`.", so the rest still reads as valid.
   - A note from another change stays. If this change builds on one that is implemented but not verified, recommend
     verifying that one first.

   `openspec-verify-architecture` removes the notes once the code matches.

8. **Connect it to the change**, because implementation reads the change's artifacts and not the docs:
   - `design.md`: add or replace a section `## Architecture` that names the document and each affected section, with a
     few words on what changes there. State that the implementation must follow them, and that a deviation is raised
     with the user first. Without impact, the section is one line: "No change to the architecture:" and the reason. If
     there is no `design.md`, create it with only the sections needed here.
   - `design.md`, `## Decisions`: record each new decision that had a real alternative, with its reason. Correct what
     contradicts the document; otherwise leave the existing text alone.
   - `tasks.md`: correct tasks that no longer fit, add missing ones for new building blocks or interfaces, and drop ones
     that only ask to write the architecture down. Keep the checkbox format and leave completed tasks alone. Unless
     there is no impact, add a plain bullet without a checkbox under `## Workflow follow-up` at the end: "Run
     openspec-verify-architecture before archiving."
   - Write references between the document and the change or its new specs as plain paths from the repository root, not
     as links. Archiving moves these files, so links would break. Links to existing specs are fine.

9. **Check.** Run `openspec validate "<name>" --strict --no-interactive`. Render the document if the project has a
   command for it. Check each diagram with a local Mermaid tool if one is available. Do not install one, and do not send
   diagrams to a hosted service without the user's consent. Say which of these did not run.

10. **Report briefly:** first whether the change is ready for apply. It is not while an open question, spec gap or
    unconfirmed fact could change the specs or the structure. One that only a test during implementation can answer does
    not block, if a task answers it before anything builds on it. Then document and sections changed, the decisions with
    one line of reason each, open questions, and conflicts found in step 4. Then stop for review.

## Writing rules

People read this document, and it has to stay true for years.

- As short as possible. A typical change needs one diagram and a few paragraphs, or only edits to existing ones. Leave
  out introductions, summaries and anything the code shows at a glance.
- Do not create empty or generic sections to complete a template.
- **Building block:** one sentence on its responsibility, and what it may depend on.
- **Interface:** who provides it, who uses it, and the guarantees a caller cannot see from a signature, such as
  ordering, threading, atomicity or versioning.
  - To the outside: all operations with input, result and errors, or a link to the schema that defines them.
  - Between building blocks: one line per operation, plus the errors a caller must handle. The code is the reference for
    the rest.
- **State machine:** a diagram with all states and the events between them, then what happens to events that are not
  drawn. If a spec already has the transition table, link it.
- State a rule together with what enforces it (a test, the build, nothing).
- No dates, progress or task numbers. Version numbers only where compatibility depends on them.

## Diagrams

Use Mermaid unless the project or the user says otherwise, embedded the way the document already does it (AsciiDoc:
`[source,mermaid]` with a `----` block; Markdown: a `mermaid` fence).

| Shows | Type |
| --- | --- |
| Building blocks and dependencies | `flowchart` |
| States | `stateDiagram-v2` |
| A flow across building blocks | `sequenceDiagram` |
| Stored data shared between building blocks | `erDiagram` |

Draw only what is hard to say in two sentences. One question per diagram, at most about 12 nodes; split larger new ones,
but do not restructure existing diagrams for this. Use the names from the code. Do not repeat the diagram in prose.
