# DLL side-loading: trust the evidence, not just the executable

**Published:** December 27, 2026 | **Focus:** Windows security and detection  
**Format:** Learning note developed during a side quest

## What I learned

I studied what Windows DLLs do, how legitimate programs can load an unexpected library, and why user-writable locations matter during investigation. The main lesson is that a trusted executable and a familiar directory name do not establish that every loaded module is safe.

These are concept notes, not a completed malware investigation. The supplied material contains no named lab artifact, image-load event, file hash, or verified compromise. The examples below describe how I would assess evidence rather than report activity I observed.

## What a DLL is

A Dynamic Link Library contains code or data that an application can load and use. Libraries support reusable functionality and modular applications. A DLL normally needs a process to load it; it is not equivalent to a standalone executable launched by double-clicking it.

When a DLL runs inside a process, its security context matters. A signed application can load unwanted code, but that code does not become separately signed or automatically receive administrator privileges. Assess the hosting process's actual user, token, and integrity level.

## What side-loading means

DLL side-loading involves a legitimate application loading an unintended library, allowing activity to occur inside that application's process. It overlaps with the broader family of DLL execution-flow hijacking techniques; terminology in reports is not always consistent.

MITRE currently groups this behavior under **T1574.001: Hijack Execution Flow — DLL**. The former **T1574.002: DLL Side-Loading** entry was revoked and incorporated into that broader technique. Use the current mapping while recognizing the older identifier in historical reports. See [MITRE's technique page](https://attack.mitre.org/techniques/T1574/001/) and [April 2025 updates](https://attack.mitre.org/resources/updates/updates-april-2025/).

Side-loading alone does not establish persistence. Continued execution after a restart would need evidence of a separate launch mechanism. It also does not imply process injection or privilege escalation without evidence supporting those conclusions.

## Correcting the search-order shortcut

“Windows always checks the application folder first” is too broad. Resolution depends on application packaging, loader options, manifests, and other system factors. Under common conditions, the application directory precedes system directories, but earlier resolution steps can apply.

The executable's directory and the process's current working directory are also different concepts. Avoid treating them as interchangeable in a finding. [Microsoft's loader reference](https://learn.microsoft.com/en-us/windows/win32/dlls/dynamic-link-library-search-order) describes the relevant variations.

Finding a DLL beside an executable is therefore a clue, not proof that the application requested or loaded it. The important artifact is the actual module-load relationship.

## Why AppData Local deserves context

`%LOCALAPPDATA%` normally resolves to the current user's local application-data directory. Users can typically write within their own profile, subject to the actual access-control settings. This does not grant them write access to every user's profile or every protected subdirectory.

Legitimate per-user applications use this location, so its presence alone should not trigger a malicious verdict. Compare the installation's provenance, expected paths, file ownership, publisher information, recent changes, and actual process behavior. A lookalike vendor directory or an unsigned DLL can justify investigation without proving compromise.

## A defender's evidence checklist

| Question | Evidence to seek | Conclusion to avoid |
| --- | --- | --- |
| Which process loaded the module? | Image-load telemetry, process identity, time, and host | Assuming that adjacent files interacted |
| Was this the expected library? | Module path, hash, package provenance, and known-good baseline | Treating an executable's signature as approval of every dependency |
| Could an untrusted account alter it? | File and directory permissions and ownership | Assuming every AppData path has identical access controls |
| What privileges were involved? | Process account, token context, and integrity level | Assuming that signed means elevated |
| Is there harmful follow-on behavior? | Correlated process, file, and network observations | Calling an unfamiliar module malicious solely because of its path |

Sysmon Event ID 7 records image loads when configured; it is disabled by default and can generate substantial volume. Correlate available module-load evidence with process creation and other relevant activity. A missing event is not proof that no library loaded. [Microsoft's Sysmon documentation](https://learn.microsoft.com/en-us/sysinternals/downloads/sysmon) explains the event and configuration considerations.

## Defensive controls

For application owners, use supported secure-loading mechanisms, trusted dependency locations, and appropriate directory permissions. A full path can help constrain one load, but dependency resolution still needs review. Test loading-policy changes for compatibility. [Microsoft's DLL security guidance](https://learn.microsoft.com/en-us/windows/win32/dlls/dynamic-link-library-security) provides implementation context.

For defenders, baseline expected module behavior, review writable application directories, and evaluate application-control policies that cover relevant executable and library activity. Retain behavior-based monitoring; allowlisting a signed executable alone is not a complete module-trust decision.

## How I would explain it in an interview

“A DLL is a library that a process loads. Side-loading is a way an otherwise legitimate application can load an unintended DLL. I would establish the process-to-module relationship, compare the module against the expected installation, check write permissions and process privileges, and correlate subsequent behavior. I would not call every AppData DLL malicious or assume the application became elevated.”

## What I would capture in the lab next

Retain a redacted process and image-load record, the resolved module path, relevant permissions, publisher verification, and a timestamped comparison with expected application behavior. Use those artifacts to distinguish a theoretical loading risk from a confirmed unexpected load and from proven malicious activity.

## Attribution

Original learning summary based on the supplied side-quest study notes, corrected against the linked Microsoft and MITRE references. No lab completion, malicious file identification, or successful exploitation is claimed.
