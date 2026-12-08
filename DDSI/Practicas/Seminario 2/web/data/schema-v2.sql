ALTER TABLE members ADD COLUMN dni TEXT;
ALTER TABLE members ADD COLUMN surnames TEXT NOT NULL DEFAULT '';
ALTER TABLE members ADD COLUMN birth_date TEXT;
ALTER TABLE members ADD COLUMN phone TEXT;
ALTER TABLE members ADD COLUMN email TEXT;
ALTER TABLE members ADD COLUMN address TEXT;
ALTER TABLE members ADD COLUMN joined_on TEXT;
ALTER TABLE members ADD COLUMN status TEXT NOT NULL DEFAULT 'activo' CHECK (status IN ('activo', 'inactivo'));
ALTER TABLE members ADD COLUMN left_on TEXT;
ALTER TABLE members ADD COLUMN reason TEXT;
ALTER TABLE members ADD COLUMN authorization INTEGER NOT NULL DEFAULT 0;
CREATE UNIQUE INDEX members_dni ON members(dni);

CREATE TABLE employees (
  id TEXT PRIMARY KEY NOT NULL,
  dni TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  email TEXT NOT NULL,
  phone TEXT NOT NULL,
  role TEXT NOT NULL,
  hired_on TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'activo' CHECK (status IN ('activo', 'inactivo')),
  left_on TEXT
);
CREATE TABLE resources (
  id TEXT PRIMARY KEY NOT NULL,
  name TEXT NOT NULL,
  acquired_on TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('disponible', 'fuera de servicio'))
);
CREATE TABLE facilities (
  id TEXT PRIMARY KEY NOT NULL REFERENCES resources(id),
  capacity INTEGER NOT NULL CHECK (capacity > 0)
);
CREATE TABLE equipment (
  id TEXT PRIMARY KEY NOT NULL REFERENCES resources(id),
  brand TEXT NOT NULL,
  model TEXT NOT NULL
);
CREATE TABLE incidents (
  id TEXT PRIMARY KEY NOT NULL,
  resource_id TEXT NOT NULL REFERENCES resources(id),
  date TEXT NOT NULL,
  description TEXT NOT NULL,
  blocks_use INTEGER NOT NULL CHECK (blocks_use IN (0, 1))
);

ALTER TABLE bookings RENAME TO old_bookings;
ALTER TABLE activities RENAME TO old_activities;
CREATE TABLE activities (
  id TEXT PRIMARY KEY NOT NULL,
  name TEXT NOT NULL,
  starts_at TEXT NOT NULL,
  facility_id TEXT NOT NULL REFERENCES facilities(id),
  monitor_id TEXT NOT NULL REFERENCES employees(id),
  capacity INTEGER NOT NULL CHECK (capacity > 0),
  UNIQUE (facility_id, starts_at),
  UNIQUE (monitor_id, starts_at)
);
CREATE TABLE bookings (
  activity_id TEXT NOT NULL REFERENCES activities(id) ON DELETE CASCADE,
  member_id TEXT NOT NULL REFERENCES members(id),
  PRIMARY KEY (activity_id, member_id)
);
CREATE TABLE rates (
  id TEXT PRIMARY KEY NOT NULL,
  activity_id TEXT NOT NULL REFERENCES activities(id),
  name TEXT NOT NULL COLLATE NOCASE,
  amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
  starts_on TEXT NOT NULL,
  ends_on TEXT NOT NULL CHECK (ends_on >= starts_on),
  description TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('activa', 'inactiva'))
);
CREATE UNIQUE INDEX active_rates ON rates(name, starts_on, ends_on) WHERE status = 'activa';
CREATE TABLE payments (
  id TEXT PRIMARY KEY NOT NULL,
  member_id TEXT NOT NULL REFERENCES members(id),
  rate_id TEXT REFERENCES rates(id),
  amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
  date TEXT NOT NULL,
  due_on TEXT,
  concept TEXT NOT NULL,
  method TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('pagado', 'pendiente')),
  CHECK (status <> 'pendiente' OR due_on IS NOT NULL)
);
CREATE TABLE rate_history (
  id INTEGER PRIMARY KEY,
  rate_id TEXT NOT NULL REFERENCES rates(id),
  changed_at TEXT NOT NULL,
  previous TEXT NOT NULL
);
