document.addEventListener("DOMContentLoaded", () => {
  // Mobile sidebar drawer toggle
  const toggleBtn = document.getElementById("sidebar-toggle");
  const backdrop = document.getElementById("sidebar-backdrop");
  if (toggleBtn && backdrop) {
    const closeSidebar = () => document.body.classList.remove("sidebar-open");
    toggleBtn.addEventListener("click", () => {
      document.body.classList.toggle("sidebar-open");
    });
    backdrop.addEventListener("click", closeSidebar);
  }

  // Client-side table filtering for quick search
  document.querySelectorAll("[data-table-filter]").forEach((input) => {
    const targetSelector = input.getAttribute("data-table-filter");
    const table = document.querySelector(targetSelector);
    if (!table) return;

    input.addEventListener("input", () => {
      const term = input.value.trim().toLowerCase();
      table.querySelectorAll("tbody tr").forEach((row) => {
        const text = row.textContent.toLowerCase();
        row.style.display = text.includes(term) ? "" : "none";
      });
    });
  });

  // Bulk status buttons and colored status indicators on the attendance sheet
  const bulkButtons = document.querySelectorAll("[data-bulk-status]");
  const statusSelects = document.querySelectorAll("select.attendance-status");
  if (statusSelects.length > 0) {
    const syncSelectStyle = (sel) => {
      sel.setAttribute("data-status", sel.value);
    };

    const updateCounts = () => {
      const counts = { PRESENT: 0, ABSENT: 0, LATE: 0, EXCUSED: 0 };
      statusSelects.forEach((sel) => {
        syncSelectStyle(sel);
        if (counts[sel.value] !== undefined) counts[sel.value] += 1;
      });
      const summary = document.getElementById("attendance-live-summary");
      if (summary) {
        summary.textContent =
          `Present: ${counts.PRESENT} · Absent: ${counts.ABSENT} · Late: ${counts.LATE} · Excused: ${counts.EXCUSED}`;
      }
    };

    bulkButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const status = btn.getAttribute("data-bulk-status");
        statusSelects.forEach((sel) => {
          sel.value = status;
        });
        updateCounts();
      });
    });

    statusSelects.forEach((sel) => {
      sel.addEventListener("change", updateCounts);
    });
    updateCounts();
  }

  // Live DB health check button
  const healthBtn = document.getElementById("check-db-btn");
  if (healthBtn) {
    healthBtn.addEventListener("click", async () => {
      const badge = document.getElementById("db-health-badge");
      const feedback = document.getElementById("db-health-feedback");
      const origText = healthBtn.textContent;
      healthBtn.disabled = true;
      healthBtn.textContent = "Checking...";
      try {
        const res = await fetch("/health/db");
        const data = await res.json();
        if (badge) {
          if (data.ok && data.schema_ready) {
            badge.className = "badge badge-success";
            badge.innerHTML = data.server_version
              ? `<span class="badge-dot"></span>MySQL ${data.server_version} Ready`
              : `<span class="badge-dot"></span>Database Ready`;
          } else if (data.ok) {
            badge.className = "badge badge-warning";
            badge.innerHTML = `<span class="badge-dot"></span>Database Schema Pending`;
          } else {
            badge.className = "badge badge-danger";
            badge.innerHTML = `<span class="badge-dot"></span>DB Unavailable`;
          }
        }
        if (feedback) {
          feedback.hidden = false;
          if (data.error) {
            feedback.className = "alert alert-warning";
            feedback.textContent = data.error;
          } else if (data.ok && data.schema_ready) {
            feedback.className = "alert alert-success";
            feedback.textContent = data.host
              ? `Verified live connection to ${data.database} on ${data.host}:${data.port} (MySQL ${data.server_version}).`
              : "Verified live database connection (Public Demo Mode).";
          } else {
            feedback.className = "alert alert-warning";
            feedback.textContent = "Database connection is unavailable or schema is not initialized.";
          }
        }
      } catch (_err) {
        if (badge) {
          badge.className = "badge badge-danger";
          badge.innerHTML = `<span class="badge-dot"></span>Health Check Failed`;
        }
        if (feedback) {
          feedback.hidden = false;
          feedback.className = "alert alert-error";
          feedback.textContent = "Could not reach /health/db endpoint.";
        }
      } finally {
        healthBtn.disabled = false;
        healthBtn.textContent = origText;
      }
    });
  }
});
