import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {inspect,sample,audit} from './check.mjs';
const load=()=>JSON.parse(readFileSync(sample));
const get=(b,id)=>b.entry.find(e=>e.resource.id===id).resource;
const row=(b,id)=>audit(b).find(r=>r.request==='ServiceRequest/'+id);

test('agrees with the published report and preserves referrals without records',()=>{
  const x=inspect(sample);
  assert.deepEqual(x,JSON.parse(readFileSync(new URL('result.json',import.meta.url))));
  assert.equal(x.passed,2);
  assert.deepEqual(x.rows.map(r=>r.review),['none','referral coordinator','receiving desk','none','receiving desk','referral coordinator','receiving desk','integration lead']);
  assert.deepEqual(x.rows[5].issues,['missing-task','no-booking']);
  assert.equal(x.rows[7].owner,null);
  assert.equal(x.rows[4].bookedIds.length,2);
  assert.deepEqual(x.rows[6].issues,['no-booking','unresolved-status']);
});
test('order independent and read only',()=>{
  const b=load(),snapshot=structuredClone(b);
  const rows=audit(b);
  assert.deepEqual(b,snapshot);
  b.entry.reverse();
  assert.deepEqual(audit(b),rows);
});
test('a receipt is insufficient until the receiving team accepts',()=>{
  const b=load();
  assert.equal(row(b,'r2').owner,null);
  get(b,'t2').status='accepted';
  assert.deepEqual(row(b,'r2').issues,[]);
  get(b,'t2').status='in-progress';
  assert.equal(row(b,'r2').owner,'Organization/intake');
  delete get(b,'t2').owner;
  assert.deepEqual(row(b,'r2').issues,['acceptance-unproven']);
});
test('do not hide a second active task',()=>{
  const b=load();
  get(b,'t2').focus.reference='ServiceRequest/r1';
  get(b,'t2').for.reference='Patient/p1';
  assert.deepEqual(row(b,'r1').issues,['multiple-tasks']);
  assert.deepEqual(row(b,'r2').issues,['missing-task']);
});
test('reinstating a cancelled slot creates a conflict',()=>{
  const b=load();
  get(b,'a4a').status='booked';
  assert.deepEqual(row(b,'r4').issues,['multiple-bookings']);
});
test('same number of bookings, different result',()=>{
  const b=load();
  get(b,'a5b').basedOn[0].reference='ServiceRequest/r3';
  get(b,'a5b').participant[0].actor.reference='Patient/p3';
  assert.equal(audit(b).filter(r=>r.issues.length===0).length,4);
});
test('catch mismatched subjects on history or task',()=>{
  const b=load();
  get(b,'a4a').participant[0].actor.reference='Patient/p2';
  get(b,'t1').for.reference='Patient/p2';
  for(const id of ['r4','r1'])assert.deepEqual(row(b,id).issues,['subject-mismatch']);
});
test('check duration and acceptance',()=>{
  const b=load();
  get(b,'a1a').participant[0].status='declined';
  get(b,'a4b').end=get(b,'a4b').start;
  for(const id of ['r1','r4'])assert.deepEqual(row(b,id).issues,['check-booking']);
});
for (const [reason,change] of Object.entries({
  'duplicate resource':b=>b.entry.push(b.entry[0]),
  'empty bundle':b=>b.entry=[],
  'paged collection':b=>b.link=[{relation:'next',url:'https://example.org/page'}],
  'search results':b=>b.type='searchset',
  'foreign ID':b=>b.entry[0].fullUrl='https://example.net/a',
  'missing patient':b=>get(b,'t3').for.reference='Patient/missing',
  'unknown owner':b=>get(b,'t4').owner.reference='Organization/missing',
  'multi-referral':b=>get(b,'a4b').basedOn.push({reference:'ServiceRequest/r1'}),
  'missing referral':b=>get(b,'a4b').basedOn[0].reference='ServiceRequest/missing',
  'historical request':b=>get(b,'r5').status='revoked',
  'unreferenced participant':b=>delete get(b,'a1a').participant[0].actor,
  'unexpected resource':b=>get(b,'p1').resourceType='Person',
  'mixed namespace':b=>get(b,'a1a').participant[0].actor.reference='https://example.org/fhir/Patient/p1'
})) test('reject '+reason,()=>{
 const b=load(); change(b); assert.throws(()=>audit(b));
});

test('explicit positive flags and matching reference types keep the original result',()=>{
  const b=load();
  get(b,'r1').doNotPerform=false;
  get(b,'p1').active=true;
  get(b,'p1').deceasedBoolean=false;
  get(b,'intake').active=true;
  get(b,'t1').owner.type='Organization';
  get(b,'a1a').participant[0].actor.type='Patient';
  assert.deepEqual(audit(b),audit(load()));
});
test('valid codes may still leave acceptance unproven',()=>{
  for (const [field,value] of [['intent','unknown'],['intent','proposal'],['status','ready']]) {
    const b=load();
    get(b,'t1')[field]=value;
    assert.deepEqual(row(b,'r1').issues,['acceptance-unproven']);
  }
});
for (const [reason,change] of Object.entries({
  'negated order':b=>get(b,'r1').doNotPerform=true,
  'ambiguous negation':b=>get(b,'r1')._doNotPerform={id:'unknown'},
  'string negation':b=>get(b,'r1').doNotPerform='false',
  'inactive desk':b=>get(b,'intake').active=false,
  'inactive patient':b=>get(b,'p1').active=false,
  'linked patient':b=>get(b,'p1').link=[{type:'replaced-by',other:{reference:'Patient/p2'}}],
  'deceased patient':b=>get(b,'p1').deceasedBoolean=true,
  'partial export':b=>b.meta={tag:[{code:'SUBSETTED'}]},
  'contained booking':b=>get(b,'r1').contained=[{...structuredClone(get(b,'a1a')),id:'local',basedOn:[{reference:'#'}]}],
  'contained task':b=>get(b,'r1').contained=[{...structuredClone(get(b,'t1')),id:'local',focus:{reference:'#'}}],
  'unspecified rules':b=>b._implicitRules={id:'special'},
  'unhandled rules':b=>b.implicitRules='https://example.org/special',
  'nested modifier':b=>get(b,'a1a').participant[0].modifierExtension=[{url:'https://example.org/special',valueBoolean:true}],
  'conflicting type':b=>get(b,'t1').owner.type='Patient',
  'unresolved second actor':b=>get(b,'a1a').participant.push({actor:{identifier:{value:'p5'}},status:'accepted'}),
  'misspelled receipt':b=>get(b,'t2').status='recieved',
  'unsupported task intent':b=>get(b,'t2').intent='directive',
  'invalid appointment status':b=>get(b,'a4a').status='canceled',
  'invalid participant status':b=>get(b,'a4a').participant[0].status='unknown'
})) test('withhold report for '+reason,()=>{
  const b=load();
  change(b);
  assert.throws(()=>audit(b),/^Error: Unsupported /);
});
