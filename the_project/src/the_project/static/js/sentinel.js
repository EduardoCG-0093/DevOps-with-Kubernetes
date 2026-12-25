"use strict";

const select = selector => document.querySelector(selector);
const form = select("form");
const boxes = Array.from(form.querySelectorAll("input"));
const key = "sentinel.storage.1.12";

function updateProgress() {
  const done = boxes.filter(box => box.checked).length;
  select("progress").value = done;
  select("output").textContent = `${done} / ${boxes.length} complete`;
  try {
    sessionStorage.setItem(key, JSON.stringify(boxes.map(box => box.checked)));
  } catch {
    select("footer span").textContent = "Manual checks · Until reload";
  }
}

try {
  const saved = JSON.parse(sessionStorage.getItem(key) || "[]");
  boxes.forEach((box, i) => { box.checked = saved[i] === true; });
} catch {
  // Storage may be unavailable in private browsing.
}
form.addEventListener("change", updateProgress);
form.addEventListener("reset", () => requestAnimationFrame(updateProgress));
updateProgress();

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
  let retry = 30;
  try {
    const response = await fetch(select("figure").dataset.url, {cache: "no-store"});
    const header = name => response.headers.get(name);
    retry = Number(header("Retry-After") || header("X-Retry-Seconds")) || 30;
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
