"use strict";
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

const MODES = {
  keyboard: ["Keyboard.", "Drückt oder hält mehrere Tasten gleichzeitig.", "Tastendrücke"],
  mouse: ["Maus.", "Klickt dort, wo dein Mauszeiger gerade steht.", "Klicks"],
  permanent: ["Permanent.", "Hält eine Taste oder Maustaste dauerhaft gedrückt.", ""],
  combo: ["Anti AFK.", "Spielt eine Tastenfolge ab und hält dich aktiv.", "Tastendrücke"],
};
const SPEED_MIN = 0.1, SPEED_RANGE = 1000;   // Regler: 0,1 bis 100 pro Sekunde, logarithmisch
const WHOLE_NUMBERS = ["combo_radius_pixels", "task.press_ms"];
// keyCode unterscheidet links und rechts nicht
const SIDE_VKS = { ShiftLeft: 160, ShiftRight: 161, ControlLeft: 162, ControlRight: 163, AltLeft: 164, AltRight: 165 };

// Deutsche Tastatur, Maße in Tastenbreiten: [Beschriftung, VK-Code, Breite, Höhe]. Zahl = Lücke.
const NAV_X = 15.25, PAD_X = 18.5;
const BOARD = [
  [0, 0, ["Esc", 27], 1, ["F1", 112], ["F2", 113], ["F3", 114], ["F4", 115], 0.5, ["F5", 116], ["F6", 117], ["F7", 118], ["F8", 119], 0.5, ["F9", 120], ["F10", 121], ["F11", 122], ["F12", 123]],
  [0, 1.25, ["^", 220], ["1", 49], ["2", 50], ["3", 51], ["4", 52], ["5", 53], ["6", 54], ["7", 55], ["8", 56], ["9", 57], ["0", 48], ["ß", 219], ["´", 221], ["⌫", 8, 2]],
  [0, 2.25, ["Tab", 9, 1.5], ["Q", 81], ["W", 87], ["E", 69], ["R", 82], ["T", 84], ["Z", 90], ["U", 85], ["I", 73], ["O", 79], ["P", 80], ["Ü", 186], ["+", 187, 1.25], ["⏎", 13, 1.25, 2]],
  [0, 3.25, ["⇪", 20, 1.75], ["A", 65], ["S", 83], ["D", 68], ["F", 70], ["G", 71], ["H", 72], ["J", 74], ["K", 75], ["L", 76], ["Ö", 192], ["Ä", 222], ["#", 191]],
  [0, 4.25, ["⇧", 160, 1.25], ["<", 226], ["Y", 89], ["X", 88], ["C", 67], ["V", 86], ["B", 66], ["N", 78], ["M", 77], [",", 188], [".", 190], ["-", 189], ["⇧", 161, 2.75]],
  [0, 5.25, ["Strg", 162, 1.25], ["Win", 91, 1.25], ["Alt", 164, 1.25], ["", 32, 6.25], ["AltGr", 165, 1.25], ["Win", 92, 1.25], ["☰", 93, 1.25], ["Strg", 163, 1.25]],
  [NAV_X, 0, ["Druck", 44], ["Roll", 145], ["Pause", 19]],
  [NAV_X, 1.25, ["Einfg", 45], ["Pos1", 36], ["Bild↑", 33]],
  [NAV_X, 2.25, ["Entf", 46], ["Ende", 35], ["Bild↓", 34]],
  [NAV_X, 4.25, 1, ["↑", 38]],
  [NAV_X, 5.25, ["←", 37], ["↓", 40], ["→", 39]],
  [PAD_X, 1.25, ["Num", 144], ["/", 111], ["*", 106], ["−", 109]],
  [PAD_X, 2.25, ["7", 103], ["8", 104], ["9", 105], ["+", 107, 1, 2]],
  [PAD_X, 3.25, ["4", 100], ["5", 101], ["6", 102]],
  [PAD_X, 4.25, ["1", 97], ["2", 98], ["3", 99], ["⏎", 13, 1, 2]],
  [PAD_X, 5.25, ["0", 96, 2], [",", 110]],
];

let settings, limits, names, windows, hotkeys, newTask;
let selected = null;        // VK-Code der Taste, deren Einstellungen offen sind
const dropped = new Map();  // Einstellungen abgewählter Tasten, falls sie wiederkommen
let run = { running: false, count: 0, seconds: 0, pause: 0, messageId: 0 };
let listening = null;   // Tastenfeld, das gerade auf einen Tastendruck wartet
let capStep = 0;

const format = (value) => String(+value.toFixed(3)).replace(".", ",");
const isMouse = () => settings.mode === "mouse" || (settings.mode === "permanent" && settings.perm_type === "Maus");

// "task.rate" meint das Tempo der ausgewählten Taste, alles andere steht direkt in settings.
const task = () => settings.keys.find((item) => item.vk === selected);
const get = (name) => (name.startsWith("task.") ? task()?.[name.slice(5)] : settings[name]);
const beat = (rate) => `${Math.min(Math.max(1 / rate, 0.12), 2)}s`;

function commit() {
  pywebview.api.update(settings);
  render();
}

function set(name, value) {
  if (!name.startsWith("task.")) settings[name] = value;
  else if (task()) task()[name.slice(5)] = value;
  commit();
}

function setNumber(name, value) {
  const [low, high] = limits[name];
  if (Number.isFinite(value)) value = Math.min(Math.max(value, low), high);
  else value = get(name);
  set(name, WHOLE_NUMBERS.includes(name) ? Math.round(value) : +value.toFixed(3));
}

/* ─── Bildschirmtastatur ─── */

function pickKey(vk) {
  if (selected === vk && task()) return dropKey();
  if (!settings.keys.some((item) => item.vk === vk)) settings.keys.push(dropped.get(vk) ?? { ...newTask, vk });
  selected = vk;
  commit();
}

function dropKey() {
  dropped.set(selected, task());
  settings.keys = settings.keys.filter((item) => item.vk !== selected);
  selected = settings.keys.at(-1)?.vk ?? null;
  commit();
}

function buildBoard() {
  for (const [left, top, ...row] of BOARD) {
    let x = left;
    for (const item of row) {
      if (typeof item === "number") { x += item; continue; }
      const [label, vk, width = 1, height = 1] = item;
      const button = document.createElement("button");
      button.className = left === PAD_X ? "k pad" : "k";
      button.classList.toggle("long", label.length > 4);
      button.tabIndex = -1;   // per Tastatur geht es über "Per Tastendruck wählen"
      button.dataset.vk = vk;
      button.title = names[vk];
      button.setAttribute("aria-label", names[vk]);
      button.style.cssText = `--x:${x};--y:${top};--w:${width};--h:${height}`;
      button.append(Object.assign(document.createElement("span"), { textContent: label }));
      button.onclick = () => pickKey(vk);
      $("#board").append(button);
      x += width;
    }
  }
}

function renderBoard() {
  const tasks = new Map(settings.keys.map((item) => [item.vk, item]));
  for (const button of $$("#board .k")) {
    const vk = +button.dataset.vk, item = tasks.get(vk), isHotkey = vk === hotkeys[settings.hotkey];
    button.classList.toggle("on", !!item);
    button.classList.toggle("picked-key", vk === selected);
    button.classList.toggle("holding", item?.action === "hold");
    button.classList.toggle("hot", isHotkey);
    button.disabled = isHotkey && !item;
    button.title = isHotkey ? `${names[vk]} (Start / Stopp)` : names[vk];
    button.setAttribute("aria-pressed", !!item);
    if (item) button.style.setProperty("--beat", beat(item.rate));
  }

  const item = task();
  $("#task-empty").hidden = !!item;
  $("#task-panel").hidden = !item;
  $("#chips").replaceChildren(...(settings.keys.length < 2 ? [] : settings.keys.map((other) => {
    const chip = document.createElement("button");
    chip.textContent = `${names[other.vk]} · ${other.action === "hold" ? "hält" : `${format(other.rate)}/s`}`;
    chip.classList.toggle("on", other.vk === selected);
    chip.onclick = () => { selected = other.vk; render(); };
    return chip;
  })));
  if (!item) return;
  const longest = Math.floor(1000 / item.rate - Math.min(10, 500 / item.rate));
  $("#task-cap").textContent = names[item.vk].length > 3 ? names[item.vk].slice(0, 3) : names[item.vk];
  $("#task-name").textContent = names[item.vk];
  $("#task-info").textContent = item.action === "hold" ? "Bleibt gedrückt, bis du stoppst." : pace(item.rate);
  $("#press-info").textContent = item.press_ms > longest ? `Bei diesem Tempo höchstens ${longest} ms.` : "So lange bleibt die Taste unten.";
  $("#tap-only").disabled = item.action === "hold";
}

const pace = (rate) => (rate === 1 ? "Eine Aktion jede Sekunde." : `Eine Aktion alle ${format(1 / rate)} Sekunden.`);

/* ─── Aufbau ─── */

function buildControls() {
  $("#steps").innerHTML = [1, 2, 3].map((n) => `
    <div class="step"><i>${n}</i><button class="key" data-key="combo_key${n}"></button>
      <div class="pills" data-choice="combo_dur${n}"><button data-value="0.2">Kurz</button><button data-value="0.5">Mittel</button><button data-value="1">Lang</button></div>
      <div data-num="combo_dur${n}" data-step="0.05" data-unit="s"></div></div>`).join("");

  for (const box of $$("[data-num]")) {
    const { num: name, step, unit } = box.dataset;
    box.className = "num";
    box.innerHTML = `<button aria-label="Weniger">−</button><input inputmode="decimal" aria-label="Wert"><span>${unit}</span><button aria-label="Mehr">+</button>`;
    const [less, more] = $$("button", box);
    const input = $("input", box);
    less.onclick = () => setNumber(name, get(name) - +step);
    more.onclick = () => setNumber(name, get(name) + +step);
    input.onfocus = () => input.select();
    input.onchange = () => setNumber(name, parseFloat(input.value.replace(",", ".")));
    input.onkeydown = (e) => { if (e.key === "Enter") input.blur(); };
  }
  for (const button of $$("[data-choice] button")) {
    const { choice } = button.parentElement.dataset;
    const { value } = button.dataset;
    button.onclick = () => set(choice, choice in limits ? +value : value);
  }
  for (const box of $$("[data-check]")) box.onchange = () => set(box.dataset.check, box.checked);
  for (const select of $$("[data-select]")) select.onchange = () => set(select.dataset.select, select.value);
  for (const button of $$("[data-key]")) button.onclick = () => listen(listening === button ? null : button);
  for (const button of $$("nav button")) button.onclick = () => switchMode(button.dataset.mode);

  for (const slider of $$("[data-speed]")) slider.oninput = () => {
    const value = SPEED_MIN * SPEED_RANGE ** (slider.value / 1000);
    setNumber(slider.dataset.speed, value < 10 ? +value.toFixed(1) : Math.round(value));
  };
  $("#drop").onclick = dropKey;
  for (const button of $$("[data-window]")) button.onclick = () => { button.blur(); pywebview.api.window(button.dataset.window); };
  $("#titlebar").ondblclick = (e) => { if (!e.target.closest("button")) pywebview.api.window("maximize"); };
  $("#toggle").onclick = toggle;
  $("#refresh").onclick = async () => { windows = await pywebview.api.windows(); fillWindows(); };
}

function fillWindows() {
  const select = $("#windows");
  const current = settings.combo_target_title;
  select.replaceChildren(new Option(windows.length ? "Fenster wählen" : "Kein Fenster offen", ""));
  for (const title of windows) select.add(new Option(title, title));
  if (current && !windows.includes(current)) select.add(new Option(`${current} (nicht offen)`, current));
  select.value = current;
}

/* ─── Anzeige ─── */

function render() {
  const [title, about, countLabel] = MODES[settings.mode];
  const held = settings.mode === "permanent";
  document.body.classList.toggle("running", run.running);
  document.body.classList.toggle("held", held);
  document.body.dataset.mode = settings.mode;

  $("#title").textContent = title;
  $("#about").textContent = about;
  $("#tagline").textContent = run.pause ? `Pause, weiter in ${run.pause} s.` : run.running ? (held ? "Wird gehalten." : "Läuft.") : "Bereit zum Start.";
  $("#toggle span").textContent = run.running ? "Stoppen" : "Starten";
  $("#toggle use").setAttribute("href", run.running ? "#i-stop" : "#i-play");
  $("#count-label").parentElement.hidden = held;
  $("#count-label").textContent = countLabel;
  $("#count").textContent = run.count.toLocaleString("de-DE");
  $("#time").textContent = `${Math.floor(run.seconds / 60)}:${String(run.seconds % 60).padStart(2, "0")}`;

  for (const button of $$("nav button")) {
    button.classList.toggle("on", button.dataset.mode === settings.mode);
    button.disabled = run.running;
  }
  for (const card of $$(".card")) {
    const { modes, when } = card.dataset;
    const wanted = !when || (when === "button") === isMouse();
    card.hidden = !modes.split(" ").includes(settings.mode) || !wanted;
  }
  for (const box of $$("[data-lock]")) box.disabled = run.running;
  for (const box of $$("[data-needs]")) box.disabled = !settings[box.dataset.needs];
  for (const box of $$("[data-check]")) box.checked = settings[box.dataset.check];
  for (const select of $$("[data-select]")) select.value = settings[select.dataset.select];
  for (const button of $$("[data-choice] button")) {
    const on = String(get(button.parentElement.dataset.choice)) === button.dataset.value;
    button.classList.toggle("on", on);
    button.setAttribute("aria-pressed", on);
  }
  for (const box of $$("[data-num]")) $("input", box).value = format(get(box.dataset.num) ?? 0);
  for (const button of $$("[data-key]")) {
    button.classList.toggle("listening", button === listening);
    const field = button.dataset.key;
    button.textContent = button === listening ? "Taste drücken …" : field === "board" ? "Per Tastendruck wählen" : names[settings[field]];
  }
  for (const slider of $$("[data-speed]")) {
    const position = 1000 * Math.log((get(slider.dataset.speed) ?? 1) / SPEED_MIN) / Math.log(SPEED_RANGE);
    slider.value = position;
    slider.style.setProperty("--fill", `${position / 10}%`);
  }
  $("#interval").textContent = pace(settings.frequency);
  renderBoard();
  renderCap();
}

function renderCap() {
  const mouse = isMouse();
  $("#cap-mouse").toggleAttribute("hidden", !mouse);
  $("#cap-mouse").dataset.button = settings.mouse_button;
  let vk = settings.key, rate = settings.frequency;
  if (settings.mode === "combo") {
    vk = settings[`combo_key${capStep % 3 + 1}`];
    rate = 1 / settings.combo_dur1;
  } else if (settings.mode === "keyboard") {
    const shown = run.running ? settings.keys[capStep % settings.keys.length] : task();
    vk = shown?.vk;
    rate = shown?.rate ?? 1;
  }
  const text = mouse ? "" : names[vk] ?? "?";
  $("#cap-label").textContent = text;
  $("#cap-label").style.fontSize = `${text.length < 3 ? 66 : text.length < 6 ? 34 : 22}px`;
  $("#hero").style.setProperty("--beat", beat(rate));
}

function enterCards() {
  $$(".card:not([hidden])").forEach((card, i) => {
    card.classList.remove("enter");
    void card.offsetWidth;   // startet die Animation neu
    card.style.setProperty("--i", i);
    card.classList.add("enter");
  });
  $("#settings").scrollTop = 0;
}

let toastTimer;
function toast(text) {
  $("#toast").textContent = text;
  $("#toast").classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $("#toast").classList.remove("show"), 4500);
}

/* ─── Aktionen ─── */

function switchMode(mode) {
  if (run.running || mode === settings.mode) return;
  listen(null);
  capStep = 0;
  set("mode", mode);
  enterCards();
}

function listen(button) {
  listening = button;
  pywebview.api.capturing(!!button);
  render();
}

async function toggle() {
  $("#toast").classList.remove("show");
  listen(null);
  document.activeElement.blur();   // übernimmt eine noch offene Zahleneingabe
  await pywebview.api.update(settings);
  await pywebview.api.toggle();
  await refresh();
}

async function refresh() {
  const next = await pywebview.api.state();
  const last = run;
  run = next;
  if (next.running && !last.running) document.activeElement.blur();
  document.body.classList.toggle("maximized", next.maximized);
  if (next.messageId !== last.messageId) toast(next.message);
  if (["running", "count", "seconds", "pause"].some((key) => next[key] !== last[key])) {
    if (next.running === last.running) renderRun(); else render();
  }
}

function renderRun() {
  // Nur die Zahlen: der Rest ändert sich während eines Laufs nicht.
  $("#count").textContent = run.count.toLocaleString("de-DE");
  $("#time").textContent = `${Math.floor(run.seconds / 60)}:${String(run.seconds % 60).padStart(2, "0")}`;
  $("#tagline").textContent = run.pause ? `Pause, weiter in ${run.pause} s.` : settings.mode === "permanent" ? "Wird gehalten." : "Läuft.";
}

async function poll() {
  try { await refresh(); } finally { setTimeout(poll, 100); }
}

window.addEventListener("keydown", (e) => {
  if (listening) {
    e.preventDefault();
    const field = listening.dataset.key;
    const vk = SIDE_VKS[e.code] ?? e.keyCode;   // Chromium liefert unter Windows den VK-Code
    if (e.repeat || !vk || vk === 229) return;
    if (e.key === "Escape") return listen(null);
    if (e.key === settings.hotkey) return toast(`${e.key} ist schon der Start/Stopp-Hotkey.`);
    listen(null);
    if (field !== "board") set(field, vk);
    else if (vk !== selected) pickKey(vk);
  } else if (run.running) {
    e.preventDefault();   // eigene Tastendrücke dürfen hier nichts auslösen
  } else if (!e.repeat && !e.ctrlKey && !e.altKey && !e.target.matches("input, select, option")) {
    const mode = Object.keys(MODES)["1234".indexOf(e.key)];
    if (mode) switchMode(mode);
  }
}, true);
window.addEventListener("keyup", (e) => { if (listening || run.running) e.preventDefault(); }, true);

/* ─── Fenster ziehen ─── */

let grab = null;   // Startpunkt, wenn die Maustaste auf Leiste oder Kante liegt
window.addEventListener("pointerdown", (e) => {
  const edge = e.target.closest("[data-drag]");
  if (e.button !== 0 || (!edge && e.target.id !== "titlebar")) return;
  grab = { x: e.screenX, y: e.screenY, action: edge ? edge.dataset.drag : "move" };
});
window.addEventListener("pointermove", (e) => {
  if (!grab) return;
  if (!(e.buttons & 1)) { grab = null; return; }
  if (Math.hypot(e.screenX - grab.x, e.screenY - grab.y) < 3) return;   // Doppelklick nicht stören
  pywebview.api.window(grab.action);
  grab = null;
});
window.addEventListener("pointerup", () => { grab = null; });

/* ─── Effekte ─── */

window.addEventListener("pointermove", (e) => {
  const card = e.target.closest?.(".card");
  if (card) {
    const box = card.getBoundingClientRect();
    card.style.setProperty("--mx", `${e.clientX - box.left}px`);
    card.style.setProperty("--my", `${e.clientY - box.top}px`);
  }
  const x = e.clientX / innerWidth - 0.5, y = e.clientY / innerHeight - 0.5;
  $("#hero").style.setProperty("--ry", `${x * 34}deg`);
  $("#hero").style.setProperty("--rx", `${y * -26}deg`);
});

setInterval(() => {
  if (!settings || !["combo", "keyboard"].includes(settings.mode) || document.hidden) return;
  capStep++;
  renderCap();
}, 1300);

function startSnow() {
  const canvas = $("#snow"), ctx = canvas.getContext("2d");
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let width, height, flakes = [], last = 0;

  const flake = (y) => {
    const depth = Math.random();
    return { x: Math.random() * width, y: y ?? -10, star: Math.random() < 0.2, depth,
      size: 0.5 + depth * 1.3, speed: 7 + depth * 20, sway: Math.random() * 6.3, turn: Math.random() * 6.3 };
  };
  const resize = () => {
    width = innerWidth; height = innerHeight;
    canvas.width = width * devicePixelRatio; canvas.height = height * devicePixelRatio;
    ctx.scale(devicePixelRatio, devicePixelRatio);
    flakes = Array.from({ length: Math.round(width * height / 7500) }, () => flake(Math.random() * height));
    draw(0);
  };
  const draw = (dt) => {
    ctx.clearRect(0, 0, width, height);
    ctx.fillStyle = ctx.strokeStyle = "#e9e2ff";
    flakes.forEach((f, i) => {
      f.y += f.speed * dt; f.sway += dt * 0.7; f.turn += dt * 0.4;
      if (f.y > height + 10) f = flakes[i] = flake();
      const x = f.x + Math.sin(f.sway) * 9;
      ctx.globalAlpha = 0.18 + f.depth * 0.5;
      if (!f.star) { ctx.beginPath(); ctx.arc(x, f.y, f.size, 0, 6.3); ctx.fill(); return; }
      const r = 3 + f.depth * 2.4;
      ctx.save(); ctx.translate(x, f.y); ctx.rotate(f.turn); ctx.lineWidth = 0.9; ctx.beginPath();
      for (let arm = 0; arm < 6; arm++) {
        ctx.rotate(Math.PI / 3);
        ctx.moveTo(0, 0); ctx.lineTo(0, r);
        ctx.moveTo(-r * 0.3, r * 0.85); ctx.lineTo(0, r * 0.55); ctx.lineTo(r * 0.3, r * 0.85);
      }
      ctx.stroke(); ctx.restore();
    });
  };
  const loop = (now) => {
    requestAnimationFrame(loop);
    if (document.body.classList.contains("idle") && now - last < 66) return;   // im Hintergrund 15 Bilder/s
    draw(Math.min((now - last) / 1000, 0.1));
    last = now;
  };
  window.addEventListener("resize", resize);
  resize();
  if (!still) requestAnimationFrame(loop);
}
window.addEventListener("blur", () => document.body.classList.add("idle"));
window.addEventListener("focus", () => document.body.classList.remove("idle"));

async function start() {
  ({ settings, limits, names, windows, hotkeys, newTask } = await pywebview.api.init());
  selected = settings.keys[0]?.vk ?? null;
  for (const name of Object.keys(hotkeys)) $("#hotkey").add(new Option(name, name));
  buildBoard();
  buildControls();
  fillWindows();
  render();
  enterCards();
  poll();
}
startSnow();
if (window.pywebview?.api?.init) start(); else window.addEventListener("pywebviewready", start);
