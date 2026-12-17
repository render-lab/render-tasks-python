/** Run shared fixtures against a checkout of the pinned TS source, with no network.
 * node scripts/check_ts_contracts.cjs SOURCE_CHECKOUT TYPESCRIPT_MODULE [--update]
 * Install TypeScript in a temporary tools directory; no TS runtime ships in Python.
 */
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const cp = require('node:child_process');
const [source, compiler, mode, batch = "batch1", vendorModule] = process.argv.slice(2);
const ts = require(path.resolve(compiler));
const parity = JSON.parse(fs.readFileSync(path.join(__dirname, '../parity.json')));
// A mixed historical batch can be replayed for one newly ported pack using
// ONLY_PACK=http. Keep unrelated fixtures pinned to their historical source.
const reviewedPacks = {
  'batch4-render': 'render',
  'batch5-agent': 'agent',
  'batch5-notion': 'notion',
};
const onlyPack = process.env.ONLY_PACK || reviewedPacks[batch];
const pinned = onlyPack
  ? parity.packages.find(pkg => pkg.sourceDistribution === '@render-lab/tasks-' + onlyPack)?.typescriptCommit
  : parity.sourceCommit;
if (!pinned || cp.execFileSync('git', ['rev-parse', 'HEAD'], {cwd:source, encoding:'utf8'}).trim() !== pinned) throw Error('TS checkout does not match parity.json');
const fixtureFile = path.join(__dirname, `fixtures/${batch}.json`);
const allFixtures = JSON.parse(fs.readFileSync(fixtureFile));
const fixtures = allFixtures.filter(f => !onlyPack || (f.sourcePack || f.task.split('.')[0]) === onlyPack);
if (!fixtures.length) throw Error('No matching fixtures');
(async()=>{
 for (const fixture of fixtures) {
  const policies={}, calls=[], sdkCalls=[], responses=structuredClone(fixture.responses || []), sdk=structuredClone(fixture.sdk || []), cache=new Map();
  const env = {...allFixtures[0].environment, ...(fixture.environment || {})};
  async function fetch(url,init={}) {
   const res = responses.shift(); if (!res) throw Error('Unexpected TS request '+url);
   const headers=batch==='batch1'?Object.fromEntries(Object.entries(init.headers||{}).map(([k,v])=>[k.toLowerCase(),v])):Object.fromEntries(new Headers(init.headers||{}).entries());
   let body; if (init.body !== undefined && !(Buffer.isBuffer(init.body)&&init.body.length===0)) {try{body=JSON.parse(init.body);}catch{body=init.body;}}
   if(init.body instanceof FormData) {
     body=[];for(const [name,value] of init.body.entries())body.push(typeof value==='string'?{name,value}:{name,filename:value.name.replace(/^blob_\d+$/, "blob_0"),contentType:value.type,base64:Buffer.from(await value.arrayBuffer()).toString('base64')});
   }
   if(Buffer.isBuffer(body)||ArrayBuffer.isView(body))body=Buffer.from(body).toString('utf8');
   if(fixture.realSdk)for(const key of Object.keys(headers))if(key==='user-agent'||key==='x-stripe-client-user-agent'||key==='content-length'||key.startsWith('x-stainless-')||key.startsWith('x-fern-'))delete headers[key];
   if(fixture.realSdk && headers['content-type']?.startsWith('multipart/form-data') && !(init.body instanceof FormData)) {
     const chunks=[];if(Buffer.isBuffer(init.body))chunks.push(init.body);else for await(const chunk of init.body)chunks.push(Buffer.from(chunk));
     const form=await new Response(Buffer.concat(chunks),{headers:{'content-type':headers['content-type']}}).formData();
     body=[];for(const [name,value] of form.entries())body.push(typeof value==='string'?{name,value}:{name,filename:value.name,contentType:value.type,base64:Buffer.from(await value.arrayBuffer()).toString('base64')});
   }
   if((fixture.realSdk && headers['content-type']?.startsWith('multipart/form-data')) || init.body instanceof FormData)delete headers['content-type'];
   calls.push({url,method:init.method||'GET',headers,...(body !== undefined ? {body} : {})});
   if(fixture.realSdk || fixture.task === "http.download")return new Response(res.base64 ? Buffer.from(res.base64,'base64') : res.text ?? JSON.stringify(res.json),{status:res.status||200,headers:res.headers||{'content-type':'application/json'}});
   return {ok:(res.status||200)<300 && (res.status||200)>=200,status:res.status||200,url:res.url||url,headers:new Headers(res.headers||{}),text:async()=>res.text ?? JSON.stringify(res.json),json:async()=>{if('json' in res)return res.json;return JSON.parse(res.text);}};
  }
  function hydrate(value) {
   if(value === null || typeof value !== 'object')return value;
   if(value.$date)return new Date(value.$date);
   for(const key of Object.keys(value)) {
    if(key==='issues' && value[key]?.nodes){const connection=value[key];value[key]=async(...args)=>{sdkCalls.push({method:'issues',args});return connection;};}
    else value[key]=hydrate(value[key]);
   }
   return value;
  }
  function proxy(parts=[]) {
   return new Proxy(function(){},{get:(_,key)=>key==='then'?undefined:proxy([...parts,key]),apply:(_,self,args)=>{
    if(fixture.task==='postgres.migrate' && parts.join('.')==='withMigrationLock')return args[0](proxy());
    const item=sdk.shift(); const name=parts.join('.'); if(!item || item.method!==name)throw Error('Unexpected SDK call '+name+' expected '+item?.method);
    sdkCalls.push({method:name,args:fixture.agentTools?JSON.parse(JSON.stringify(args)):args});if(item.error){const error=new Error(item.error.message);Object.assign(error,item.error);throw error;}if(name==='connect' && fixture.task.startsWith('e2b.'))return Promise.resolve(proxy(['sandbox']));if(name==='patch')return proxy(['patch']);if(name.startsWith('list') && fixture.task.startsWith('langsmith.'))return (async function*(){yield* item.result;})();return Promise.resolve(hydrate(item.result));
   }});
  }
  class FixedDate extends Date { constructor(...args){super(...(args.length?args:['2026-09-04T00:00:00.000Z']));} static now(){return 1788480000000;} }
  function load(filename) {
   filename=path.resolve(filename);if(cache.has(filename))return cache.get(filename).exports;
   const module={exports:{}};cache.set(filename,module);
   const text=fs.readFileSync(filename,'utf8');
   const code=ts.transpileModule(text.replaceAll('import.meta.url',JSON.stringify(filename)),{compilerOptions:{module:ts.ModuleKind.CommonJS,esModuleInterop:false,target:ts.ScriptTarget.ES2022}}).outputText;
   function requireLocal(name) {
    if(fixture.agent && name==='@render-lab/tasks-llm')return {DEFAULT_MODEL:'anthropic/claude-opus-4-8',extractJson:load(path.join(source,'packages/tasks-llm/src/json.ts')).extractJson,completeImpl:async(ctx,input)=>proxy(['complete'])(input)};

    if(fixture.llm && name==='ajv')return require(path.resolve(source,'packages/tasks-llm/node_modules/ajv'));
    if(fixture.llm && name==='./chat.js')return {DEFAULT_MODEL:'anthropic/claude-opus-4-8',defaultDeps:{chat:proxy(['chat']),structured:proxy(['structured'])},structured:proxy(['structured'])};
    if(fixture.llm && name==='./embedding.js')return {DEFAULT_EMBED_MODEL:'openai/text-embedding-3-small',defaultEmbedDeps:{embed:proxy(['embed'])}};

    if(name==='@renderinc/sdk/workflows')return {task:(options,fn)=>{policies[options.name]=options.retry||{maxRetries:0,waitDurationMs:0};return fn;}};
    if(name==='@octokit/rest'){const Real=require(path.resolve(vendorModule)).Octokit;return {Octokit:class{constructor(config){return new Real({...config,request:{fetch},log:{debug(){},info(){},warn(){},error(){}}});}}};}
    if(name==='@notionhq/client'){const Real=require(path.resolve(vendorModule)).Client;return {Client:class{constructor(config){return new Real({...config,fetch});}}};}
    if(name==='stripe'){const Real=require(path.resolve(vendorModule));return {default:class{constructor(key,config){return new Real(key,{...config,httpClient:Real.createFetchHttpClient(fetch)});}}};}
    if(name==='twilio') {
      const real=require(path.resolve(vendorModule));
      const client=(sid,token,config)=>real(sid,token,{...config,httpClient:{request:async options=>{
       const url=new URL(options.uri);for(const [k,v] of Object.entries(options.params||{}))for(const item of Array.isArray(v)?v:[v])url.searchParams.append(k,String(item));
       const body=new URLSearchParams();for(const [k,v] of Object.entries(options.data||{}))for(const item of Array.isArray(v)?v:[v])body.append(k,String(item));
       const response=await fetch(url.toString(),{method:options.method.toUpperCase(),headers:{...options.headers,Authorization:'Basic '+Buffer.from(options.username+':'+options.password).toString('base64')},...(body.size?{body:body.toString()}:{})});
       return {statusCode:response.status,body:await response.text(),headers:Object.fromEntries(response.headers)};
      }}});
      Object.assign(client,real);return {default:client};
    }
    if(name==='@e2b/code-interpreter')return {Sandbox:new Proxy({}, {get:(_,key)=>key==='list'?((...args)=>({nextItems:()=>proxy(['list'])(...args)})):proxy([key])})};
    if(name==='@elevenlabs/elevenlabs-js'){const Real=require(path.resolve(vendorModule)).ElevenLabsClient;return {ElevenLabsClient:class{constructor(config){return new Real({...config,fetch});}}};}
    if(name==='cloudinary') {
      const https=require('node:https');const {Writable,Readable}=require('node:stream');
      https.request=(options, callback)=>{
       const chunks=[];const request=new Writable({write(chunk,encoding,done){chunks.push(Buffer.from(chunk));done();},final(done){
        fetch('https://'+(options.hostname||options.host)+(options.port?':'+options.port:'')+options.path,{method:options.method,headers:{...options.headers,...(options.auth?{Authorization:'Basic '+Buffer.from(options.auth).toString('base64')}:{})},body:Buffer.concat(chunks)}).then(async response=>{
         const incoming=Readable.from([Buffer.from(await response.arrayBuffer())]);incoming.statusCode=response.status;incoming.headers=Object.fromEntries(response.headers);callback(incoming);done();
        }).catch(error=>request.destroy(error));
       }});request.setTimeout=()=>request;return request;
      };
      const real=require(path.resolve(vendorModule));real.utils.timestamp=()=>1788480000;return real;
    }
    if(name==='@browserbasehq/sdk'){const real=require(path.resolve(vendorModule));return {...real,default:class{constructor(config){return new real.default({...config,fetch});}}};}
    if(name==='playwright-core')return {chromium:{connectOverCDP:async()=>({contexts:()=>[{pages:()=>[{
      goto:async()=>{},locator:()=>({click:async()=>{},fill:async()=>{},press:async()=>{},selectOption:async()=>{},waitFor:async()=>{},innerText:async()=>fixture.browser.text}),keyboard:{press:async()=>{}},screenshot:async()=>Buffer.from(fixture.browser.base64,'base64'),url:()=>fixture.browser.url,title:async()=>fixture.browser.title
    }]}],close:async()=>{}})}};
    if(name==='replicate')return {default:require(path.resolve(vendorModule))};
    if(name==='@render-lab/media-contract')return load(path.join(source,'packages/media-contract/src/index.ts'));
    if(name==='@render-lab/tasks-core')return load(path.join(source,'packages/tasks-core/src/index.ts'));
    if(name==='@pinecone-database/pinecone') {if(!vendorModule)throw Error('Pass installed Pinecone SDK path as final argument');const Real=require(path.resolve(vendorModule)).Pinecone;return {Pinecone:class{constructor(config){return new Real({...config,fetchApi:fetch});}}};}
    if(name==='pg')return {Pool:class{constructor(){return proxy();}}};
    if(name==='ioredis')return {Redis:class{constructor(){return proxy();}}};
    if(name==='exa-js')return {Exa:class{constructor(){return proxy();}}};
    if(name==='node:module' && fixture.task.startsWith('langsmith.'))return {createRequire:()=>()=>({Client:class{constructor(){return proxy();}}})};
    if(name==='@sanity/client')return {createClient:()=>proxy()};
    if(name==='@linear/sdk')return {LinearClient:class {constructor(){return proxy();}}};
    if(name==='@hubspot/api-client')return {Client:class {constructor(){return proxy();}}};
    if(name.startsWith('.'))return load(path.resolve(path.dirname(filename),name.replace(/\.js$/,'.ts')));
    if(name.startsWith('node:'))return require(name);
    throw Error('Unexpected dependency '+name);
   }
   const context={module,exports:module.exports,require:requireLocal,process:{env},fetch,Buffer,URL,URLSearchParams,TextEncoder,Headers,FormData,Blob,Error,TypeError,Date:FixedDate,console};
   vm.runInNewContext(code,context,{filename});return module.exports;
  }
  const [pack,operation]=fixture.task.split('.');
  const exports=load(path.join(source,`packages/tasks-${fixture.sourcePack || pack}/src/${fixture.sourceFile || operation+'.ts'}`));
  const agentDeps=fixture.agentTools?{step:proxy(['step']),tools:Object.fromEntries(fixture.agentTools.map(spec=>[spec.name,{spec,run:async(ctx,args)=>proxy(['tool:'+spec.name])(args)}]))}:undefined;
  const ctx={run:async(fn,...args)=>fn(ctx,...args)};
  let expected;
  try { expected={output:JSON.parse(JSON.stringify(await exports[fixture.implExport || operation+'Impl'](...(fixture.noInput?[ctx]:[ctx,fixture.input,...(agentDeps?[agentDeps]:fixture.injectPort?[{[fixture.injectPort]:proxy()}]:[])]))))}; }
  catch(error) { expected={error:error.message}; }
  if(responses.length || sdk.length)throw Error(fixture.id+': unconsumed responses '+JSON.stringify(expected));
  if(batch!=='batch1')expected.retry=policies[fixture.task];
  expected.requests=calls;expected.sdkCalls=JSON.parse(JSON.stringify(sdkCalls));
  if(mode==='--update')fixture.expected=expected;
  else if(JSON.stringify(fixture.expected)!==JSON.stringify(expected))throw Error(fixture.id+': baseline changed\n'+JSON.stringify(expected));
 }
 if(mode==='--update')fs.writeFileSync(fixtureFile,JSON.stringify(allFixtures,null,2)+'\n');
 console.log(`Verified ${fixtures.length} fixtures against TS ${pinned}`);
})().catch(error=>{console.error(error);process.exitCode=1;});
