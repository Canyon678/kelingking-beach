// Offline unit checks for the local review source. No browser or dependencies.
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
const page = new URL('../../Previews/Stage04/index.html',import.meta.url)
const html = readFileSync(page,'utf8')
const code = html.match(/<script>([\s\S]*?)<\/script>/)[1]
new Function(code)
const ids = Array.from(html.matchAll(/ id="([^"]+)"/g),m=>m[1])
assert.equal(new Set(ids).size,ids.length)
for (const m of code.matchAll(/\$\('([^']+)'\)/g)) assert(ids.includes(m[1]),m[1])
const stills = Array.from(code.matchAll(/\['(0[1-5]_\w+\.png)'/g),m=>m[1])
assert.deepEqual(stills,['01_Dawn.png','02_Sunrise.png','03_Noon.png','04_Sunset.png','05_Night.png'])
for (const f of stills) {
  const buf = readFileSync(new URL(f,page))
  assert.equal(buf.readUInt32BE(16),1920)
  assert.equal(buf.readUInt32BE(20),1080)
  assert.equal(buf.readUInt16BE(24),0x1002)
  assert.equal(buf.toString('ascii',buf.length-8,buf.length-4),'IEND')
}
const chooser = code.match(/function choose\(pos,i\)\{[\s\S]*?\n\}/)[0]
const choose = new Function('sides','pos','i','refresh',
  'let target;'+chooser+';choose(pos,i);return target')
let checks=0
for(let a=0;a<5;a++) for(let b=0;b<5;b++){
  if(a===b)continue
  for (const side of [0,1]) for(let idx=0;idx<5;idx++){
    const pair=[a,b]
    let changes=0
    const next=choose(pair,side,idx,()=>changes++)
    assert.equal(pair[side],idx)
    assert.notEqual(pair[0],pair[1])
    assert.equal(next,1-side)
    assert.equal(changes,1)
    checks++
  }
}
console.log('Review source OK. PNG files:',stills.length,'selection cases:',checks)
