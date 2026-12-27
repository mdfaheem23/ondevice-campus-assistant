// Sends a question, shows the answer while it is being written, then shows the pages behind it.
// Ported from Business RAG's Chat.jsx, without React, so there is nothing to build.

// Shown before the first question. Change them here.
const EXAMPLES = [
  "How many credits does the whole degree have?",
  "In which semester is Machine Learning taught?",
  "What marks does a student need to pass a theory course?",
  "How much is the tuition fee?", // not in the document: shows what happens then
];

const find = (id) => document.getElementById(id);
const thread = find("thread"), welcome = find("welcome"), input = find("question");
const send = find("send"), stop = find("stop"), clear = find("clear");

let running = null; // while an answer is being written: the controller that can stop it
let turns = 0;      // counts questions, so every passage gets its own id


// ---- Building the page ----

// Makes an element. Strings are added as text, never as HTML, so nothing
// written in the document or in an answer can run as code here.
function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

// One line of text: **bold**, and markers like [1] or [1, 2]. cite(n) makes the link for a marker.
function inline(text, cite) {
  return text.split(/(\*\*.+?\*\*|\[\d[\d,\s]*\])/).flatMap((part) => {
    if (/^\*\*.+\*\*$/.test(part)) return el("strong", {}, ...inline(part.slice(2, -2), cite));
    const links = cite && /^\[\d/.test(part) ? part.match(/\d+/g).map((n) => cite(n)) : [];
    return links.length && links.every(Boolean) ? links : part;
  });
}

// Simple Markdown: tables, lists, headings and paragraphs.
function markdown(text, cite) {
  const page = new DocumentFragment();
  let open = null; // the table or list that the next line may belong to
  for (const line of text.split("\n").map((l) => l.trim())) {
    const item = line.match(/^(?:[-*•●]|(\d+)[.)])\s+(.+)/);
    if (line.startsWith("|")) {
      if (open?.tagName !== "TABLE") page.append(el("div", { className: "scroll" }, (open = el("table"))));
      if (/^[|:\s-]+$/.test(line)) continue; // the |---|---| line under the header
      const cell = open.rows.length ? "td" : "th";
      const cells = line.replace(/^\||\|$/g, "").split("|");
      open.append(el("tr", {}, ...cells.map((c) => el(cell, {}, ...inline(c.trim(), cite)))));
    } else if (item) {
      const tag = item[1] ? "OL" : "UL";
      if (open?.tagName !== tag) page.append((open = el(tag)));
      open.append(el("li", item[1] ? { value: item[1] } : {}, ...inline(item[2], cite)));
    } else {
      open = null;
      const heading = line.match(/^#+\s+(.+)/);
      if (/^[*_-]{3,}$/.test(line)) page.append(el("hr")); // a ******* line between sections
      else if (heading) page.append(el("p", {}, el("strong", {}, ...inline(heading[1], cite))));
      else if (line) page.append(el("p", {}, ...inline(line, cite)));
    }
  }
  return page;
}

// "Page 14 · PDF page 15", or "Pages 14–15 · PDF pages 15–16" if the passage runs over a page.
function pageLabel({ page, pages, printed_page }) {
  const extra = pages.at(-1) - page;
  const numbers = (first) => (extra ? `s ${first}–${first + extra}` : ` ${first}`);
  const printed = printed_page > 0 ? `Page${numbers(printed_page)} · ` : ""; // the cover has no number
  return `${printed}PDF page${numbers(page)}`;
}

// A titled group of passage cards.
function passages(title, sources, turn, open) {
  if (!sources.length) return "";
  return el("section", { className: "passages" }, el("h3", {}, title), ...sources.map((s) =>
    el("div", { className: "passage" },
      el("details", { id: `answer${turn}-passage${s.n}`, open },
        el("summary", {}, `[${s.n}] ${pageLabel(s)}`),
        el("div", { className: "text" }, markdown(s.text))),
      el("a", { href: `/document.pdf#page=${s.page}`, target: "_blank", rel: "noopener",
                ariaLabel: `Open page, PDF page ${s.page}` }, "Open page"))));
}

// The finished answer: links on its [1] markers, the passages, and the time it took.
function showResult(reply, text, turn, { answer, refused, sources, stats }) {
  const cited = refused ? [] : sources.filter((s) => s.cited);
  const others = sources.filter((s) => !cited.includes(s));

  const cite = (n) => sources.some((s) => s.n == n) && el("a", {
    href: `#answer${turn}-passage${n}`,
    onclick: () => { find(`answer${turn}-passage${n}`).open = true; }, // then the link scrolls to it
  }, `[${n}]`);
  text.replaceChildren(markdown(answer, cite));

  if (refused) reply.append(el("p", { className: "note" },
    "The document does not seem to contain this. You can check the closest pages yourself."));
  else if (!cited.length) reply.append(el("p", { className: "note" },
    "This answer does not say which page it used. Compare it with the pages below."));

  reply.append(
    passages("Pages used", cited, turn, true),
    passages(cited.length ? "Also checked" : "Pages checked", others, turn, false),
    el("p", { className: "time" }, `Answered in ${stats.total_s.toFixed(1)} seconds`));
}


// ---- Asking ----

// The server sends one JSON object per line. A chunk from the network can end in the middle of a line.
async function* readEvents(response) {
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let waiting = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) return;
    const lines = (waiting + value).split("\n");
    waiting = lines.pop();
    for (const line of lines) yield JSON.parse(line);
  }
}

function setRunning(controller) {
  running = controller;
  send.hidden = running !== null;
  stop.hidden = running === null;
}

async function ask(question) {
  const turn = ++turns;
  const step = el("span", {}, "Searching the document");
  const status = el("p", { className: "typing" }, el("i"), el("i"), el("i"), step);
  const text = el("div", { className: "text" });
  const reply = el("div", { className: "reply", ariaBusy: "true" }, status, text);
  const section = el("section", { className: "turn" }, el("p", { className: "question" }, question), reply);

  welcome.hidden = true;
  clear.hidden = false;
  thread.append(section);
  section.scrollIntoView();
  input.focus({ preventScroll: true });
  setRunning(new AbortController());

  let answer = "";
  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
      signal: running.signal,
    });
    if (!response.ok) throw new Error(`The assistant could not take this question (error ${response.status}).`);

    let finished = false;
    for await (const event of readEvents(response)) {
      if (event.type === "error") throw new Error(event.message);
      if (event.type === "sources") {
        step.textContent = `Reading PDF pages ${[...new Set(event.sources.map((s) => s.page))].join(", ")}`;
      } else if (event.type === "token") {
        status.remove();
        answer += event.text;
        text.replaceChildren(markdown(answer));
      } else if (event.type === "done") {
        finished = true;
        showResult(reply, text, turn, event);
      }
    }
    if (!finished) throw new Error("The answer was cut off. Please ask again.");
  } catch (error) {
    if (error.name === "AbortError") {
      reply.append(el("p", { className: "note" }, "Stopped."));
    } else {
      console.error(error);
      const offline = error instanceof TypeError; // what fetch throws when the server is gone
      reply.append(el("p", { className: "error" },
        offline ? "Can't reach the assistant. Check that the campus command is still running, then ask again." : error.message));
      input.value ||= question; // ready to try again
    }
  } finally {
    status.remove();
    reply.ariaBusy = "false"; // tells screen readers the answer is complete
    setRunning(null);
  }
}


// ---- Buttons and keys ----

find("form").addEventListener("submit", (event) => {
  event.preventDefault();
  if (running) return; // one answer at a time; the text stays in the box
  const question = input.value.trim();
  input.value = "";
  if (question) ask(question);
  else input.reportValidity(); // only spaces: the browser's own "fill in this field" message
});

stop.addEventListener("click", () => { running?.abort(); input.focus(); });
document.addEventListener("keydown", (event) => { if (event.key === "Escape") running?.abort(); });

clear.addEventListener("click", () => {
  running?.abort();
  document.querySelectorAll(".turn").forEach((turn) => turn.remove());
  welcome.hidden = false;
  clear.hidden = true;
  input.focus();
});

find("examples").append(...EXAMPLES.map((question) =>
  el("button", { type: "button", className: "quiet", onclick: () => ask(question) }, question)));

fetch("/api/info").then((response) => response.json()).then(({ model, document: title, settings }) => {
  find("document").textContent = title;
  find("model").textContent = model;
  const host = new URL(settings.base_url).hostname;
  if (!["localhost", "127.0.0.1", "[::1]"].includes(host)) find("where").textContent = `Model running on ${host}`;
});
