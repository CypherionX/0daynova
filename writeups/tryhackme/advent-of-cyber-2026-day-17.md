# Day 17: recovering clues from a damaged image

**Platform:** TryHackMe | **Event:** Advent of Cyber 2026, Day 17  
**Published:** December 23, 2026 | **Focus:** Digital forensics

## Executive summary

This lab follows the recovery of `grid_dump`, a damaged file associated with a simulated power-grid incident. I studied a forensic workflow that combines file-signature inspection, header repair, EXIF metadata review, and identification of an embedded archive. The supplied accepted answers identify the image format, operation name, archive type, and information recovered from a note.

## Evidence and scope

This write-up summarizes supplied room notes and answers marked correct by TryHackMe. The original file, tool output, and screenshots were not supplied, so the commands below illustrate the workflow rather than a recorded execution transcript. The photo's original timestamp and city were not included in the pasted answers and remain undocumented here.

## Preserve before repairing

Work on a copy and retain the original unchanged. Record an integrity hash for the original and the working copy before editing, then record the modified copy's hash and the exact offsets and bytes changed. A repair creates a derived artifact; it should remain distinguishable from the original evidence.

```bash
cp -p grid_dump grid_dump.working
sha256sum grid_dump grid_dump.working
file grid_dump.working
xxd -l 32 grid_dump.working
```

The supplied answer reports that `file` initially classified the artifact as `data`. That is an unrecognized type, rather than proof by itself of deliberate tampering. File extensions are labels; signature bytes and internal structure provide stronger identification clues. A partial signature is a lead to validate against the rest of the file.

## Identify and repair the header

The accepted answers identify the evidence as a JPEG image and the restored leading bytes as `FF D8 FF`. In the lab, readable internal markers provided clues after the leading signature had been wiped.

```bash
hexedit grid_dump.working
# Make only the justified header changes in the working copy.
file grid_dump.working
xxd -l 32 grid_dump.working
sha256sum grid_dump.working
```

After repair, check both format recognition and whether the image decodes successfully in the lab viewer. Recognition alone does not establish that every part of the file is intact. The operation name reported from the image was `OPERATION-BLACKOUT`.

## Review metadata with context

```bash
exiftool grid_dump.working
exiftool -DateTimeOriginal -GPSPosition grid_dump.working
exiftool -c "%.6f" -GPSPosition grid_dump.working
```

The workflow uses EXIF fields to look for capture time and geographic clues. For map input, write decimal coordinates as latitude followed by longitude, using negative values for South or West. Neither the coordinates nor a city answer was present in the supplied notes, so no location is claimed here.

Metadata can be absent, edited, or copied. A capture timestamp may lack a timezone, and coordinates do not establish who operated the device. Corroborate both with independent evidence before making attribution or timeline claims. EXIF is common in photographs, but it is not present in every image.

## Inspect for embedded data

```bash
strings grid_dump.working | less
binwalk grid_dump.working
unzip -l grid_dump.working
```

Readable strings can suggest a filename or clue. A filename alone does not prove that a separate file is embedded. Signature scanning provides another lead, which should be confirmed by parsing the candidate structure and reviewing its contents. Some signatures, such as TIFF structures used by EXIF, may be legitimate parts of the image.

The accepted answers identify an embedded ZIP archive and a password clue in the file. The workflow uses the already recovered password to open the lab archive; password guessing is not part of this write-up. Extract into a separate analysis directory, preserve the image, and inspect recovered text without executing unknown content. When a password is required, use an interactive prompt rather than placing it in command history.

```bash
mkdir -p extracted-day17
unzip grid_dump.working -d extracted-day17
```

An extra-bytes warning can occur when image data precedes an appended ZIP archive. That warning alone does not validate the recovered material. Check the extraction result and document the recovered files.

## Reported findings

| Evidence point | Finding from supplied accepted answers |
| --- | --- |
| Initial file classification | `data` |
| Recovered format | JPEG |
| Restored leading bytes | `FF D8 FF` |
| Operation name in the image | `OPERATION-BLACKOUT` |
| Embedded archive type | ZIP |
| Control-server address reported in the recovered note | `10.10.13.37` |
| Mechanism the note says must be disabled | `grid lockout` |
| Original capture time and mapped city | Not supplied |

The private IP address and lockout reference are findings from the simulated scenario. They are not independently verified infrastructure or instructions to modify a real power system. The archive password is omitted from this public summary.

## What I learned

- Separate a file's label, signature, internal structure, and ability to decode when assessing its type and condition.
- Preserve originals and document repairs so another analyst can distinguish evidence from derived artifacts.
- Treat metadata and readable strings as leads that need context and corroboration.
- Recognize that an image can carry additional data beyond what a viewer displays.
- Explain the difference between a confirmed lab answer and a finding supported by attached forensic output.

## Next evidence to capture

Add before-and-after header views, recorded byte offsets, artifact hashes, a redacted EXIF report with timezone limitations, the archive offset and listing, and a redacted recovered note. Record extraction results and tool versions so the workflow can be repeated.

## Attribution

Original portfolio summary based on the supplied TryHackMe Advent of Cyber 2026 Day 17 material and accepted answers. No official room subtitle, difficulty rating, or completion date was supplied; none is inferred here.
