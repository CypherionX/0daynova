// Optional browser QA: install Playwright separately and set PLAYWRIGHT_MODULE if needed.
const assert = require("node:assert/strict");
const path = require("node:path");
const os = require("node:os");
const fs = require("node:fs");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const catalog = require("../content/courses.json");
const base = process.env.COURSE_TEST_URL || "http://127.0.0.1:8765/";
const artifacts = path.join(os.tmpdir(), "0daynova-course-artifacts");
fs.mkdirSync(artifacts, { recursive: true });

(async () => {
  const browser = await chromium.launch({ channel: "msedge", headless: true });
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await context.newPage(), errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  async function grade(unit, wrong = 0) {
    for (let i = 0; i < unit.questions.length; i++) {
      const answer = i < wrong ? (unit.questions[i].answer + 1) % unit.questions[i].options.length : unit.questions[i].answer;
      await page.locator(`input[name=q${i}][value="${answer}"]`).check();
    }
    await page.locator(".course-quiz button[type=submit]").click();
  }
  async function review() {
    for (const input of await page.locator("input[data-progress]").all()) await input.check();
  }
  async function noOverflow() {
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
  }
  try {
    await page.goto(base + "courses.html");
    assert.equal(await page.locator("[data-course-card]").count(), 4); await noOverflow();
    await page.screenshot({ path: path.join(artifacts, "catalog-desktop.png"), fullPage: true });
    await page.setViewportSize({ width: 390, height: 844 }); await noOverflow();
    await page.locator(".menu-toggle").click();
    assert.equal(await page.locator("#primary-nav").isVisible(), true);
    await page.locator(".menu-toggle").click();
    await page.screenshot({ path: path.join(artifacts, "catalog-mobile.png"), fullPage: true });
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.goto(base + catalog.program.file);
    assert.equal(await page.locator(".course-quiz button[type=submit]").isDisabled(), true);
    await page.goto(base + catalog.courses[0].file);
    await grade(catalog.courses[0]);
    assert.equal(await page.locator("#certificate-access").isVisible(), false);
    await page.reload(); assert.match(await page.locator("#course-status").innerText(), /100%/);
    await review(); assert.equal(await page.locator("#certificate-access").isVisible(), true);
    const name = '<img src=x onerror="alert(1)">';
    await page.locator("#learner-name").fill(name); await page.locator("#certificate-form button").click();
    assert.equal(await page.locator(".certificate-name").innerText(), name);
    assert.equal(await page.locator("#credential-preview img").count(), 0);
    await grade(catalog.courses[0], 5); assert.match(await page.locator("#course-status").innerText(), /100%/);
    await page.locator("#learner-name").fill("Nova Test Learner"); await page.locator("#certificate-form button").click();
    const coursePdf = await page.pdf({ path: path.join(artifacts, "course-certificate.pdf"), preferCSSPageSize: true, printBackground: true });
    assert.equal((coursePdf.toString("latin1").match(/\/Type\s*\/Page\b/g) || []).length, 1);
    for (const course of catalog.courses.slice(1)) {
      await page.goto(base + course.file); await review();
      assert.equal(await page.locator("#certificate-access").isVisible(), false);
      await grade(course); assert.equal(await page.locator("#certificate-access").isVisible(), true);
    }
    await page.goto(base + "courses.html"); assert.equal(await page.locator("#program-count").innerText(), "4 / 4");
    await page.goto(base + catalog.program.file);
    assert.equal(await page.locator(".course-quiz button[type=submit]").isDisabled(), false);
    await review(); await grade(catalog.program, 2);
    assert.equal(await page.locator("#certificate-access").isVisible(), false);
    await grade(catalog.program, 1);
    assert.equal(await page.locator("#certificate-access").isVisible(), true);
    await page.locator("#learner-name").fill("Nova Test Learner"); await page.locator("#certificate-form button").click();
    const href = await page.locator(".certificate-actions a").getAttribute("href");
    await page.goto(base + href);
    assert.equal(await page.locator(".certificate-name").innerText(), "Nova Test Learner");
    assert.match(await page.locator(".certificate-heading").innerText(), /Cybersecurity Foundations/);
    await page.screenshot({ path: path.join(artifacts, "program-certificate.png"), fullPage: true });
    const pdf = await page.pdf({ path: path.join(artifacts, "program-certificate.pdf"), preferCSSPageSize: true, printBackground: true });
    assert.ok(pdf.length > 10000);
    assert.equal((pdf.toString("latin1").match(/\/Type\s*\/Page\b/g) || []).length, 1);
    await page.setViewportSize({ width: 390, height: 844 }); await noOverflow();
    await page.goto(base + catalog.courses[1].file); await noOverflow();
    await page.screenshot({ path: path.join(artifacts, "course-mobile.png"), fullPage: true });
    const other = await browser.newContext(); const otherPage = await other.newPage();
    await otherPage.goto(base + href); assert.match(await otherPage.locator("#certificate-page-message").innerText(), /No matching/); await other.close();
    await page.goto(base + catalog.courses[0].file); page.once("dialog", (d) => d.accept()); await page.locator("#reset-course").click();
    await page.goto(base + href); assert.match(await page.locator("#certificate-page-message").innerText(), /No matching/);
    await page.evaluate(() => localStorage.setItem("0daynova.learning.v1", "invalid-json"));
    await page.goto(base + "courses.html"); assert.equal(await page.locator("#storage-notice").isVisible(), true);
    const blocked = await browser.newContext();
    await blocked.addInitScript(() => Object.defineProperty(window, "localStorage", { get() { throw new Error("Blocked for test"); } }));
    const blockedPage = await blocked.newPage(); await blockedPage.goto(base + catalog.courses[0].file);
    assert.equal(await blockedPage.locator("#storage-notice").isVisible(), true);
    for (const input of await blockedPage.locator("input[data-progress]").all()) await input.check();
    for (let i = 0; i < catalog.courses[0].questions.length; i++) await blockedPage.locator(`input[name=q${i}][value="${catalog.courses[0].questions[i].answer}"]`).check();
    await blockedPage.locator(".course-quiz button[type=submit]").click();
    await blockedPage.locator("#learner-name").fill("Private Session Learner"); await blockedPage.locator("#certificate-form button").click();
    assert.equal(await blockedPage.locator(".certificate-name").innerText(), "Private Session Learner"); await blocked.close();
    assert.deepEqual(errors, []);
    console.log("Browser QA passed: desktop/mobile, persistence, prerequisites, pass boundaries, retries, name escaping, printing, reset, missing records, corrupt and blocked storage.");
    console.log("Artifacts: " + artifacts);
  } finally { await browser.close(); }
})().catch((error) => { console.error(error); process.exitCode = 1; });
