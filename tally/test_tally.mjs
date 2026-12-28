import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import vm from 'node:vm'
const html=readFileSync(new URL('./gp-call-tally.html',import.meta.url),'utf8')
const [core,ui]=Array.from(html.matchAll(/<script>([\s\S]*?)<\/script>/g),m=>m[1])
const ctx=vm.createContext({})
const {example,compare,advice}=vm.runInContext(core+';({example,compare,advice})',ctx)
const demo=example()
const blank=demo.split('\n').slice(1).map(line=>line.split(',').slice(0,2).join(',')+','.repeat(13))
const header=demo.split('\n')[0]
const monday=demo.split('\n').filter(line=>line.includes('Monday'))
const template=[header,...monday.map(line=>'Example '+line.toLowerCase().replace('monday','Monday')),...blank].join('\n')
const zero=demo.replace('40,29,6,3,1,1,0,7,3,15,4,','0,0,0,0,0,0,0,0,0,0,0,0')
test('real template and only example rows are excluded',()=>{
  if(process.env.TALLY_CSV)assert.equal(readFileSync(process.env.TALLY_CSV,'utf8').trimEnd(),template)
  assert.throws(()=>compare(template),/No completed/)
  const csv=[header,...template.split('\n').slice(1,3),...demo.split('\n').slice(1)].join('\n')
  assert.equal(compare(csv).totals[0].attempts,40)
  assert.equal(compare('\uFEFF'+csv.replaceAll('\n','\r\n')).totals[1].missed,9)
})
test('example, blank close and zero attempts',()=>{
 const {totals}=compare(demo)
 assert.equal(totals[0].rate,.225)
 assert.equal(totals[1].rate,.25)
 assert.equal(totals[0].close,null)
 assert.match(advice(totals)[0],/misses unchanged/)
 assert.equal(compare(zero).totals[0].close,0)
 assert.equal(compare(zero).totals[0].rate,null)
})
test('five matched days pooled by volume, closing stock is not summed',()=>{
 const csv=demo.split('\n').map((line,i)=>i===0?line:line.split(',').slice(0,2).join(',')+',08:30-09:00,'+(i===1?'40,29,6,3,1,1,0,7,3,15,4,1':'10,10,0,0,0,0,0,0,0,0,10,2')).join('\n')
 const {active,totals}=compare(csv)
 assert.equal(active.length,5)
 assert.equal(totals[0].rate,9/80)
 assert.equal(totals[0].close,2)
 assert.equal(totals[1].close,2)
})
test('unmatched shifts, missing days and reconciliations',()=>{
 for(const [old,next] of [['08:30','08:00'],['40,29','41,29'],['15,4','15,3'],['Tuesday','Monday'],['09:00','07:30'],['40,29',',29']]) assert.throws(()=>compare(demo.replace(old,next)))
 assert.throws(()=>compare(demo.split('\n').slice(0,-1).join('\n')))
})
test('free text, formulas, non-integers and oversize counts rejected with no echoes',()=>{
 for(const term of ['=1+1','+4','@a','-1','5.1','4e1','Mira','1000000']){
   assert.throws(()=>compare(demo.replace('40,',term+',')),e=>!e.message.includes(term))
 }
 assert.doesNotMatch(html,/innerHTML|fetch\(|localStorage|XMLHttpRequest/)
})
test('opening, loading and clearing a previous comparison on error',async()=>{
 const node=()=>({style:{},setAttribute(){},append(){},replaceChildren(){},focus(){}})
 const nodes={}
 ctx.document={createElement:node,getElementById:id=>nodes[id]??=node()}
 vm.runInContext(ui,ctx)
 assert.match(nodes.scope.textContent,/Fictional/)
 const load=csv=>nodes.file.onchange({target:{files:[{size:csv.length,text:async()=>csv}]}})
 await load(demo)
 assert.equal(nodes.result.hidden,false)
 assert.match(nodes.scope.textContent,/Your tally/)
 await load(template)
 assert.equal(nodes.result.hidden,true)
 assert.match(nodes.problem.textContent,/No completed/)
})
