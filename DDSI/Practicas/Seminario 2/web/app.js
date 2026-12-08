const activities = [
  { id: "yoga", name: "Yoga", schedule: "Lunes · 18:00", room: "Sala 1", instructor: "Lucía", capacity: 4 },
  { id: "ciclo", name: "Ciclo indoor", schedule: "Martes · 19:00", room: "Sala de ciclo", instructor: "Mario", capacity: 2 },
  { id: "fuerza", name: "Circuito de fuerza", schedule: "Jueves · 17:30", room: "Sala funcional", instructor: "Nora", capacity: 3 },
  { id: "pilates", name: "Pilates", schedule: "Viernes · 18:30", room: "Sala 1", instructor: "Lucía", capacity: 5 },
];
const members = [
  { id: "ana", name: "Ana Romero" },
  { id: "bruno", name: "Bruno Vidal" },
  { id: "carla", name: "Carla León" },
  { id: "diego", name: "Diego Martín" },
];
const initialBookings = { yoga: ["ana"], ciclo: ["ana", "bruno"], fuerza: [], pilates: ["carla"] };
const storageKey = "ddsi-seminario2-reservas-v1";

const activityList = document.querySelector("#activities");
const template = document.querySelector("#activity-card");
const activitySelect = document.querySelector("#activity");
const memberSelect = document.querySelector("#member");
const bookedMembers = document.querySelector("#booked-members");
const feedback = document.querySelector("#feedback");

function readBookings() {
  const saved = localStorage.getItem(storageKey);
  return saved === null ? initialBookings : JSON.parse(saved);
}

let bookings = initialBookings;
try {
  bookings = readBookings();
} catch {
  showFeedback("El navegador no pudo leer las reservas guardadas.", true);
}

function showFeedback(message, isError = false) {
  feedback.textContent = message;
  feedback.classList.toggle("error", isError);
}

function renderActivities() {
  activityList.replaceChildren();
  for (const activity of activities) {
    const card = template.content.cloneNode(true);
    const available = activity.capacity - bookings[activity.id].length;
    card.querySelector("h2").textContent = activity.name;
    card.querySelector(".schedule").textContent = activity.schedule;
    card.querySelector(".details").textContent = activity.room + " · " + activity.instructor;
    const availability = card.querySelector(".availability");
    availability.textContent = available === 0 ? "Completa" : available + " de " + activity.capacity + " plazas libres";
    availability.classList.toggle("full", available === 0);
    const selectButton = card.querySelector("button");
    selectButton.setAttribute("aria-label", "Seleccionar " + activity.name);
    selectButton.addEventListener("click", () => {
      activitySelect.value = activity.id;
      activitySelect.dispatchEvent(new Event("change"));
      memberSelect.focus();
    });
    activityList.append(card);
  }
}

function renderMembers() {
  const names = bookings[activitySelect.value].map(id => members.find(member => member.id === id).name);
  bookedMembers.replaceChildren();
  for (const name of names.length ? names : ["Aún no hay reservas."]) {
    const item = document.createElement("li");
    item.textContent = name;
    bookedMembers.append(item);
  }
}

for (const activity of activities) activitySelect.add(new Option(activity.name, activity.id));
for (const member of members) memberSelect.add(new Option(member.name, member.id));

activitySelect.addEventListener("change", () => {
  showFeedback("");
  renderMembers();
});

document.querySelector("#booking").addEventListener("submit", event => {
  event.preventDefault();
  const activity = activities.find(item => item.id === activitySelect.value);
  const member = members.find(item => item.id === memberSelect.value);
  if (!activity || !member) return;

  try {
    bookings = readBookings();
    const enrolled = bookings[activity.id];
    if (enrolled.includes(member.id)) {
      showFeedback(member.name + " ya tiene una reserva en " + activity.name + ".", true);
    } else if (enrolled.length >= activity.capacity) {
      showFeedback("No quedan plazas para " + activity.name + ".", true);
    } else {
      const updated = { ...bookings, [activity.id]: [...enrolled, member.id] };
      localStorage.setItem(storageKey, JSON.stringify(updated));
      bookings = updated;
      showFeedback("Reserva confirmada para " + member.name + " en " + activity.name + ".");
    }
    renderActivities();
    renderMembers();
  } catch {
    showFeedback("El navegador no pudo guardar la reserva.", true);
  }
});

renderActivities();
renderMembers();