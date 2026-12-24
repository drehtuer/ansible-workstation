---
name: openspec-verify-architecture
description: Check that the implementation of an OpenSpec change matches the architecture documented in the project's docs, after openspec-apply-change and before openspec-archive-change. Finds deviations in both directions in building blocks, dependencies, interfaces and state machines. Use when the user wants to verify the architecture or check the architecture docs for drift, or says "openspec verify architecture" or "opsx verify architecture". Never edits code.
allowed-tools: Bash(openspec:*)
compatibility: Requires openspec CLI.
metadata:
  author: drehtuer
  version: "1.0"
  managed-by: ansible-github (openspec_skills); changes made in other repositories are overwritten
---

# Verify the architecture of an OpenSpec change

Compare the documented architecture with the code, and settle every difference with the user. Never edit code.

Workflow: propose → plan-architecture → apply → **verify-architecture** → archive.

The document is what was agreed before the implementation. A difference is therefore a question, not an error in the
document: rewriting it to match whatever was built would make this check worthless.

## Steps

1. **Select the scope.**
   - A change: use the name given, or the one from the conversation, or the only active one. Otherwise run
     `openspec list --json` and ask. If the change lives in a store, add `--store <id>` to every openspec command.
   - The whole document, without a change, when the user asks for that. Skip the steps that need a change.

2. **Read the plan.** Run `openspec instructions apply --change "<name>" --json` and read every file in `contextFiles`.
   The sections in scope are those named in the `## Architecture` section of `design.md` plus those with the note
   "Planned in change `<name>`"; if the two differ, check both and complete the list in `design.md`. A note covers the
   subsections below it, or only the items it lists. Follow the project's `context` and `rules` from
   `openspec/config.yaml` and its agent instructions.
   - If `design.md` says the change has no architectural impact, check that claim in step 4.
   - If there is no `## Architecture` section, say that the architecture was not planned, and compare with the
     architecture document as it is. If there is no such document either, report that and suggest
     `openspec-plan-architecture`.
   - If tasks are still open, say so. Check what is implemented and list the rest as not implemented yet, not as
     deviations.

   Check with git whether the sections in scope were changed after the plan, along with the implementation. If
   `design.md` gives no reason for such a change, nobody has agreed to it: treat it as a deviation, even if it matches
   the code.

3. **Document → code.** Turn the sections in scope, diagrams included, into single claims and look for the code that
   proves or refutes each one:
   - Building blocks exist and do what is stated.
   - Dependencies: compare the build files and imports with every arrow, and look for ones that are not drawn. Forbidden
     dependencies are absent.
   - Interfaces: operations, inputs, results, errors and guarantees. Check the callers as well as the provider.
   - State machines: every state and transition, in both directions, including the handling of events that are not
     drawn.
   - Rules: whatever is said to enforce a rule exists and really covers it.

   Read the code itself. Run it or its tests where that gives stronger evidence, without leaving files behind. A
   completed task, a comment or a passing test name is not proof. A claim that code cannot prove, such as behaviour on a
   device, is "not verifiable here".

4. **Code → document.** Find the commits and uncommitted work that belong to the change, and look in that diff for
   architecture nobody documented: new building blocks, dependencies, public or external interfaces, stored formats,
   states. Report only what would still be true after the inside of a building block was rewritten, or what another
   building block, program or installation relies on. Implementation details do not belong in the document. Report one
   difference per interface or building block, not per detail. If you cannot tell which commits belong to the change,
   say what you compared instead.

5. **Classify each difference.**

   | Kind | Action |
   | --- | --- |
   | Only a name, path or link differs, the meaning is the same, and nothing outside this repository relies on it | Correct the document right away and list it in the report |
   | The document is right but incomplete or ambiguous, and nobody would build something wrong from it | Correct the wording right away and list it in the report |
   | Structure, contract, state or rule differs, or is undocumented | Deviation. Ask the user: change the code or change the document |
   | Documented, but its task is still open | List it, no action |

   Look in `design.md` and the commit messages for the reason of a deviation; it may be deliberate.

6. **Remove the "Planned in change" note** from each section whose claims all match now. Leave it where something is
   open; if only some items are open, shorten it to those and name them. A claim that is not verifiable here does not
   block removal, but name it in the report.

7. **Check** that `openspec validate "<name>" --strict --no-interactive` passes and that an edited document still
   renders, if the project has a command for it.

8. **Report, then ask** about the deviations, one question each. Without an answer they stay open, and so do their
   notes.

9. **Apply the answers.**
   - Document changes: edit it now, in its dialect and style, as briefly as the rest. Record the reason in `design.md`.
     If specified behaviour is affected, suggest `openspec-update-change`.
   - Code changes: add a task to `tasks.md` in its checkbox format, stating how to verify it, and point to
     `openspec-apply-change`. Verify again afterwards.
   - Then remove the notes that are settled.

## Report

Verdict first, then only what needs attention. Do not list every claim that matched.

```markdown
## Architecture: <N deviations | incomplete | in sync>

Change: <name> · Document: <path> · Sections: <checked sections>

### Deviations
1. <what differs>
   Document: <file:line> · Code: <file:line>
   Consequence: ... · Recommendation: ...

### Corrected in the document
### Not implemented yet
### Not verifiable here
### Other findings
```

End with the notes removed and the result of step 7, one line. Leave out empty sections. "Other findings" is for
problems that are not about architecture, such as a completed task without the promised test or a requirement nothing
implements; one line each.

Any open deviation makes the verdict "N deviations". Without one, open tasks make it "incomplete". Say "in sync" only
when no deviation is open, no "Planned" note for this change is left, and every claim in scope was checked or is listed
as not verifiable here. Then the change can be archived as far as the architecture is concerned; with open deviations,
advise against it. Do not archive it yourself.
