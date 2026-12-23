# Footprints in the Snow: investigating SSH login activity

**Platform:** TryHackMe | **Event:** Advent of Cyber 2026, Day 16  
**Learning date:** December 11, 2026 | **Published:** December 22, 2026  
**Focus:** SSH authentication, Linux logs, incident investigation

## Executive summary

I studied how SSH authentication events can reveal repeated password guessing and a subsequent successful login. The supplied lab answers identify one source address, three targeted usernames, and a successful password login to an existing account. This exercise connects command-line log filtering to incident triage and SSH hardening.

## Scope and evidence

The investigation concerns a simulated TryHackMe host and its rotated authentication log, `/var/log/auth.log.1`. Findings below come from my supplied room notes and answers marked correct by the platform. Raw investigation output and screenshots are not attached, so this write-up distinguishes the reported findings from the workflow used to validate them.

The room's introductory examples use different addresses and dates; those examples are not evidence for the final investigation. Temporary access credentials, machine addresses, and flags are omitted.

## Investigation workflow

These read-only commands illustrate how to review the lab evidence; they are not a transcript of recorded execution:

```bash
# Review the rotated authentication log.
less /var/log/auth.log.1

# Find failed password attempts, including attempts for invalid users.
grep -n 'Failed password' /var/log/auth.log.1

# Find successful password logins.
grep -n 'Accepted password' /var/log/auth.log.1

# Correlate events for the source identified in the lab answers.
grep -nF '192.168.130.54' /var/log/auth.log.1

# Check key-based successes as well as password-based successes.
grep -nE 'Accepted (password|publickey)' /var/log/auth.log.1
```

I would compare timestamps, source addresses, usernames, and authentication outcomes while retaining the surrounding log context. An invalid-user event indicates the attempted username was not recognized at that time; it should not be treated as a successful account login. If the rotated file is incomplete, current logs, other rotations, and the system journal may be needed.

## Reported findings

| Question | Finding from supplied lab answers |
| --- | --- |
| Was repeated password guessing identified? | Yes |
| Source address | `192.168.130.54` |
| Targeted usernames, alphabetically | `it-admin`, `it-backup`, `it-support` |
| Existing account identified by the exercise | `it-support` |
| Successful login time reported by the exercise | `2026-07-28 10:27:29` |

The event time belongs to the simulated incident, rather than the learning date. Its timezone was not supplied. A successful authentication record establishes when the server accepted a login; it does not establish the exact instant a password was discovered. The notes do not establish an attempt count, attack duration, privilege escalation, or post-login activity.

## What I learned

- A single failed login can be an ordinary mistake. Repeated failures clustered by source, account, and time merit investigation, especially when followed by success.
- Password guessing against SSH targets account credentials. It does not imply that SSH encryption was broken.
- Password and public key authentication leave different event messages. Searching only for `Accepted password` can miss key-based access.
- A source IP is an investigation lead, not proof of a person's identity. Shared infrastructure, proxies, and other context affect attribution.
- An accepted login is an entry point for further investigation. Session activity and other evidence are needed to assess impact.

## Defensive recommendations

1. Prefer managed SSH keys and protect private keys with appropriate access controls and passphrases. Verify a working alternative before disabling password authentication.
2. Restrict SSH exposure through network controls, approved source ranges, or a managed access gateway. Remove unused accounts and apply least privilege.
3. Use rate limiting or carefully configured temporary bans to reduce repeated guessing, with monitoring for lockouts and distributed attempts.
4. Alert on bursts of failures and successful authentication after repeated failures. Centralize logs, retain rotations, and synchronize clocks.
5. If unauthorized access is confirmed, preserve evidence, contain affected access, rotate exposed credentials, and review session activity and persistence before declaring recovery complete.

## Next evidence to capture

Add redacted log excerpts with line references, failure counts over a stated time window, the relevant accepted-login event, and supporting account evidence. Record the log timezone and review subsequent session activity before making impact claims.

## Attribution

Based on TryHackMe's **Advent of Cyber 2026 — Day 16: Footprints in the Snow** and the room material and accepted answers supplied for this portfolio. This write-up is an original summary, not a reproduction of the room text.
