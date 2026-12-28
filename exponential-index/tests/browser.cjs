const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true}),context=await browser.newContext({viewport:{width:1440,height:1000},acceptDownloads:true}),page=await context.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));const base=process.env.INDEX_TEST_URL||'http://127.0.0.1:8765/';try{
 await page.goto(base+'exponential-index.html');await page.locator('#status').filter({hasText:'Public snapshot'}).waitFor();assert.equal(await page.locator('#chart svg').count(),1);assert.equal(await page.locator('#category-grid .card').count(),21);assert.equal(await page.locator('#sources .card').count(),38);
 await page.selectOption('#category','cybersecurity');assert.match(await page.locator('#diagnostics').textContent(),/8 observations/);assert.equal(await page.locator('#chart circle').count(),2);
 await page.selectOption('#category','quantum');assert.match(await page.locator('#chart').innerText(),/coverage gap/);
 await page.selectOption('#category','all');await page.selectOption('#metric','renewable-electricity');await page.selectOption('#scale','log');assert.equal(await page.locator('#chart svg').count(),1);
 await page.selectOption('#scenario','accelerated');await page.locator('#drag').fill('50');await page.locator('#drag').dispatchEvent('input');assert.equal(await page.locator('#drag-value').innerText(),'50%');
 let downloadPromise=page.waitForEvent('download');await page.click('#csv');const csv=await downloadPromise;const csvPath=await csv.path();assert.match(fs.readFileSync(csvPath,'utf8'),/dataset_version/);
 downloadPromise=page.waitForEvent('download');await page.click('#svg');const exported=await downloadPromise;assert.match(fs.readFileSync(await exported.path(),'utf8'),/<svg/);
 await page.click('#share');assert.match(page.url(),/drag=50/);await page.reload();await page.locator('#status').filter({hasText:'Public snapshot'}).waitFor();assert.equal(await page.locator('#metric').inputValue(),'renewable-electricity');
 await page.locator('#network button').first().click();assert.match(await page.locator('#relationship-detail').innerText(),/Grid connections/);
 await page.selectOption('#timeline-significance','breakthrough');assert.match(await page.locator('#timeline').innerText(),/No reviewed entries/);
 await page.locator('#source-search').fill('Epoch');assert.equal(await page.locator('#sources .card').count(),1);
 for(const width of [1440,1024,768,390]){await page.setViewportSize({width,height:900});assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,'Horizontal overflow at '+width);}
 const out=path.join(os.tmpdir(),'0daynova-index-artifacts');fs.mkdirSync(out,{recursive:true});await page.screenshot({path:path.join(out,'mobile.png'),fullPage:true});await page.setViewportSize({width:1440,height:1000});await page.screenshot({path:path.join(out,'desktop.png'),fullPage:true});
 // External strings are rendered as text even when markup arrives from a source.
 await page.route('**/exponential-index/data/public.json',async route=>{const response=await route.fetch(),d=await response.json();d.publications[0].title='<img src=x onerror="window.injected=true">';await route.fulfill({json:d});});await page.reload();await page.locator('#publications .card').first().waitFor();assert.equal(await page.locator('#publications img').count(),0);assert.equal(await page.evaluate(()=>window.injected),undefined);
 await page.goto(base+'exponential-index/admin.html');await page.locator('#admin-status').filter({hasText:'unavailable'}).waitFor();assert.equal(await page.locator('#admin-content').isVisible(),false);
 assert.deepEqual(errors,[]);console.log('PASS dashboard controls, gaps, provenance exports, share view, relationships, filters, responsive widths, safe rendering and unavailable admin. Screenshots: '+out);
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1);});

