(function () {
  "use strict";
  const catalog = window.NOVA_COURSES, model = window.NovaLearning;
  if (!catalog || !model) return;
  const key = "0daynova.learning.v1";
  let storage = null, state = model.fresh();
  function warn(text) {
    const notice = document.querySelector("#storage-notice");
    if (notice) { notice.textContent = text; notice.hidden = false; }
  }
  try {
    storage = window.localStorage;
    const saved = storage.getItem(key);
    if (saved) {
      const parsed = JSON.parse(saved); state = model.restore(parsed);
      if (parsed.version !== catalog.version) warn("The curriculum changed. Start fresh with this version's completion requirements.");
    }
  } catch { warn("Saved progress could not be loaded. You can still learn and print a certificate during this visit; saving may be unavailable."); }
  function save() {
    try {
      if (!storage) throw new Error("Storage unavailable");
      storage.setItem(key, JSON.stringify(state));
    } catch { warn("This browser could not save progress. Keep this page open and print any earned certificate now; it may not be available after leaving."); }
  }
  function el(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }
  function link(text, href, className = "text-link") { const a = el("a", text, className); a.href = href; return a; }
  function date(value) { return new Intl.DateTimeFormat(undefined, { year: "numeric", month: "long", day: "numeric", timeZone: "UTC" }).format(new Date(value)); }
  function recordId() {
    if (window.crypto && typeof window.crypto.randomUUID === "function") return `0N-${window.crypto.randomUUID().toUpperCase()}`;
    // A display identifier, not a security token or verification signature.
    return `0N-${Date.now().toString(36).toUpperCase()}-${Math.random().toString(36).slice(2, 12).toUpperCase()}`;
  }
  function renderCertificate(c) {
    const preview = document.querySelector("#credential-preview"); if (!preview) return;
    preview.replaceChildren(); preview.hidden = false; document.body.classList.add("has-credential");
    const unit = model.find(c.unitId), program = unit.id === catalog.program.id;
    const actions = el("div", undefined, "certificate-actions");
    const print = el("button", "Print / Save as PDF", "button button-dark"); print.type = "button"; print.addEventListener("click", () => window.print());
    const copy = el("button", "Copy completion summary", "button button-outline"); copy.type = "button";
    const copyStatus = el("p"); copyStatus.setAttribute("role", "status");
    copy.addEventListener("click", async () => {
      const summary = `${c.name} completed ${unit.title} with 0DayNova. Self-paced, unproctored completion record. Issued ${date(c.issuedAt)} (UTC). Record ${c.recordId}. No public verification registry.`;
      try { await navigator.clipboard.writeText(summary); copyStatus.textContent = "Summary copied. Attach your saved PDF if you want to share the certificate."; }
      catch { copyStatus.textContent = summary; }
    });
    actions.append(print, copy, link("View certificate record", `certificate.html?record=${encodeURIComponent(c.recordId)}`), copyStatus);
    const card = el("article", undefined, "completion-certificate"), masthead = el("div", undefined, "certificate-masthead");
    masthead.append(el("span", "0N", "certificate-mark"), el("span", "0DayNova / Learning", "mono"));
    card.append(masthead, el("p", "CERTIFICATE OF COMPLETION", "certificate-kicker"), el("h2", program ? "Cybersecurity Foundations" : "Learning, completed.", "certificate-heading"));
    card.append(el("p", "Presented to", "certificate-presented"), el("p", c.name, "certificate-name"));
    card.append(el("p", `For completing ${program ? "the four-course program and incident capstone" : unit.title}, including lesson review, self-attested practice, and an assessment meeting the 80% pass requirement.`, "certificate-description"));
    const facts = el("dl", undefined, "certificate-facts");
    [["Issued (UTC)", date(c.issuedAt)], [program ? "Capstone score" : "Best assessment score", `${model.status(state, unit.id).score}%`], ["Curriculum version", String(c.version)], ["Record ID", c.recordId]].forEach(([label, value]) => {
      const group = el("div"); group.append(el("dt", label), el("dd", value)); facts.append(group);
    });
    card.append(facts);
    if (program) card.append(el("p", catalog.courses.map((course) => course.title).join(" · "), "certificate-curriculum"));
    card.append(el("p", "Issued by 0DayNova · Self-paced and unproctored · Learner name self-reported · No public verification", "certificate-disclosure"));
    card.append(el("p", "Independent completion record; not an accredited or proctored professional certification.", "certificate-disclosure"));
    preview.append(actions, card);
  }
  function renderCatalog() {
    document.querySelectorAll("[data-course-card]").forEach((card) => {
      const status = model.status(state, card.dataset.courseCard), begun = status.lessons || status.attempts;
      card.querySelector("[data-course-status]").textContent = status.complete ? `Completed · Best score ${status.score}%` : begun ? `${status.lessons}/${status.lessonTotal} lessons reviewed · Best score ${status.attempts ? status.score + "%" : "not attempted"}` : "Not started";
      card.querySelector("a.button").textContent = status.complete ? "Review course →" : begun ? "Continue course →" : "Start course →";
      card.classList.toggle("is-complete", status.complete);
    });
    const count = document.querySelector("#program-count"); if (count) count.textContent = `${catalog.courses.filter((c) => model.eligible(state, c.id)).length} / ${catalog.courses.length}`;
    const records = document.querySelector("#saved-certificates");
    if (records) {
      records.replaceChildren(); const credentials = Object.values(state.credentials).filter((c) => model.eligible(state, c.unitId));
      if (!credentials.length) records.append(el("p", "No completion certificates saved here yet."));
      credentials.forEach((c) => { const row = el("p"); row.append(link(`${model.find(c.unitId).title} — ${date(c.issuedAt)}`, `certificate.html?record=${encodeURIComponent(c.recordId)}`)); records.append(row); });
    }
  }
  const id = document.body.dataset.unit, unit = model.find(id);
  function refreshUnit() {
    if (!unit) return;
    const status = model.status(state, id), progress = model.record(state, id), available = model.prerequisites(state, id);
    document.querySelectorAll("[data-progress]").forEach((input) => {
      input.checked = progress[input.dataset.progress][Number(input.dataset.index)] === true; input.disabled = status.complete;
    });
    document.querySelector("#course-progress").value = status.lessons;
    document.querySelector("#course-status").textContent = status.complete ? `Complete. Best score ${status.score}%. Your certificate is available below.` : `${status.lessons}/${status.lessonTotal} sections reviewed. Practice ${status.practiced ? "complete" : "remaining"}. Best assessment: ${status.attempts ? status.score + "%" : "not attempted"}.`;
    const prerequisites = document.querySelector("#prerequisite-list");
    if (prerequisites) {
      prerequisites.replaceChildren(); catalog.courses.forEach((c) => { const li = el("li"); li.append(link(`${model.eligible(state, c.id) ? "Complete" : "Remaining"}: ${c.title}`, c.file)); prerequisites.append(li); });
      document.querySelector("#prerequisite-status").textContent = available ? "All four courses are complete. Your capstone assessment is unlocked." : "Read the case now. Complete the four courses to unlock assessment submission.";
    }
    document.querySelectorAll(".course-quiz fieldset, .course-quiz button[type=submit]").forEach((control) => { control.disabled = !available; });
    document.querySelector("#certificate-access").hidden = !status.complete;
    const credential = state.credentials[id];
    if (credential && status.complete) {
      const name = document.querySelector("#learner-name"); if (!name.value) name.value = credential.name;
      renderCertificate(credential);
    } else {
      const preview = document.querySelector("#credential-preview"); preview.hidden = true; preview.replaceChildren(); document.body.classList.remove("has-credential");
    }
  }
  if (unit) {
    document.querySelectorAll("[data-progress]").forEach((input) => input.addEventListener("change", () => {
      model.setChecklist(state, id, input.dataset.progress, Number(input.dataset.index), input.checked); save(); refreshUnit();
    }));
    const quiz = document.querySelector(".course-quiz"), result = document.querySelector("#quiz-result");
    quiz.addEventListener("submit", (event) => {
      event.preventDefault(); result.replaceChildren();
      try {
        const form = new FormData(quiz), answers = unit.questions.map((_, i) => form.has(`q${i}`) ? Number(form.get(`q${i}`)) : null);
        const grade = model.assess(state, id, answers); save(); refreshUnit();
        result.append(el("h3", `${grade.count} of ${grade.total} correct (${grade.score}%). ${grade.passed ? "Assessment passed." : "Review and retry."}`));
        if (grade.passed && !model.eligible(state, id)) result.append(el("p", "Finish the lesson-review and practice checklist to earn your completion certificate."));
        unit.questions.forEach((q, i) => result.append(el("p", `${i + 1}. ${grade.correct[i] ? "Correct." : "Review:"} ${q.explanation}`)));
      } catch (error) { result.append(el("p", error.message)); }
      result.focus();
    });
    document.querySelector("#certificate-form").addEventListener("submit", (event) => {
      event.preventDefault();
      try {
        const credential = model.issue(state, id, document.querySelector("#learner-name").value, recordId()); save(); renderCertificate(credential);
        document.querySelector("#certificate-feedback").textContent = "Certificate ready. Print or save a PDF below. The record link works only in this browser while its saved data remains available.";
        document.querySelector("#credential-preview").scrollIntoView({ behavior: "auto", block: "start" });
      } catch (error) { document.querySelector("#certificate-feedback").textContent = error.message; }
    });
    document.querySelector("#reset-course").addEventListener("click", () => {
      if (!window.confirm("Reset this unit's progress and completion record? Resetting a course also clears the capstone result and program certificate in this browser.")) return;
      model.reset(state, id); save(); quiz.reset(); result.replaceChildren(); document.querySelector("#certificate-form").reset(); document.querySelector("#certificate-feedback").textContent = ""; refreshUnit();
    });
    refreshUnit();
  }
  const certificatePage = document.querySelector("#certificate-page-message");
  if (certificatePage) {
    const requested = new URLSearchParams(window.location.search).get("record");
    const credential = Object.values(state.credentials).find((c) => c.recordId === requested && model.eligible(state, c.unitId));
    if (credential) renderCertificate(credential);
    else certificatePage.append(el("p", "No matching completion record is saved in this browser. Return to the courses to complete the requirements or reopen the PDF you previously saved."), link("Go to courses →", "courses.html"));
  }
  renderCatalog();
  window.addEventListener("storage", (event) => {
    if (event.key !== key) return;
    try { state = model.restore(JSON.parse(event.newValue)); } catch { state = model.fresh(); }
    renderCatalog(); refreshUnit(); if (certificatePage) window.location.reload();
  });
})();
