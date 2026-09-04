/* Execute the pinned TypeScript webhook modules against deterministic signature vectors. */
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const crypto = require('node:crypto');
const { execFileSync } = require('node:child_process');
const [source, compiler, mode = '--check', twilioPath] = process.argv.slice(2);
if (!source || !compiler || !['--check', '--update'].includes(mode)) throw Error('Usage: node check_ts_webhooks.cjs TS_ROOT TYPESCRIPT_PATH [--check|--update] TWILIO_PATH');
const pin = '45f9c2d44bd28e01ae9813e0d2ff56ee6c533816';
if (execFileSync('git', ['rev-parse', 'HEAD'], { cwd: source, encoding: 'utf8' }).trim() !== pin) throw Error('TS reference must match pinned commit');
const ts = require(compiler);
const now = 1_783_080_000_000;
const seconds = String(now / 1000);
const secret = 'test-webhook-secret';
const cache = new Map();
function load(filename) {
  filename = path.resolve(filename);
  if (cache.has(filename)) return cache.get(filename).exports;
  const module = { exports: {} }; cache.set(filename, module);
  const code = ts.transpileModule(fs.readFileSync(filename, 'utf8'), { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022, esModuleInterop: true } }).outputText;
  const localRequire = name => {
    if (name.startsWith('node:')) return require(name);
    if (name === 'twilio') return require(path.resolve(twilioPath));
    if (name.startsWith('.')) return load(path.resolve(path.dirname(filename), name.replace(/\.js$/, '.ts')));
    throw Error('Unexpected runtime import in registration-free webhook: ' + name);
  };
  class FixedDate extends Date { constructor(...args) { super(...(args.length ? args : [now])); } static now() { return now; } }
  vm.runInNewContext(code, { module, exports: module.exports, require: localRequire, Buffer, URL, URLSearchParams, Date: FixedDate, process: { env: {} } }, { filename });
  return module.exports;
}
function hmac(body, encoding = 'hex', algorithm = 'sha256', key = secret) { return crypto.createHmac(algorithm, key).update(body).digest(encoding); }
const metadata = {
 github: ['github_adapter','GITHUB_WEBHOOK_SECRET'], slack:['slack_adapter','SLACK_SIGNING_SECRET'], stripe:['stripe_adapter','STRIPE_WEBHOOK_SECRET'],
 twilio:['twilio_adapter','TWILIO_AUTH_TOKEN'], gitlab:['gitlab_adapter','GITLAB_WEBHOOK_SECRET'], strapi:['strapi_adapter','STRAPI_WEBHOOK_SECRET'],
 sanity:['sanity_adapter','SANITY_WEBHOOK_SECRET'], intercom:['intercom_adapter','INTERCOM_CLIENT_SECRET'], zendesk:['zendesk_adapter','ZENDESK_WEBHOOK_SECRET'],
 firecrawl:['firecrawl_adapter','FIRECRAWL_WEBHOOK_SECRET'], contentful:['contentful_adapter','CONTENTFUL_WEBHOOK_SECRET'], exa:['exa_websets_adapter','EXA_WEBHOOK_SECRET'],
 workos:['workos_adapter','WORKOS_WEBHOOK_SECRET'], pagerduty:['pagerduty_adapter','PAGERDUTY_WEBHOOK_SECRET'], datadog:['datadog_shared_secret_adapter','DATADOG_WEBHOOK_SECRET'],
 linear:['linear_adapter','LINEAR_WEBHOOK_SECRET'], sentry:['sentry_adapter','SENTRY_WEBHOOK_SECRET'], shopify:['shopify_adapter','SHOPIFY_WEBHOOK_SECRET'],
 langsmith:['langsmith_engine_adapter','LANGSMITH_ENGINE_WEBHOOK_SECRET'], launchdarkly:['launchdarkly_adapter','LAUNCHDARKLY_WEBHOOK_SECRET'],
 replicate:['replicate_adapter','REPLICATE_WEBHOOK_SIGNING_SECRET'], cloudinary:['cloudinary_adapter','CLOUDINARY_API_SECRET'], elevenlabs:['elevenlabs_adapter','ELEVENLABS_WEBHOOK_SECRET']
};
const fixtures = [];
for (const [vendor, [pythonAdapter, env]] of Object.entries(metadata)) {
 const exports = load(path.join(source, 'packages/tasks-' + vendor, 'src/webhooks/index.ts'));
 const factory = Object.entries(exports).find(([key]) => key.endsWith('Adapter'))[1];
 const payload = { type: vendor === 'firecrawl' ? 'crawl.completed' : 'issue.created', topic: 'ticket.created', action: 'created', event: { type: 'message', event_type: 'incident.triggered' }, notification_type: 'upload', data: { text: 'héllo' } };
 const rawBody = JSON.stringify(payload);
 const headers = { 'x-github-event':'issues', 'x-gitlab-event':'Issue Hook', 'sentry-hook-resource':'issue', 'x-shopify-topic':'orders/create', 'x-contentful-topic':'ContentManagement.Entry.publish' };
 const options = { secret, nowMs: now };
 switch(vendor) {
 case 'github': headers['x-hub-signature-256']='sha256='+hmac(rawBody); break;
 case 'slack': headers['x-slack-request-timestamp']=seconds; headers['x-slack-signature']='v0='+hmac(`v0:${seconds}:${rawBody}`); break;
 case 'stripe': headers['stripe-signature']=`t=${seconds},v1=${hmac(`${seconds}.${rawBody}`)}`;break;
 case 'twilio': options.authToken=secret;options.contentType='application/json';options.url='https://example.test/twilio?bodySHA256='+crypto.createHash('sha256').update(rawBody).digest('hex'); headers['x-twilio-signature']=hmac(options.url,'base64','sha1');break;
 case 'gitlab':headers['x-gitlab-token']=secret;break;
 case 'strapi':headers.authorization='Bearer '+secret;break;
 case 'sanity':headers['sanity-webhook-signature']=`t=${seconds},v1=${hmac(`${seconds}.${rawBody}`,'base64url')}`;break;
 case 'intercom':headers['x-hub-signature']='sha1='+hmac(rawBody,'hex','sha1');break;
 case 'zendesk':headers['x-zendesk-webhook-signature-timestamp']=new Date(now).toISOString();headers['x-zendesk-webhook-signature']=hmac(headers['x-zendesk-webhook-signature-timestamp']+rawBody,'base64');break;
 case 'firecrawl':headers['x-firecrawl-signature']='sha256='+hmac(rawBody);break;
 case 'contentful':options.path='/hooks/a%20b?x=1&name=héllo';headers['x-contentful-timestamp']=String(now);headers['x-contentful-signed-headers']='x-contentful-timestamp,x-contentful-topic';headers['x-contentful-signature']=exports.computeContentfulSignature(secret,{method:'POST',path:options.path,headers,body:rawBody},headers['x-contentful-signed-headers'].split(','));break;
 case 'exa':headers['exa-signature']=`t=${seconds},v1=${hmac(`${seconds}.${rawBody}`)}`;break;
 case 'workos':headers['workos-signature']=`t=${now},v1=${hmac(`${now}.${rawBody}`)}`;break;
 case 'pagerduty':headers['x-pagerduty-signature']='v1='+hmac(rawBody);break;
 case 'datadog':headers['x-render-webhook-secret']=secret;break;
 case 'linear':headers['linear-signature']=hmac(rawBody);break;
 case 'sentry':headers['sentry-hook-signature']=hmac(rawBody);break;
 case 'shopify':headers['x-shopify-hmac-sha256']=hmac(rawBody,'base64');break;
 case 'langsmith':headers['x-langsmith-signature']='sha256='+hmac(rawBody);break;
 case 'launchdarkly':headers['x-ld-signature']=' '+hmac(rawBody).toUpperCase()+' ';break;
 case 'replicate':options.secret='whsec_'+Buffer.from(secret).toString('base64');headers['webhook-id']='msg_123';headers['webhook-timestamp']=seconds;headers['webhook-signature']='v1,'+hmac(`msg_123.${seconds}.${rawBody}`,'base64');break;
 case 'cloudinary':options.apiSecret=secret;headers['x-cld-timestamp']=seconds;headers['x-cld-signature']=crypto.createHash('sha1').update(rawBody+seconds+secret).digest('hex');break;
 case 'elevenlabs':headers['elevenlabs-signature']=`t=${seconds},v0=${hmac(`${seconds}.${rawBody}`)}`;break;
 }
 const signatureHeaders = Object.keys(headers).filter(k => /signature|token|authorization|secret|timestamp|webhook-id/.test(k));
 const cases = [{name:'valid',headers,rawBody,options,body:payload, assertValid:true}, {name:'tampered-body',headers,rawBody:rawBody+' ',options,body:payload}, {name:'missing-headers',headers:{},rawBody,options,body:payload}, {name:'wrong-secret',headers,rawBody,options:{...options,secret:'wrong',authToken:'wrong',apiSecret:'wrong'},body:payload}, {name:'old-request',headers,rawBody,options:{...options,nowMs:now+100_000_000},body:payload}, {name:'future-request',headers,rawBody,options:{...options,nowMs:now-100_000_000},body:payload}, {name:'null-payload-map',headers,rawBody,options,body:null}];
 for (const key of signatureHeaders) cases.push({name:'malformed-'+key,headers:{...headers,[key]:'é-invalid'},rawBody,options,body:payload});
 if(vendor==='firecrawl') cases.push({name:'unknown-event-map',headers,rawBody,options,body:{type:'crawl.unknown'}});
 if(vendor==='langsmith') cases.push({name:'missing-type-map',headers,rawBody,options,body:{id:'x'}});
 if(['stripe','exa','workos'].includes(vendor)) { const key=vendor+'-signature'; cases.push({name:'rotation',headers:{...headers,[key]:headers[key].replace(',v1=',',v1=wrong,v1=')+',v1=wrong'},rawBody,options,body:payload}); }
 if(vendor==='replicate') cases.push({name:'rotation',headers:{...headers,'webhook-signature':'v1,wrong '+headers['webhook-signature']+' v1,wrong'},rawBody,options,body:payload});
 for(const item of cases) {
  const opts = {...item.options, now:()=>item.options.nowMs, nowSeconds:()=>Math.floor(item.options.nowMs/1000), onEvent:event=>({task:'events.handle',args:[event]})};
  if(vendor==='zendesk') opts.now=()=>new Date(item.options.nowMs);
  const adapter = factory(opts);
  const valid = adapter.verify({headers:item.headers,rawBody:item.rawBody});
  if(item.assertValid && !valid) throw Error(vendor+' valid vector rejected');
  const mapped = adapter.map({headers:item.headers,body:item.body});
  fixtures.push({vendor,pythonAdapter,env,name:item.name,options:item.options,request:{headers:item.headers,rawBody:item.rawBody},body:item.body,expected:{valid,mapped}});
 }
}
const output = {sourceCommit:pin,fixtures};
const target=path.join(__dirname,'fixtures/webhooks.json');
if(mode==='--update') fs.writeFileSync(target,JSON.stringify(output,null,2)+'\n');
else if(JSON.stringify(JSON.parse(fs.readFileSync(target,'utf8')))!==JSON.stringify(output)) throw Error('Webhook fixtures differ from actual TS source');
console.log(`Verified ${fixtures.length} actual TypeScript webhook vectors across ${Object.keys(metadata).length} adapters.`);
