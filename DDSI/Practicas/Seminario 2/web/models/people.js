import { randomUUID } from "node:crypto";
import { choice, date, dni, email, found, GymError, now, positiveInteger, required, today } from "./validation.js";

export function peopleModel({ db, transaction }) {
  function uniqueDni(table, identity, id) {
    // Solo se llama con nombres de tablas definidos en este módulo.
    if (db.prepare(`SELECT 1 FROM ${table} WHERE dni = ? AND id <> ?`).get(identity, id ?? "")) {
      throw new GymError(409, "Ya existe un registro con ese DNI.");
    }
  }

  return {
    members(status) {
      if (status) choice(status, ["activo", "inactivo"], "Estado");
      return db.prepare("SELECT * FROM members WHERE (? = '' OR status = ?) ORDER BY name, surnames").all(status, status);
    },

    member(identifier) {
      const member = found(db.prepare("SELECT * FROM members WHERE id = ? OR dni = ?").get(identifier, identifier.toUpperCase()),
        "Socio no encontrado.");
      const reactivations = db.prepare(`
        SELECT left_on, reason, reactivated_at FROM member_reactivations
        WHERE member_id = ? ORDER BY id DESC
      `).all(member.id);
      return { ...member, reactivations };
    },

    saveMember(input, id) {
      const identity = dni(input.dni);
      const birth = date(input.birth_date, "Fecha de nacimiento");
      const current = today();
      const sixteenthBirthday = String(Number(birth.slice(0, 4)) + 16).padStart(4, "0") + birth.slice(4);
      if (birth > current) throw new GymError(400, "La fecha de nacimiento debe ser anterior o igual a hoy.");
      if (sixteenthBirthday > current && input.authorization !== true) {
        throw new GymError(400, "Para un menor de 16 años debes confirmar la autorización legal.");
      }

      const data = [
        identity, required(input.name, "Nombre", 30), required(input.surnames, "Apellidos", 50),
        birth, required(input.phone, "Teléfono", 15), email(input.email), required(input.address, "Dirección", 100),
        Number(input.authorization === true),
      ];

      return transaction(() => {
        if (id) found(db.prepare("SELECT id FROM members WHERE id = ?").get(id), "Socio no encontrado.");
        uniqueDni("members", identity, id);
        const memberId = id ?? randomUUID();
        if (id) {
          db.prepare(`
            UPDATE members SET dni=?, name=?, surnames=?, birth_date=?, phone=?, email=?, address=?, authorization=? WHERE id=?
          `).run(...data, id);
        } else {
          db.prepare(`
            INSERT INTO members (dni,name,surnames,birth_date,phone,email,address,authorization,id,joined_on)
            VALUES (?,?,?,?,?,?,?,?,?,?)
          `).run(...data, memberId, current);
        }
        return { id: memberId, dni: identity, message: id ? "Datos del socio actualizados." : "Socio dado de alta." };
      });
    },

    withdrawMember(id, input) {
      const reason = required(input.reason, "Motivo de baja", 500);
      return transaction(() => {
        const member = found(db.prepare("SELECT status, dni FROM members WHERE id = ?").get(id), "Socio no encontrado.");
        if (member.status === "inactivo") throw new GymError(409, "El socio ya está inactivo.");
        db.prepare("UPDATE members SET status = 'inactivo', left_on = ?, reason = ? WHERE id = ?").run(today(), reason, id);
        return { dni: member.dni, message: "Baja de socio tramitada." };
      });
    },

    reactivateMember(id) {
      return transaction(() => {
        const member = found(db.prepare("SELECT status, dni, left_on, reason FROM members WHERE id = ?").get(id),
          "Socio no encontrado.");
        if (member.status === "activo") throw new GymError(409, "El socio ya está activo.");
        db.prepare("INSERT INTO member_reactivations (member_id, left_on, reason, reactivated_at) VALUES (?,?,?,?)")
          .run(id, member.left_on, member.reason, now());
        db.prepare("UPDATE members SET status = 'activo', left_on = NULL, reason = NULL WHERE id = ?").run(id);
        return { id, dni: member.dni, message: "Socio reactivado." };
      });
    },

    staff() {
      return db.prepare("SELECT * FROM employees ORDER BY name").all();
    },

    saveEmployee(input, id) {
      const contact = [email(input.email), required(input.phone, "Teléfono", 15), required(input.role, "Puesto", 60)];
      return transaction(() => {
        if (id) {
          if (!db.prepare("UPDATE employees SET email=?,phone=?,role=? WHERE id=?").run(...contact, id).changes) {
            throw new GymError(404, "Empleado no encontrado.");
          }
        } else {
          const identity = dni(input.dni);
          uniqueDni("employees", identity);
          id = randomUUID();
          db.prepare("INSERT INTO employees (email,phone,role,id,dni,name,hired_on) VALUES (?,?,?,?,?,?,?)")
            .run(...contact, id, identity, required(input.name, "Nombre"), date(input.hired_on, "Fecha de contratación"));
        }
        return { id, message: "Datos del empleado guardados." };
      });
    },

    withdrawEmployee(id, input) {
      const left = date(input.left_on, "Fecha de baja");
      return transaction(() => {
        const employee = found(db.prepare("SELECT status, hired_on FROM employees WHERE id = ?").get(id), "Empleado no encontrado.");
        if (employee.status === "inactivo") throw new GymError(409, "El empleado ya está inactivo.");
        if (left < employee.hired_on || left > today()) throw new GymError(400, "La baja debe estar entre la contratación y hoy.");
        db.prepare("UPDATE employees SET status = 'inactivo', left_on = ? WHERE id = ?").run(left, id);
        return { message: "Baja de empleado tramitada." };
      });
    },

    resources() {
      return db.prepare(`
        SELECT r.*, f.capacity, e.brand, e.model, CASE WHEN f.id IS NULL THEN 'equipamiento' ELSE 'instalación' END AS type
        FROM resources r LEFT JOIN facilities f ON f.id = r.id LEFT JOIN equipment e ON e.id = r.id ORDER BY r.name
      `).all();
    },

    saveResource(input) {
      const name = required(input.name, "Nombre");
      const acquired = date(input.acquired_on, "Fecha de adquisición");
      const status = choice(input.status, ["disponible", "fuera de servicio"], "Estado");
      const type = choice(input.type, ["instalación", "equipamiento"], "Tipo");
      return transaction(() => {
        const id = randomUUID();
        db.prepare("INSERT INTO resources VALUES (?,?,?,?)").run(id, name, acquired, status);
        if (type === "instalación") {
          db.prepare("INSERT INTO facilities VALUES (?,?)").run(id, positiveInteger(input.capacity, "Capacidad"));
        } else {
          db.prepare("INSERT INTO equipment VALUES (?,?,?)")
            .run(id, required(input.brand, "Marca"), required(input.model, "Modelo"));
        }
        return { id, message: "Recurso registrado." };
      });
    },

    incidents() {
      return db.prepare(`
        SELECT i.*, r.name AS resource FROM incidents i JOIN resources r ON r.id = i.resource_id ORDER BY i.date DESC
      `).all();
    },

    saveIncident(input) {
      const id = randomUUID();
      const resource = required(input.resource_id, "Recurso");
      const occurred = date(input.date, "Fecha de incidencia");
      const description = required(input.description, "Descripción", 500);
      return transaction(() => {
        const row = found(db.prepare("SELECT acquired_on FROM resources WHERE id = ?").get(resource), "Recurso no encontrado.");
        if (occurred < row.acquired_on || occurred > today()) throw new GymError(400, "La fecha debe estar entre la adquisición y hoy.");
        db.prepare("INSERT INTO incidents VALUES (?,?,?,?,?)").run(id, resource, occurred, description, Number(input.blocks_use === true));
        if (input.blocks_use === true) db.prepare("UPDATE resources SET status = 'fuera de servicio' WHERE id=?").run(resource);
        return { id, message: "Incidencia registrada." };
      });
    },
  };
}
