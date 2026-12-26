# Doctors Orders: from OSINT to medical-imaging security

**Platform:** TryHackMe | **Room:** SQ3: Doctors Orders  
**Series:** Advent of Cyber 2026, Sidequest 3 | **Published:** December 25, 2026  
**Focus:** OSINT, network enumeration, DICOM, and Linux security

## Executive summary

This case study follows an investigation into the fictional Cypher Creek Clinic. I reviewed information exposed across the town's websites, identified leads involving password reuse and social engineering, and investigated connectivity to a medical-imaging service. The accompanying walkthrough describes how unsafe metadata handling and a privileged backup job could extend the impact to the host.

The portfolio value is the reasoning between stages: distinguish a useful OSINT lead from attribution, a reachable TCP port from a successful DICOM association, and a reported exploitation outcome from retained execution evidence.

## Scope and evidence

This is an authorized TryHackMe lab involving fictional identities and medical infrastructure. The supplied notes combine personal investigation steps with findings attributed to an original walkthrough. Directly recorded results include TCP connectivity, the local operating-system check, and missing DICOM tooling. The notes do not include a complete association response, metadata-processing trace, or verified root identity.

Ubuntu 24.04.5 LTS was identified on the local analysis machine. That output does not establish the target host's operating system. Flag values, temporary target addresses, and credentials are omitted from this entry.

## 1. Establish the exposed services

| Port | Service identified in the notes | Investigation question |
| --- | --- | --- |
| 22/tcp | SSH | Is an administrative service exposed, and what access controls protect it? |
| 8080/tcp | HTTP portal | What information is available through the town's linked websites? |
| 11112/tcp | DICOM | Can the intended imaging client establish an approved protocol association? |

The portal provided the starting point for manual review. A successful TCP connection to port 11112 established reachability only; application-level negotiation still needed separate evidence.

## 2. Correlate the OSINT leads

I used the public community forum, activity feed, local newspaper, and library catalogue to connect fictional accounts and locations. A forum participant discussed password reuse, while other posts exposed personal interests and activity near the clinic. These were leads to investigate, not proof of account ownership or wrongdoing.

The walkthrough reports that a private-network account connected the handle to a named character and that private messages revealed pressure on clinic staff to maintain access. It also describes a photograph disclosing DICOM configuration. Those later observations are attributed to the walkthrough; no independent account-access or message export is attached here.

The defensive lesson is broader than any one clue: public personal information, reused credentials, and social engineering can expose operational details. Sensitive configuration should not travel through informal messages, and attribution should rely on corroborated evidence.

## 3. Check the analysis environment

Before attempting a protocol test, I checked which tools were available locally:

```bash
cat /etc/os-release
command -v echoscu
python3 -m pip show pynetdicom
```

The notes report Ubuntu 24.04.5 LTS, no located `echoscu` executable, and no installed `pynetdicom` package. An absent tool is a local setup issue, not evidence that the remote service rejected a connection.

DCMTK provides DICOM utilities such as `echoscu` and `storescu`. Installation was proposed in the notes, but a successful installation and subsequent protocol exchange were not recorded. A reproducible follow-up should record tool versions and the actual association result before reporting DICOM access as confirmed.

## 4. Separate protocol identifiers from trust

The configuration photograph reportedly included Calling and Called Application Entity titles. These identify participants in a DICOM association; their presence in configuration is not sufficient evidence of a secure authentication design.

Network reachability, an accepted association, and permission to perform a particular operation are different observations. Capture them separately. Restrict imaging access to trusted systems and use the deployment's supported authentication and transport protections. The [Orthanc security guide](https://orthanc.uclouvain.be/book/faq/security.html) recommends network controls, protected configuration, and a dedicated non-privileged service account.

## 5. Review the metadata-processing boundary

The walkthrough attributes initial host access to unsafe handling of a DICOM metadata value. The example field is **Institution Name**, tag `(0008,0080)`, as defined by the [DICOM data dictionary](https://dicom.nema.org/medical/dicom/current/output/chtml/part06/chapter_6.html).

A valid field identifier does not make its content trustworthy. Application code must keep incoming metadata separate from executable shell syntax. Prefer safe APIs, constrain expected values, and minimize the service account's permissions.

The reported initial execution context was the `orthanc` service account. This is not a claim that DICOM itself or every Orthanc deployment has this vulnerability: the described weakness is in the lab's metadata-processing workflow. A process trace and harmless validation result would be needed to document the precise implementation defect independently.

## 6. Review privileged backup inputs

The notes identify a backup script and a scheduled task reportedly running it as root every five minutes. The security question is whether lower-privilege writable filenames can influence how the backup utility interprets its arguments.

The required evidence is the scheduler's execution identity, the script's actual working directory and invocation, and the service account's write permissions. Without those conditions, identifying a wildcard alone does not demonstrate escalation.

Use controlled inputs, explicit file selection, appropriate argument handling, and restricted ownership for privileged jobs. Run backups with only the permissions they require. This entry records the risk described by the walkthrough; it does not claim a captured root session or successful cleanup.

## Findings and recommendations

| Finding area | Supported conclusion | Recommended control |
| --- | --- | --- |
| Public information | Community content exposes personal and relationship clues | Review sharing practices and separate public profiles from operational information |
| Account security | Password reuse is discussed in the scenario | Unique credentials, a password manager, and multifactor authentication |
| Imaging exposure | TCP reachability is recorded; protocol access needs further evidence | Segment the service and permit only approved clients |
| Metadata processing | Command injection is reported by the walkthrough | Keep metadata out of shell construction and minimize process privileges |
| Backup automation | Unsafe handling of writable inputs is reported | Restrict input ownership and validate privileged job argument handling |

## Skills demonstrated and next evidence

This investigation exercised manual source correlation, service interpretation, local tool troubleshooting, and separation of protocol layers. It also connected application input handling with the impact of service-account and backup permissions.

To strengthen the record, retain redacted OSINT source references, an association transcript, relevant metadata-processing evidence, the job configuration, and account identity checks. Document actual outcomes before promoting reported walkthrough results to independently demonstrated findings.

## Attribution

Original portfolio summary based on the supplied TryHackMe Advent of Cyber 2026, Sidequest 3: Doctors Orders notes. External references support protocol and defensive context; they do not independently confirm the lab's reported compromise.
