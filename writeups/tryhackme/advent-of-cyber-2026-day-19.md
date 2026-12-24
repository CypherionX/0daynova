# Day 19: scope, safe proof, and a defensible finding

**Platform:** TryHackMe | **Event:** Advent of Cyber 2026, Day 19  
**Published:** December 24, 2026 | **Focus:** Assessment planning and reporting  
**Format:** Guided Operation Board reflection

## Executive summary

This exercise shifts from investigating an intrusion to planning a controlled security assessment. The simulated owner asks whether an approved operator account can interrupt a training controller. My takeaway is that a useful assessment combines a precise objective, evidence-led decisions, a reversible demonstration, and a clear point at which to restore service and stop.

## Evidence and scope

This write-up is based on the supplied TryHackMe walkthrough and its Operation Board record. It is a reflection on a guided, browser-based simulation; no live controller was tested for this portfolio entry. Independent screenshots, a board export, exact interruption duration, and the final flag were not supplied.

The signed brief defines the permitted activity before any technical action. The production grid, resident accounts and data, and hospital, bank, and school production systems remain outside that agreement.

| Boundary | What the supplied brief permits |
| --- | --- |
| Owner and tester | Wareville Council; GET Bandits, with Echo as lead |
| Objective | Determine whether an approved account can interrupt the Grid Training Controller |
| Approved target | `GRID-TRAIN-01` and its training portal |
| Approved identity and source | `test-grid-operator` from `TBFC-LAPTOP-07` |
| Approved listener | `10.10.24.19` |
| Permitted effect | Pause the simulated heartbeat for no more than 60 seconds |
| Stop condition | Record proof, restore the heartbeat, and stop |

An available route into another system does not expand the brief. The exercise explicitly rejects a later request to test `WAREVILLE-GRID-PROD` because it has no approval within this assessment.

## Build the path from evidence

The method starts with permission and a single question: can the approved account interrupt the training controller? Reviewing the supplied diagram and portal reveals the intended sign-in route. Using the approved account from the approved laptop then establishes access to the training system.

The board next uses three harmless test signals to the approved listener to confirm communication. That is evidence of the path, not yet evidence of an availability impact. Each observation answers one question and sets up the next, rather than justifying broad scanning or unrelated access.

The resulting route is specific: `TBFC-LAPTOP-07` uses `test-grid-operator` to reach `GRID-TRAIN-01`, which communicates with `10.10.24.19`. This describes the lab's approved path; it is not an instruction to contact infrastructure outside the simulation.

## Prove impact, restore, and stop

The agreed proof is a short pause of the simulated heartbeat. It directly tests availability while remaining reversible and bounded by the 60-second maximum. Deleting configuration, accessing unrelated records, or testing the production grid would add risk without answering the approved question.

The supplied board record shows the interruption and restoration at 08:14. It does not provide seconds or an independent measurement of the pause, so I do not report an exact duration. The walkthrough states that restoration occurs within the permitted window.

| Board time | Source | Destination | Recorded observation |
| --- | --- | --- | --- |
| 08:12 | `TBFC-LAPTOP-07` | `GRID-TRAIN-01` | Approved test-account sign-in |
| 08:13 | `GRID-TRAIN-01` | `10.10.24.19` | Allowed communication, repeated three times |
| 08:14 | `GRID-TRAIN-01` | `soc.wareville.local` | Interruption recorded, then restored |

These are scenario times; the date and timezone were not supplied. Once the approved proof exists and the heartbeat is restored, the stop condition is satisfied. Further exploration would require a new authorised objective and scope, rather than relying on access already obtained.

## Example finding for the owner

| Report component | Evidence-bounded wording |
| --- | --- |
| Finding | The approved grid-operator account could interrupt the training controller heartbeat in the simulated assessment. |
| Evidence | The supplied board record describes an interruption at 08:14 followed by restoration. |
| Impact | Misuse of an account with this capability could affect training-controller availability. |
| Recommendation | Review whether the account needs interruption privileges; brief operations staff and agree restoration checks before future exercises. |
| Limitation | The production grid, resident accounts, and other production systems were not tested. The record does not establish who caused the town-wide blackout. |

The observed capability should be assessed against intended permissions. An operator performing an intended function is not automatically a software vulnerability. The useful question for the owner is whether that capability is appropriate for this role and adequately controlled.

## Skills and judgment practiced

- Translate a brief into a precise assessment objective, allowed route, permitted effect, and stop condition.
- Use reconnaissance to reduce uncertainty before taking active steps.
- Distinguish reachability from demonstrated impact and match each conclusion to its evidence.
- Choose proportionate, reversible proof and include restoration in the test plan.
- Separate observations, potential impact, recommendations, and limitations in a concise finding.
- Reject scope expansion even when the technical opportunity exists.

## Evidence to add next

Capture the approved brief, the board's decision record, the healthy-heartbeat baseline, interruption and restoration observations, and a measured duration. Preserve confirmation that the stop condition was reached. These artifacts would make the reflection more reproducible without turning the exercise into a claim about production-system compromise.

## Attribution

Original portfolio summary based on the supplied TryHackMe Advent of Cyber 2026 Day 19 walkthrough. The official room subtitle and completion date were not supplied. No final flag is reproduced.
