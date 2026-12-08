import { randomUUID } from "node:crypto";
import { choice, date, found, GymError, now, required, today } from "./validation.js";

function cents(value) {
  const amount = String(value ?? "");
  if (!/^\d{1,8}(\.\d{1,2})?$/.test(amount) || Number(amount) <= 0) {
    throw new GymError(400, "Introduce un importe positivo con hasta dos decimales.");
  }
  return Math.round(Number(amount) * 100);
}

export function billingModel({ db, transaction }) {
  const getRate = db.prepare("SELECT * FROM rates WHERE id = ?");
  const selectedMember = db.prepare("SELECT status FROM members WHERE id = ?");

  return {
    rates() {
      return db.prepare(`
        SELECT r.*, a.name AS activity FROM rates r JOIN activities a ON a.id = r.activity_id ORDER BY r.name, r.starts_on
      `).all();
    },

    rateHistory(id) {
      found(getRate.get(id), "Tarifa no encontrada.");
      return db.prepare("SELECT changed_at, previous FROM rate_history WHERE rate_id=? ORDER BY id DESC")
        .all(id).map(row => ({ ...row, previous: JSON.parse(row.previous) }));
    },

    saveRate(input, id) {
      const activity = required(input.activity_id, "Actividad");
      const name = required(input.name, "Nombre");
      const amount = cents(input.amount);
      const start = date(input.starts_on, "Inicio de vigencia");
      const end = date(input.ends_on, "Fin de vigencia");
      const description = required(input.description, "Descripción", 500);
      const status = choice(input.status, ["activa", "inactiva"], "Estado");
      if (start > end) throw new GymError(400, "El fin de vigencia debe ser posterior o igual al inicio.");
      if (id && input.confirmed !== true) throw new GymError(400, "Confirma la modificación de la tarifa.");

      return transaction(() => {
        found(db.prepare("SELECT id FROM activities WHERE id = ?").get(activity), "Actividad no encontrada.");
        if (status === "activa" && db.prepare(`
          SELECT 1 FROM rates WHERE id <> ? AND name = ? AND starts_on = ? AND ends_on = ? AND status = 'activa'
        `).get(id ?? "", name, start, end)) {
          throw new GymError(409, "Ya hay una tarifa activa con ese nombre y periodo.");
        }

        if (id) {
          const previous = found(getRate.get(id), "Tarifa no encontrada.");
          const pending = db.prepare("SELECT date FROM payments WHERE rate_id = ? AND status = 'pendiente'").all(id);
          if (pending.length && (activity !== previous.activity_id || amount !== previous.amount_cents
            || status !== "activa" || pending.some(payment => payment.date < start || payment.date > end))) {
            throw new GymError(409, "El cambio dejaría pagos pendientes fuera de las condiciones de su tarifa.");
          }
          db.prepare("UPDATE rates SET activity_id=?,name=?,amount_cents=?,starts_on=?,ends_on=?,description=?,status=? WHERE id=?")
            .run(activity, name, amount, start, end, description, status, id);
          db.prepare("INSERT INTO rate_history (rate_id,changed_at,previous) VALUES (?,?,?)")
            .run(id, now(), JSON.stringify(previous));
        } else {
          id = randomUUID();
          db.prepare("INSERT INTO rates VALUES (?,?,?,?,?,?,?,?)").run(id, activity, name, amount, start, end, description, status);
        }
        return { id, message: "Tarifa guardada." };
      });
    },

    savePayment(input) {
      const memberId = required(input.member_id, "Socio");
      const rateId = input.rate_id ? required(input.rate_id, "Tarifa") : null;
      const concept = required(input.concept, "Concepto");
      const amount = cents(input.amount);
      const day = date(input.date, "Fecha");
      const method = choice(input.method, ["efectivo", "tarjeta", "transferencia"], "Método");
      const status = choice(input.status, ["pagado", "pendiente"], "Estado");
      const due = status === "pendiente" ? date(input.due_on, "Fecha límite") : null;
      if (day > today() || (due && due < day)) throw new GymError(400, "Revisa la fecha de registro y la fecha límite.");
      return transaction(() => {
        const member = found(selectedMember.get(memberId), "Socio no encontrado.");
        if (member.status !== "activo") throw new GymError(409, "El socio está inactivo.");
        if (rateId) {
          const rate = found(getRate.get(rateId), "Tarifa no encontrada.");
          if (rate.status !== "activa" || day < rate.starts_on || day > rate.ends_on) {
            throw new GymError(409, "La tarifa no está vigente en la fecha indicada.");
          }
        }
        const id = randomUUID();
        db.prepare("INSERT INTO payments VALUES (?,?,?,?,?,?,?,?,?)")
          .run(id, memberId, rateId, amount, day, due, concept, method, status);
        return { id, status, message: `Registro guardado. Referencia: ${id}.` };
      });
    },

    settlePayment(id, input) {
      const method = choice(input.method, ["efectivo", "tarjeta", "transferencia"], "Método");
      const payment = found(db.prepare("SELECT status FROM payments WHERE id = ?").get(id), "Pago no encontrado.");
      if (payment.status !== "pendiente") throw new GymError(409, "El pago ya está registrado como pagado.");
      const result = db.prepare("UPDATE payments SET status='pagado', method=?, date=? WHERE id=? AND status='pendiente'")
        .run(method, today(), id);
      if (!result.changes) throw new GymError(409, "El pago ya se ha actualizado.");
      return { id, message: "Cobro confirmado." };
    },

    payments(input) {
      const member = required(input.member_id, "Socio");
      found(selectedMember.get(member), "Socio no encontrado.");
      const status = choice(input.status || "todos", ["pendiente", "pagado", "todos"], "Estado");
      const concept = typeof input.concept === "string" ? input.concept.trim().toLowerCase() : "";
      const method = input.method ? choice(input.method, ["efectivo", "tarjeta", "transferencia"], "Método") : "";
      const start = input.start ? date(input.start, "Desde") : "";
      const end = input.end ? date(input.end, "Hasta") : "";
      if (start && end && start > end) throw new GymError(400, "El rango de fechas no es válido.");
      const page = Number(input.page ?? 1);
      if (!Number.isSafeInteger(page) || page < 1 || page > 10000) throw new GymError(400, "Página no válida.");
      const filters = `
        FROM payments WHERE member_id = ? AND (? = 'todos' OR status = ?)
        AND instr(lower(concept), ?) > 0 AND (? = '' OR method = ?)
        AND date >= ? AND (? = '' OR date <= ?)
      `;
      const parameters = [member, status, status, concept, method, method, start, end, end];
      const { total } = db.prepare("SELECT COUNT(*) AS total " + filters).get(...parameters);
      const rows = db.prepare("SELECT * " + filters + " ORDER BY date DESC, rowid DESC LIMIT 10 OFFSET ?")
        .all(...parameters, (page - 1) * 10);
      return { rows, total, page };
    },
  };
}
