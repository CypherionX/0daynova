"""Build dependency-free course pages from the original 0DayNova curriculum."""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "content/courses.json").read_text(encoding="utf-8"))
e = html.escape


def shell(title, description, body, unit=None):
    page_id = f' data-unit="{e(unit)}"' if unit else ""
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#f5f4ef">
  <meta name="description" content="{e(description)}">
  <meta property="og:title" content="{e(title)} | 0DayNova">
  <meta property="og:description" content="{e(description)}">
  <meta property="og:type" content="website">
  <meta name="twitter:card" content="summary">
  <title>{e(title)} | 0DayNova</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&amp;family=DM+Sans:wght@400;500;600;700&amp;family=Manrope:wght@400;500;600;700;800&amp;display=swap" rel="stylesheet">
  <link rel="stylesheet" href="styles.css">
  <link rel="stylesheet" href="courses.css">
  <script src="script.js" defer></script>
  <script src="course-data.js" defer></script>
  <script src="course-state.js" defer></script>
  <script src="courses.js" defer></script>
</head>
<body{page_id}>
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header">
    <a class="brand" href="index.html" aria-label="0DayNova home"><span class="brand-mark" aria-hidden="true">0N</span><span>0DayNova<span class="brand-period">.</span></span></a>
    <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="primary-nav"><span class="sr-only">Toggle navigation</span><span></span><span></span></button>
    <nav class="primary-nav" id="primary-nav" aria-label="Main navigation">
      <a href="index.html#notes">Field notes</a><a href="news.html">News</a><a href="resources.html">Resources</a><a href="exponential-index.html">Exponential Index</a><a href="courses.html" aria-current="{('page' if title == 'Courses & Completion Certificates' else 'true')}">Courses</a><a href="index.html#toolkit">Toolkit</a><a href="index.html#about">About</a>
    </nav>
  </header>
  <main id="main" class="page-wrap academy">{body}</main>
  <footer class="site-footer"><div class="page-wrap footer-inner"><a class="brand footer-brand" href="index.html"><span class="brand-mark" aria-hidden="true">0N</span><span>0DayNova<span class="brand-period">.</span></span></a><p class="mono">LEARN. PRACTICE. SHOW YOUR WORK.</p><a class="back-top mono" href="#main">BACK TO TOP &uarr;</a><span class="footer-copy mono">&copy; <span id="year">2026</span> 0DAYNOVA</span></div></footer>
</body>
</html>
'''


def storage_notice():
    return '<p id="storage-notice" class="storage-notice" role="status" hidden></p><noscript><p class="academy-notice">Lessons and exercises are available below. Enable JavaScript to save progress, score assessments, and generate completion certificates.</p></noscript>'


def certificate_panel():
    return '''<section id="certificate-access" class="academy-panel" hidden aria-labelledby="certificate-title">
      <p class="eyebrow">COMPLETION EARNED</p><h2 id="certificate-title">Make it yours.</h2>
      <p>You completed the requirements. Enter the name you want on your completion certificate. It stays in this browser.</p>
      <form id="certificate-form"><label for="learner-name">Name on certificate</label><input id="learner-name" name="learner-name" autocomplete="name" required minlength="2" maxlength="80"><button class="button button-dark" type="submit">Create certificate</button></form>
      <p id="certificate-feedback" role="status"></p>
    </section>
    <section id="credential-preview" hidden aria-label="Completion certificate preview"></section>'''


def unit_page(unit, program=False):
    identity = unit["id"]
    minimum = (len(unit["questions"]) * 8 + 9) // 10
    breadcrumbs = '<a class="text-link" href="courses.html">&larr; Courses &amp; program</a>'
    label = "FOUNDATIONS / FINAL CAPSTONE" if program else "ORIGINAL COURSE / BEGINNER / FREE"
    prereq = '''<section class="academy-panel" aria-labelledby="entry-title"><h2 id="entry-title">Your path to the program certificate</h2><p>Complete all four courses, review the case and submit your own incident brief, then score at least 7 of 8 on this capstone assessment. Course completion is checked in this browser.</p><ul id="prerequisite-list"></ul><p id="prerequisite-status" role="status"></p></section>''' if program else ""
    outline = "".join(f'<li><a href="#lesson-{i}">{e(lesson["title"])}</a></li>' for i, lesson in enumerate(unit["lessons"]))
    lessons = "".join(f'''<section class="academy-lesson" id="lesson-{i}" aria-labelledby="lesson-title-{i}"><p class="eyebrow">{'CASE' if program else 'LESSON'} {i+1:02d}</p><h2 id="lesson-title-{i}">{e(lesson['title'])}</h2>{lesson['html']}<label class="completion-check"><input type="checkbox" data-progress="lessons" data-index="{i}"> I have reviewed this {'case section' if program else 'lesson'}.</label></section>''' for i, lesson in enumerate(unit["lessons"]))
    checks = "".join(f'<label class="completion-check"><input type="checkbox" data-progress="practice" data-index="{i}"> {e(text)}</label>' for i, text in enumerate(unit["practice"]["checks"]))
    questions = "".join(f'''<fieldset><legend>{i+1}. {e(question['prompt'])}</legend>{''.join(f'<label><input type="radio" name="q{i}" value="{j}" required> {e(option)}</label>' for j, option in enumerate(question['options']))}</fieldset>''' for i, question in enumerate(unit["questions"]))
    reference = "" if program else f'<p class="source-note">Further reference: <a href="{e(unit["reference"]["url"])}">{e(unit["reference"]["title"])}</a>. Lessons and assessment are original 0DayNova material; reference providers do not issue or endorse this certificate.</p>'
    related = ""
    if unit.get("related"):
        items = "".join(f'<li><a href="{e(item["url"])}">{e(item["title"])}</a><p>{e(item["description"])}</p></li>' for item in unit["related"])
        related = f'<section class="academy-panel" aria-labelledby="related-title"><p class="eyebrow">CONNECT THE LESSON TO A CASE</p><h2 id="related-title">Related study guides</h2><ul>{items}</ul><p class="source-note">These readings provide context beyond the foundation. They do not add completion requirements or award another certificate.</p></section>'
    body = f'''{breadcrumbs}<header class="academy-hero"><p class="eyebrow">{label}</p><h1>{e(unit['title'])}<span class="brand-period">.</span></h1><p class="academy-intro">{e(unit['summary'])}</p><div class="academy-tags"><span>{unit['minutes']} MINUTES EST.</span><span>{len(unit['lessons'])} {'CASE SECTIONS' if program else 'LESSONS'}</span><span>{len(unit['questions'])} QUESTIONS</span><span>80% PASS MARK</span></div></header>
    {storage_notice()}{prereq}
    <div class="academy-layout"><aside class="academy-outline"><h2>Your progress</h2><label for="course-progress">Reviewed lessons</label><progress id="course-progress" max="{len(unit['lessons'])}" value="0"></progress><p id="course-status" role="status">Progress loads in this browser.</p><ol>{outline}<li><a href="#practice">Practical exercise</a></li><li><a href="#assessment">Assessment</a></li></ol><button type="button" class="text-button" id="reset-course">Reset this {'capstone' if program else 'course'}</button></aside>
    <article class="academy-content">{lessons}
      <section id="practice" class="academy-lesson"><p class="eyebrow">PRACTICE / YOUR OWN WORK</p><h2>{e(unit['practice']['title'])}</h2>{unit['practice']['html']}<p class="source-note">Practice is self-attested. Keep your notes as a learning artifact; they are not uploaded or marked by an instructor.</p>{checks}</section>
      <section id="assessment" class="academy-lesson"><p class="eyebrow">ASSESSMENT / UNPROCTORED</p><h2>Check your decisions</h2><p>Answer every question. Pass with at least {minimum} of {len(unit['questions'])} correct (80% minimum). Review feedback and retry freely. Your best result is retained.</p><p>To earn the completion certificate, review every lesson, complete and attest to the practical exercise, and pass this assessment.</p><form class="course-quiz">{questions}<button class="button button-dark" type="submit">Submit assessment</button><div id="quiz-result" class="quiz-result" role="status" tabindex="-1"></div></form></section>
      {certificate_panel()}{reference}{related}
    </article></div>'''
    return shell(unit["title"], unit["summary"], body, identity)


def catalog_page():
    cards = "".join(f'''<article class="academy-card" data-course-card="{e(c['id'])}"><p class="eyebrow">{i+1:02d} / {e(c['category'].upper())}</p><h2>{e(c['title'])}</h2><p>{e(c['summary'])}</p><ul>{''.join('<li>'+e(o)+'</li>' for o in c['outcomes'])}</ul><div class="card-learning-meta"><span>{c['minutes']} minutes</span><span>3 lessons + practice + assessment</span></div><p class="card-progress" data-course-status="{e(c['id'])}">Not started</p><a class="button button-outline" href="{c['file']}">Start course &rarr;</a></article>''' for i, c in enumerate(DATA["courses"]))
    return shell("Courses & Completion Certificates", "Four free original courses, practical exercises, and a Cybersecurity Foundations completion certificate from 0DayNova.", f'''
      <header class="academy-hero"><p class="eyebrow"><span class="status-dot"></span> 0DAYNOVA LEARNING</p><h1>Learn the fundamentals.<br>Show your <em>progress.</em></h1><p class="academy-intro">Four original courses. Practical work you can explain. A completion certificate that records the learning you finish.</p><div class="academy-actions"><a class="button button-dark" href="#courses">Explore the courses &darr;</a><a class="text-link" href="certificate-program.html">View the certificate program &nearr;</a></div><div class="academy-tags"><span>FREE</span><span>BEGINNER</span><span>SELF-PACED</span><span>NO ACCOUNT REQUIRED</span></div></header>
      {storage_notice()}
      <section class="program-banner" aria-labelledby="program-title"><div><p class="eyebrow">THE CERTIFICATE PROGRAM</p><h2 id="program-title">Cybersecurity<br><em>Foundations.</em></h2><p>Complete the four courses and a final incident capstone. Earn an individual completion certificate for each course and one for the full program.</p><a class="button button-dark" href="certificate-program.html">Explore the program &rarr;</a></div><div class="program-metrics"><strong id="program-count">0 / 4</strong><span>courses completed in this browser</span><p>12 lessons &middot; 4 practical exercises<br>20 course questions &middot; 8 capstone questions<br>About 3 hours total &middot; 80% minimum per assessment</p><a class="text-link" href="#certificate-policy">What the certificate means &darr;</a></div></section>
      <section id="courses" aria-labelledby="catalog-title"><div class="academy-section-heading"><p class="eyebrow">BUILD YOUR FOUNDATION</p><h2 id="catalog-title">One course at a time.</h2></div><div class="academy-grid">{cards}</div></section>
      <section class="academy-panel" aria-labelledby="my-records-title"><h2 id="my-records-title">Your completion records</h2><p>Records and learner names stay in this browser. Print a copy to keep it when you clear browsing data or change devices.</p><div id="saved-certificates"><p>No completion certificates saved here yet.</p></div></section>
      <section class="academy-panel" id="certificate-policy" aria-labelledby="policy-title"><p class="eyebrow">CLEAR EXPECTATIONS</p><h2 id="policy-title">A record of completion.</h2><p>0DayNova certificates record self-paced learning and unproctored assessments. Practical exercises are self-attested and learner names are self-reported. These are independent completion records, not accredited or proctored professional certifications.</p><p>There is no public verification registry or cross-device sync in this version. A record ID identifies the saved record; it is not proof of identity. Use your browser's print dialog to save a PDF.</p></section>
    ''')


def main():
    (ROOT / "courses.html").write_text(catalog_page(), encoding="utf-8")
    for course in DATA["courses"]:
        (ROOT / course["file"]).write_text(unit_page(course), encoding="utf-8")
    (ROOT / DATA["program"]["file"]).write_text(unit_page(DATA["program"], True), encoding="utf-8")
    body = f'''<a class="text-link" href="courses.html">&larr; Courses &amp; completion records</a><header class="academy-hero certificate-page-heading"><p class="eyebrow">YOUR LOCAL COMPLETION RECORD</p><h1>Your certificate.</h1><p class="academy-intro">This page opens records saved in this browser. It is not a public verification service.</p></header>{storage_notice()}<div id="certificate-page-message" role="status"></div><section id="credential-preview" hidden aria-label="Completion certificate"></section>'''
    (ROOT / "certificate.html").write_text(shell("Completion Certificate", "View and print a 0DayNova completion record saved in this browser.", body), encoding="utf-8")
    (ROOT / "course-data.js").write_text("// Generated by scripts/build_courses.py from content/courses.json.\nwindow.NOVA_COURSES = " + json.dumps(DATA, ensure_ascii=True, separators=(",", ":")) + ";\n", encoding="utf-8")
    print("Built catalog, four courses, capstone, certificate viewer, and browser curriculum.")


if __name__ == "__main__":
    main()
