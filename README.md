# 0daynova

## Security Fieldnotes

A framework-free static site for documenting cybersecurity learning and sharing useful resources. It is an original design, not a copy of Check Point Research's site or content.

## Run locally

Open `index.html` in a browser. The site has no build step or package dependencies.

## Personalize it

- Replace the starter note titles, summaries, and links in `index.html` with your own TryHackMe write-ups.
- Update the bio and profile links in the About section and navigation.
- For each note, set `data-category` to `web`, `network`, or `fundamentals` to keep the filters working.
- Adjust the site name, description, and footer to match your portfolio.

## Publish with Cloudflare Pages

To publish automatically when you push to GitHub:

1. In Cloudflare, open **Workers & Pages** and create a Pages application using **Connect to Git**.
2. Authorize GitHub if prompted and select `CypherionX/0daynova`.
3. Choose `main` as the production branch.
4. Choose **None** for the framework preset, leave the build command blank, and set the output directory to `.`.
5. Save and deploy. Cloudflare will provide a `*.pages.dev` address, and later pushes to `main` will trigger deployments.

If your existing Pages project was created with **Direct Upload**, it cannot be converted to Git integration; create a new Pages project using **Connect to Git** instead. Menu labels may vary slightly in the Cloudflare dashboard.

## Daily security news

The News page is a static, search-indexable roundup generated daily from the RSS feeds of BleepingComputer, The Hacker News, and KrebsOnSecurity. It displays publisher headlines, dates, and links—not article excerpts or AI-generated stories.

The GitHub Actions workflow in `.github/workflows/update-news.yml` runs `scripts/update_news.py`, commits changed headlines to `main`, and lets the connected Cloudflare Pages project deploy the update. You can also run the workflow manually from the repository's **Actions** tab. If its commit step is denied, check **Settings → Actions → General → Workflow permissions** and allow read/write access to repository contents.

The generator uses only Python's standard library. If every feed is unavailable, it fails without replacing the current News page. Review feed availability and attribution if you change the configured sources.

## Courses and completion certificates

Open `courses.html` for four original courses: cryptography, network security, log analysis, and digital forensics. Each course has three lessons, a self-attested practical exercise, and five assessment questions. Learners must review every lesson, attest to both practice outcomes, and score at least 4/5 to earn that course's completion record.

`certificate-program.html` unlocks the final assessment after all four courses are complete. Learners review its three case sections, write and attest to an incident brief, and score at least 7/8 to earn the **0DayNova Cybersecurity Foundations** completion certificate.

Progress, best scores, and certificate names are stored under `0daynova.learning.v1` in localStorage. No server receives learner information. If storage is unavailable, the page warns the learner and supports printing during the current visit. Clearing site data or using another device loses the local records. A certificate's record link works only in the browser containing that record. There is no public verification service, identity verification, instructor marking, or proctoring. Certificates clearly state that they are independent completion records, not accredited professional certifications. Assessment keys are delivered to the browser; this is intentionally a self-paced learning program, not a secure examination system.

Learners use **Print / Save as PDF** to retain a certificate, or copy a completion summary for a portfolio. `certificate.html` displays an eligible saved record, with a helpful missing-record state. Resetting a course clears that course's local certificate and dependent capstone progress. Retries preserve the best score.

Curriculum lives in `content/courses.json`. Run `python scripts/build_courses.py` after editing it to rebuild the static course pages and `course-data.js`. Lessons remain readable without JavaScript; scoring and records require it. Increment the curriculum version when changed requirements should invalidate old browser progress. `course-state.js` contains completion and record rules, `courses.js` controls browser behavior, and `courses.css` includes responsive and certificate print styles.

Validation: `node --test tests/course-state.test.js` checks thresholds, prerequisites, persistence normalization, record issuance, and reset behavior. Browser checks also exercise the complete learning-to-certificate flow and blocked-storage behavior. Serve with `python -m http.server 8765 --bind 127.0.0.1` for consistent localStorage behavior during development.


## Exponential Index

Open `exponential-index.html` through a local HTTP server. The evidence-first research observatory uses versioned public datasets, transparent model comparisons, original SVG charts, an immutable prediction registry and explicit editorial review. See [implementation plan](exponential-index/IMPLEMENTATION.md) and [operations](exponential-index/OPERATIONS.md) for tested coverage, scheduling, backups and the optional unconfigured Cloudflare Access/D1 administration service.
