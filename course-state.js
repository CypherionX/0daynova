(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory;
  else root.NovaLearning = factory(root.NOVA_COURSES);
})(typeof globalThis !== "undefined" ? globalThis : this, function (catalog) {
  "use strict";
  const units = [...catalog.courses, catalog.program];
  const find = (id) => units.find((unit) => unit.id === id);
  const emptyRecord = () => ({ lessons: [], practice: [], bestCorrect: 0, attempts: 0, passedAt: null, completedAt: null });
  const fresh = () => ({ schema: 1, version: catalog.version, courses: {}, credentials: {} });
  const validDate = (value) => typeof value === "string" && Number.isFinite(Date.parse(value));
  function restore(raw) {
    const state = fresh();
    if (!raw || raw.schema !== 1 || raw.version !== catalog.version) return state;
    units.forEach((unit) => {
      const source = raw.courses && raw.courses[unit.id];
      if (!source || typeof source !== "object") return;
      state.courses[unit.id] = {
        lessons: unit.lessons.map((_, i) => Array.isArray(source.lessons) && source.lessons[i] === true),
        practice: unit.practice.checks.map((_, i) => Array.isArray(source.practice) && source.practice[i] === true),
        bestCorrect: Number.isInteger(source.bestCorrect) ? Math.max(0, Math.min(unit.questions.length, source.bestCorrect)) : 0,
        attempts: Number.isInteger(source.attempts) ? Math.max(0, Math.min(100000, source.attempts)) : 0,
        passedAt: validDate(source.passedAt) ? source.passedAt : null,
        completedAt: validDate(source.completedAt) ? source.completedAt : null,
      };
    });
    units.forEach((unit) => {
      const c = raw.credentials && raw.credentials[unit.id];
      if (!eligible(state, unit.id) || !c || typeof c.name !== "string" || c.name.trim().length < 2 || c.name.length > 80) return;
      if (!/^0N-[A-Z0-9-]{8,64}$/.test(c.recordId || "") || !validDate(c.issuedAt)) return;
      state.credentials[unit.id] = { unitId: unit.id, name: c.name, recordId: c.recordId, issuedAt: c.issuedAt, version: catalog.version };
    });
    return state;
  }
  function record(state, id) {
    if (!find(id)) throw new Error("Unknown course.");
    if (!state.courses[id]) state.courses[id] = emptyRecord();
    return state.courses[id];
  }
  function prerequisites(state, id) {
    return id !== catalog.program.id || catalog.courses.every((course) => eligible(state, course.id));
  }
  function eligible(state, id) {
    const unit = find(id);
    if (!unit) return false;
    const progress = state.courses[id];
    return !!progress && prerequisites(state, id) &&
      unit.lessons.every((_, i) => progress.lessons[i] === true) &&
      unit.practice.checks.every((_, i) => progress.practice[i] === true) &&
      progress.attempts > 0 && progress.bestCorrect / unit.questions.length >= 0.8;
  }
  function status(state, id) {
    const unit = find(id), progress = record(state, id);
    const done = unit.lessons.filter((_, i) => progress.lessons[i]).length;
    const practiced = unit.practice.checks.every((_, i) => progress.practice[i]);
    return {
      lessons: done, lessonTotal: unit.lessons.length, practiced,
      score: Math.round(progress.bestCorrect / unit.questions.length * 100),
      attempts: progress.attempts, complete: eligible(state, id),
      passed: progress.attempts > 0 && progress.bestCorrect / unit.questions.length >= 0.8,
    };
  }
  function refresh(state, id, now) {
    if (eligible(state, id) && !record(state, id).completedAt) record(state, id).completedAt = now;
  }
  function setChecklist(state, id, kind, index, checked, now = new Date().toISOString()) {
    const unit = find(id);
    const size = unit && (kind === "lessons" ? unit.lessons.length : kind === "practice" ? unit.practice.checks.length : 0);
    if (!Number.isInteger(index) || index < 0 || index >= size) throw new Error("Invalid progress item.");
    record(state, id)[kind][index] = checked === true;
    if (!checked) {
      record(state, id).completedAt = null;
      delete state.credentials[id];
      if (id !== catalog.program.id) {
        record(state, catalog.program.id).completedAt = null;
        delete state.credentials[catalog.program.id];
      }
    }
    refresh(state, id, now);
  }
  function assess(state, id, answers, now = new Date().toISOString()) {
    const unit = find(id);
    if (!unit || !prerequisites(state, id)) throw new Error("Complete the four courses before attempting the capstone.");
    if (!Array.isArray(answers) || answers.length !== unit.questions.length || answers.some((answer, i) => !Number.isInteger(answer) || answer < 0 || answer >= unit.questions[i].options.length)) {
      throw new Error("Answer every question before submitting.");
    }
    const correct = answers.map((answer, i) => answer === unit.questions[i].answer);
    const count = correct.filter(Boolean).length, progress = record(state, id);
    progress.attempts += 1;
    progress.bestCorrect = Math.max(progress.bestCorrect, count);
    if (count / unit.questions.length >= 0.8 && !progress.passedAt) progress.passedAt = now;
    refresh(state, id, now);
    return { correct, count, total: unit.questions.length, score: Math.round(count / unit.questions.length * 100), passed: count / unit.questions.length >= 0.8 };
  }
  function issue(state, id, name, recordId, now = new Date().toISOString()) {
    if (!eligible(state, id)) throw new Error("Complete the lessons, practice, and assessment first.");
    const clean = String(name || "").replace(/[\u0000-\u001f\u007f]/g, " ").trim();
    if (clean.length < 2 || clean.length > 80) throw new Error("Enter a name between 2 and 80 characters.");
    if (!/^0N-[A-Z0-9-]{8,64}$/.test(recordId)) throw new Error("Invalid record identifier.");
    const previous = state.credentials[id];
    const credential = { unitId: id, name: clean, recordId: previous ? previous.recordId : recordId, issuedAt: previous ? previous.issuedAt : now, version: catalog.version };
    state.credentials[id] = credential;
    return credential;
  }
  function reset(state, id) {
    record(state, id);
    delete state.courses[id]; delete state.credentials[id];
    if (id !== catalog.program.id) {
      delete state.courses[catalog.program.id]; delete state.credentials[catalog.program.id];
    }
  }
  return { fresh, restore, find, record, status, prerequisites, eligible, setChecklist, assess, issue, reset };
});
