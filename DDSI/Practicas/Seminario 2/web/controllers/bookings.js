import { Router } from "express";
import { GymError, required } from "../models/validation.js";

export function bookingRoutes(model) {
  const router = Router();

  router.use((_request, response, next) => {
    response.set("Cache-Control", "no-store");
    next();
  });

  router.get("/schedule", (_request, response) => {
    response.json(model.readSchedule());
  });

  router.post("/bookings", (request, response) => {
    const body = request.body ?? {};
    const activityId = required(body.activityId, "Actividad");
    const selection = body.memberIds ?? [body.memberId];
    if (!Array.isArray(selection) || !selection.length) {
      throw new GymError(400, "Selecciona uno o varios socios distintos.");
    }
    const memberIds = selection.map(id => required(id, "Socio"));
    if (new Set(memberIds).size !== memberIds.length) {
      throw new GymError(400, "Selecciona uno o varios socios distintos.");
    }
    response.status(201).json(model.reserve(activityId, memberIds));
  });

  router.post("/activities", (request, response) => {
    response.status(201).json(model.saveActivity(request.body ?? {}));
  });

  router.put("/activities/:id", (request, response) => {
    response.json(model.saveActivity(request.body ?? {}, request.params.id));
  });

  router.delete("/activities/:id", (request, response) => {
    response.json(model.deleteActivity(request.params.id));
  });

  router.delete("/bookings/:activityId/:memberId", (request, response) => {
    const { activityId, memberId } = request.params;
    response.json(model.cancel(activityId, memberId));
  });

  return router;
}
