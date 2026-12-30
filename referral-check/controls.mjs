// Only the repository's fictional example. Never read a user path or send data.
import {readFileSync} from 'node:fs';
import {audit, sample} from './check.mjs';

const changes = [
  ['Request says not to perform', ({r1})=>r1.doNotPerform=true],
  ['Replaced patient identifier', ({p1})=>p1.link=[{type:'replaced-by',other:{reference:'Patient/p2'}}]],
  ['Partial export marked SUBSETTED', ({t1})=>t1.meta={tag:[{system:'http://terminology.hl7.org/CodeSystem/v3-ObservationValue',code:'SUBSETTED'}]}],
  ['Task.owner has conflicting type', ({t1})=>t1.owner.type='Patient'],
  ['Unknown modifier on Task', ({t1})=>t1.modifierExtension=[
    {url:'https://example.org/StructureDefinition/acceptance-void',valueBoolean:true}]],
  ['Participant without a resolvable actor', ({a1a})=>a1a.participant.push(
    {actor:{type:'Patient',identifier:{value:'p5'}},status:'accepted'})],
  ['Unknown receipt status', ({t2})=>t2.status='recieved'],
  ['Unknown participant status on cancelled appointment', ({a4a})=>a4a.participant[0].status='invalid']
];
const fixture=()=>JSON.parse(readFileSync(sample));
const base=JSON.stringify(audit(fixture()));
let ignored=0;
for (const [label,change] of changes) {
  const b=fixture();
  change(Object.fromEntries(b.entry.map(({resource:r})=>[r.id,r])));
  try {
    const result=audit(b);
    console.log(label,JSON.stringify(result)===base?'UNCHANGED REPORT':'SCORED',result.length);
    ignored++;
  } catch (err) {
    if (!/^Unsupported (negative request|patient identity|partial record|reference type|modifier|participant|Task status|participant status)/.test(err.message)) throw err;
    console.log(label,'INCONCLUSIVE');
  }
}
if(ignored) process.exitCode=1;
