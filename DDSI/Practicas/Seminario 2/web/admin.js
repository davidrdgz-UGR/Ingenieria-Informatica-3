(() => {
  const membersPanel = document.querySelector("#members-module");
  const staffPanel = document.querySelector("#staff-module");
  const billingPanel = document.querySelector("#billing-module");
  const nav = [...document.querySelectorAll("[data-module]")];
  const euro = new Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR" });
  const madridDate = new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Madrid" });
  const money = value => euro.format(value / 100);
  const localDate = () => madridDate.format(new Date());
  const idPath = id => encodeURIComponent(id);
  const choices = values => values.map(value => [value, value]);
  const personOptions = members => members.map(row => [row.id, `${row.name} ${row.surnames} · ${row.dni || row.id}`]);
  const methods = choices(["efectivo", "tarjeta", "transferencia"]);
  let formNumber = 0;

  function element(tag, value) {
    const node = document.createElement(tag);
    if (value !== undefined) node.textContent = value;
    return node;
  }

  function button(label, action, className = "secondary") {
    const node = element("button", label);
    node.type = "button";
    node.className = className;
    node.addEventListener("click", action);
    return node;
  }

  async function api(path, method = "GET", data) {
    const options = { method };
    if (data !== undefined) {
      options.headers = { "Content-Type": "application/json" };
      options.body = JSON.stringify(data);
    }
    const response = await fetch("/api" + path, options);
    const result = await response.json();
    if (!response.ok) throw new Error(result.message || "No se pudo completar la operación.");
    return result;
  }

  function statusLine() {
    const line = element("p");
    line.className = "module-status";
    line.setAttribute("role", "status");
    return line;
  }

  function report(line, message, error = false) {
    line.textContent = message;
    line.classList.toggle("error", error);
  }

  function actions(...buttons) {
    const row = element("div");
    row.className = "actions";
    row.append(...buttons);
    return row;
  }

  function section(title, ...children) {
    const node = element("section");
    node.className = "panel admin-panel";
    node.append(element("h2", title), ...children);
    return node;
  }

  function table(caption, headings, rows) {
    if (!rows.length) return element("p", "No hay registros para mostrar.");
    const wrapper = element("div");
    wrapper.className = "table-scroll";
    const node = element("table");
    node.append(element("caption", caption));
    const header = node.createTHead().insertRow();
    for (const heading of headings) {
      const cell = element("th", heading);
      cell.scope = "col";
      header.append(cell);
    }
    const body = node.createTBody();
    for (const values of rows) {
      const row = body.insertRow();
      for (const value of values) {
        const cell = row.insertCell();
        if (value instanceof Node) cell.append(value);
        else cell.textContent = value ?? "—";
      }
    }
    wrapper.append(node);
    return wrapper;
  }

  function field(name, label, type = "text", options = {}) {
    return { name, label, type, ...options };
  }

  function createForm(fields, values = {}, submitLabel = "Guardar") {
    const form = element("form");
    form.className = "admin-form";
    const formId = ++formNumber;
    for (const specification of fields) {
      const { name, label, type, required = true, options, maxLength, min, step, when } = specification;
      const row = element("div");
      row.className = "form-field";
      const caption = element("label", label);
      const input = element(type === "select" ? "select" : type === "textarea" ? "textarea" : "input");
      input.name = name;
      input.id = `form-${formId}-${name}`;
      caption.htmlFor = input.id;
      if (input instanceof HTMLInputElement) input.type = type;
      if (options) {
        for (const [value, text] of options) input.add(new Option(text, value));
      }
      if (maxLength) input.maxLength = maxLength;
      if (min !== undefined) input.min = min;
      if (step !== undefined) input.step = step;
      const value = values[name] ?? specification.defaultValue;
      if (type === "checkbox") {
        input.checked = value === true || value === 1;
        row.className = "filter";
        row.append(input, caption);
      } else {
        if (value !== undefined && value !== null) input.value = value;
        row.append(caption, input);
      }
      input.required = required && type !== "checkbox";
      form.append(row);
      if (when) {
        const update = () => {
          const visible = form.elements.namedItem(when[0]).value === when[1];
          row.hidden = !visible;
          input.disabled = !visible;
        };
        form.elements.namedItem(when[0]).addEventListener("change", update);
        update();
      }
    }

    const submit = element("button", submitLabel);
    submit.type = "submit";
    form.append(submit);
    return form;
  }

  function readForm(form) {
    const values = Object.fromEntries(new FormData(form));
    for (const control of form.elements) {
      if (control.type === "checkbox" && !control.disabled) values[control.name] = control.checked;
      if (control.type === "number" && !control.disabled && control.step === "1") {
        values[control.name] = control.valueAsNumber;
      }
    }
    return values;
  }

  function dialog(title, content) {
    const modal = element("dialog");
    const heading = element("h2", title);
    heading.id = "management-dialog-title";
    modal.setAttribute("aria-labelledby", heading.id);
    const close = button("Cerrar", () => modal.close());
    modal.append(heading, content, close);
    modal.addEventListener("close", () => modal.remove(), { once: true });
    document.body.append(modal);
    modal.showModal();
    return { modal, close };
  }

  function edit(title, fields, values, path, method, after, submitLabel) {
    const form = createForm(fields, values, submitLabel);
    const feedback = statusLine();
    form.append(feedback);
    const { modal, close } = dialog(title, form);
    const submit = form.querySelector("button");
    let saving = false;
    modal.addEventListener("cancel", event => { if (saving) event.preventDefault(); });
    form.addEventListener("submit", async event => {
      event.preventDefault();
      if (saving) return;
      saving = true;
      submit.disabled = true;
      close.disabled = true;
      report(feedback, "Guardando…");
      try {
        const result = await api(path, method, readForm(form));
        modal.close();
        await after(result.message);
      } catch (error) {
        report(feedback, error.message, true);
      } finally {
        saving = false;
        submit.disabled = false;
        close.disabled = false;
      }
    });
  }

  const memberFields = [
    field("dni", "DNI", "text", { maxLength: 9 }),
    field("name", "Nombre", "text", { maxLength: 30 }),
    field("surnames", "Apellidos", "text", { maxLength: 50 }),
    field("birth_date", "Fecha de nacimiento", "date"),
    field("phone", "Teléfono", "tel", { maxLength: 15 }),
    field("email", "Correo electrónico", "email", { maxLength: 40 }),
    field("address", "Dirección", "text", { maxLength: 100 }),
    field("authorization", "Autorización legal para menores de 16 años", "checkbox"),
  ];
  let memberFilter = "";

  function memberDetails(member) {
    const list = element("dl");
    for (const [label, value] of [
      ["Identificador", member.id], ["DNI", member.dni], ["Nombre", `${member.name} ${member.surnames}`],
      ["Nacimiento", member.birth_date], ["Teléfono", member.phone], ["Correo", member.email], ["Dirección", member.address],
      ["Alta", member.joined_on], ["Estado", member.status], ["Baja", member.left_on], ["Motivo", member.reason],
    ]) list.append(element("dt", label), element("dd", value ?? "—"));
    const body = element("div");
    body.append(list);
    if (member.reactivations?.length) {
      body.append(element("h3", "Historial de reactivaciones"),
        table("Bajas finalizadas", ["Fecha de baja", "Motivo", "Reactivación"], member.reactivations.map(row => [
          row.left_on, row.reason, row.reactivated_at.replace("T", " "),
        ])));
    }
    dialog("Ficha del socio", body);
  }

  async function renderMembersModule(message = "") {
    const heading = element("h1", "Inscripciones");
    const status = statusLine();
    const results = element("div");
    const filter = element("select");
    filter.setAttribute("aria-label", "Estado de los socios");
    for (const [value, label] of [["", "Todos los estados"], ...choices(["activo", "inactivo"])]) {
      filter.add(new Option(label, value));
    }
    filter.value = memberFilter;
    filter.addEventListener("change", () => {
      memberFilter = filter.value;
      renderMembersModule();
    });
    const search = createForm([field("identifier", "DNI o identificador")], {}, "Consultar ficha");
    search.addEventListener("submit", async event => {
      event.preventDefault();
      try {
        memberDetails(await api("/members/" + idPath(readForm(search).identifier.trim())));
        report(status, "");
      } catch (error) {
        report(status, error.message, true);
      }
    });
    membersPanel.replaceChildren(heading, section("Socios", actions(filter, button("Dar de alta", () =>
      edit("Alta de socio", memberFields, {}, "/members", "POST", renderMembersModule), "")), search, status, results));
    report(status, message || "Cargando socios…");
    try {
      const rows = await api("/members?" + new URLSearchParams({ status: memberFilter }));
      results.append(table("Listado de socios", ["DNI", "Socio", "Teléfono", "Estado", "Acciones"], rows.map(row => [
        row.dni, `${row.name} ${row.surnames}`, row.phone, row.status,
        actions(
          button("Ver ficha", async () => {
            try {
              memberDetails(await api("/members/" + idPath(row.id)));
            } catch (error) {
              report(status, error.message, true);
            }
          }),
          button("Editar", () => edit("Modificar socio", memberFields, row, "/members/" + idPath(row.id), "PUT", renderMembersModule)),
          row.status === "activo" ? button("Dar de baja", () => edit("Baja de socio",
            [field("reason", "Motivo de baja", "textarea", { maxLength: 500 })], {},
            `/members/${idPath(row.id)}/withdrawal`, "POST", renderMembersModule, "Confirmar baja"))
            : button("Reactivar", () => edit(`Reactivar a ${row.name} ${row.surnames}`, [], {},
              `/members/${idPath(row.id)}/reactivation`, "POST", renderMembersModule, "Confirmar reactivación")),
        ),
      ])));
      report(status, message);
    } catch (error) {
      report(status, error.message, true);
    }
  }

  const employeeContact = [
    field("email", "Correo electrónico", "email", { maxLength: 40 }),
    field("phone", "Teléfono", "tel", { maxLength: 15 }),
    field("role", "Puesto", "text", { maxLength: 60 }),
  ];
  const employeeFields = [
    field("dni", "DNI", "text", { maxLength: 9 }), field("name", "Nombre"),
    field("hired_on", "Fecha de contratación", "date"), ...employeeContact,
  ];
  const resourceFields = [
    field("name", "Nombre"),
    field("type", "Tipo", "select", { options: choices(["instalación", "equipamiento"]) }),
    field("acquired_on", "Fecha de adquisición", "date"),
    field("status", "Estado", "select", { options: choices(["disponible", "fuera de servicio"]) }),
    field("capacity", "Capacidad", "number", { min: 1, step: "1", when: ["type", "instalación"] }),
    field("brand", "Marca", "text", { when: ["type", "equipamiento"] }),
    field("model", "Modelo", "text", { when: ["type", "equipamiento"] }),
  ];

  async function renderStaffModule(message = "") {
    const status = statusLine();
    staffPanel.replaceChildren(element("h1", "Personal y recursos"), status);
    report(status, message || "Cargando personal y recursos…");
    try {
      const [employees, resources, incidents] = await Promise.all([api("/employees"), api("/resources"), api("/incidents")]);
      if (status.parentNode !== staffPanel) return;
      const incidentFields = [
        field("resource_id", "Recurso", "select", { options: resources.map(row => [row.id, row.name]) }),
        field("date", "Fecha", "date", { defaultValue: localDate() }),
        field("description", "Descripción", "textarea", { maxLength: 500 }),
        field("blocks_use", "Impide utilizar el recurso", "checkbox"),
      ];
      staffPanel.append(
        section("Empleados", button("Dar de alta", () => edit("Alta de empleado", employeeFields, {}, "/employees", "POST", renderStaffModule), ""),
          table("Empleados registrados", ["DNI", "Nombre", "Puesto", "Contacto", "Alta", "Estado", "Acciones"], employees.map(row => [
            row.dni, row.name, row.role, `${row.email} · ${row.phone}`, row.hired_on,
            row.left_on ? `${row.status} desde ${row.left_on}` : row.status,
            actions(button("Editar", () => edit("Modificar empleado", employeeContact, row, "/employees/" + idPath(row.id), "PUT", renderStaffModule)),
              ...(row.status === "activo" ? [button("Dar de baja", () => edit("Baja de empleado",
                [field("left_on", "Fecha de baja", "date", { defaultValue: localDate() })], {},
                `/employees/${idPath(row.id)}/withdrawal`, "POST", renderStaffModule, "Confirmar baja"))] : [])),
          ]))),
        section("Recursos", button("Registrar recurso", () => edit("Registrar recurso", resourceFields, {}, "/resources", "POST", renderStaffModule), ""),
          table("Recursos registrados", ["Recurso", "Tipo", "Características", "Adquisición", "Estado"], resources.map(row => [
            row.name, row.type, row.capacity ? `Capacidad: ${row.capacity}` : `${row.brand} · ${row.model}`, row.acquired_on, row.status,
          ]))),
        section("Incidencias", button("Registrar incidencia", () =>
          edit("Registrar incidencia", incidentFields, {}, "/incidents", "POST", renderStaffModule), ""),
          table("Incidencias registradas", ["Recurso", "Fecha", "Descripción", "Bloquea el uso"], incidents.map(row =>
            [row.resource, row.date, row.description, row.blocks_use ? "Sí" : "No"]))),
      );
      report(status, message);
    } catch (error) {
      report(status, error.message, true);
    }
  }

  let paymentQuery;
  async function renderBillingModule(message = "") {
    const status = statusLine();
    billingPanel.replaceChildren(element("h1", "Pagos y tarifas"), status);
    report(status, message || "Cargando pagos y tarifas…");
    try {
      const [members, activities, rates] = await Promise.all([api("/members"), api("/activity-catalog"), api("/rates")]);
      if (status.parentNode !== billingPanel) return;
      const activityOptions = activities.map(row => [row.id, row.name]);
      const amount = field("amount", "Importe (€)", "number", { min: "0.01", step: "0.01" });
      const rateFields = [
        field("activity_id", "Actividad", "select", { options: activityOptions }),
        field("name", "Nombre"), amount, field("starts_on", "Inicio de vigencia", "date"),
        field("ends_on", "Fin de vigencia", "date"), field("description", "Descripción", "textarea", { maxLength: 500 }),
        field("status", "Estado", "select", { options: choices(["activa", "inactiva"]) }),
      ];
      const paymentFields = [
        field("member_id", "Socio", "select", { options: personOptions(members.filter(row => row.status === "activo")) }),
        field("rate_id", "Tarifa", "select", { required: false, options: [["", "Sin tarifa"], ...rates.filter(row => row.status === "activa")
          .map(row => [row.id, `${row.name} · ${money(row.amount_cents)}`])] }),
        field("concept", "Concepto"), amount,
        field("date", "Fecha de registro", "date", { defaultValue: localDate() }),
        field("method", "Método", "select", { options: methods }),
        field("status", "Estado", "select", { options: choices(["pagado", "pendiente"]) }),
        field("due_on", "Fecha límite", "date", { when: ["status", "pendiente"] }),
      ];
      const filters = createForm([
        field("member_id", "Socio", "select", { options: personOptions(members) }),
        field("status", "Estado", "select", { options: choices(["pendiente", "pagado", "todos"]) }),
        field("concept", "Concepto", "text", { required: false }),
        field("method", "Método", "select", { required: false, options: [["", "Todos"], ...methods] }),
        field("start", "Desde", "date", { required: false }),
        field("end", "Hasta", "date", { required: false }),
      ], paymentQuery, "Consultar pagos");
      const results = element("div");
      const paymentsStatus = statusLine();

      async function loadPayments(query) {
        paymentQuery = query;
        const submittedQuery = query;
        report(paymentsStatus, "Consultando pagos…");
        results.replaceChildren();
        try {
          const data = await api("/payments?" + new URLSearchParams(query));
          if (submittedQuery !== paymentQuery) return;
          const pages = Math.max(1, Math.ceil(data.total / 10));
          if (data.page > pages) {
            await loadPayments({ ...query, page: pages });
            return;
          }
          results.append(table("Pagos del socio seleccionado", ["Referencia", "Fecha", "Concepto", "Importe", "Método", "Vencimiento", "Estado", "Acción"],
            data.rows.map(row => [row.id, row.date, row.concept, money(row.amount_cents), row.method, row.due_on, row.status,
              row.status === "pendiente" ? button("Registrar cobro", () => edit("Cobrar pago pendiente",
                [field("method", "Método", "select", { options: methods })], row, `/payments/${idPath(row.id)}/settlement`,
                "POST", renderBillingModule, "Confirmar cobro")) : "—",
            ])));
          const previous = button("Anterior", () => loadPayments({ ...query, page: data.page - 1 }));
          const next = button("Siguiente", () => loadPayments({ ...query, page: data.page + 1 }));
          previous.disabled = data.page <= 1;
          next.disabled = data.page >= pages;
          results.append(actions(previous, element("span", `Página ${data.page} de ${pages}`), next));
          report(paymentsStatus, `${data.total} pagos.`);
        } catch (error) {
          if (submittedQuery === paymentQuery) report(paymentsStatus, error.message, true);
        }
      }

      filters.addEventListener("submit", event => {
        event.preventDefault();
        loadPayments({ ...readForm(filters), page: 1 });
      });
      filters.elements.member_id.addEventListener("change", () => {
        paymentQuery = undefined;
        results.replaceChildren();
        report(paymentsStatus, "");
      });

      async function history(rate) {
        try {
          const rows = await api(`/rates/${idPath(rate.id)}/history`);
          dialog(`Historial de ${rate.name}`, table("Versiones anteriores", ["Modificación", "Nombre", "Importe", "Vigencia", "Descripción", "Estado"],
            rows.map(({ changed_at, previous }) => [changed_at.replace("T", " "), previous.name, money(previous.amount_cents),
              `${previous.starts_on} a ${previous.ends_on}`, previous.description, previous.status])));
        } catch (error) {
          report(status, error.message, true);
        }
      }

      billingPanel.append(
        section("Pagos", button("Registrar pago", () =>
          edit("Registrar pago o cargo pendiente", paymentFields, {}, "/payments", "POST", renderBillingModule), ""),
          filters, paymentsStatus, results),
        section("Tarifas", button("Registrar tarifa", () => edit("Registrar tarifa", rateFields, {}, "/rates", "POST", renderBillingModule), ""),
          table("Tarifas registradas", ["Tarifa", "Actividad", "Importe", "Vigencia", "Descripción", "Estado", "Acciones"], rates.map(row => [
            row.name, row.activity, money(row.amount_cents), `${row.starts_on} a ${row.ends_on}`, row.description, row.status,
            actions(button("Editar", () => edit("Modificar tarifa",
              [...rateFields, field("confirmed", "Confirmo los cambios de esta tarifa", "checkbox")],
              { ...row, amount: row.amount_cents / 100 }, "/rates/" + idPath(row.id), "PUT", renderBillingModule)),
            button("Ver historial", () => history(row))),
          ]))),
      );
      report(status, message);
      if (paymentQuery) loadPayments(paymentQuery);
    } catch (error) {
      report(status, error.message, true);
    }
  }

  membersPanel.addEventListener("moduleopen", () => renderMembersModule());
  staffPanel.addEventListener("moduleopen", () => renderStaffModule());
  billingPanel.addEventListener("moduleopen", () => renderBillingModule());
  for (const tab of nav) {
    tab.addEventListener("click", () => {
      if (tab.hasAttribute("aria-current")) return;
      for (const item of nav) {
        const panel = document.getElementById(item.dataset.module);
        panel.hidden = item !== tab;
        if (item === tab) item.setAttribute("aria-current", "true");
        else item.removeAttribute("aria-current");
      }
      document.getElementById(tab.dataset.module).dispatchEvent(new Event("moduleopen"));
    });
  }
})();
