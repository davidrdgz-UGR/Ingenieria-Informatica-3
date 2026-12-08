export class GymError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

const madrid = new Intl.DateTimeFormat("sv-SE", {
  timeZone: "Europe/Madrid", year: "numeric", month: "2-digit", day: "2-digit",
  hour: "2-digit", minute: "2-digit",
});
export const now = () => madrid.format(new Date()).replace(" ", "T");
export const today = () => now().slice(0, 10);

export function required(value, label, max = 120) {
  if (typeof value !== "string" || !value.trim() || value.trim().length > max) {
    throw new GymError(400, `${label}: introduce entre 1 y ${max} caracteres.`);
  }
  return value.trim();
}

export function date(value, label) {
  const valid = typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value);
  const parsed = valid ? new Date(value + "T00:00:00Z") : new Date(NaN);
  if (!Number.isFinite(+parsed) || parsed.toISOString().slice(0, 10) !== value) {
    throw new GymError(400, `${label}: introduce una fecha válida.`);
  }
  return value;
}

export function choice(value, options, label) {
  if (!options.includes(value)) throw new GymError(400, `${label}: selecciona una opción válida.`);
  return value;
}

export function positiveInteger(value, label) {
  if (!Number.isSafeInteger(value) || value <= 0) {
    throw new GymError(400, `${label}: introduce un entero positivo.`);
  }
  return value;
}

export function dni(value) {
  const normalized = required(value, "DNI", 9).toUpperCase();
  if (!/^\d{8}[A-Z]$/.test(normalized)
    || "TRWAGMYFPDXBNJZSQVHLCKE"[Number(normalized.slice(0, 8)) % 23] !== normalized[8]) {
    throw new GymError(400, "Introduce un DNI válido con su letra.");
  }
  return normalized;
}

export function email(value) {
  const address = required(value, "Correo electrónico", 40);
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(address)) throw new GymError(400, "Correo electrónico inválido.");
  return address;
}

export function found(row, message) {
  if (!row) throw new GymError(404, message);
  return row;
}
