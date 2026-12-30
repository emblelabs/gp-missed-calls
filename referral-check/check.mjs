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
const requireShape=(valid,msg)=>{ if(!valid) throw Error(msg) };
const one=(a)=>Array.isArray(a)&&a.length===1;
const path=(x,expr)=>evalFhirPath(expr,x);
const wanted=['ServiceRequest','Task','Appointment','Patient','Organization'];
export const sample=new URL('../skills/fhir-referral-handoff/references/referrals.json',import.meta.url);
export function audit(bundle) {
  requireShape(bundle?.resourceType==='Bundle' && bundle.type==='collection' && !bundle.link?.length &&
    Array.isArray(bundle.entry) && bundle.entry.length>0 && bundle.entry.length<=1000,
    'Expected one complete, unpaged R4 collection of up to 1,000 records.');
  const byId=new Map();
  for(const entry of bundle.entry) {
    const r=entry?.resource;
    requireShape(wanted.includes(r?.resourceType) && typeof r.id==='string' && /^[A-Za-z0-9.-]{1,64}$/.test(r.id),
      'Unsupported resource type or missing logical ID.');
    const id=r.resourceType+'/'+r.id;
    requireShape(!byId.has(id) && entry.fullUrl==='https://example.org/fhir/'+id,
      'Duplicate resource or unexpected test namespace.');
    requireShape(!validateResource(r).length,'One resource failed the Medplum R4 structural check.');
    byId.set(id,r);
  }
  requireShape(!validateResource(bundle).length,'R4 bundle structure failed.');
  function link(rel,type) {
    const id=rel?.reference;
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
      const patient=r.participant.filter(p=>p.actor?.reference?.startsWith('Patient/'));
      requireShape(one(patient),'Expected one patient participant.');
      if(link(patient[0].actor,'Patient')!==g.person) g.mismatch=true;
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
      const event=booked[0], p=event.participant.find(p=>p.actor?.reference?.startsWith('Patient/'));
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
    console.error('Inconclusive. '+(/^(Expected|Broken|R4 |Duplicate|Unsupported|One resource|No referrals)/.test(e.message)?e.message:'Check the test file and schema.'));
    process.exitCode=2;
  }
}
