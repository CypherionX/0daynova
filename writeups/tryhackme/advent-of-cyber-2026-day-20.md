# Day 20: mapping an exposed control channel

**Platform:** TryHackMe | **Event:** Advent of Cyber 2026, Day 20  
**Published:** December 24, 2026 | **Focus:** Network reconnaissance  
**Format:** Guided lab walkthrough reflection

## Executive summary

This walkthrough uses Nmap, web-page inspection, and banner grabbing to map a simulated server's exposed services. The route progresses from a default TCP scan to full-port coverage, service identification, a targeted UDP probe, and a port-knock sequence that makes a gated TCP service reachable. My main takeaway is that each result should guide the next scoped question, while port labels and scan states need careful interpretation.

## Scope and evidence

This entry summarizes the supplied TryHackMe walkthrough and its example outputs. Independent scan files, packet captures, and final answer values were not supplied. The room's dated terminal output belongs to the scenario, rather than establishing when I ran an exercise. Commands below illustrate the authorized lab workflow using `LAB_IP` as a placeholder; they were not executed against the target while preparing this page.

The exercise ends at identifying the gated service and receiving its proof-of-access banner. It does not demonstrate control of a real grid, restoration of electricity, privilege escalation, or the identity of an operator.

## Start broad, then ask specific questions

```bash
# Replace LAB_IP with the assigned TryHackMe target.
nmap LAB_IP
nmap -p- LAB_IP
nmap -sV -p 8080 LAB_IP
nc LAB_IP 3000
```

The default scan checks the 1,000 most common TCP ports. The supplied output reports four open ports: 22, 80, 3000, and 8080. Expanding to `-p-` checks TCP ports 1 through 65535 and adds a filtered result on port 1225.

The distinction matters: filtered means probes cannot establish whether the port is open or closed, commonly because filtering prevents useful responses. It does not independently prove that a listening service exists behind the filter. Likewise, a service label based on a port number is a starting hypothesis rather than confirmed application identity.

## Combine web clues with service evidence

The walkthrough's dashboard on port 80 contains a reference to UDP 40311. That clue narrows the next scan rather than justifying unrelated probing.

On TCP 8080, version detection reports `GridManager/1.6.1`. On TCP 3000, a direct Netcat connection returns a `Techo-Relay v3.1` greeting, refining the default scan's `ppp` label. Banners and fingerprints are evidence about what a service reports, not guarantees about its implementation or patch status. The version string alone does not establish a vulnerability or a verified CVE match.

## Check the UDP lead

```bash
# The walkthrough combines UDP scanning, version probes, and default scripts.
sudo nmap -sU -sV -sC -p 40311 LAB_IP
```

This reproduces the components of the room's compact `-sUVC` option spelling. Default scripts and version probes add active interactions, so their use belongs within the authorized lab scope.

UDP has no TCP-style connection handshake. A silent response can leave a port classified as `open|filtered`, and timeouts or rate limiting can make scans slow. Here the supplied output reports `40311/udp` as open and includes a relay response. The walkthrough identifies that response as the source of the ordered knock sequence and target-port clue; its displayed excerpt does not include every line of that response.

## Verify the gated-port transition

The walkthrough gives the sequence as **24, 12, 2026**, in that order. Its lab firewall temporarily permits access to TCP 1225 after recognizing the sequence from the tester's source address. Sequence, timing, and source identity affect the result; a knock sequence is not a substitute for service authentication.

After the approved sequence, verify the specific port and inspect the greeting:

```bash
nmap -p 1225 LAB_IP
nc LAB_IP 1225
```

The walkthrough describes an open-port result and a relay-unlocked banner. A convincing record would retain the before-and-after scan states, source address, times, and banner. A connection to the service establishes reachability and the reported response; it does not establish wider system access.

## Findings described by the walkthrough

| Evidence point | Reported result |
| --- | --- |
| Initial open TCP ports | 22, 80, 3000, 8080: four ports |
| Full TCP scan's additional lead | 1225/tcp reported filtered before the knock |
| Port 8080 service fingerprint | `GridManager/1.6.1` |
| Port 3000 greeting | `Techo-Relay v3.1` |
| Dashboard's UDP lead | 40311/udp |
| Knock sequence described in the text | 24, 12, 2026 |
| Gated service after the sequence | 1225/tcp, with an unlocked-relay greeting |

The supplied output uses slightly different formatting for the port 8080 fingerprint; the product and version agree. Flags and credential material are omitted from this portfolio summary.

## Defensive relevance

- Inventory both TCP and UDP services, including services on uncommon ports. A default TCP scan is not complete exposure coverage.
- Review web-page source and service greetings for operational clues or credential leakage. Reduce unnecessary disclosures, while recognizing that banner removal alone is not access control.
- Restrict management interfaces and require appropriate authentication even when a port is gated by firewall rules or knocking.
- Validate reported versions against deployment records and vendor guidance before making patch or vulnerability claims.
- Retain probe context and firewall configuration when interpreting filtered states or changes in reachability.

## Evidence to capture next

Record scan commands, Nmap version, target assignment, source address, UTC timestamps, and normal or XML output. Save the relevant dashboard excerpt, UDP response, and redacted banners. A packet capture and firewall events would help explain the knock sequence and port-state transition without guessing from scanner output alone.

## References

- Supplied TryHackMe Advent of Cyber 2026 Day 20 story and port-scanning walkthrough.
- [Nmap: port states](https://nmap.org/book/man-port-scanning-basics.html).
- [Nmap: port specification](https://nmap.org/book/man-port-specification.html).
- [Nmap: service and version detection](https://nmap.org/book/man-version-detection.html).
