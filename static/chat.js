"use strict";

const form = document.querySelector("#chat-form");
const input = document.querySelector("#pergunta");
const send = document.querySelector("#send");
const reset = document.querySelector("#reset");
const log = document.querySelector("#messages");
const scroll = document.querySelector("#chat-scroll");
const suggestions = document.querySelector("#suggestions");
const error = document.querySelector("#chat-error");
const catalog = document.querySelector("#catalog");
const logo = document.querySelector("#brand-logo");
const turns = [];
const formatter = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });

function node(tag, className, text) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text) el.textContent = text;
  return el;
}

function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const use = document.createElementNS(svg.namespaceURI, "use");
  use.setAttribute("href", `#icon-${name}`);
  svg.setAttribute("aria-hidden", "true");
  svg.append(use);
  return svg;
}

function message(role, text) {
  const article = node("div", `message ${role}`);
  const content = node("div");
  const bubble = node("div", "bubble", text);
  content.append(node("p", "message-label", role === "user" ? "VOCÊ" : "CONSULTOR"), bubble);
  if (role === "agent") {
    const avatar = node("span", "avatar");
    avatar.setAttribute("aria-hidden", "true");
    avatar.append(icon("spark"));
    article.append(avatar);
  }
  article.append(content);
  log.append(article);
  return { article, bubble };
}

function resizeInput() {
  input.style.height = "auto";
  input.style.height = `${input.scrollHeight}px`;
}

function showEnd() {
  scroll.scrollTop = scroll.scrollHeight;
}

function setBusy(busy) {
  send.disabled = busy;
  reset.disabled = busy;
  input.readOnly = busy;
}

function hideError() {
  error.hidden = true;
  error.textContent = "";
}

function renderCatalog(items) {
  const rows = items.map((item) => {
    const row = node("article", "catalog-row");
    const mark = node("span", "car-icon");
    mark.append(icon("car"));
    const details = node("div");
    details.append(
      node("h3", "", item.categoria),
      node("p", "", `Grupo ${item.grupo} · ${item.modelos.join(", ")} ou similares`)
    );
    const price = node("div", "catalog-price");
    price.append(node("strong", "", formatter.format(item.antecipado / 100)), node("span", "", "por dia"));
    row.title = `Na retirada: ${formatter.format(item.retirada / 100)} por dia`;
    row.append(mark, details, price);
    return row;
  });
  catalog.replaceChildren(...rows);
  const count = document.querySelector("#catalog-count");
  count.textContent = `${items.length} grupos`;
  count.hidden = false;
}

async function loadCatalog() {
  try {
    const result = await fetch("/api/catalogo");
    if (!result.ok) throw new Error("Falha ao carregar o catálogo.");
    renderCatalog(await result.json());
  } catch {
    catalog.replaceChildren(node("p", "notice", "Não foi possível carregar o catálogo."));
  }
}

function showBrandFallback() {
  logo.hidden = true;
  document.querySelector("#brand-fallback").hidden = false;
}
logo.addEventListener("error", showBrandFallback);
if (logo.complete && !logo.naturalWidth) showBrandFallback();

suggestions.addEventListener("click", (event) => {
  const chip = event.target.closest("button[data-prompt]");
  if (!chip || send.disabled) return;
  input.value = chip.dataset.prompt;
  resizeInput();
  input.focus();
});

reset.addEventListener("click", () => {
  turns.length = 0;
  while (log.children.length > 1) log.lastElementChild.remove();
  suggestions.hidden = false;
  input.value = "";
  hideError();
  resizeInput();
  scroll.scrollTop = 0;
  input.focus();
});

input.addEventListener("input", resizeInput);
input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing && !send.disabled) {
    event.preventDefault();
    form.requestSubmit();
  }
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const pergunta = input.value.trim();
  if (!pergunta || send.disabled) return;
  hideError();
  setBusy(true);
  suggestions.hidden = true;
  input.value = "";
  resizeInput();
  const sent = message("user", pergunta);
  const status = message("agent", "Preparando a resposta");
  status.article.classList.add("pending");
  const dots = node("span", "dots");
  dots.setAttribute("aria-hidden", "true");
  dots.append(node("i"), node("i"), node("i"));
  status.bubble.append(dots);
  showEnd();

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pergunta, historico: turns }),
    });
    const data = await response.json();
    if (!response.ok || typeof data.resposta !== "string" || !data.resposta.trim()) {
      throw new Error(typeof data.detail === "string" ? data.detail : "Resposta inválida do agente.");
    }
    status.article.remove();
    const reply = message("agent", data.resposta);
    turns.push({ pergunta, resposta: data.resposta });
    if (turns.length > 8) turns.shift();
    scroll.scrollTop = Math.min(scroll.scrollHeight - scroll.clientHeight, reply.article.offsetTop - log.offsetTop);
  } catch (failure) {
    sent.article.remove();
    status.article.remove();
    input.value = pergunta;
    resizeInput();
    suggestions.hidden = turns.length > 0;
    error.textContent = failure instanceof TypeError || failure instanceof SyntaxError
      ? "Não foi possível comunicar com o servidor. Tente novamente."
      : failure.message;
    error.hidden = false;
  } finally {
    setBusy(false);
    input.focus({ preventScroll: true });
  }
});

loadCatalog();
