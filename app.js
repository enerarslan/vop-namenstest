const account = document.querySelector("#account");
const entry = document.querySelector("#entry");
const statusLine = document.querySelector("#status");
const results = document.querySelector("#results");
const examples = document.querySelectorAll("[data-pair]");
const labels = {
  EPC: ["EPC v1.0", "Akzente entfernen, ü wie u, ö wie o oder oe"],
  "+ue": ["+ ue", "Zusätzlich gilt ue als u, auch in Bauer."],
  Examples: ["Nur die Beispiele", "Nur die im Text genannten Zeichen ersetzen. So bleiben etwa ş und ł stehen."],
  Order: ["Freie Reihenfolge", "EPC-Basis mit sortierten Wörtern"],
  Edit: ["Levenshtein", "Auf EPC-Basis ein Eingriff ab sieben Zeichen ohne Leerzeichen"],
  JW: ["Jaro-Winkler", "Auf EPC-Basis ab 0,95 ein Treffer"]
};
let explain;

function element(tag, text, className = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  return node;
}

function displayName(parts) {
  const line = document.createElement("code");
  for (const [text, changed] of parts) {
    if (text) line.append(changed ? element("mark", text) : text);
  }
  return line;
}

function update() {
  for (const button of examples) {
    button.setAttribute("aria-pressed", button.dataset.pair === account.value + "|" + entry.value);
  }
  if (!explain) return;
  results.replaceChildren();
  const data = JSON.parse(explain(account.value, entry.value));
  statusLine.textContent = data.error || "";
  if (data.error) return;
  for (const [rule, [outcome, left, right, reason]] of Object.entries(data.rows)) {
    const [title, subtitle] = labels[rule];
    const row = element("article", "");
    const ruleInfo = element("div", "");
    ruleInfo.append(element("h3", title), element("p", subtitle));
    const names = element("div", "", "names");
    names.append(displayName(left), displayName(right));
    const decision = element("div", "");
    const style = {"Match": "yes", "Close Match": "near", "No Match": "no"}[outcome];
    decision.append(element("strong", outcome, style), element("p", reason));
    row.append(ruleInfo, names, decision);
    results.append(row);
  }
}

for (const input of [account, entry]) input.addEventListener("input", update);
for (const button of examples) {
  button.addEventListener("click", () => {
    [account.value, entry.value] = button.dataset.pair.split("|");
    update();
  });
}

async function start() {
  update();
  try {
    const [python, source] = await Promise.all([loadPyodide(), fetch("./rules.py")]);
    if (!source.ok) throw new Error("rules.py");
    python.runPython(await source.text());
    explain = python.globals.get("explain");
    update();
  } catch {
    statusLine.textContent = "Vergleich nicht verfügbar. Bitte über einen lokalen Webserver öffnen und die Verbindung zum Pyodide-CDN prüfen.";
  }
}
start();
