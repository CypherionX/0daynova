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
