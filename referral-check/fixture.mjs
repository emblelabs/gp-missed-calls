// Build fictional R4 resources for a single test day. No patient data, imports or network.
import {writeFileSync} from 'node:fs';
const rows=[];
const add=(resourceType,id,props)=>rows.push({resource:{resourceType,id,...props}});
const ref=reference=>({reference});
add('Organization','intake',{name:'Test referral desk'});
for (const [i,status,slots] of [
  [1,'accepted',['booked']], [2,'received',['booked']], [3,'accepted',['cancelled']],
  [4,'accepted',['cancelled','booked']], [5,'accepted',['booked','booked']],
  [6,null,[]], [7,'accepted',['pending']], [8,'accepted',['booked']]
]) {
 const person=ref('Patient/p'+i), request=ref('ServiceRequest/r'+i);
 add('Patient','p'+i,{});
 add('ServiceRequest','r'+i,{intent:'order',status:'active',subject:person,code:{text:'Test referral'}});
 if(status) add('Task','t'+i,{intent:'order',status,focus:request,for:person,owner:ref('Organization/intake')});
 slots.forEach((s,k)=>{
   const who=i===8?ref('Patient/p1'):person;
   const hour=String(i+9).padStart(2,'0');
   const minute=k?'30':'00', end=k?'45':'15';
   add('Appointment','a'+i+String.fromCharCode(97+k),{status:s,basedOn:[request],
      start:'2027-01-11T'+hour+':'+minute+':00Z',end:'2027-01-11T'+hour+':'+end+':00Z',
      participant:[{actor:who,status:s==='pending'?'needs-action':'accepted'}]});
 });
}
for(const row of rows) row.fullUrl='https://example.org/fhir/'+row.resource.resourceType+'/'+row.resource.id;
writeFileSync(new URL('../skills/fhir-referral-handoff/references/referrals.json',import.meta.url),
  JSON.stringify({resourceType:'Bundle',type:'collection',entry:rows},null,2)+'\n');
