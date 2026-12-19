import assert from "node:assert/strict";
import {createHash, webcrypto} from "node:crypto";
import {readFileSync} from "node:fs";
import vm from "node:vm";

const html = readFileSync(0, "utf8");
const script = html.match(/<script type="module">([\s\S]+)<\/script>/)[1];
const hash = createHash("sha256").update(script).digest("base64");
assert.ok(html.includes(`default-src 'none'; script-src 'sha256-${hash}'`));
assert.doesNotMatch(html, /\b(?:src|href|action)=|<(?:form|iframe|img)\b/i);
assert.doesNotMatch(script, /fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|console|location|navigator|import\b|storage|speechSynthesis|https?:/i);

const elements = {};
const ui = id => elements[id] ??= {};
const original = html.match(/<template id="assets">(.+)<\/template>/)[1];
ui("assets").content = {textContent: original};
const played = [];
let tick;
class AudioContext {
  currentTime = 0;
  resume() {}
  createBuffer(channels, length, rate) {
    assert.deepEqual([channels, rate], [1, 22050]);
    return {copyToChannel(data) {
      assert.equal(data.length, length);
      this.samples = data;
    }};
  }
  createBufferSource() {
    return {connect() {}, start() { played.push(this); }};
  }
}
const inputs = [];
const env = vm.createContext({
  document: {getElementById: ui}, crypto: webcrypto, TextDecoder, atob, AudioContext,
  requestAnimationFrame(fn) { tick = fn; }, cancelAnimationFrame() {},
  applyInputs(doc, values) {
    assert.deepEqual(Object.keys(values), ["mouth_open_level"]);
    const mapping = doc.spec.input_mappings[0];
    inputs.push(values[mapping.input_name]);
    return {ok: true, value: {[mapping.target_param_id]: inputs.at(-1)}};
  }
});
vm.runInContext(script, env);
ui("line").value = "青い、青い";
ui("reading").value = "アオイ、アオイ";
ui("accent").value = "1、2";
ui("review").onclick();
assert.match(ui("summary").textContent, /核1.*核2/);
ui("accent").oninput();
await ui("play").onclick();
assert.equal(played.length, 0);
ui("review").onclick();
await ui("play").onclick();
assert.match(ui("status").textContent, /確認済み.*保留/);
const {phrases} = JSON.parse(ui("record").textContent);
assert.deepEqual(phrases.map(p => p.frames), [[0,17199],[17199,34398]]);
assert.deepEqual(phrases[1].moras[0].frames, [17199,21609]);
const pcm = played[0].buffer.samples;
assert.equal(pcm.length, 34398);
for (const [i, rms] of [-18.053, -18.069].entries()) {
  const samples = pcm.slice(i*17199, (i+1)*17199);
  const level = 10*Math.log10(samples.reduce((sum,x) => sum+x*x,0)/samples.length);
  assert.ok(Math.abs(level-rms)<0.001);
  for (const [a,b] of [[4410,5292],[9702,10584],[14994,17199]]) {
    assert.ok(samples.slice(a,b).every(x => x === 0));
  }
}
for (const frame of [4410,5292,14994,17199,34398]) {
  vm.runInContext(`context.currentTime = (${frame}+0.1)/22050`, env);
  tick();
}
assert.deepEqual(inputs, [1,0,1,0,1,0]);
played[0].onended();
ui("line").value = "非公開";
ui("reading").value = "ヒコウカイ";
ui("accent").value = "1";
ui("review").onclick();
await ui("play").onclick();
assert.match(ui("status").textContent, /未検証/);
for (const broken of ["", "A"+original.slice(1)]) {
  ui("assets").content.textContent = broken;
  await ui("sample").onclick();
  assert.match(ui("status").textContent, /停止/);
}
assert.equal(played.length, 1);
