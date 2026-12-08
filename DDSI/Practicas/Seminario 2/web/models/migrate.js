import { readFileSync } from "node:fs";
import { now } from "./validation.js";

function readData(name) {
  return readFileSync(new URL(`../data/${name}`, import.meta.url), "utf8");
}

function nextSession(schedule) {
  const [day, time] = schedule.split(" · ");
  const days = ["Domingo", "Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"];
  const current = now();
  const date = new Date(current.slice(0, 10) + "T00:00:00Z");
  let offset = (days.indexOf(day) - date.getUTCDay() + 7) % 7;
  if (offset === 0 && time <= current.slice(11)) offset = 7;
  date.setUTCDate(date.getUTCDate() + offset);
  return date.toISOString().slice(0, 10) + "T" + time;
}

function seedLegacy(db) {
  db.exec(`
    CREATE TABLE activities (id TEXT PRIMARY KEY, name TEXT, schedule TEXT, room TEXT, instructor TEXT, capacity INTEGER);
    CREATE TABLE members (id TEXT PRIMARY KEY NOT NULL, name TEXT NOT NULL);
    CREATE TABLE bookings (activity_id TEXT REFERENCES activities(id), member_id TEXT REFERENCES members(id),
      PRIMARY KEY (activity_id, member_id));
  `);
  const seed = JSON.parse(readData("examples.json"));
  const activity = db.prepare("INSERT INTO activities VALUES (?, ?, ?, ?, ?, ?)");
  const member = db.prepare("INSERT INTO members VALUES (?, ?)");
  const booking = db.prepare("INSERT INTO bookings VALUES (?, ?)");
  for (const row of seed.activities) activity.run(row.id, row.name, row.schedule, row.room, row.instructor, row.capacity);
  for (const row of seed.members) member.run(row.id, row.name);
  for (const row of seed.bookings) booking.run(row.activityId, row.memberId);
}

export function migrate(db) {
  const version = db.prepare("PRAGMA user_version").get().user_version;
  if (version === 3) return;
  if (version === 0 || version === 1) migrateToV2(db, version);
  else if (version !== 2) throw new Error(`Versión de base desconocida: ${version}`);

  db.exec(`
    CREATE TABLE member_reactivations (
      id INTEGER PRIMARY KEY,
      member_id TEXT NOT NULL REFERENCES members(id),
      left_on TEXT NOT NULL,
      reason TEXT NOT NULL,
      reactivated_at TEXT NOT NULL
    );
    CREATE INDEX member_reactivations_by_member ON member_reactivations(member_id, id);
    PRAGMA user_version = 3;
  `);
}

function migrateToV2(db, version) {
  if (version === 0) seedLegacy(db);

  db.exec(readData("schema-v2.sql"));
  const rooms = new Map([
    ["Sala 1", "sala-1"], ["Sala de ciclo", "sala-ciclo"], ["Sala funcional", "sala-funcional"],
  ]);
  const monitors = new Map([["Lucía", "lucia"], ["Mario", "mario"], ["Nora", "nora"]]);
  db.exec(`
    INSERT INTO resources VALUES
      ('sala-1', 'Sala 1', '2025-01-01', 'disponible'),
      ('sala-ciclo', 'Sala de ciclo', '2025-01-01', 'disponible'),
      ('sala-funcional', 'Sala funcional', '2025-01-01', 'disponible'),
      ('bicicleta-1', 'Bicicleta estática', '2025-01-01', 'disponible');
    INSERT INTO facilities VALUES ('sala-1', 18), ('sala-ciclo', 12), ('sala-funcional', 10);
    INSERT INTO equipment VALUES ('bicicleta-1', 'Demo', 'Ciclo 01');

    INSERT INTO employees (id,dni,name,email,phone,role,hired_on) VALUES
      ('lucia','10000000Z','Lucía','lucia@example.test','600000001','Monitor','2025-01-01'),
      ('mario','10000001S','Mario','mario@example.test','600000002','Monitor','2025-01-01'),
      ('nora','10000002Q','Nora','nora@example.test','600000003','Monitor','2025-01-01');
  `);
  const oldActivities = db.prepare("SELECT * FROM old_activities").all();
  const insertActivity = db.prepare("INSERT INTO activities VALUES (?, ?, ?, ?, ?, ?)");
  for (const row of oldActivities) {
    insertActivity.run(row.id, row.name, nextSession(row.schedule), rooms.get(row.room), monitors.get(row.instructor), row.capacity);
  }
  db.exec("INSERT INTO bookings SELECT * FROM old_bookings; DROP TABLE old_bookings; DROP TABLE old_activities;");
  const updateMember = db.prepare(`
    UPDATE members SET name = ?, surnames = ?, dni = ?, birth_date = '1998-05-10',
      phone = ?, email = ?, address = 'Dirección de ejemplo', joined_on = '2025-01-01' WHERE id = ?
  `);
  for (const [id, name, surnames, number] of [
    ["ana", "Ana", "Romero", 20000000], ["bruno", "Bruno", "Vidal", 20000001],
    ["carla", "Carla", "León", 20000002], ["diego", "Diego", "Martín", 20000003],
  ]) {
    updateMember.run(name, surnames, number + "TRWAGMYFPDXBNJZSQVHLCKE"[number % 23],
      String(600000010 + number % 10), id + "@example.test", id);
  }

  const yoga = db.prepare("SELECT starts_at FROM activities WHERE id = 'yoga'").get();
  if (yoga) {
    const day = yoga.starts_at.slice(0, 10);
    db.prepare("INSERT INTO rates VALUES ('tarifa-yoga','yoga','Sesión de yoga',1200,?,?,'Precio por sesión','activa')")
      .run(now().slice(0, 10), day);
    db.prepare("INSERT INTO payments VALUES ('pendiente-ana','ana','tarifa-yoga',1200,?,?,'Sesión de yoga','tarjeta','pendiente')")
      .run(now().slice(0, 10), day);
  }
  db.exec("PRAGMA user_version = 2");
}
