# Day 18: tracing a living-off-the-land intrusion

**Platform:** TryHackMe | **Event:** Advent of Cyber 2026, Day 18  
**Published:** December 24, 2026 | **Focus:** Windows detection and Sysmon analysis  
**Format:** Guided walkthrough reflection

## Executive summary

The walkthrough investigates unusual outbound traffic from `WAREVILLE-DSKTP-007`, a simulated workstation used by a control-room technician. The described intrusion progresses from a fake verification page to PowerShell execution, a download using a trusted Windows utility, and scheduled-task persistence. My focus is reconstructing that sequence from process, network, and file-creation evidence rather than judging a process by its name or signature alone.

## Scope and evidence

This entry summarizes the supplied guided lab material. Raw EVTX files, event exports, decoded input, and answer values were not supplied. The findings below are attributed to the walkthrough, rather than presented as independently reproduced results. The story reports no preceding antivirus alerts; that absence does not establish that the activity was undetectable.

## Reconstructed sequence

| Stage | Behavior described by the walkthrough | Evidence to correlate |
| --- | --- | --- |
| Entry | A phishing page presents a fake CAPTCHA and instructs the user to paste a command into Windows Run | Reconstructed page, clipboard behavior, and subsequent process creation |
| Execution | `explorer.exe` launches `powershell.exe` with an encoded command | `task3-logs.evtx`: Sysmon Event ID 1, including parent image, command line, user, and process identity |
| Outbound activity | PowerShell contacts a URL ending in `update.ps1` | `task3-logs.evtx`: Sysmon Event ID 3 correlated with the PowerShell process |
| Download | `certutil.exe` is used to retrieve the next stage, described as `stage2.exe` in `C:\Windows\` | `task4-logs.evtx`: Event IDs 1, 3, and 11 |
| Persistence | A scheduled task with an update-like name is configured to launch the staged file at logon | `task5-logs.evtx`: Event ID 1, followed by task-registration evidence where available |

This is a relative sequence, not a timestamped forensic timeline. Event times and the exact scheduled-task name and principal were not included in the supplied text.

## ClickFix: user-driven execution

The fake verification page copies a command to the clipboard and persuades the user to run it. That connects social engineering to execution through a legitimate interface. The process relationship `explorer.exe` to `powershell.exe` can also occur during ordinary work, so it needs context from arguments, user activity, and subsequent events.

The story states that the technician uses an Administrator account for daily work. That increases concern about potential impact, but account membership alone does not prove that every child process ran with an elevated token. Integrity level and user fields should be checked before making privilege claims.

## Decode for inspection, without execution

The lab describes a Base64-encoded PowerShell command. Its CyberChef workflow is **From Base64**, followed by **Decode Text** using **UTF-16LE (1200)**. The goal is to inspect the resulting text, without running it. Encoding is reversible representation, not encryption.

The supplied decoded example fetches script text and passes it to `Invoke-Expression` (`IEX`). The destination is retained only as a defanged indicator: `hxxp://179[.]197[.]236[.]7/update.ps1`. This is a walkthrough indicator, not independently verified live infrastructure.

`-EncodedCommand` is a review signal, not proof of malicious intent. Similarly, hidden-window options affect visibility, while `-NoProfile` suppresses profile loading; it does not itself hide the window. Meaning comes from the full command line and surrounding activity.

## Correlate the Sysmon events

Sysmon Event ID 1 records process creation, Event ID 3 records network connections when configured, and Event ID 11 records file creation or overwrite. Correlate the host, event timestamps, image, user, and ProcessGuid. Process IDs can be reused, so matching a PID alone is weaker evidence.

For the described download, compare the `certutil.exe` command line with its network event and file-creation event. Check that the file event names the intended output and is tied to the relevant process. A network event alone does not prove that the complete response was received or that downloaded code executed. A file-creation event alone does not prove the file's contents or maliciousness.

The initial script stage is described as running in memory, but the next stage is explicitly written to disk. Calling the whole chain fileless would obscure a useful evidence source. Modern endpoint products can inspect behavior and script activity as well as file signatures; a trusted signature does not make an execution benign.

## Validate persistence separately

The walkthrough describes a logon-triggered scheduled task. A process-creation event can reveal an attempt to register it, but successful registration and later execution need corroboration. Review task definitions, Task Scheduler operational events, and Security events where auditing is enabled, then look for execution of the configured action.

The exact native utility, task name, trigger arguments, and execution principal should be copied from the actual evidence before being reported as findings. The pasted questions are marked correct but contain no answer values for the utility or principal, so this entry does not supply them.

## Detection and response takeaways

- Investigate command lines, ancestry, destinations, and user context together. Signed binaries are part of the evidence, not a reason to close an alert.
- Correlate encoded PowerShell, unusual outbound traffic, file creation, and new scheduled tasks. Each signal can be legitimate; the combination and sequence determine investigative priority.
- Reduce routine use of administrative accounts and teach users that verification pages should not require pasting commands into Windows Run.
- Preserve endpoint and task evidence before containment changes. If compromise is confirmed, isolate affected access, review the task and staged file, and scope related activity across the fleet.
- Verify recovery against observed behavior and persistence artifacts rather than relying on an empty antivirus alert list.

## Next evidence to capture

Add redacted Event IDs 1, 3, and 11 with UTC times, record identifiers, ProcessGuids, integrity levels, destination fields, and target filenames. Include the task definition and registration result, plus evidence of whether its action actually ran. Record log configuration and gaps so missing events are not mistaken for absent behavior.

## References

- Supplied TryHackMe Advent of Cyber 2026 Day 18 walkthrough.
- [Microsoft Sysmon documentation](https://learn.microsoft.com/en-us/sysinternals/downloads/sysmon).
- [Windows PowerShell command-line parameters](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_powershell_exe?view=powershell-5.1).
- [0DayNova Resources: LOLBAS, GTFOBins, and CyberChef](../../resources.html).
