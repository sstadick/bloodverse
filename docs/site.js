const search = document.querySelector("#query");
const results = document.querySelector("#results");
const menu = document.querySelector("#menu");
const root = document.body.dataset.root;
const records = window.entries.map(entry => ({
  ...entry, text: [entry.key, entry.doc, entry.signature].join(" ").toLowerCase()
}));

function selectLink(index) {
  const links = results.querySelectorAll("a");
  links.forEach((link, i) => link.classList.toggle("selected", i === index));
  if (links[index]) {
    search.setAttribute("aria-activedescendant", links[index].id);
    links[index].scrollIntoView({ block: "nearest" });
  } else {
    search.removeAttribute("aria-activedescendant");
  }
}

function update() {
  const q = search.value.toLowerCase().trim();
  results.replaceChildren();
  results.hidden = !q;
  if (!q) return;
  const words = q.split(/\s+/);
  const rank = r => r.name.toLowerCase() === q || r.key.toLowerCase() === q ? 0
    : r.name.toLowerCase().startsWith(q) ? 1 : r.key.toLowerCase().includes(q) ? 2 : 3;
  const matches = records.filter(r => words.every(word => r.text.includes(word)));
  matches.sort((a, b) => rank(a) - rank(b) || a.key.localeCompare(b.key));
  if (!matches.length) results.textContent = "No matches. Try a name such as find or Reader.";
  matches.slice(0, 40).forEach((entry, index) => {
    const link = document.createElement("a");
    link.href = root + "api.html#" + entry.key;
    link.id = "result-" + index;
    const code = document.createElement("code");
    code.textContent = entry.key;
    const summary = document.createElement("span");
    summary.textContent = entry.doc;
    link.append(code, summary);
    results.append(link);
  });
  selectLink(0);
}

function hide() {
  results.hidden = true;
  search.removeAttribute("aria-activedescendant");
}

search.addEventListener("input", update);
search.addEventListener("focus", update);
results.addEventListener("click", hide);
document.addEventListener("click", event => {
  if (!event.target.closest(".search")) hide();
});
document.addEventListener("keydown", event => {
  if (event.key === "/" && !document.activeElement.matches("input, textarea, select") && !event.ctrlKey && !event.metaKey) {
    event.preventDefault();
    search.focus();
    search.select();
  } else if (event.key === "Escape") {
    hide();
    search.blur();
    menu.setAttribute("aria-expanded", "false");
  } else if (document.activeElement === search && !results.hidden) {
    const links = Array.from(results.querySelectorAll("a"));
    if (!links.length) return;
    const selected = results.querySelector(".selected");
    if (event.key === "Enter" && selected) {
      event.preventDefault();
      selected.click();
      search.blur();
    } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const delta = event.key === "ArrowDown" ? 1 : -1;
      selectLink((links.indexOf(selected) + delta + links.length) % links.length);
    }
  }
});
menu.addEventListener("click", () => {
  menu.setAttribute("aria-expanded", String(menu.getAttribute("aria-expanded") !== "true"));
});
