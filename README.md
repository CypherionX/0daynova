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

For the simplest dashboard workflow, upload the site as a **Direct Upload** project:

1. Put `index.html`, `styles.css`, and `script.js` in one folder.
2. Sign in to Cloudflare and open **Workers & Pages**.
3. Choose **Create application** → **Pages** → **Upload assets** (labels may change).
4. Give the project a name, then upload the folder or a ZIP containing those files.
5. Deploy. Cloudflare will provide a `*.pages.dev` address.

Direct Upload projects cannot later be converted to Git integration. If you want each GitHub push to publish automatically, create a Pages project with **Connect to Git** instead and select the repository. This static site needs no build command; set the build output directory to the project root (often `.`).
