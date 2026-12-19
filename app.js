"use strict";

const editor = document.querySelector("#editor");
const checkButton = document.querySelector("#checkButton");
const clearButton = document.querySelector("#clearButton");
const sampleButton = document.querySelector("#sampleButton");
const applyButton = document.querySelector("#applyAllButton");
const copyButton = document.querySelector("#copyButton");
const countLabel = document.querySelector("#countLabel");
const issueCount = document.querySelector("#issueCount");
const resultsContent = document.querySelector("#resultsContent");
let correctedText = "";

function updateCount() {
  const text = editor.value;
  const words = text.trim() ? text.trim().split(/\s+/u).length : 0;
  countLabel.innerHTML = `${words} ${words === 1 ? "word" : "words"} <span>·</span> ${text.length} characters`;
  clearButton.disabled = text.length === 0;
}

function escapeHtml(value) {
  return value.replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
}

async function checkText() {
  const text = editor.value.trim();
  if (!text) {
    editor.focus();
    return;
  }
  checkButton.disabled = true;
  checkButton.classList.add("checking");
  checkButton.querySelector(".button-label").textContent = "Correcting…";
  applyButton.hidden = true;
  copyButton.hidden = true;
  issueCount.textContent = "…";
  resultsContent.innerHTML = `<div class="review-state"><div class="review-icon spinner">◌</div><h2>Reading your Malayalam…</h2><p>The local correction model is working on your text.</p></div>`;
  try {
    const response = await fetch("/api/correct", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Correction failed. Please try again.");
    correctedText = payload.corrected_text;
    const unchanged = correctedText.trim() === text.trim();
    issueCount.textContent = unchanged ? "0" : "AI";
    resultsContent.innerHTML = `<div class="correction-result"><div class="result-summary">${unchanged ? "The model did not suggest a change." : "Here is the corrected draft."}</div><pre class="corrected-text" lang="ml">${escapeHtml(correctedText)}</pre><p class="model-note">Review carefully. A correction model can miss errors or alter your intended meaning.</p></div>`;
    applyButton.hidden = false;
    copyButton.hidden = false;
  } catch (error) {
    issueCount.textContent = "!";
    let detail = "The local correction server is not responding. Start it with <code>python app_server.py</code>, then open <code>http://127.0.0.1:8000</code>.";
    if (location.protocol === "file:") {
      detail = "You opened the HTML file directly. Start <code>python app_server.py</code> from the project folder, then open <code>http://127.0.0.1:8000</code> instead.";
    } else if (!(error instanceof TypeError) && error.message) {
      detail = escapeHtml(error.message);
    }
    resultsContent.innerHTML = `<div class="review-state"><div class="review-icon">!</div><h2>Could not reach the local corrector.</h2><p>${detail}</p></div>`;
  } finally {
    checkButton.disabled = false;
    checkButton.classList.remove("checking");
    checkButton.querySelector(".button-label").textContent = "Correct my writing";
  }
}

checkButton.addEventListener("click", checkText);
editor.addEventListener("input", updateCount);
clearButton.addEventListener("click", () => {
  editor.value = "";
  correctedText = "";
  updateCount();
  issueCount.textContent = "—";
  applyButton.hidden = true;
  copyButton.hidden = true;
  resultsContent.innerHTML = `<div class="empty-state"><div class="empty-art"><span class="art-star star-one">✳</span><span class="art-paper"><span></span><span></span><span></span><i>✓</i></span><span class="art-star star-two">✦</span></div><h2>Ready when you are.</h2><p>Your complete corrected draft<br />will appear here.</p><span class="empty-hint">Spelling · Grammar · Clarity</span></div>`;
  editor.focus();
});
sampleButton.addEventListener("click", () => {
  editor.value = "മലയാലം ഭാഷ മനോഹരമാണ്. ഇന്നലെ ഞാൻ സ്കൂളിൽ പോകുന്നു.";
  updateCount();
  editor.focus();
});
applyButton.addEventListener("click", () => {
  if (!correctedText) return;
  editor.value = correctedText;
  updateCount();
});
copyButton.addEventListener("click", async () => {
  if (!correctedText) return;
  try {
    await navigator.clipboard.writeText(correctedText);
    copyButton.textContent = "Copied";
    setTimeout(() => { copyButton.textContent = "Copy"; }, 1400);
  } catch {
    copyButton.textContent = "Select text to copy";
  }
});
updateCount();
