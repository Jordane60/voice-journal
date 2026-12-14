const searchDialog = $("workspace-search");
const workspaceQuery = $("workspace-query");
const workspaceResults = $("workspace-results");
const scopeButtons = [...$("search-scope").querySelectorAll("button")];
let searchScope = "all";
let workspaceHits = [];
let selectedHit = -1;
let searchVersion = 0;
let searchDelay = null;
let searchOrigin = null;

function searchSince() {
  const value = $("search-date").value;
  if (value === "") return null;
  const date = new Date();
  date.setDate(date.getDate() - Number(value));
  const pad = (n) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

function selectHit(index, scroll = false) {
  const old = workspaceResults.children[selectedHit];
  old?.setAttribute("aria-selected", "false");
  selectedHit = index;
  const row = workspaceResults.children[index];
  if (!row) {
    workspaceQuery.removeAttribute("aria-activedescendant");
    return;
  }
  row.setAttribute("aria-selected", "true");
  workspaceQuery.setAttribute("aria-activedescendant", row.id);
  if (scroll) row.scrollIntoView({ block: "nearest" });
}

function renderSearch(results) {
  workspaceHits = results.hits;
  const rows = workspaceHits.map((hit, i) => {
    const row = document.createElement("li");
    row.id = `workspace-hit-${i}`;
    row.setAttribute("role", "option");
    row.setAttribute("aria-selected", "false");
    const heading = document.createElement("strong");
    const meta = document.createElement("span");
    meta.className = "search-meta";
    if (hit.kind === "journal") {
      heading.textContent = hit.excerpt || hit.heading;
      meta.textContent = ["Journal", dayTitle(hit.date), hit.heading].filter(Boolean).join(" · ");
    } else {
      heading.textContent = hit.title;
      const due = hit.due ? new Date(hit.due).toLocaleString(undefined, {
        month: "short", day: "numeric", hour: "numeric", minute: "2-digit",
      }) : hit.date ? dayTitle(hit.date) : "";
      meta.textContent = ["Task", hit.completed ? "Completed" : "Open", due, hit.excerpt].filter(Boolean).join(" · ");
    }
    const icon = $(hit.kind === "journal" ? "journal-nav" : "tasks-nav").querySelector("svg").cloneNode(true);
    row.append(icon, heading, meta);
    row.onpointerenter = () => selectHit(i);
    row.onclick = () => openHit(i);
    return row;
  });
  workspaceResults.replaceChildren(...rows);
  selectHit(rows.length ? 0 : -1);
  $("workspace-search-status").textContent = results.limited
    ? `${rows.length} results shown. Refine your search to see more.`
    : rows.length ? `${rows.length} ${rows.length === 1 ? "result" : "results"}` : "No matching entries or tasks.";
}

function scheduleSearch() {
  clearTimeout(searchDelay);
  const version = ++searchVersion;
  const query = workspaceQuery.value.trim();
  workspaceResults.replaceChildren();
  workspaceHits = [];
  selectHit(-1);
  $("workspace-search-status").textContent = query ? "Searching…" : "Search journal entries and tasks.";
  if (!query) return;
  const options = { query, scope: searchScope, since: searchSince(), status: $("search-task-status").value };
  searchDelay = setTimeout(async () => {
    try {
      const results = await invoke("search_workspace", { query: options });
      if (version === searchVersion && searchDialog.open) renderSearch(results);
    } catch (error) {
      if (version === searchVersion) $("workspace-search-status").textContent = String(error);
    }
  }, 160);
}

async function openHit(index) {
  const hit = workspaceHits[index];
  if (!hit) return;
  searchOrigin = null;
  searchDialog.close();
  if (!await flushSave()) return;
  if (hit.kind === "journal") await openSource(hit);
  else await openTask(hit.id);
}

function showSearch() {
  if (searchDialog.open) {
    workspaceQuery.focus();
    return;
  }
  if (document.querySelector("dialog[open]")) return;
  searchOrigin = document.activeElement;
  searchDialog.showModal();
  workspaceQuery.focus();
  workspaceQuery.select();
  scheduleSearch();
}

$("global-search").onclick = showSearch;
$("close-search").onclick = () => searchDialog.close();
searchDialog.onclose = () => {
  searchVersion++;
  clearTimeout(searchDelay);
  searchOrigin?.focus();
  searchOrigin = null;
};
workspaceQuery.oninput = scheduleSearch;
$("search-date").onchange = scheduleSearch;
$("search-task-status").onchange = scheduleSearch;
scopeButtons.forEach((button) => {
  button.onclick = () => {
    searchScope = button.dataset.scope;
    for (const item of scopeButtons) item.setAttribute("aria-pressed", String(item === button));
    $("search-task-status").disabled = searchScope === "journal";
    scheduleSearch();
    workspaceQuery.focus();
  };
});
workspaceQuery.onkeydown = (event) => {
  if (!workspaceHits.length) return;
  if (event.key === "Enter" && selectedHit >= 0) {
    event.preventDefault();
    openHit(selectedHit);
  } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
    event.preventDefault();
    const step = event.key === "ArrowDown" ? 1 : -1;
    selectHit((selectedHit + step + workspaceHits.length) % workspaceHits.length, true);
  }
};
document.addEventListener("keydown", (event) => {
  if (event.ctrlKey && !event.altKey && !event.shiftKey && !event.metaKey && event.key.toLowerCase() === "k") {
    event.preventDefault();
    showSearch();
  }
});
