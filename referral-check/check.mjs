// Narrow, read-only adapter for a complete, synthetic R4 referral snapshot.
// Never fetch an external reference. The source file stays on this machine.
import { readFileSync, lstatSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';
import { indexStructureDefinitionBundle, validateResource, evalFhirPath } from '@medplum/core';
import { readJson } from '@medplum/definitions';

for (const name of ['profiles-types','profiles-resources']) {
  indexStructureDefinitionBundle(readJson('fhir/r4/'+name+'.json'));
}
class ExportError extends Error {}
const requireShape=(valid,msg)=>{ if(!valid) throw new ExportError(msg) };
const one=(a)=>Array.isArray(a)&&a.length===1;
const path=(x,expr)=>evalFhirPath(expr,x);
const wanted=['ServiceRequest','Task','Appointment','Patient','Organization'];
export const sample=new URL('../skills/fhir-referral-handoff/references/referrals.json',import.meta.url);
// This is a narrow administrative export contract, not a general FHIR validator.
// Read the four required bindings from the pinned R4 tables. Task.intent has
// both a complete code system and a restricted subset of request-intent.
function requiredBindings() {
  const definitions=readJson('fhir/r4/valuesets.json').entry.map(e=>e.resource);
  const codes=id=>{
    const vs=definitions.find(r=>r.resourceType==='ValueSet' && r.id===id);
    requireShape(vs?.compose?.include?.length && !vs.compose.exclude,'Check R4 value set.');
    const values=new Set();
    for(const part of vs.compose.include) {
      requireShape(!part.filter && !part.valueSet,'Unsupported binding filter.');
      const items=part.concept ?? definitions.find(r=>r.resourceType==='CodeSystem' && r.url===part.system)?.concept;
      requireShape(items?.length,'Check R4 code list.');
      for(const item of items) values.add(item.code);
    }
    return values;
  };
  return {task:codes('task-status'),intent:codes('task-intent'),
    appointment:codes('appointmentstatus'),participant:codes('participationstatus')};
}
const allowed=requiredBindings();

function requireCompleteSnapshot(bundle) {
  const pending=[bundle];
  while(pending.length) {
    const value=pending.pop();
    if(!value || typeof value!=='object')continue;
    requireShape(!Object.hasOwn(value,'modifierExtension'),'Unsupported modifier extension.');
    requireShape(!Object.hasOwn(value,'contained'),'Unsupported contained resource. Use top-level records.');
    requireShape(!Object.hasOwn(value,'implicitRules') && !Object.hasOwn(value,'_implicitRules'),'Unsupported implicit rules.');
    requireShape(!value.meta?.tag?.some(t=>t?.code==='SUBSETTED'),'Unsupported partial record.');
    for(const child of Object.values(value))if(child && typeof child==='object')pending.push(child);
  }
}
function requireSupportedRecord(r) {
  if(r.resourceType==='ServiceRequest'){
    requireShape(!Object.hasOwn(r,'_doNotPerform') &&
      (!Object.hasOwn(r,'doNotPerform') || r.doNotPerform===false),'Unsupported negative request or unclear instruction.');
  }
  if(r.resourceType==='Patient'||r.resourceType==='Organization'){
    requireShape(!Object.hasOwn(r,'_active') && (!Object.hasOwn(r,'active')||r.active===true),
      'Unsupported inactive or unclear participant.');
  }
  if(r.resourceType==='Patient'){
    requireShape(!['link','_deceasedBoolean','_deceasedDateTime','deceasedDateTime'].some(k=>Object.hasOwn(r,k)) &&
      (!Object.hasOwn(r,'deceasedBoolean')||r.deceasedBoolean===false),'Unsupported patient identity or status.');
  }
  if(r.resourceType==='Task'){
    requireShape(allowed.task.has(r.status),'Unsupported Task status.');
    requireShape(allowed.intent.has(r.intent),'Unsupported Task intent.');
  }
  if(r.resourceType==='Appointment'){
    requireShape(allowed.appointment.has(r.status),'Unsupported Appointment status.');
    requireShape(Array.isArray(r.participant) && r.participant.every(p=>allowed.participant.has(p?.status)),
      'Unsupported participant status.');
  }
}
export function audit(bundle) {
  requireShape(bundle?.resourceType==='Bundle' && bundle.type==='collection' && !bundle.link?.length &&
    Array.isArray(bundle.entry) && bundle.entry.length>0 && bundle.entry.length<=1000,
    'Expected one complete, unpaged R4 collection of up to 1,000 records.');
  requireCompleteSnapshot(bundle);
  const byId=new Map();
  for(const entry of bundle.entry) {
    const r=entry?.resource;
    requireShape(wanted.includes(r?.resourceType) && typeof r.id==='string' && /^[A-Za-z0-9.-]{1,64}$/.test(r.id),
      'Unsupported resource type or missing logical ID.');
    const id=r.resourceType+'/'+r.id;
    requireShape(!byId.has(id) && entry.fullUrl==='https://example.org/fhir/'+id,
      'Duplicate resource or unexpected test namespace.');
    requireSupportedRecord(r);
    requireShape(!validateResource(r).length,'One resource failed the Medplum R4 structural check.');
    byId.set(id,r);
  }
  requireShape(!validateResource(bundle).length,'R4 bundle structure failed.');
  function link(rel,type) {
    const id=rel?.reference;
    requireShape(rel && !Object.hasOwn(rel,'_type') && (!Object.hasOwn(rel,'type')||rel.type===type),
      'Unsupported reference type. Check the declared and linked types.');
    requireShape(typeof id==='string' && id.startsWith(type+'/') && byId.has(id),
      'Broken, external or unsupported reference. Review the export.');
    return id;
  }
  const groups=new Map();
  for(const [id,r] of byId) if(r.resourceType==='ServiceRequest') {
    requireShape(r.status==='active'&&r.intent==='order','Expected active orders only.');
    groups.set(id,{person:link(r.subject,'Patient'),tasks:[],slots:[],mismatch:false});
  }
  requireShape(groups.size>0,'No referrals.');
  for(const [id,r] of byId) {
    if(r.resourceType==='Task'){
      const g=groups.get(link(r.focus,'ServiceRequest'));
      if(link(r.for,'Patient')!==g.person) g.mismatch=true;
      if(r.owner) link(r.owner,'Organization');
      g.tasks.push(r);
    } else if(r.resourceType==='Appointment'){
      requireShape(one(r.basedOn),'Expected exactly one referral per appointment.');
      const g=groups.get(link(r.basedOn[0],'ServiceRequest'));
      requireShape(one(r.participant),'Unsupported participant count. Expected one test patient.');
      if(link(r.participant[0].actor,'Patient')!==g.person) g.mismatch=true;
      g.slots.push(r);
    }
  }
  const cases=[];
  for(const [request,{tasks,slots,mismatch}] of groups) {
    const issues=[];
    const owned=tasks.filter(t=>t.intent==='order' && path(t,"status = 'accepted' or status = 'in-progress'")[0] && t.owner?.reference);
    const booked=slots.filter(a=>path(a,"status = 'booked'")[0]);
    if(mismatch)issues.push('subject-mismatch');
    if(!one(tasks))issues.push(tasks.length?'multiple-tasks':'missing-task');
    else if(!one(owned))issues.push('acceptance-unproven');
    if(!one(booked))issues.push(booked.length?'multiple-bookings':'no-booking');
    else {
      const event=booked[0], p=event.participant[0];
      if(p.status!=='accepted'||!(Date.parse(event.end)>Date.parse(event.start))) issues.push('check-booking');
    }
    if(slots.some(a=>!['booked','cancelled'].includes(a.status))) issues.push('unresolved-status');
    const owner=one(tasks)&&one(owned)&&!mismatch?owned[0].owner.reference:null;
    cases.push({request,taskIds:tasks.map(t=>t.id).sort(),owner,bookedIds:booked.map(a=>a.id).sort(),
      issues,review:!issues.length?'none':mismatch?'integration lead':owner?'receiving desk':'referral coordinator'});
  }
  return cases.sort((a,b)=>a.request.localeCompare(b.request,'en'));
}
export function inspect(file) {
  const stat=lstatSync(file);
  requireShape(stat.isFile()&&stat.size>0&&stat.size<=1048576,'Expected a regular file up to 1 MiB.');
  const raw=readFileSync(file);
  const rows=audit(JSON.parse(raw));
  return {schema:'emble-referral-review/1',fixtureSha256:createHash('sha256').update(raw).digest('hex'),
    context:'Synthetic R4 collection, declared complete by operator. No live system or identity verified.',
    records:rows.length,passed:rows.filter(r=>r.issues.length===0).length,rows};
}
if(process.argv[1] && pathToFileURL(resolve(process.argv[1])).href===import.meta.url) {
  try {
    requireShape(process.argv.length<=3,'Expected zero or one local test file.');
    const result=inspect(process.argv[2]??sample);
    console.log(JSON.stringify(result,null,2));
  } catch(e) {
    console.error('Inconclusive. '+(e instanceof ExportError?e.message:'Check the test file and schema.'));
    process.exitCode=2;
  }
}
