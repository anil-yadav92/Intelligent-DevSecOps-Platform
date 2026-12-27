async function loadDashboard() {
  try {
    const [statusResponse, readyResponse] = await Promise.all([
      fetch("/api/status"),
      fetch("/ready")
    ]);
    if (!statusResponse.ok) throw new Error("Status API unavailable");
    const data = await statusResponse.json();
    const ready = await readyResponse.json();
    document.getElementById("app-status").textContent = data.application.status;
    document.getElementById("environment").textContent = data.application.environment;
    document.getElementById("version").textContent = data.application.version;
    document.getElementById("database").textContent = ready.database;
    const badge = document.getElementById("global-status");
    badge.textContent = readyResponse.ok ? "Healthy" : "Degraded";
    badge.className = "badge " + (readyResponse.ok ? "text-bg-success" : "text-bg-danger");

    const deploymentBody = document.getElementById("deployment-body");
    deploymentBody.replaceChildren();
    if (data.deployments.length) {
      data.deployments.forEach(item => {
        const row = document.createElement("tr");
        [item.version, item.environment, item.status].forEach(value => {
          const cell = document.createElement("td");
          cell.textContent = value;
          row.appendChild(cell);
        });
        deploymentBody.appendChild(row);
      });
    } else {
      const row = document.createElement("tr");
      const cell = document.createElement("td");
      cell.colSpan = 3;
      cell.textContent = "No deployment records";
      row.appendChild(cell);
      deploymentBody.appendChild(row);
    }

    const recoveryList = document.getElementById("recovery-list");
    recoveryList.replaceChildren();
    if (data.recovery.length) {
      data.recovery.forEach(item => {
        const entry = document.createElement("li");
        entry.className = "list-group-item";
        const type = document.createElement("strong");
        type.textContent = item.event_type;
        const details = document.createElement("div");
        details.textContent = item.details;
        entry.append(type, details);
        recoveryList.appendChild(entry);
      });
    } else {
      const entry = document.createElement("li");
      entry.className = "list-group-item";
      entry.textContent = "No recovery events";
      recoveryList.appendChild(entry);
    }
  } catch (error) {
    document.getElementById("global-status").textContent = "Unavailable";
    document.getElementById("global-status").className = "badge text-bg-danger";
  }
}

async function submitRecord(form, endpoint, messageElement, successMessage) {
  const formData = new FormData(form);
  const payload = Object.fromEntries(formData.entries());
  messageElement.textContent = "Saving...";
  messageElement.className = "small mb-2 text-muted";

  try {
    const response = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.error || "The record could not be saved.");
    }
    messageElement.textContent = successMessage;
    messageElement.className = "small mb-2 text-success";
    form.reset();
    await loadDashboard();
  } catch (error) {
    messageElement.textContent = error.message;
    messageElement.className = "small mb-2 text-danger";
  }
}

document.getElementById("deployment-form").addEventListener("submit", event => {
  event.preventDefault();
  submitRecord(
    event.currentTarget,
    "/api/deployments",
    document.getElementById("deployment-message"),
    "Deployment record added."
  );
});

document.getElementById("recovery-form").addEventListener("submit", event => {
  event.preventDefault();
  submitRecord(
    event.currentTarget,
    "/api/recovery",
    document.getElementById("recovery-message"),
    "Recovery record added."
  );
});

loadDashboard();
