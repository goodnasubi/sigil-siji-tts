const ui = id => document.getElementById(id);
const mapping = {spec: {input_mappings: [{
  id: "lip", input_name: "mouth_open_level", input_min: 0, input_max: 1,
  target_param_id: "mouth", keys: [{input: 0, value: 0}, {input: 1, value: 1}]
}]}};
const connected = typeof applyInputs === "function";
ui("mode").textContent = connected ? "Karakuri 入力写像を使用" : "受け渡し値のみ（Karakuri 未接続）";

function mouthAt(packet, frame) {
  const open = packet.phrases.some(p =>
    p.moras.some(({frames: [a, b]}) => a <= frame && frame < b));
  return {mouth_open_level: Number(open)};
}

function showMouth(inputs) {
  if (!connected) {
    ui("mouth").value = inputs.mouth_open_level;
    return;
  }
  const result = applyInputs(mapping, inputs);
  if (!result.ok) throw Error();
  ui("mouth").value = result.value.mouth;
}

const bytes = encoded => Uint8Array.from(atob(encoded), c => c.charCodeAt(0));
async function verify(data, expected) {
  const hash = await crypto.subtle.digest("SHA-256", data);
  const hex = Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2, "0")).join("");
  if (hex !== expected) throw Error();
}

async function synthesize(request) {
  const data = bytes(ui("assets").content.textContent);
  await verify(data, "BUNDLE_SHA");
  const assets = JSON.parse(new TextDecoder().decode(data));
  const phrases = [];
  const pcm = [];
  for (const {surface, reading, accent} of request) {
    const asset = assets.find(({report}) => {
      const p = report.spec.phrases[0];
      return p.surface === surface && p.reading === reading && p.accent === accent;
    });
    if (!asset) return null;
    const {report, audio} = asset;
    const wav = bytes(audio);
    await verify(wav, report.wav_sha256);
    // 固定した段2 WAV は44バイトヘッダ、mono PCM16 LE。
    const view = new DataView(wav.buffer, 44);
    const start = pcm.length;
    const shift = frames => frames.map(f => start + f);
    const obs = report.observations[0];
    phrases.push({...report.spec.phrases[0], frames: shift(obs.frames),
      moras: obs.moras.map(m => ({...m, frames: shift(m.frames)})),
      silence: report.silence_frames.map(shift),
      sha256: report.wav_sha256, checks: report.checks});
    for (let i = 0; i < view.byteLength; i += 2) pcm.push(view.getInt16(i, true));
  }
  return {version: 1, sample_rate_hz: 22050, phrases, pcm: Int16Array.from(pcm)};
}

const fields = ["line", "reading", "accent"].map(ui);
let approved, context;
function reset() {
  approved = null;
  ui("play").disabled = true;
  ui("summary").textContent = "";
  ui("record").textContent = "";
  ui("status").textContent = "未検証";
}
for (const field of fields) field.oninput = reset;
ui("review").onclick = () => {
  reset();
  const [lines, readings, accents] = fields.map(f => f.value.split("、"));
  if (lines.length > 8 || lines.length !== readings.length || lines.length !== accents.length ||
      lines.some((s, i) => !s || !readings[i] || !/^[12]$/.test(accents[i]))) {
    ui("status").textContent = "仕様不正・停止";
    return;
  }
  approved = lines.map((surface, i) => ({surface, reading: readings[i], accent: Number(accents[i])}));
  ui("summary").textContent = approved.map(p =>
    `${p.surface}（${p.reading}・核${p.accent}・末尾100 ms）`).join(" → ");
  ui("play").disabled = false;
};

async function play(request) {
  if (!request) return;
  reset();
  const controls = [...fields, ui("sample"), ui("review")];
  for (const c of controls) c.disabled = true;
  let animation;
  function finish() {
    cancelAnimationFrame(animation);
    ui("mouth").value = 0;
    for (const c of controls) c.disabled = false;
  }
  try {
    context ??= new AudioContext();
    await context.resume();
    const packet = await synthesize(request);
    if (!packet) {
      ui("status").textContent = "未検証（試験対の範囲外）・停止";
      return finish();
    }
    const {pcm, sample_rate_hz: rate, ...metadata} = packet;
    ui("record").textContent = JSON.stringify({...metadata, sample_rate_hz: rate}, null, 2);
    const buffer = context.createBuffer(1, pcm.length, rate);
    buffer.copyToChannel(Float32Array.from(pcm, x => x / 32768), 0);
    const source = context.createBufferSource();
    source.buffer = buffer;
    source.connect(context.destination);
    source.onended = finish;
    const start = context.currentTime;
    function update() {
      showMouth(mouthAt(packet, Math.floor((context.currentTime - start) * rate)));
      animation = requestAnimationFrame(update);
    }
    update();
    source.start(start);
    ui("status").textContent = "各句の数値・読み・核は確認済み ／ 総合は保留";
  } catch {
    ui("status").textContent = "資産または処理の検証失敗・停止";
    finish();
  }
}
ui("sample").onclick = () => play([{surface: "青い", reading: "アオイ", accent: 1}]);
ui("play").onclick = () => play(approved);
