import { randomUUID } from "node:crypto";
import { DatabaseSync } from "node:sqlite";
import { fileURLToPath } from "node:url";
import { migrate } from "./migrate.js";
import { GymError, date, found, now, positiveInteger, required } from "./validation.js";

const database = fileURLToPath(new URL("../data/gym.sqlite", import.meta.url));
const monitorRoles = ["monitor", "monitora"];

export function openBookings(filename = database) {
  const db = new DatabaseSync(filename);
  db.exec("PRAGMA busy_timeout = 5000; PRAGMA foreign_keys = ON;");

  function transaction(operation) {
    db.exec("BEGIN IMMEDIATE");
    try {
      const result = operation();
      db.exec("COMMIT");
      return result;
    } catch (error) {
      db.exec("ROLLBACK");
      throw error;
    }
  }

  transaction(() => migrate(db));
  const activityById = db.prepare("SELECT * FROM activities WHERE id = ?");
  const countBookings = db.prepare("SELECT COUNT(*) AS total FROM bookings WHERE activity_id = ?");
  const memberById = db.prepare("SELECT name, surnames, status FROM members WHERE id = ?");
  const findBooking = db.prepare("SELECT 1 FROM bookings WHERE activity_id = ? AND member_id = ?");
  const insertBooking = db.prepare("INSERT INTO bookings VALUES (?, ?)");
  const deleteBooking = db.prepare("DELETE FROM bookings WHERE activity_id = ? AND member_id = ?");

  function readSchedule() {
    const current = now();
    const activities = db.prepare(`
      SELECT a.id, a.name, a.starts_at AS startsAt, a.capacity, a.facility_id AS facilityId,
        a.monitor_id AS monitorId, r.name AS room, e.name AS instructor,
        CASE WHEN a.starts_at > ? THEN 'próxima' ELSE 'activa' END AS status
      FROM activities a JOIN resources r ON r.id = a.facility_id JOIN employees e ON e.id = a.monitor_id
      WHERE datetime(a.starts_at, '+1 hour') > datetime(?) ORDER BY a.starts_at, a.name
    `).all(current, current);
    const members = db.prepare(`
      SELECT id, trim(name || ' ' || surnames) AS name, status FROM members ORDER BY name
    `).all();
    const memberIds = db.prepare("SELECT member_id FROM bookings WHERE activity_id = ?");
    return {
      activities: activities.map(activity => {
        const ids = memberIds.all(activity.id).map(row => row.member_id);
        return { ...activity, memberIds: ids, available: activity.capacity - ids.length };
      }),
      members,
      facilities: db.prepare(`
        SELECT r.id, r.name, f.capacity, r.status
        FROM facilities f JOIN resources r ON r.id = f.id ORDER BY r.name
      `).all(),
      monitors: db.prepare("SELECT id, name, status FROM employees WHERE lower(role) IN (?, ?) ORDER BY name").all(...monitorRoles),
    };
  }

  function saveActivity(input, id) {
    const name = required(input.name, "Nombre de actividad");
    const facilityId = required(input.facilityId, "Instalación");
    const monitorId = required(input.monitorId, "Monitor");
    const startsAt = required(input.startsAt, "Horario", 16);
    if (!/^\d{4}-\d{2}-\d{2}T(?:[01]\d|2[0-3]):[0-5]\d$/.test(startsAt)) {
      throw new GymError(400, "Introduce una fecha y una hora válidas.");
    }
    date(startsAt.slice(0, 10), "Horario");
    const capacity = positiveInteger(input.capacity, "Plazas");

    return transaction(() => {
      const previous = id && found(activityById.get(id), "Actividad no encontrada.");
      if (startsAt < now() && startsAt !== previous?.starts_at) throw new GymError(400, "Elige un horario futuro.");
      const facility = found(db.prepare(`
        SELECT capacity, status FROM facilities JOIN resources USING (id) WHERE id = ?
      `).get(facilityId), "Instalación no encontrada.");
      const monitor = found(db.prepare("SELECT role, status FROM employees WHERE id = ?").get(monitorId), "Monitor no encontrado.");
      if (facility.status !== "disponible" || monitor.status !== "activo" || !monitorRoles.includes(monitor.role.toLowerCase())) {
        throw new GymError(409, "La instalación y el monitor deben estar disponibles.");
      }
      if (capacity > facility.capacity) throw new GymError(409, `La instalación admite como máximo ${facility.capacity} plazas.`);
      if (id && countBookings.get(id).total > capacity) throw new GymError(409, "El aforo no puede ser menor que las reservas existentes.");

      const clash = db.prepare(`
        SELECT facility_id, monitor_id FROM activities WHERE id <> ?
        AND (facility_id = ? OR monitor_id = ?)
        AND datetime(starts_at) < datetime(?, '+1 hour')
        AND datetime(starts_at, '+1 hour') > datetime(?)
      `).get(id ?? "", facilityId, monitorId, startsAt, startsAt);
      if (clash) {
        const detail = clash.facility_id === facilityId ? "La instalación ya está ocupada" : "El monitor ya tiene una actividad";
        throw new GymError(409, detail + " en ese horario.");
      }

      const activityId = id ?? randomUUID();
      if (id) {
        db.prepare("UPDATE activities SET name=?, starts_at=?, facility_id=?, monitor_id=?, capacity=? WHERE id=?")
          .run(name, startsAt, facilityId, monitorId, capacity, activityId);
      } else {
        db.prepare("INSERT INTO activities VALUES (?, ?, ?, ?, ?, ?)")
          .run(activityId, name, startsAt, facilityId, monitorId, capacity);
      }
      return { ...readSchedule(), activityId, message: id ? "Actividad actualizada." : "Actividad creada." };
    });
  }

  return {
    db, transaction, readSchedule, saveActivity,

    deleteActivity(id) {
      return transaction(() => {
        const activity = found(activityById.get(id), "Actividad no encontrada.");
        if (db.prepare("SELECT 1 FROM rates WHERE activity_id = ?").get(id)) {
          throw new GymError(409, "La actividad tiene tarifas asociadas y debe conservarse para mantener su historial.");
        }
        db.prepare("DELETE FROM activities WHERE id = ?").run(id);
        return { ...readSchedule(), message: `Actividad ${activity.name} eliminada.` };
      });
    },

    reserve(activityId, memberIds) {
      return transaction(() => {
        const activity = found(activityById.get(activityId), "Actividad no encontrada.");
        const ended = db.prepare("SELECT datetime(?, '+1 hour') <= datetime(?) AS ended").get(activity.starts_at, now());
        if (ended.ended) throw new GymError(409, "La actividad ya ha terminado.");
        for (const id of memberIds) {
          const member = found(memberById.get(id), "Socio no encontrado.");
          if (member.status !== "activo") throw new GymError(409, `${member.name} es un socio inactivo.`);
          if (findBooking.get(activityId, id)) {
            throw new GymError(409, `${member.name} ${member.surnames} ya tiene una reserva en ${activity.name}.`);
          }
        }
        const available = activity.capacity - countBookings.get(activityId).total;
        if (available < memberIds.length) throw new GymError(409, `Plazas libres en ${activity.name}: ${available}.`);
        for (const id of memberIds) insertBooking.run(activityId, id);
        return { ...readSchedule(), message: `Reservas confirmadas en ${activity.name}: ${memberIds.length}.` };
      });
    },

    cancel(activityId, memberId) {
      return transaction(() => {
        if (!deleteBooking.run(activityId, memberId).changes) {
          throw new GymError(404, "La reserva indicada ya no existe.");
        }
        const activity = activityById.get(activityId);
        const member = memberById.get(memberId);
        return { ...readSchedule(), message: `Reserva de ${member.name} ${member.surnames} en ${activity.name} cancelada.` };
      });
    },
  };
}
