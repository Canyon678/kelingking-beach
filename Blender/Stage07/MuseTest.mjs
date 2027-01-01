import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {museTimeline} from '../../Web/muse.mjs';
const url = new URL('../../Web/media/muse.json', import.meta.url);
const spec = JSON.parse(readFileSync(url, 'utf8'));
const original = museTimeline(spec, url);
for (let i=0; i<5; i++) assert.deepEqual(original(i), {kind:'loop',period:spec.periods[i]});
for (let i=0; i<4; i++) {
  if (spec.transitions[i].frames === null) assert.equal(original(i+0.9), null);
  Object.assign(spec.transitions[i], {frames:48+i,exitLoopFrame:145,enterLoopFrame:1});
}
const at = museTimeline(spec,url);
for (let i=0; i<4; i++) {
  assert.equal(at(i+.001).time,0);
  assert.equal(at(i+.999).time,(47+i)/24);
  assert.equal(at(i+.999).src,new URL(spec.transitions[i].file,url).href);
  assert.equal(at(i+.999).enterLoopFrame,1);
  assert.equal(at(i+.01).exitLoopFrame,145);
}
assert.equal(at(10).period,'05_Night');
assert.equal(at(-1).period,'01_Dawn');
assert.throws(()=>at(NaN));
spec.transitions[2].enterLoopFrame = 193;
assert.throws(()=>museTimeline(spec,url));
spec.transitions.reverse();
assert.throws(()=>museTimeline(spec,url));
console.log('Muse manifest, 5 stops, 4 clips, seek boundaries and invalid inputs passed');
