const activityList = document.querySelector("#activities");
const template = document.querySelector("#activity-card");
const activitySelect = document.querySelector("#activity");
const memberOptions = document.querySelector("#member-options");
const bookedMembers = document.querySelector("#booked-members");
const form = document.querySelector("#booking");
const submit = form.querySelector("button");
const feedback = document.querySelector("#feedback");
const summary = document.querySelector("#summary");
const availableOnly = document.querySelector("#available-only");
const refresh = document.querySelector("#refresh");
const facilityFilter = document.querySelector("#filter-facility");
const monitorFilter = document.querySelector("#filter-monitor");
const statusFilter = document.querySelector("#filter-status");
const createActivity = document.querySelector("#create-activity");
const editor = document.querySelector("#activity-editor");
const activityForm = document.querySelector("#activity-form");
const editFeedback = document.querySelector("#edit-feedback");
const deleteActivity = document.querySelector("#delete-activity");

let schedule;
let busy = false;
let editingId;

function fillOptions(select, items, placeholder) {
  const value = select.value;
  const options = items.map(item => new Option(item.name, item.id));
  if (placeholder) options.unshift(new Option(placeholder, ""));
  select.replaceChildren(...options);
  if (options.some(option => option.value === value)) select.value = value;
}

function openEditor(activity) {
  editingId = activity?.id;
  document.querySelector("#activity-editor-title").textContent = activity ? "Editar actividad" : "Añadir actividad";
  activityForm.reset();
  fillOptions(activityForm.elements.facilityId, schedule.facilities.filter(row => row.status === "disponible"), "Selecciona instalación");
  fillOptions(activityForm.elements.monitorId, schedule.monitors.filter(row => row.status === "activo"), "Selecciona monitor");
  if (activity) {
    for (const field of ["name", "facilityId", "monitorId", "startsAt", "capacity"]) {
      activityForm.elements.namedItem(field).value = activity[field];
    }
  }
  deleteActivity.hidden = !activity;
  editFeedback.textContent = "";
  editor.showModal();
}

function showFeedback(message, isError = false) {
  feedback.textContent = message;
  feedback.classList.toggle("error", isError);
}

function selectedActivity() {
  return schedule?.activities.find(activity => activity.id === activitySelect.value);
}

function updateControls() {
  activitySelect.disabled = busy || !schedule?.activities.length;
  memberOptions.disabled = busy || !selectedActivity()?.available;
  submit.disabled = memberOptions.disabled || !memberOptions.querySelector("input:checked");
  refresh.disabled = busy;
  createActivity.disabled = busy || !schedule;
  for (const button of document.querySelectorAll("#activities button, #booked-members button")) {
    button.disabled = busy;
  }
  for (const button of activityForm.querySelectorAll("button")) button.disabled = busy;
}

function renderActivities() {
  if (!schedule) return;
  const { activities } = schedule;
  const free = activities.reduce((total, activity) => total + activity.available, 0);
  summary.textContent = `${activities.length} actividades · ${free} plazas libres en total`;
  activityList.replaceChildren();

  const visible = activities.filter(activity =>
    (!availableOnly.checked || activity.available > 0)
    && (!facilityFilter.value || activity.facilityId === facilityFilter.value)
    && (!monitorFilter.value || activity.monitorId === monitorFilter.value)
    && (!statusFilter.value || activity.status === statusFilter.value));
  if (!visible.length) {
    const empty = document.createElement("p");
    empty.textContent = "No hay actividades que coincidan con los filtros.";
    activityList.append(empty);
  }

  for (const activity of visible) {
    const card = template.content.cloneNode(true);
    card.querySelector("h2").textContent = activity.name;
    const [day, time] = activity.startsAt.split("T");
    card.querySelector(".schedule").textContent = `${day.split("-").reverse().join("/")} · ${time} · ${activity.status}`;
    card.querySelector(".details").textContent = `${activity.room} · ${activity.instructor}`;
    const availability = card.querySelector(".availability");
    availability.textContent = activity.available === 0
      ? "Completa"
      : `${activity.available} de ${activity.capacity} plazas libres`;
    availability.classList.toggle("full", activity.available === 0);

    const occupancy = card.querySelector("progress");
    occupancy.max = activity.capacity;
    occupancy.value = activity.memberIds.length;
    occupancy.setAttribute("aria-label", `Ocupación de ${activity.name}`);

    const button = card.querySelector(".select-activity");
    button.setAttribute("aria-label", `Seleccionar ${activity.name}`);
    button.addEventListener("click", () => {
      activitySelect.value = activity.id;
      activitySelect.dispatchEvent(new Event("change"));
      const firstMember = memberOptions.querySelector("input:not(:disabled)");
      (memberOptions.disabled ? activitySelect : firstMember ?? activitySelect).focus();
    });
    const edit = card.querySelector(".edit-activity");
    edit.setAttribute("aria-label", `Editar ${activity.name}`);
    edit.addEventListener("click", () => openEditor(activity));
    activityList.append(card);
  }
}

function renderMembers() {
  const activity = selectedActivity();
  const checked = new Set([...memberOptions.querySelectorAll("input:checked")].map(input => input.value));
  for (const label of memberOptions.querySelectorAll("label")) label.remove();
  memberOptions.querySelector("p")?.remove();
  bookedMembers.replaceChildren();
  if (!activity) return;

  const eligible = schedule.members.filter(member => member.status === "activo" && !activity.memberIds.includes(member.id));
  if (!eligible.length) {
    const empty = document.createElement("p");
    empty.textContent = "No hay socios activos disponibles para inscribir.";
    memberOptions.append(empty);
  }
  for (const member of eligible) {
    const label = document.createElement("label");
    const input = document.createElement("input");
    label.className = "filter";
    input.type = "checkbox";
    input.value = member.id;
    input.checked = checked.has(member.id);
    label.append(input, member.name);
    memberOptions.append(label);
  }

  if (!activity.memberIds.length) {
    const empty = document.createElement("li");
    empty.textContent = "Aún no hay reservas.";
    bookedMembers.append(empty);
  }

  for (const member of schedule.members.filter(item => activity.memberIds.includes(item.id))) {
    const item = document.createElement("li");
    const name = document.createElement("span");
    const cancel = document.createElement("button");
    name.textContent = member.name;
    cancel.type = "button";
    cancel.className = "secondary";
    cancel.textContent = "Cancelar";
    cancel.setAttribute("aria-label", `Cancelar la reserva de ${member.name}`);
    cancel.addEventListener("click", async () => {
      await request(`/api/bookings/${encodeURIComponent(activity.id)}/${encodeURIComponent(member.id)}`, { method: "DELETE" });
      activitySelect.focus();
    });
    item.append(name, cancel);
    bookedMembers.append(item);
  }
}

function renderSchedule() {
  fillOptions(activitySelect, schedule.activities);
  fillOptions(facilityFilter, schedule.facilities, "Todas");
  const monitors = new Map(schedule.monitors.map(row => [row.id, row]));
  for (const row of schedule.activities) monitors.set(row.monitorId, { id: row.monitorId, name: row.instructor });
  fillOptions(monitorFilter, [...monitors.values()], "Todos");
  renderActivities();
  renderMembers();
}

async function fetchGymData(path, options) {
  const connectionError = "No se pudo conectar con la API. Inicia el servidor de Ceuta Feet y abre http://127.0.0.1:3000 desde el navegador.";
  if (location.protocol === "file:") throw new Error(connectionError);

  const response = await fetch(path, options).catch(() => {
    throw new Error(connectionError);
  });
  if (!response.headers.get("content-type")?.includes("application/json")) {
    throw new Error(connectionError);
  }
  const data = await response.json();
  if (!response.ok) throw new Error(data.message || "No se pudo completar la operación.");
  return data;
}

async function request(path, options, fromEditor = false) {
  if (busy) return;
  busy = true;
  updateControls();
  const report = (message, error = false) => {
    if (fromEditor) editFeedback.textContent = message;
    else showFeedback(message, error);
  };
  report("Consultando el servidor…");

  try {
    const data = await fetchGymData(path, options);
    schedule = data;
    renderSchedule();
    if (fromEditor) editor.close();
    showFeedback(data.message ?? "");
  } catch (error) {
    if (!schedule) summary.textContent = "No se pudieron cargar las actividades.";
    report(error.message, true);
  } finally {
    busy = false;
    updateControls();
  }
}

activitySelect.addEventListener("change", () => {
  showFeedback("");
  for (const input of memberOptions.querySelectorAll("input:checked")) input.checked = false;
  renderMembers();
  updateControls();
});

for (const filter of [availableOnly, facilityFilter, monitorFilter, statusFilter]) {
  filter.addEventListener("change", () => {
    renderActivities();
    updateControls();
  });
}
memberOptions.addEventListener("change", updateControls);
refresh.addEventListener("click", () => request("/api/schedule"));
document.querySelector("#activities-module").addEventListener("moduleopen", () => request("/api/schedule"));
createActivity.addEventListener("click", () => openEditor());
document.querySelector("#close-editor").addEventListener("click", () => editor.close());
editor.addEventListener("cancel", event => { if (busy) event.preventDefault(); });
activityForm.addEventListener("submit", event => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(activityForm));
  data.capacity = Number(data.capacity);
  request(editingId ? `/api/activities/${encodeURIComponent(editingId)}` : "/api/activities", {
    method: editingId ? "PUT" : "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  }, true);
});
deleteActivity.addEventListener("click", () => {
  if (confirm("¿Eliminar la actividad y sus reservas?")) {
    request(`/api/activities/${encodeURIComponent(editingId)}`, { method: "DELETE" }, true);
  }
});

form.addEventListener("submit", event => {
  event.preventDefault();
  request("/api/bookings", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      activityId: activitySelect.value,
      memberIds: [...memberOptions.querySelectorAll("input:checked")].map(input => input.value),
    }),
  });
});

request("/api/schedule");
