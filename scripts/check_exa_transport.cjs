/** Verify hand-reviewed HTTP fixtures through exa-js's real request builders.
 * node scripts/check_exa_transport.cjs /path/to/exa-js/dist/index.js
 * No network: the SDK request method is replaced before any operation runs.
 */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {Exa} = require(path.resolve(process.argv[2]));
const cases = JSON.parse(fs.readFileSync(path.join(__dirname, 'fixtures/batch3.json')));
function url(endpoint, params) {
  const result = new URL('https://api.exa.ai' + endpoint);
  for (const [k,v] of Object.entries(params || {})) {
    if (v !== undefined) for (const item of (Array.isArray(v) ? v : [v])) result.searchParams.append(k,String(item));
  }
  result.searchParams.sort(); return result.toString();
}
(async()=>{
  let count=0;
  for (const c of cases.filter(c=>c.task.startsWith('exa.') && c.sdk?.length)) {
    const client = new Exa('fixture-secret');
    const responses = structuredClone(c.sdk); const calls=[];
    client.request = async(endpoint,method,body,params)=>{
      calls.push({url:url(endpoint,params),method,body:JSON.parse(JSON.stringify(body ?? null))});
      return responses.shift().result;
    };
    for (const call of c.expected.sdkCalls) {
      const parts=call.method.split('.');let owner=client;
      for(const part of parts.slice(0,-1))owner=owner[part];
      await owner[parts.at(-1)](...call.args);
    }
    const expected=c.pythonRequests.map(r=>({url:url(r.url.replace('https://api.exa.ai','')),method:r.method,body:r.body ?? null}));
    assert.deepEqual(calls,expected,c.id);
    count++;
  }
  console.log(`Verified ${count} Exa SDK-to-HTTP translations without network`);
})().catch(error=>{console.error(error);process.exitCode=1;});
