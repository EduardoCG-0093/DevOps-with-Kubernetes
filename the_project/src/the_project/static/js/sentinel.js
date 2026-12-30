"use strict";

const settings = document.body.dataset;
const select = selector => document.querySelector(selector);
const composer = select("#composer");
const task = select("#task");
const tasks = select("#tasks");

const taskNote = select("#task-note");
let saving = false;
let loaded = false;

function updateProgress() {
  const total = tasks.children.length;
  const done = tasks.querySelectorAll("input:checked").length;
  select("progress").max = Math.max(1, total);
  select("progress").value = done;
  select("#completed").textContent = `${done} / ${total} complete`;
}

function updateComposer() {
  const length = task.value.length;
  select("#count").textContent = `${length} / ${task.maxLength}`;
  composer.querySelector("button").disabled = saving || !loaded || !task.value.trim() || length > task.maxLength;
}

function appendTodo(text) {
  const item = document.createElement("li");
  const label = document.createElement("label");
  const box = document.createElement("input");
  box.type = "checkbox";
  const title = document.createElement("span");
  title.textContent = text;
  label.append(box, title);
  item.append(label);
  tasks.append(item);
}

function showHint() {
  taskNote.textContent = tasks.children.length
    ? "Saved in server memory. Checkmarks reset on reload."
    : "No todos yet. Add your first task above.";
}

async function requestTodos(options = {}) {
  const response = await fetch(settings.todoPath, {
    cache: "no-store", signal: AbortSignal.timeout(Number(settings.timeoutMs)), ...options
  });
  if (!response.ok) throw new Error("HTTP " + response.status);
  return response.json();
}

async function loadTodos() {
  try {
    const todos = await requestTodos();
    if (!Array.isArray(todos)) throw new Error("Invalid list");
    todos.forEach(todo => appendTodo(todo.text));
    loaded = true;
    showHint();
    updateProgress();
    updateComposer();
  } catch {
    taskNote.textContent = `Cannot load todos. Retrying in ${Number(settings.retryMs) / 1000} seconds…`;
    setTimeout(loadTodos, Number(settings.retryMs));
  }
}

composer.addEventListener("submit", async event => {
  event.preventDefault();
  const text = task.value.trim();
  if (saving || !loaded || !text || task.value.length > task.maxLength) return;
  saving = true;
  task.readOnly = true;
  updateComposer();
  taskNote.textContent = "Saving…";
  try {
    const todo = await requestTodos({
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({text})
    });
    if (typeof todo.text !== "string") throw new Error("Invalid todo");
    appendTodo(todo.text);
    task.value = "";
    updateProgress();
    showHint();
  } catch {
    taskNote.textContent = "Save unconfirmed. Your text is here. Check the list before retrying.";
  } finally {
    saving = false;
    task.readOnly = false;
    updateComposer();
    task.focus();
  }
});

task.addEventListener("input", updateComposer);
tasks.addEventListener("change", updateProgress);
updateComposer();
updateProgress();
loadTodos();

const photo = select("#photo");
const expand = select(".expand");
const notice = select("#notice");
let deadline = 0;
let busy = false;
let currentURL;

function schedule(milliseconds, warning = "") {
  deadline = Date.now() + Math.max(1000, milliseconds);
  notice.textContent = warning;
  notice.hidden = !warning;
  select("#timer-label").textContent = warning ? "Retry in" : "Refresh in";
}

async function loadSnapshot() {
  if (busy || document.hidden) return;
  busy = true;
  let candidate;
  let retry = Number(settings.imageRetry);
  try {
    const response = await fetch(select("figure").dataset.url, {cache: "no-store"});
    const header = name => response.headers.get(name);
    retry = Number(header("Retry-After") || header("X-Retry-Seconds")) || retry;
    if (!response.ok || header("Content-Type") !== "image/jpeg") throw Error("Unavailable");
    const received = Date.now();
    const blob = await response.blob();
    candidate = URL.createObjectURL(blob);
    const next = new Image();
    next.src = candidate;
    await next.decode();

    const state = header("X-Image-Cache");
    const saved = new Date(Number(header("X-Saved-At")) * 1000).toISOString();
    const remaining = Number(header("X-Remaining-Ms"));
    const oldURL = currentURL;
    currentURL = candidate;
    candidate = null;
    photo.src = currentURL;
    expand.href = currentURL;
    photo.hidden = expand.hidden = false;
    select("#placeholder").hidden = true;
    if (oldURL) URL.revokeObjectURL(oldURL);

    select("#dimensions").textContent = `${next.naturalWidth} × ${next.naturalHeight}`;
    select("#status").textContent = "CACHE / " + state;
    select("#image-id").textContent = "#" + header("X-Picsum-Id");
    select("#bytes").textContent = (blob.size / 1024).toFixed(1) + " KiB";
    select("#saved").textContent = saved.slice(11, 19);
    select("#saved").title = saved;
    if (state === "STALE") {
      schedule(retry * 1000, "Showing the last saved photo. Refresh failed.");
    } else {
      schedule(remaining - (Date.now() - received));
    }
  } catch {
    if (candidate) URL.revokeObjectURL(candidate);
    select("#status").textContent = currentURL ? "LAST SNAPSHOT" : "OFFLINE";
    select("#placeholder").textContent = "Photo unavailable";
    schedule(retry * 1000, "Could not load a new photo. Retrying automatically.");
  } finally {
    busy = false;
    tick();
  }
}

function tick() {
  if (busy || document.hidden) return;
  const seconds = Math.ceil((deadline - Date.now()) / 1000);
  if (seconds <= 0) {
    select("#timer").textContent = "Loading…";
    loadSnapshot();
    return;
  }
  select("#timer").textContent = [Math.floor(seconds / 60), seconds % 60]
    .map(value => String(value).padStart(2, "0")).join(":");
}

document.addEventListener("visibilitychange", tick);
setInterval(tick, 1000);
tick();
