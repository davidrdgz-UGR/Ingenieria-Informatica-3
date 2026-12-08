import { Router } from "express";
import { peopleModel } from "../models/people.js";
import { billingModel } from "../models/billing.js";

export function managementRoutes(model) {
  const router = Router();
  const people = peopleModel(model);
  const billing = billingModel(model);

  router.get("/members", (req, res) => res.json(people.members(req.query.status ?? "")));
  router.get("/members/:identifier", (req, res) => res.json(people.member(req.params.identifier)));
  router.post("/members", (req, res) => res.status(201).json(people.saveMember(req.body ?? {})));
  router.put("/members/:id", (req, res) => res.json(people.saveMember(req.body ?? {}, req.params.id)));
  router.post("/members/:id/withdrawal", (req, res) => res.json(people.withdrawMember(req.params.id, req.body ?? {})));
  router.post("/members/:id/reactivation", (req, res) => res.json(people.reactivateMember(req.params.id)));

  router.get("/employees", (_req, res) => res.json(people.staff()));
  router.post("/employees", (req, res) => res.status(201).json(people.saveEmployee(req.body ?? {})));
  router.put("/employees/:id", (req, res) => res.json(people.saveEmployee(req.body ?? {}, req.params.id)));
  router.post("/employees/:id/withdrawal", (req, res) => res.json(people.withdrawEmployee(req.params.id, req.body ?? {})));
  router.get("/resources", (_req, res) => res.json(people.resources()));
  router.post("/resources", (req, res) => res.status(201).json(people.saveResource(req.body ?? {})));
  router.get("/incidents", (_req, res) => res.json(people.incidents()));
  router.post("/incidents", (req, res) => res.status(201).json(people.saveIncident(req.body ?? {})));

  router.get("/activity-catalog", (_req, res) => res.json(model.db.prepare("SELECT id, name FROM activities ORDER BY name").all()));
  router.get("/rates", (_req, res) => res.json(billing.rates()));
  router.get("/rates/:id/history", (req, res) => res.json(billing.rateHistory(req.params.id)));
  router.post("/rates", (req, res) => res.status(201).json(billing.saveRate(req.body ?? {})));
  router.put("/rates/:id", (req, res) => res.json(billing.saveRate(req.body ?? {}, req.params.id)));
  router.get("/payments", (req, res) => res.json(billing.payments(req.query)));
  router.post("/payments", (req, res) => res.status(201).json(billing.savePayment(req.body ?? {})));
  router.post("/payments/:id/settlement", (req, res) => res.json(billing.settlePayment(req.params.id, req.body ?? {})));

  return router;
}
