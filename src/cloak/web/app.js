"use strict";
const $ = (id) => document.getElementById(id);
const KEY = document.querySelector("meta[name=cloak-key]").content;
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const WORDS = {
  en: {
    dir: "ltr", other: "العربية", fresh: "Start over", night: ["Night", "Day"], mine: "What you write", theirs: "What the chatbot sees", copy: "Copy", also: "Hide selected",
    try: "Try an example:", tries: ["Clinic email", "Bank message", "Chat about a delivery"],
    empty: "Write as you normally would.", emptyUnder: "Names, numbers, addresses and passwords stay on this PC. The chatbot gets stand-ins.",
    clear: "Nothing private found.", clearUnder: "Read it once yourself before you send it.",
    stays: (list) => `${list} ${list.includes(" and ") || !/^(One|1) /.test(list) ? "stay" : "stays"} home.`, staysUnder: "The first box is yours. The second is all that leaves this PC. Click a piece of cloth to change your mind.",
    kinds: { person: ["name", "names"], phone: ["phone number", "phone numbers"], national_id: ["ID number", "ID numbers"], iban: ["bank account", "bank accounts"], card: ["card", "cards"], email: ["email", "emails"],
      address: ["address", "addresses"], secret: ["password or key", "passwords or keys"], username: ["user name", "user names"], birthdate: ["birth date", "birth dates"], plate: ["car plate", "car plates"], ip: ["network address", "network addresses"], host: ["computer name", "computer names"], other: ["thing you picked", "things you picked"] },
    doubt: "Is this private too?", noDoubt: "Missed something? Select it and press “Hide selected”.", legend: "The same person always gets the same stand-in.",
    ask: "Ask the practice chatbot to", tasks: { reply: "write a reply", summary: "summarise", translate: "switch language" }, go: "Send", paste: "Use a real chatbot instead",
    bot: "The practice chatbot is a small script, not an AI. It only gets what is in the second box.", pasteNote: "1. Copy the second box into any chatbot.  2. Paste its answer here.", pasteHint: "Paste the chatbot's answer",
    restore: "Put my details back", answer: "The answer", real: "For you", wrote: "As the chatbot wrote it", copied: "Copied",
    back: (n, bent) => `${n} ${n === 1 ? "detail" : "details"} put back.` + (bent ? ` The chatbot had changed ${bent} of the stand-ins. Still recognised.` : ""), noneBack: "The answer used none of your details.",
    guess: "Underlined: you never typed this spelling, so check it.", left: "Check these, they could not be put back:", swap: (a, b) => `The chatbot sees “${b}” instead of “${a}”.`, leave: "Leave it visible",
    honest: "No filter catches everything. On 120 new test texts, 95 of every 100 private details were fully hidden. Always read the second box before you send it.",
    failed: "CLOAK is not running any more. Start it again.", long: "That text is too long.",
  },
  ar: {
    dir: "rtl", other: "English", fresh: "ابدأ من جديد", night: ["ليل", "نهار"], mine: "ما تكتبه أنت", theirs: "ما يراه الذكاء الاصطناعي", copy: "نسخ", also: "أخفِ المحدد",
    try: "جرّب مثالًا:", tries: ["رسالة لعيادة", "رسالة للبنك", "محادثة عن توصيل"],
    empty: "اكتب كما تكتب عادةً.", emptyUnder: "الأسماء والأرقام والعناوين وكلمات السر تبقى في جهازك، ويصل إلى الذكاء الاصطناعي بديل عنها.",
    clear: "لم أجد شيئًا خاصًا.", clearUnder: "اقرأه مرة بنفسك قبل الإرسال.",
    stays: (list) => `يبقى عندك: ${list}.`, staysUnder: "المربع الأول لك، والثاني هو كل ما يغادر جهازك. اضغط على قطعة القماش إن غيّرت رأيك.",
    kinds: { person: "الأسماء", phone: "أرقام الهاتف", national_id: "أرقام الهوية", iban: "الحسابات البنكية", card: "البطاقات", email: "البريد", address: "العناوين", secret: "كلمات السر", username: "أسماء المستخدم", birthdate: "تواريخ الميلاد", plate: "لوحات السيارات", ip: "عناوين الشبكة", host: "أسماء الأجهزة", other: "ما اخترته أنت" },
    doubt: "هل هذا خاص أيضًا؟", noDoubt: "فاتنا شيء؟ حدده ثم اضغط «أخفِ المحدد».", legend: "للشخص نفسه البديل نفسه دائمًا.",
    ask: "اطلب من روبوت التجربة أن", tasks: { reply: "يكتب ردًا", summary: "يلخّص", translate: "يغيّر اللغة" }, go: "أرسل", paste: "استخدم روبوتًا حقيقيًا",
    bot: "روبوت التجربة برنامج صغير وليس ذكاءً اصطناعيًا، ولا يصله إلا ما في المربع الثاني.", pasteNote: "١. انسخ ما يراه الذكاء الاصطناعي إلى أي روبوت محادثة.  ٢. الصق جوابه هنا.", pasteHint: "الصق الجواب هنا",
    restore: "أعد بياناتي", answer: "الجواب", real: "لك", wrote: "كما كتبه الروبوت", copied: "تم النسخ",
    back: (n, bent) => `عدد البيانات التي عادت: ${num(n)}.` + (bent ? ` غيّر الروبوت بعض البدائل (${num(bent)}) وتعرّفنا عليها.` : ""), noneBack: "لم يستخدم الجواب شيئًا من بياناتك.",
    guess: "ما تحته خط لم تكتبه أنت بهذه الحروف، فتأكد منه.", left: "تأكد من هذه، لم نستطع إعادتها:", swap: (a, b) => `يرى الذكاء الاصطناعي «${b}» بدل «${a}».`, leave: "اتركه ظاهرًا",
    honest: "لا يوجد مرشّح يلتقط كل شيء. في ١٢٠ نصًا جديدًا أُخفيت بالكامل ٩٥ من كل ١٠٠ معلومة خاصة. اقرأ ما سيخرج قبل أن ترسله.",
    failed: "توقف برنامج CLOAK. شغّله من جديد.", long: "النص أطول من اللازم.",
  },
};
const EXAMPLES = [
  "السلام عليكم دكتورة هند،\nأنا سارة القحطاني، رقم هويتي 1000022010.\nأحتاج تقريرًا طبيًا لوالدي خالد القحطاني قبل يوم الأحد.\nجوالي ٠٥٥ ١٢٣ ٤٥٦٧ وعنواني حي النرجس، شارع الندى 12، الرياض.\nشكرًا لكم",
  "Hello,\n\nMy name is Omar Al-Dossari and my transfer has not arrived.\nIBAN: SA52 8000 0000 1299 4453 2028\nPhone: +966 55 123 4567\nEmail: omar.d@noorclinic.sa\n\nThe app password I used was Falcon#77, is that why it was blocked?\nPlease copy my wife Sarah on the reply.\n\nBest regards,\nOmar",
  "المندوب فهد يقول الـ order جاهز، ممكن تكتب له رد؟\nPlease send it to سارة at Villa 14, Al Yasmin District, Riyadh 13325.\nرقمها 0551234567 ولو ما ردت كلموا Khalid.",
];
let lang = localStorage.getItem("cloak-lang") === "ar" ? "ar" : "en";
let t = WORDS[lang], talk = crypto.randomUUID(), task = "reply", look = null, last = null, shown = new Set(), turn = 0, timer = 0, seeing = "real";
function num(n) { return new Intl.NumberFormat("ar-SA-u-nu-arab").format(n); }

async function call(path, body) {
  try {
    const r = await fetch("/api/" + path, { method: "POST", headers: { "X-Cloak": KEY, "Content-Type": "application/json" }, body: JSON.stringify({ talk, ...body }) });
    if (r.ok) return await r.json();
    say(r.status === 400 ? t.long : t.failed);
  } catch { say(t.failed); }
  return null;
}
function say(text) { const s = $("said"); s.textContent = text; s.classList.add("on"); clearTimeout(say.t); say.t = setTimeout(() => s.classList.remove("on"), 2200); }
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }

/* Arabic letters change shape when they touch. A cloth cuts the word, so tell both sides that they are still joined. */
const JOINS = /[\u0626\u0628\u062a-\u062e\u0633-\u063a\u0640-\u0647\u064a]$/, ARABIC = /^[\u0621-\u064a]/;
function touching(a, b) { return JOINS.test(a) && ARABIC.test(b) ? "\u200d" : ""; }

function drawPieces(box, pieces, make) {
  const nodes = [];
  pieces.forEach((p, i) => {
    const before = i ? touching(pieces[i - 1].text, p.text) : "", after = i + 1 < pieces.length ? touching(p.text, pieces[i + 1].text) : "";
    nodes.push(p.kind ? make(p, before, after) : document.createTextNode(before + p.text + after));
  });
  if (!pieces.length || pieces.at(-1).text.endsWith("\n")) nodes.push(document.createTextNode("\u200b"));
  box.replaceChildren(...nodes);
}

function counts(pieces) {
  const c = new Map(), seen = new Set();
  for (const p of pieces) if (p.kind && !seen.has(p.text)) { seen.add(p.text); if (!(p.kind === "person" && p.glued)) c.set(p.kind, (c.get(p.kind) || 0) + 1); }
  const people = pieces.filter((p) => p.kind === "person" && p.real.length > 1);  // "Sarah Al-Qahtani" is one name, not two
  if (people.length) {
    const full = []; let end = -9;
    pieces.forEach((p) => { if (p.kind !== "person" || p.real.length < 2) return; if (p.start - end <= 1 && full.length) full[full.length - 1].push(p.text); else full.push([p.text]); end = p.end; });
    const firsts = new Set(full.map((f) => f[0]));
    c.set("person", firsts.size);
  }
  return c;
}
function headline() {
  let text, under;
  const c = look ? counts(look.pieces) : new Map();
  if (!$("text").value.trim()) [text, under] = [t.empty, t.emptyUnder];
  else if (!c.size) [text, under] = [t.clear, t.clearUnder];
  else {
    const parts = [...c].map(([k, n]) => lang === "ar" ? `${t.kinds[k]} (${num(n)})` : `${n} ${t.kinds[k][n > 1 ? 1 : 0]}`);
    let list;
    if (lang === "ar") list = parts.join("، ");
    else { const small = parts.slice(0, 3), rest = parts.length - 3; if (rest > 0) small.push(`${rest} more`); list = small.length > 1 ? small.slice(0, -1).join(", ") + " and " + small.at(-1) : small[0]; }
    [text, under] = [t.stays(list), t.staysUnder];
  }
  if ($("headline").textContent !== text) $("headline").textContent = text;
  $("under").textContent = under;
}

function draw() {
  const pieces = look ? look.pieces : [];
  const glow = [];
  for (const p of pieces) glow.push(p.kind ? el("mark", "", p.real) : document.createTextNode(p.text));
  glow.push(document.createTextNode("\u200b"));
  $("glow").replaceChildren(...glow);
  let fresh = 0;
  const now = new Set();
  drawPieces($("sent"), pieces, (p, before, after) => {
    const b = el("button", "cloth", before + p.text + after);
    b.type = "button";
    if (p.text.length < 30) b.classList.add("short");
    if (p.kind !== "person" && !/[\u0600-\u06ff]/.test(p.text)) b.dir = "ltr";
    now.add(p.text);
    if (!shown.has(p.text)) { b.classList.add("new"); b.style.setProperty("--wait", Math.min(fresh++, 8) * 70 + "ms"); }
    b.addEventListener("click", () => pop(b, p));
    return b;
  });
  if (fresh) sway();
  shown = now;
  const doubt = $("doubt"), words = look ? look.doubtful : [];
  doubt.replaceChildren(document.createTextNode(words.length ? t.doubt : t.noDoubt), ...words.map((w) => {
    const b = el("button", "maybe", w);
    b.type = "button"; b.dir = "auto";
    b.addEventListener("click", async () => { if (await call("hide", { text: w })) refresh(); });
    return b;
  }));
  headline();
  const has = !!$("text").value.trim();
  $("ask").disabled = $("copy").disabled = !has;
}
function sway() { const d = $("drape"); d.classList.remove("sway"); void d.offsetWidth; d.classList.add("sway"); }

async function refresh() {
  const mine = ++turn, text = $("text").value;
  const r = await call("look", { text });
  if (r && mine === turn) { look = r; draw(); }
}
function pop(at, p) {
  const box = $("pop"), r = at.getBoundingClientRect();
  box.querySelector("p").textContent = t.swap(p.real, p.text);
  const b = box.querySelector("button");
  b.textContent = t.leave;
  b.onclick = async () => { box.hidden = true; if (await call("leave", { text: p.real })) refresh(); };
  box.hidden = false;
  box.style.top = scrollY + r.bottom + 8 + "px";
  box.style.left = Math.max(12, Math.min(r.left, innerWidth - box.offsetWidth - 12)) + "px";
  b.focus();
}
document.addEventListener("pointerdown", (e) => { if (!$("pop").contains(e.target) && !e.target.closest(".cloth")) $("pop").hidden = true; });
document.addEventListener("keydown", (e) => { if (e.key === "Escape") $("pop").hidden = true; });

/* --- the answer --- */
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
function showWrote() {
  drawPieces($("back"), last.pieces.map((p) => p.kind ? { ...p, text: p.real, back: p.text } : p), (p, before, after) => {
    const s = el("span", "cloth", before + p.text + after);
    if (p.text.length < 30) s.classList.add("short");
    s.dataset.back = p.back; s.dataset.guess = p.guess;
    return s;
  });
}
function realNode(p, before, after) {
  const s = el("span", "real", before + p.text + after);
  if (p.text.length < 26) s.classList.add("short");
  if (p.guess) s.classList.add("guess");
  if (!/[\u0600-\u06ff]/.test(p.text)) s.dir = "ltr";
  return s;
}
function showReal() { drawPieces($("back"), last.pieces, realNode); }
function press() { $("see-real").setAttribute("aria-pressed", seeing === "real"); $("see-wrote").setAttribute("aria-pressed", seeing !== "real"); }
function notes() {
  const n = last.pieces.filter((p) => p.kind).length, out = [el("span", "", n ? t.back(n, last.bent) : t.noneBack)];
  if (last.pieces.some((p) => p.guess)) out.push(el("span", "", t.guess));
  if (last.leftovers.length) out.push(el("span", "warn", t.left + " " + last.leftovers.join(", ")));
  $("back-note").replaceChildren(...out);
}
async function answer(r) {
  if (!r) return;
  last = r; seeing = "real"; press(); notes();
  const card = $("answer"), run = answer.run = (answer.run || 0) + 1;
  card.hidden = false;
  card.classList.remove("in"); void card.offsetWidth; card.classList.add("in");
  if (calm.matches) return showReal();
  showWrote();
  card.scrollIntoView({ behavior: "smooth", block: "nearest" });
  await wait(1000);  // long enough to read that the chatbot really wrote stand-ins
  for (const s of [...$("back").querySelectorAll(".cloth")]) {
    if (run !== answer.run || seeing !== "real") return;
    const p = { text: s.dataset.back, guess: s.dataset.guess === "true" };
    const a = s.previousSibling?.textContent ?? "", b = s.nextSibling?.textContent ?? "";
    const n = realNode(p, touching(a.replace(/\u200d$/, ""), p.text), touching(p.text, b.replace(/^\u200d/, "")));
    n.classList.add("lift");
    s.replaceWith(n);
    await wait(110);
  }
}
$("see-real").addEventListener("click", () => { seeing = "real"; answer.run++; press(); showReal(); });
$("see-wrote").addEventListener("click", () => { seeing = "wrote"; answer.run++; press(); showWrote(); });

/* --- buttons --- */
async function copy(text) {
  try { await navigator.clipboard.writeText(text); say(t.copied); } catch { say(t.failed); }
}
$("copy").addEventListener("click", async () => { const r = await call("send", { text: $("text").value }); if (r) copy(r.sent); });
$("copy-answer").addEventListener("click", () => last && copy(last.pieces.map((p) => seeing === "real" ? p.text : p.kind ? p.real : p.text).join("")));
$("ask").addEventListener("click", async () => { sway(); answer(await call("ask", { text: $("text").value, task })); });
$("restore").addEventListener("click", async () => answer(await call("restore", { text: $("pasted").value })));
$("paste").addEventListener("click", () => { const box = $("paste-box"); box.hidden = !box.hidden; $("paste").setAttribute("aria-expanded", !box.hidden); $("bot-note").textContent = box.hidden ? t.bot : t.pasteNote; if (!box.hidden) $("pasted").focus(); });
$("text").addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(refresh, 130); });
function selection() { const a = $("text"); return a.value.slice(a.selectionStart, a.selectionEnd).trim(); }
document.addEventListener("selectionchange", () => { $("also").disabled = !selection(); });
$("also").addEventListener("pointerdown", (e) => e.preventDefault());
$("also").addEventListener("click", async () => { const s = selection(); if (s && await call("hide", { text: s })) refresh(); });
async function startOver(text) {
  await call("forget", {});
  talk = crypto.randomUUID(); last = null; shown = new Set(); answer.run = (answer.run || 0) + 1;
  $("answer").hidden = true; $("pasted").value = ""; $("text").value = text; $("pop").hidden = true;
  await refresh();
}
$("fresh").addEventListener("click", () => { startOver(""); $("text").focus(); });
addEventListener("pagehide", () => fetch("/api/forget", { method: "POST", keepalive: true, headers: { "X-Cloak": KEY }, body: JSON.stringify({ talk }) }).catch(() => {}));

function language(to) {
  lang = to; t = WORDS[lang];
  document.documentElement.lang = lang; document.documentElement.dir = t.dir;
  localStorage.setItem("cloak-lang", lang);
  const put = { fresh: t.fresh, lang: t.other, "mine-title": t.mine, "theirs-title": t.theirs, copy: t.copy, "copy-answer": t.copy, also: t.also, "try-label": t.try, "ask-label": t.ask, ask: t.go, paste: t.paste,
    restore: t.restore, "answer-title": t.answer, "see-real": t.real, "see-wrote": t.wrote, legend: t.legend, honest: t.honest, "bot-note": $("paste-box").hidden ? t.bot : t.pasteNote };
  for (const [id, text] of Object.entries(put)) $(id).textContent = text;
  $("pasted").placeholder = t.pasteHint; $("pasted").setAttribute("aria-label", t.pasteHint);
  $("tries").replaceChildren(...t.tries.map((name, i) => { const b = el("button", "btn small", name); b.type = "button"; b.addEventListener("click", () => startOver(EXAMPLES[i])); return b; }));
  $("tasks").replaceChildren(...Object.entries(t.tasks).map(([id, name]) => { const b = el("button", "", name); b.type = "button"; b.setAttribute("aria-pressed", id === task);
    b.addEventListener("click", () => { task = id; for (const o of $("tasks").children) o.setAttribute("aria-pressed", o === b); }); return b; }));
  theme();
  if (last) notes();
  draw();
}
function theme() {
  const night = localStorage.getItem("cloak-night") === "yes";
  document.documentElement.dataset.theme = night ? "night" : "day";
  $("night").textContent = t.night[night ? 1 : 0]; $("night").setAttribute("aria-pressed", night);
}
$("night").addEventListener("click", () => { localStorage.setItem("cloak-night", localStorage.getItem("cloak-night") === "yes" ? "no" : "yes"); fade(theme); });
function fade(change) { if (document.startViewTransition && !calm.matches) document.startViewTransition(change).ready.catch(() => {}); else change(); }
$("lang").addEventListener("click", () => { const to = lang === "en" ? "ar" : "en"; fade(() => language(to)); });
document.addEventListener("copy", (e) => {  // the joiners are for the eye only
  if (e.target.closest?.("textarea")) return;
  e.clipboardData.setData("text/plain", String(getSelection()).replace(/[\u200b\u200d]/g, "")); e.preventDefault();
});

language(lang);
$("text").value = EXAMPLES[lang === "ar" ? 0 : 1];
document.body.classList.add("opening");
refresh();
