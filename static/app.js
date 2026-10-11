"use strict";

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (character) => ({
  "&": "&amp;",
  "<": "&lt;",
  ">": "&gt;",
  '"': "&quot;",
  "'": "&#39;"
})[character]);
const icon = (name) => `<svg class="icon" aria-hidden="true"><use href="#i-${name}"/></svg>`;
const dateLabel = (value) => value ? new Intl.DateTimeFormat("es-CR", {
  day: "numeric",
  month: "short",
  year: "numeric"
}).format(new Date(`${value.slice(0, 10)}T12:00:00`)) : "A tu ritmo";
const today = () => new Intl.DateTimeFormat("en-CA", {
  timeZone: "America/Costa_Rica",
  year: "numeric",
  month: "2-digit",
  day: "2-digit"
}).format(new Date());
const kindInfo = {
  achievement: {
    label: "Logro",
    icon: "star",
    color: "peach"
  },
  learning: {
    label: "Aprendizaje",
    icon: "leaf",
    color: "sage"
  },
  reflection: {
    label: "Reflexión",
    icon: "spark",
    color: "lavender"
  }
};
const statusInfo = {
  active: "En marcha",
  paused: "En pausa",
  completed: "Completada"
};

class ApiError extends Error {
  constructor(message, fields = {}) {
    super(message);
    this.fields = fields;
  }
}

class ApiClient {
  csrfToken() {
    return document.cookie.split("; ").find((item) => item.startsWith("csrftoken="))?.split("=").slice(1)
      .join("=") ?? "";
  }

  async request(path, {
    method = "GET",
    data
  } = {}) {
    const url = new URL(path, window.location.origin);
    if (url.origin !== window.location.origin) throw new ApiError("La dirección solicitada no es válida.");
    const headers = {
      Accept: "application/json"
    };
    if (method !== "GET") {
      if (!this.csrfToken()) await this.request("/api/v1/auth/csrf/");
      headers["X-CSRFToken"] = this.csrfToken();
      headers["Content-Type"] = "application/json";
    }
    let response;
    try {
      response = await fetch(url, {
        method,
        headers,
        credentials: "same-origin",
        ...(data === undefined ? {} : {
          body: JSON.stringify(data)
        })
      });
    } catch {
      throw new ApiError("No pudimos conectar. Revisa tu conexión e inténtalo otra vez.");
    }
    if (response.status === 204) return null;
    const json = response.headers.get("content-type")?.includes("application/json") ? await response
    .json() : {};
    if (!response.ok) {
      const fallback = response.status === 403 ?
        "No se pudo validar la sesión. Recarga la página e inténtalo de nuevo." : response.status === 429 ?
        "Has hecho varios intentos. Espera un momento y vuelve a intentarlo." :
        "No pudimos completar la acción. Inténtalo otra vez.";
      throw new ApiError(json.detail || fallback, json);
    }
    return json;
  }
}

class FormFeedback {
  static clear(form, errorElement) {
    errorElement.hidden = true;
    errorElement.replaceChildren();
    $$('[aria-invalid="true"]', form).forEach((field) => field.removeAttribute("aria-invalid"));
  }

  static show(form, element, error) {
    const labels = {
      email: "Correo",
      password: "Contraseña",
      first_name: "Nombre",
      last_name: "Apellidos",
      current_password: "Contraseña actual",
      new_password: "Nueva contraseña",
      title: "Título",
      body: "Registro",
      occurred_on: "Fecha",
      target_date: "Fecha objetivo",
      goal: "Meta",
      progress: "Avance",
      status: "Estado",
      description: "Motivación"
    };
    const messages = Object.entries(error.fields ?? {}).filter(([name]) => name !== "detail").map(([name,
      value
    ]) => {
      const field = form.elements.namedItem(name);
      if (field) field.setAttribute("aria-invalid", "true");
      return `${labels[name] ? `${labels[name]}: ` : ""}${Array.isArray(value) ? value.join(" ") : String(value)}`;
    });
    element.textContent = messages.length ? messages.join(" · ") : error.message;
    element.hidden = false;
    form.querySelector('[aria-invalid="true"]')?.focus();
  }

  static busy(form, busy) {
    const button = $('button[type="submit"]', form);
    form.setAttribute("aria-busy", String(busy));
    button.disabled = busy;
    if (busy) {
      button.dataset.label = button.innerHTML;
      button.textContent = "Guardando…";
    } else if (button.dataset.label) button.innerHTML = button.dataset.label;
  }
}

class Notifications {
  static show(message) {
    clearTimeout(this.timer);
    const toast = $("#toast");
    toast.textContent = message;
    toast.hidden = false;
    this.timer = setTimeout(() => {
      toast.hidden = true;
    }, 4500);
  }
}

class AuthPage {
  constructor(api) {
    this.api = api;
  }

  mount() {
    $("#auth-form").addEventListener("submit", (event) => this.submit(event));
    $$('[data-password]').forEach((button) => button.addEventListener("click", () => {
      const input = document.getElementById(button.dataset.password);
      const visible = input.type === "password";
      input.type = visible ? "text" : "password";
      button.textContent = visible ? "Ocultar" : "Mostrar";
      button.setAttribute("aria-pressed", String(visible));
    }));
  }

  async submit(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const errorElement = $("#auth-error");
    FormFeedback.clear(form, errorElement);
    FormFeedback.busy(form, true);
    try {
      await this.api.request(`/api/v1/auth/${form.dataset.mode}/`, {
        method: "POST",
        data: Object.fromEntries([...new FormData(form)].filter(([key]) => key !==
          "csrfmiddlewaretoken"))
      });
      window.location.assign("/");
    } catch (error) {
      FormFeedback.show(form, errorElement, error);
    } finally {
      FormFeedback.busy(form, false);
    }
  }
}

class RecordRenderer {
  static empty(type, filtered = false) {
    if (filtered)
    return `<div class="empty-state"><div class="section-icon">${icon("search")}</div><h3>No encontramos coincidencias</h3><p>Prueba con otra palabra o cambia el filtro.</p></div>`;
    const entry = type === "entry";
    return `<div class="empty-state"><div class="section-icon">${icon(entry ? "book" : "target")}</div><h3>${entry ? "Tu primera página te espera" : "¿Qué te gustaría conseguir?"}</h3><p>${entry ? "Recuerda un logro, guarda un aprendizaje o escribe cómo te sientes hoy." : "Una intención clara es un buen comienzo. Define una meta y dale tu propio ritmo."}</p><button class="button secondary" data-new-${entry ? "entry" : "goal"}>${icon("plus")}${entry ? "Escribir mi primer registro" : "Crear una meta"}</button></div>`;
  }

  static entry(entry, compact = false) {
    const info = kindInfo[entry.kind];
    const emblem = `<span class="entry-emblem ${info.color}">${icon(info.icon)}</span>`;
    const metadata =
      `<div class="entry-meta"><span class="entry-kind">${info.label}</span><span>${escapeHtml(dateLabel(entry.occurred_on))}</span></div>`;
    if (compact)
    return `<button class="recent-entry" data-edit-entry="${escapeHtml(entry.id)}" aria-label="Editar registro: ${escapeHtml(entry.title)}">${emblem}<div class="recent-entry-copy"><h3>${escapeHtml(entry.title)}</h3><p>${escapeHtml(entry.body)}</p>${metadata}</div></button>`;
    return `<button class="record-card" data-edit-entry="${escapeHtml(entry.id)}" aria-label="Editar registro: ${escapeHtml(entry.title)}"><div class="record-card-top">${emblem}<span>${escapeHtml(dateLabel(entry.occurred_on))}</span></div><h3>${escapeHtml(entry.title)}</h3><p>${escapeHtml(entry.body)}</p><div class="entry-meta"><span class="entry-kind">${info.label}</span><span>${entry.goal_title ? `↗ ${escapeHtml(entry.goal_title)}` : "Ver página ↗"}</span></div></button>`;
  }

  static goal(goal, compact = false) {
    const progress = Math.min(100, Math.max(0, Number(goal.progress) || 0));
    const bar =
      `<div class="progress-label"><span>${escapeHtml(dateLabel(goal.target_date))}</span><strong>${progress}%</strong></div><div class="progress-track" role="progressbar" aria-label="Avance de ${escapeHtml(goal.title)}" aria-valuenow="${progress}" aria-valuemin="0" aria-valuemax="100"><div class="progress-fill" style="--progress:${progress}%"></div></div>`;
    if (compact)
    return `<button class="compact-goal" data-edit-goal="${escapeHtml(goal.id)}" aria-label="Editar meta: ${escapeHtml(goal.title)}"><h3>${escapeHtml(goal.title)}</h3>${bar}</button>`;
    return `<button class="record-card goal-card" data-edit-goal="${escapeHtml(goal.id)}" aria-label="Editar meta: ${escapeHtml(goal.title)}"><div class="record-card-top"><span class="entry-emblem lavender">${icon("target")}</span><span class="status-badge ${escapeHtml(goal.status)}">${statusInfo[goal.status]}</span></div><h3>${escapeHtml(goal.title)}</h3><p>${escapeHtml(goal.description || "Cada paso te acerca a esta meta.")}</p>${bar}</button>`;
  }

  static pagination(data, type) {
    if (!data.previous && !data.next) return "";
    return `<button class="button secondary" data-page-type="${type}" data-page-url="${escapeHtml(data.previous ?? "")}" ${data.previous ? "" : "disabled"}>← Anterior</button><span>${data.count} en total</span><button class="button secondary" data-page-type="${type}" data-page-url="${escapeHtml(data.next ?? "")}" ${data.next ? "" : "disabled"}>Siguiente →</button>`;
  }
}

class JournalPage {
  constructor(api) {
    this.api = api;
    this.entries = new Map();
    this.goals = new Map();
    this.section = "resumen";
    this.editingEntry = null;
    this.editingGoal = null;
    this.listVersions = {
      entry: 0,
      goal: 0
    };
    this.searchTimers = {};
  }

  async mount() {
    $("#today-label").textContent = new Intl.DateTimeFormat("es-CR", {
      day: "numeric",
      month: "long",
      year: "numeric",
      timeZone: "America/Costa_Rica"
    }).format(new Date());
    document.addEventListener("click", (event) => this.handleClick(event));
    window.addEventListener("hashchange", () => this.run(() => this.navigate()));
    $("#menu-toggle").addEventListener("click", () => this.toggleMenu(!$("#sidebar").classList.contains(
      "open")));
    $("#sidebar-backdrop").addEventListener("click", () => this.toggleMenu(false));
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") this.toggleMenu(false);
    });
    $("#logout").addEventListener("click", () => this.run(() => this.logout()));
    $("#entry-form").addEventListener("submit", (event) => this.saveEntry(event));
    $("#goal-form").addEventListener("submit", (event) => this.saveGoal(event));
    $("#profile-form").addEventListener("submit", (event) => this.saveProfile(event));
    $("#password-form").addEventListener("submit", (event) => this.savePassword(event));
    $("#delete-entry").addEventListener("click", () => this.run(() => this.deleteRecord("entry")));
    $("#delete-goal").addEventListener("click", () => this.run(() => this.deleteRecord("goal")));
    $("#goal-progress").addEventListener("input", () => this.syncProgress());
    $("#goal-status").addEventListener("change", () => this.syncStatus());
    ["entry", "goal"].forEach((type) => {
      $(`#${type}-search`).addEventListener("input", () => {
        clearTimeout(this.searchTimers[type]);
        this.searchTimers[type] = setTimeout(() => this.run(() => this.loadList(type)), 300);
      });
      $(`#${type}-filter`).addEventListener("change", () => this.run(() => this.loadList(type)));
    });
    await this.run(async () => {
      await this.loadSummary();
      await this.navigate();
    });
  }

  async run(action) {
    $("#page-error").hidden = true;
    try {
      await action();
    } catch (error) {
      $("#page-error").textContent = error.message;
      $("#page-error").hidden = false;
    }
  }

  handleClick(event) {
    const target = event.target.closest("button");
    if (!target) return;
    if (target.hasAttribute("data-close-dialog")) target.closest("dialog").close();
    else if (target.hasAttribute("data-new-entry")) this.run(() => this.openEntry());
    else if (target.hasAttribute("data-new-goal")) this.openGoal();
    else if (target.dataset.editEntry) this.run(() => this.openEntry(this.entries.get(target.dataset
      .editEntry)));
    else if (target.dataset.editGoal) this.openGoal(this.goals.get(target.dataset.editGoal));
    else if (target.dataset.pageUrl) this.run(() => this.loadList(target.dataset.pageType, target.dataset
      .pageUrl));
  }

  toggleMenu(open) {
    $("#sidebar").classList.toggle("open", open);
    $("#sidebar-backdrop").hidden = !open;
    $("#menu-toggle").setAttribute("aria-expanded", String(open));
  }

  async navigate() {
    const requested = window.location.hash.slice(1) || "resumen";
    this.section = ["resumen", "bitacora", "metas", "cuenta"].includes(requested) ? requested : "resumen";
    $$('[data-section]').forEach((section) => {
      section.hidden = section.dataset.section !== this.section;
    });
    $$('[data-nav]').forEach((link) => {
      const selected = link.dataset.nav === this.section;
      link.classList.toggle("active", selected);
      if (selected) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    });
    const label = {
      resumen: "Resumen",
      bitacora: "Bitácora",
      metas: "Metas",
      cuenta: "Mi cuenta"
    } [this.section];
    $("#page-label").textContent = label;
    document.title = `${label} · Rumbo`;
    this.toggleMenu(false);
    if (this.section === "bitacora") await this.loadList("entry");
    if (this.section === "metas") await this.loadList("goal");
  }

  async loadSummary() {
    const data = await this.api.request("/api/v1/dashboard/");
    $("#stat-entries").textContent = data.entries_count;
    $("#stat-achievements").textContent = data.achievements_count;
    $("#stat-active").textContent = data.active_goals_count;
    $("#stat-completed").textContent = data.completed_goals_count;
    $("#nav-entry-count").textContent = data.entries_count;
    $("#nav-goal-count").textContent = data.active_goals_count;
    data.recent_entries.forEach((entry) => this.entries.set(entry.id, entry));
    data.upcoming_goals.forEach((goal) => this.goals.set(goal.id, goal));
    $("#recent-entries").innerHTML = data.recent_entries.length ? data.recent_entries.map((entry) =>
      RecordRenderer.entry(entry, true)).join("") : RecordRenderer.empty("entry");
    $("#upcoming-goals").innerHTML = data.upcoming_goals.length ? data.upcoming_goals.map((goal) =>
      RecordRenderer.goal(goal, true)).join("") : RecordRenderer.empty("goal");
  }

  async loadList(type, url = null) {
    const version = ++this.listVersions[type];
    const list = $(`#${type}-list`);
    list.setAttribute("aria-busy", "true");
    const params = new URLSearchParams({
      search: $(`#${type}-search`).value,
      [type === "entry" ? "kind" : "status"]: $(`#${type}-filter`).value
    });
    for (const [key, value] of [...params])
      if (!value) params.delete(key);
    try {
      const data = await this.api.request(url ||
        `/api/v1/${type === "entry" ? "entries" : "goals"}/?${params}`);
      if (version !== this.listVersions[type]) return;
      const records = type === "entry" ? this.entries : this.goals;
      data.results.forEach((record) => records.set(record.id, record));
      list.innerHTML = data.results.length ? data.results.map((record) => RecordRenderer[type](record))
        .join("") : RecordRenderer.empty(type, params.size > 0);
      $(`#${type}-pagination`).innerHTML = RecordRenderer.pagination(data, type);
    } finally {
      if (version === this.listVersions[type]) list.setAttribute("aria-busy", "false");
    }
  }

  async refresh() {
    await this.loadSummary();
    if (this.section === "bitacora") await this.loadList("entry");
    if (this.section === "metas") await this.loadList("goal");
  }

  async openEntry(entry = null) {
    this.editingEntry = entry?.id ?? null;
    const form = $("#entry-form");
    form.reset();
    FormFeedback.clear(form, $("#entry-error"));
    $("#entry-dialog-title").textContent = entry ? "Editar registro" : "Nuevo registro";
    $("#delete-entry").hidden = !entry;
    form.elements.title.value = entry?.title ?? "";
    form.elements.body.value = entry?.body ?? "";
    form.elements.kind.value = entry?.kind ?? "achievement";
    form.elements.occurred_on.value = entry?.occurred_on ?? today();
    form.elements.occurred_on.max = today();
    $("#entry-dialog").showModal();
    FormFeedback.busy(form, true);
    try {
      const data = await this.api.request("/api/v1/goals/");
      const options = data.results;
      if (entry?.goal && !options.some((goal) => goal.id === entry.goal)) options.push(await this.api
        .request(`/api/v1/goals/${entry.goal}/`));
      form.elements.goal.innerHTML = '<option value="">Sin meta relacionada</option>' + options.map((
        goal) => `<option value="${escapeHtml(goal.id)}">${escapeHtml(goal.title)}</option>`).join("");
      form.elements.goal.value = entry?.goal ?? "";
      $("#entry-goal-help").textContent = data.next ?
        "Se muestran tus 25 metas más recientes y la meta vinculada a este registro." :
        "Conecta este momento con algo que quieres conseguir.";
    } catch (error) {
      $("#entry-dialog").close();
      throw error;
    } finally {
      FormFeedback.busy(form, false);
    }
  }

  openGoal(goal = null) {
    this.editingGoal = goal?.id ?? null;
    const form = $("#goal-form");
    form.reset();
    FormFeedback.clear(form, $("#goal-error"));
    $("#goal-dialog-title").textContent = goal ? "Editar meta" : "Nueva meta";
    $("#delete-goal").hidden = !goal;
    ["title", "description", "target_date"].forEach((name) => {
      form.elements[name].value = goal?.[name] ?? "";
    });
    form.elements.status.value = goal?.status ?? "active";
    form.elements.progress.value = goal?.progress ?? 0;
    this.syncProgress();
    $("#goal-dialog").showModal();
  }

  syncProgress() {
    const progress = Number($("#goal-progress").value);
    $("#progress-output").textContent = `${progress}%`;
    if (progress === 100) $("#goal-status").value = "completed";
    else if ($("#goal-status").value === "completed") $("#goal-status").value = "active";
  }

  syncStatus() {
    if ($("#goal-status").value === "completed") $("#goal-progress").value = 100;
    else if (Number($("#goal-progress").value) === 100) $("#goal-progress").value = 0;
    this.syncProgress();
  }

  async submitForm(event, errorId, action) {
    event.preventDefault();
    const form = event.currentTarget;
    const errorElement = $(errorId);
    FormFeedback.clear(form, errorElement);
    FormFeedback.busy(form, true);
    try {
      await action(Object.fromEntries(new FormData(form)));
    } catch (error) {
      FormFeedback.show(form, errorElement, error);
    } finally {
      FormFeedback.busy(form, false);
    }
  }

  async saveEntry(event) {
    await this.submitForm(event, "#entry-error", async (data) => {
      data.goal ||= null;
      await this.api.request(`/api/v1/entries/${this.editingEntry ? `${this.editingEntry}/` : ""}`, {
        method: this.editingEntry ? "PATCH" : "POST",
        data
      });
      $("#entry-dialog").close();
      Notifications.show("Un momento más en tu historia. Registro guardado.");
      await this.run(() => this.refresh());
    });
  }

  async saveGoal(event) {
    await this.submitForm(event, "#goal-error", async (data) => {
      data.target_date ||= null;
      data.progress = Number(data.progress);
      await this.api.request(`/api/v1/goals/${this.editingGoal ? `${this.editingGoal}/` : ""}`, {
        method: this.editingGoal ? "PATCH" : "POST",
        data
      });
      $("#goal-dialog").close();
      Notifications.show(data.progress === 100 ? "¡Meta cumplida! Date un momento para celebrarlo." :
        "Tu meta está guardada. Un paso a la vez.");
      await this.run(() => this.refresh());
    });
  }

  confirmDeletion(type) {
    const dialog = $("#confirm-dialog");
    $("#confirm-title").textContent = type === "entry" ? "¿Eliminar este registro?" :
    "¿Eliminar esta meta?";
    $("#confirm-copy").textContent = type === "entry" ?
      "Este momento se eliminará de tu bitácora. Esta acción no se puede deshacer." :
      "La meta se eliminará. Los registros relacionados se conservarán en tu bitácora, sin una meta vinculada.";
    return new Promise((resolve) => {
      $("#confirm-delete").onclick = () => dialog.close("delete");
      $("#confirm-cancel").onclick = () => dialog.close("cancel");
      dialog.addEventListener("close", () => resolve(dialog.returnValue === "delete"), {
        once: true
      });
      dialog.returnValue = "cancel";
      dialog.showModal();
      $("#confirm-cancel").focus();
    });
  }

  async deleteRecord(type) {
    if (!await this.confirmDeletion(type)) return;
    const id = type === "entry" ? this.editingEntry : this.editingGoal;
    const button = $(`#delete-${type}`);
    button.disabled = true;
    try {
      await this.api.request(`/api/v1/${type === "entry" ? "entries" : "goals"}/${id}/`, {
        method: "DELETE"
      });
      $(`#${type}-dialog`).close();
      Notifications.show(type === "entry" ? "Registro eliminado." :
        "Meta eliminada. Tus registros se conservan.");
      await this.refresh();
    } finally {
      button.disabled = false;
    }
  }

  async saveProfile(event) {
    await this.submitForm(event, "#profile-error", async ({
      first_name,
      last_name
    }) => {
      const user = await this.api.request("/api/v1/me/", {
        method: "PATCH",
        data: {
          first_name,
          last_name
        }
      });
      $("#sidebar-name").textContent = user.first_name;
      $("#greeting-name").textContent = user.first_name;
      $("#avatar").textContent = user.first_name.slice(0, 1).toUpperCase();
      Notifications.show("Tu perfil está actualizado.");
    });
  }

  async savePassword(event) {
    const form = event.currentTarget;
    await this.submitForm(event, "#password-error", async (data) => {
      await this.api.request("/api/v1/me/password/", {
        method: "POST",
        data
      });
      form.reset();
      Notifications.show("Contraseña actualizada. Tu sesión sigue abierta.");
    });
  }

  async logout() {
    $("#logout").disabled = true;
    try {
      await this.api.request("/api/v1/auth/logout/", {
        method: "POST"
      });
      window.location.assign("/login/");
    } finally {
      $("#logout").disabled = false;
    }
  }
}

const api = new ApiClient();
if (document.body.dataset.page === "auth") new AuthPage(api).mount();
if (document.body.dataset.page === "dashboard") new JournalPage(api).mount();
