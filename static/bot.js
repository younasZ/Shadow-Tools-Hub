const el = id => document.getElementById(id);
el("toggle").onclick = () => { el("chat").hidden = !el("chat").hidden; };
function say(text, cls) {
  const p = document.createElement("p"); p.textContent = text; p.className = cls || "";
  el("log").append(p); el("log").scrollTop = el("log").scrollHeight;
}
el("ask").onsubmit = async e => {
  e.preventDefault();
  const q = el("q").value.trim(); if (!q) return;
  say(q, "me"); el("q").value = "";
  try {
    const r = await fetch("/api/ask", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({q})});
    say((await r.json()).a);
  } catch { say("The bot could not answer. Please use the WhatsApp button."); }
};
