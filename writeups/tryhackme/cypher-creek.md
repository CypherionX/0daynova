# Cypher Creek: lessons across application and host trust boundaries

**Platform:** TryHackMe | **Series:** Advent of Cyber 2026 side quest  
**Published:** December 25, 2026 | **Focus:** Web and Linux security  
**Format:** Defensive case study

## Executive summary

Cypher Creek begins with a simulated ransom portal and expands into a review of application trust, sensitive local files, account provisioning, and privileged maintenance. The notes record five flag milestones. My main takeaway is that weaknesses at several boundaries can compound: protecting the web front end is only one part of securing the service account and the host behind it.

This entry focuses on findings, evidence quality, and remediation. It omits flags, credentials, session material, and reproducible authentication-bypass instructions.

## Scope and evidence

The room authorizes a single target machine through the VPN. Its rules explicitly exclude reliance on external services, platform brute force, and password spraying. The objectives are file recovery, access to the host behind the portal, and identification of its operator.

The retained material includes scan output, application HTML, HTTP responses, and a later five-flag summary with walkthrough guidance. These support different levels of certainty. The vault response is directly visible in the transcript; the later account transitions are described by the summary rather than accompanied by complete identity captures. This distinction keeps the report's conclusions tied to its evidence.

## Discover the actual service

| Port | Supplied observation | Interpretation |
| --- | --- | --- |
| 22/tcp | OpenSSH 9.6p1 Ubuntu 3ubuntu13.5 | An SSH service is exposed; the banner alone does not establish a vulnerability. |
| 31337/tcp | HTTP response with Werkzeug/3.1.9 and Python/3.12.3 headers | A web application is reachable on an unusual port, despite the scanner's tentative `Elite?` label. |

The web page identifies itself as the Cypher Creek Ransom Portal and presents a browser game. The useful lesson is to interpret the response, rather than treating a port-number label as definitive service identification.

The later notes show an SSH rejection offering public-key authentication. That describes the methods offered for the observed connection; it does not establish a successful SSH login or the server's complete authentication policy.

## Review the trust boundaries

| Area | Weakness reported in the notes | Defensive response |
| --- | --- | --- |
| Application trust | Authentication material delivered to the browser | Keep server secrets on trusted infrastructure, rotate exposed material, and invalidate affected sessions. |
| Recovery functionality | Request data reaches a shell-backed operation | Prefer constrained APIs over shell command construction, validate expected input, and minimize service privileges. |
| Local application files | Operational notes disclose sensitive information | Remove secrets from source and comments, restrict access, and review affected credentials. |
| Account provisioning | Password generation is predictable | Use established credential-management mechanisms and cryptographically secure randomness for generated credentials. |
| Privileged maintenance | A higher-privilege runner trusts lower-privilege writable material | Enforce ownership and write restrictions across the boundary and tightly control privileged job inputs. |

These recommendations address separate weaknesses. A server-side validation fix does not repair unsafe process invocation, and strong credentials do not make a privileged maintenance job safe when its inputs remain writable by an untrusted account.

## State the result precisely

The supplied transcript includes an HTTP 200 response containing the vault page. This supports successful page access for the captured session. The summary then lists all five flags and describes progression through local accounts to root.

The retained evidence does not contain complete command-and-output records for every later transition. Accordingly, this case study records those stages as reported results. It does not claim independent verification of root identity, restoration of resident files, identification of the operator, or removal of persistence.

The distinction matters in a portfolio: a flag is a challenge milestone, while a professional finding needs an observation that supports its access and impact claims.

## What I learned

- Read protocol responses and application behavior instead of relying on scanner labels alone.
- Identify which component makes an authoritative access decision and where secrets are exposed.
- Review web processes, local file access, credential handling, and maintenance jobs as separate security boundaries.
- Match each reported account transition to identity and permissions evidence.
- Distinguish successful page access, host access, data recovery, and attribution rather than combining them into one claim.

## Evidence and remediation follow-through

A stronger retained record would include redacted recovery requests and responses, identity output at each claimed account level, relevant file ownership and permissions, and the privileged maintenance configuration. Recovery and cleanup outcomes should be recorded separately when observed.

For remediation validation, confirm that authoritative decisions stay server-side, exposed secrets and affected credentials are replaced, request data cannot become shell syntax, and lower-privilege accounts cannot alter privileged job inputs. Validate each control in the approved lab without assuming that correcting one weakness resolves the others.

## Attribution

Original defensive summary based on the supplied TryHackMe Cypher Creek side-quest story, transcript, and follow-up notes. Flag values, keys, session cookies, and temporary target addresses are excluded.
