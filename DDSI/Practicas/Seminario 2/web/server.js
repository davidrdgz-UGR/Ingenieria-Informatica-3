import express from "express";
import { fileURLToPath } from "node:url";
import { bookingRoutes } from "./controllers/bookings.js";
import { managementRoutes } from "./controllers/management.js";
import { openBookings } from "./models/bookings.js";
import { GymError } from "./models/validation.js";

const app = express();
const model = openBookings(process.env.DDSI_DATABASE);
const root = fileURLToPath(new URL(".", import.meta.url));
const port = Number(process.env.PORT ?? 3000);

app.use("/api", express.json({ limit: "8kb" }), bookingRoutes(model), managementRoutes(model));
app.use("/api", (_request, response) => {
  response.status(404).json({ message: "Ruta de la API desconocida." });
});

for (const file of ["index.html", "app.js", "admin.js", "styles.css"]) {
  const route = file === "index.html" ? ["/", "/index.html"] : "/" + file;
  app.get(route, (_request, response) => response.sendFile(file, { root }));
}

app.use((error, _request, response, next) => {
  if (response.headersSent) return next(error);
  if (error instanceof GymError) return response.status(error.status).json({ message: error.message });
  if (error.status === 400) return response.status(400).json({ message: "La petición tiene un formato incorrecto." });
  if (error.status === 413) return response.status(413).json({ message: "La petición supera el tamaño permitido." });
  console.error(error);
  return response.status(500).json({ message: "El servidor no pudo completar la operación." });
});

const server = app.listen(port, "127.0.0.1", error => {
  if (error) {
    console.error(error.message);
    process.exitCode = 1;
    return;
  }
  console.log(`Gimnasio disponible en http://127.0.0.1:${server.address().port}`);
});
