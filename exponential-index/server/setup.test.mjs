import test from 'node:test';
import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {readFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {inspectSetup,initializeResearch} from './setup.mjs';
const repository=fileURLToPath(new URL('../../',import.meta.url));
class D1 {
 constructor(){this.sqlite=new DatabaseSync(':memory:');this.sqlite.exec('PRAGMA foreign_keys=ON');}
 prepare(sql){return new Statement(this,sql,[]);}
 async batch(statements){this.sqlite.exec('BEGIN');try{const result=statements.map(s=>({results:this.sqlite.prepare(s.sql).all(...s.params)}));this.sqlite.exec('COMMIT');return result;}catch(e){this.sqlite.exec('ROLLBACK');throw e;}}
}
class Statement{
 constructor(db,sql,params){this.db=db;this.sql=sql;this.params=params;}
 bind(...params){return new Statement(this.db,this.sql,params);}
 async all(){return {results:this.db.sqlite.prepare(this.sql).all(...this.params)};}
 async first(){return (await this.all()).results[0]||null;}
}
function environment(){
 return {
  DB:new D1(),
  ASSETS:{fetch:async request=>{
   const path=new URL(request.url).pathname;
   assert.ok(path.startsWith('/exponential-index/'));
   assert.ok(!path.includes('..'));
   try{return new Response(await readFile(repository+path.slice(1)),{headers:{'content-type':'application/json'}});}
   catch{return new Response('',{status:404});}
  }}
 };
}
const snapshot=JSON.parse(await readFile(repository+'exponential-index/data/public.json','utf8'));
test('Empty database is detected without creating tables',async()=>{const env=environment();const status=await inspectSetup(env.DB);assert.equal(status.ready,false);assert.ok(status.missing_tables.includes('rate_limits'));assert.equal(env.DB.sqlite.prepare("SELECT count(*) AS n FROM sqlite_master WHERE type='table'").get().n,0);});
test('Setup imports source-backed records, preserves history and is idempotent',async()=>{const env=environment(),result=await initializeResearch(env,'owner@example.org','https://site.example.org',{expected_snapshot:snapshot.snapshot_id});assert.equal(result.database.ready,true);assert.equal(result.database.records.observations,snapshot.metrics.reduce((n,m)=>n+m.observations.length,0));assert.equal(result.database.records.predictions,snapshot.predictions.length);assert.equal(env.DB.sqlite.prepare("SELECT count(*) AS n FROM audit_logs WHERE action='database_initialized'").get().n,1);assert.equal(env.DB.sqlite.prepare("SELECT actor FROM application_migrations").get().actor,'owner@example.org');assert.throws(()=>env.DB.sqlite.exec('UPDATE observations SET value=1'),/immutable/);const again=await initializeResearch(env,'owner@example.org','https://site.example.org',{expected_snapshot:snapshot.snapshot_id});assert.equal(again.already_initialized,true);assert.equal(env.DB.sqlite.prepare("SELECT count(*) AS n FROM audit_logs WHERE action='database_initialized'").get().n,1);});
test('A changed snapshot is rejected before any schema or data is written',async()=>{const env=environment();await assert.rejects(initializeResearch(env,'owner@example.org','https://site.example.org',{expected_snapshot:'stale'}),/snapshot changed/);assert.equal(env.DB.sqlite.prepare("SELECT count(*) AS n FROM sqlite_master WHERE type='table'").get().n,0);});
test('Failed initialization rolls back schema and seed as one transaction',async()=>{const env=environment(),original=env.DB.batch.bind(env.DB);env.DB.batch=async statements=>original([...statements,env.DB.prepare('INSERT INTO table_that_does_not_exist VALUES (1)')]);await assert.rejects(initializeResearch(env,'owner@example.org','https://site.example.org',{expected_snapshot:snapshot.snapshot_id}));assert.equal(env.DB.sqlite.prepare("SELECT count(*) AS n FROM sqlite_master WHERE type='table'").get().n,0);});
import worker from './worker.mjs';
import {generateKeyPair,exportJWK,SignJWT} from 'jose';
test('First-run API requires the allowed Access identity and same-origin POST',async t=>{const env=Object.assign(environment(),{ACCESS_TEAM_DOMAIN:'https://setup-test.cloudflareaccess.com',ACCESS_AUD:'setup-audience',ADMIN_EMAILS:'owner@example.org',ALLOWED_ORIGIN:'https://site.example.org'});const {privateKey,publicKey}=await generateKeyPair('RS256'),jwk=await exportJWK(publicKey);jwk.kid='setup-key';jwk.alg='RS256';t.mock.method(globalThis,'fetch',async()=>new Response(JSON.stringify({keys:[jwk]}),{headers:{'content-type':'application/json'}}));const token=await new SignJWT({email:'owner@example.org'}).setProtectedHeader({alg:'RS256',kid:'setup-key'}).setSubject('owner').setIssuer(env.ACCESS_TEAM_DOMAIN).setAudience(env.ACCESS_AUD).setIssuedAt().setExpirationTime('1h').sign(privateKey);const request=(route,origin)=>new Request('https://site.example.org/exponential-index/api/admin/'+route,{headers:{'Cf-Access-Jwt-Assertion':token,...(origin?{Origin:origin,'Content-Type':'application/json'}:{})},...(origin?{method:'POST',body:JSON.stringify({expected_snapshot:snapshot.snapshot_id})}:{})});let response=await worker.fetch(request('session'),env);assert.equal(response.status,200);assert.equal((await response.json()).database.ready,false);response=await worker.fetch(new Request('https://site.example.org/exponential-index/api/admin/setup',{method:'POST'}),env);assert.equal(response.status,401);response=await worker.fetch(request('setup','https://other.example.org'),env);assert.equal(response.status,403);assert.equal((await inspectSetup(env.DB)).ready,false);response=await worker.fetch(request('setup',env.ALLOWED_ORIGIN),env);assert.equal(response.status,200);assert.equal((await response.json()).database.ready,true);response=await worker.fetch(request('overview'),env);assert.equal(response.status,200);assert.ok((await response.json()).metrics.length>0);response=await worker.fetch(request('metrics/broadband/latest'),env);assert.equal(response.status,200);const latest=await response.json();assert.equal(latest.metric_id,'broadband');assert.ok(latest.version_id);assert.deepEqual(latest.bounds,[0,null]);response=await worker.fetch(request('metrics/unknown-metric/latest'),env);assert.equal(response.status,404);});
