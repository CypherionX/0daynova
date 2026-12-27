const assert = require("node:assert/strict");
const { test } = require("node:test");
const catalog = require("../content/courses.json");
const model = require("../course-state.js")(catalog);
const time = "2026-12-26T12:00:00.000Z";
const answers = (unit) => unit.questions.map((q) => q.answer);
function review(state, unit) {
  unit.lessons.forEach((_, i) => model.setChecklist(state, unit.id, "lessons", i, true, time));
  unit.practice.checks.forEach((_, i) => model.setChecklist(state, unit.id, "practice", i, true, time));
}
function complete(state, unit) { review(state, unit); model.assess(state, unit.id, answers(unit), time); }

test("passing a quiz without reviewing lessons or practice does not earn a certificate", () => {
  const state = model.fresh(), unit = catalog.courses[0];
  model.assess(state, unit.id, answers(unit), time);
  assert.equal(model.eligible(state, unit.id), false);
  assert.throws(() => model.issue(state, unit.id, "Test Learner", "0N-TEST-12345678", time));
  review(state, unit);
  assert.equal(model.eligible(state, unit.id), true);
});
test("course pass boundary is 4 of 5; retries retain a qualifying best score", () => {
  const state = model.fresh(), unit = catalog.courses[0]; review(state, unit);
  const wrong = answers(unit).map((a, i) => (a + 1) % unit.questions[i].options.length);
  const three = answers(unit); three[0] = wrong[0]; three[1] = wrong[1];
  assert.equal(model.assess(state, unit.id, three, time).passed, false);
  const four = answers(unit); four[0] = wrong[0];
  assert.equal(model.assess(state, unit.id, four, time).passed, true);
  model.assess(state, unit.id, wrong, time);
  assert.equal(model.status(state, unit.id).score, 80);
  assert.equal(model.eligible(state, unit.id), true);
});
test("capstone requires all four courses and at least 7 of 8 answers", () => {
  const state = model.fresh(), capstone = catalog.program;
  assert.throws(() => model.assess(state, capstone.id, answers(capstone), time));
  catalog.courses.slice(0, 3).forEach((course) => complete(state, course));
  assert.equal(model.prerequisites(state, capstone.id), false);
  complete(state, catalog.courses[3]); review(state, capstone);
  const six = answers(capstone); six[0] = (six[0] + 1) % 3; six[1] = (six[1] + 1) % 3;
  assert.equal(model.assess(state, capstone.id, six, time).passed, false);
  const seven = answers(capstone); seven[0] = (seven[0] + 1) % 3;
  assert.equal(model.assess(state, capstone.id, seven, time).passed, true);
  assert.equal(model.eligible(state, capstone.id), true);
});
test("saved progress round-trips and certificate name changes preserve its original record and date", () => {
  const state = model.fresh(), unit = catalog.courses[0]; complete(state, unit);
  const first = model.issue(state, unit.id, " Test Learner ", "0N-TEST-12345678", time);
  assert.equal(first.name, "Test Learner");
  const restored = model.restore(JSON.parse(JSON.stringify(state)));
  assert.equal(model.eligible(restored, unit.id), true);
  const second = model.issue(restored, unit.id, "New Name", "0N-TEST-87654321", "2026-12-27T12:00:00.000Z");
  assert.equal(second.recordId, first.recordId); assert.equal(second.issuedAt, time);
});
test("resetting one course invalidates dependent program progress and records", () => {
  const state = model.fresh(); catalog.courses.forEach((unit) => complete(state, unit)); complete(state, catalog.program);
  model.issue(state, catalog.program.id, "Test Learner", "0N-TEST-12345678", time);
  model.reset(state, catalog.courses[0].id);
  assert.equal(model.eligible(state, catalog.program.id), false);
  assert.equal(state.credentials[catalog.program.id], undefined);
  assert.equal(model.eligible(state, catalog.courses[1].id), true);
});
test("invalid progress, incomplete submissions, and stale curriculum are handled", () => {
  assert.deepEqual(model.restore(null), model.fresh());
  assert.deepEqual(model.restore({ schema: 1, version: -1 }), model.fresh());
  const state = model.fresh(), unit = catalog.courses[0];
  assert.throws(() => model.setChecklist(state, unit.id, "lessons", 100, true));
  assert.throws(() => model.assess(state, unit.id, [null], time));
  const malformed = model.restore({ schema: 1, version: catalog.version, courses: { [unit.id]: { lessons: "yes", practice: {}, bestCorrect: "5", attempts: -9 } }, credentials: {} });
  assert.equal(model.eligible(malformed, unit.id), false);
  complete(state, unit);
  assert.throws(() => model.issue(state, unit.id, "X", "0N-TEST-12345678", time));
});
test("curriculum has valid answer indices and every course provides original lessons and a practice", () => {
  [...catalog.courses, catalog.program].forEach((unit) => {
    assert.equal(unit.lessons.length, 3); assert.ok(unit.practice.checks.length >= 2);
    unit.questions.forEach((q) => { assert.ok(Number.isInteger(q.answer)); assert.ok(q.answer >= 0 && q.answer < q.options.length); assert.ok(q.explanation); });
  });
});
