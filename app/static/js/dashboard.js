document.addEventListener("DOMContentLoaded", () => {
  if (typeof Chart === "undefined") return;

  const COLORS = {
    amber: "#F59E0B",
    amberBright: "#FBBF24",
    goldMuted: "#D97706",
    coral: "#FB7185",
    present: "#34D399",
    absent: "#FB7185",
    late: "#FBBF24",
    excused: "#60A5FA",
    textPrimary: "#F4F4F5",
    textSecondary: "#A1A1AA",
    textMuted: "#71717A",
    grid: "rgba(255, 255, 255, 0.06)",
    tooltipBg: "rgba(18, 18, 24, 0.96)",
    tooltipBorder: "rgba(245, 158, 11, 0.35)",
  };

  Chart.defaults.color = COLORS.textSecondary;
  Chart.defaults.font.family = '"Inter", "Segoe UI", system-ui, sans-serif';
  Chart.defaults.font.size = 12;

  const baseTooltip = {
    backgroundColor: COLORS.tooltipBg,
    titleColor: COLORS.textPrimary,
    bodyColor: COLORS.textSecondary,
    borderColor: COLORS.tooltipBorder,
    borderWidth: 1,
    padding: 10,
    cornerRadius: 8,
    displayColors: true,
  };

  let trendChart = null;
  let distChart = null;
  let deptChart = null;
  let subjectChart = null;
  let thresholdValue = 75;
  let allSubjectsCache = [];

  function toggleEmpty(canvasId, emptyId, hasData) {
    const canvas = document.getElementById(canvasId);
    const empty = document.getElementById(emptyId);
    if (canvas) canvas.hidden = !hasData;
    if (empty) empty.hidden = hasData;
  }

  function renderTrendChart(trend) {
    const canvas = document.getElementById("trendChart");
    if (!canvas) return;
    const hasData = trend.labels && trend.labels.length > 0;
    toggleEmpty("trendChart", "trend-empty", hasData);
    if (!hasData) return;

    const ctx = canvas.getContext("2d");
    const presentGrad = ctx.createLinearGradient(0, 0, 0, 260);
    presentGrad.addColorStop(0, "rgba(52, 211, 153, 0.28)");
    presentGrad.addColorStop(1, "rgba(52, 211, 153, 0.0)");

    const absentGrad = ctx.createLinearGradient(0, 0, 0, 260);
    absentGrad.addColorStop(0, "rgba(251, 113, 133, 0.22)");
    absentGrad.addColorStop(1, "rgba(251, 113, 133, 0.0)");

    if (trendChart) trendChart.destroy();
    trendChart = new Chart(ctx, {
      type: "line",
      data: {
        labels: trend.labels,
        datasets: [
          {
            label: "Present",
            data: trend.present,
            borderColor: COLORS.present,
            backgroundColor: presentGrad,
            borderWidth: 2.5,
            pointRadius: 4,
            pointHoverRadius: 6,
            pointBackgroundColor: COLORS.present,
            tension: 0.32,
            fill: true,
          },
          {
            label: "Absent",
            data: trend.absent,
            borderColor: COLORS.absent,
            backgroundColor: absentGrad,
            borderWidth: 2.2,
            pointRadius: 4,
            pointHoverRadius: 6,
            pointBackgroundColor: COLORS.absent,
            tension: 0.32,
            fill: true,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        animation: { duration: 600 },
        plugins: {
          legend: {
            position: "top",
            align: "end",
            labels: { boxWidth: 10, usePointStyle: true, pointStyle: "circle" },
          },
          tooltip: {
            ...baseTooltip,
            callbacks: {
              afterBody: (items) => {
                if (!items.length) return [];
                const idx = items[0].dataIndex;
                const other = trend.other_attended[idx] ?? 0;
                const total = trend.totals[idx] ?? 0;
                const pct = trend.percentages[idx] ?? 0;
                return [
                  `Late / Excused: ${other}`,
                  `Total Marked: ${total}`,
                  `Attendance Rate: ${pct}%`,
                ];
              },
            },
          },
        },
        scales: {
          x: { grid: { color: COLORS.grid } },
          y: {
            beginAtZero: true,
            ticks: { precision: 0 },
            grid: { color: COLORS.grid },
          },
        },
      },
    });
  }

  function renderDistributionChart(dist) {
    const canvas = document.getElementById("distributionChart");
    const centerVal = document.getElementById("doughnut-total");
    if (!canvas) return;
    const total = dist.total_records || 0;
    if (centerVal) centerVal.textContent = total;

    const hasData = total > 0;
    toggleEmpty("distributionChart", "distribution-empty", hasData);
    const centerOverlay = document.getElementById("doughnut-center");
    if (centerOverlay) centerOverlay.hidden = !hasData;
    if (!hasData) return;

    if (distChart) distChart.destroy();
    distChart = new Chart(canvas.getContext("2d"), {
      type: "doughnut",
      data: {
        labels: dist.labels,
        datasets: [
          {
            data: dist.counts,
            backgroundColor: [
              COLORS.present,
              COLORS.absent,
              COLORS.late,
              COLORS.excused,
            ],
            borderColor: "#14141B",
            borderWidth: 3,
            hoverOffset: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "68%",
        animation: { duration: 650 },
        plugins: {
          legend: {
            position: "bottom",
            labels: { padding: 14, boxWidth: 10, usePointStyle: true, pointStyle: "circle" },
          },
          tooltip: {
            ...baseTooltip,
            callbacks: {
              label: (ctx) => {
                const idx = ctx.dataIndex;
                const count = dist.counts[idx] ?? 0;
                const pct = dist.percentages[idx] ?? 0;
                return ` ${ctx.label}: ${count} (${pct}%)`;
              },
            },
          },
        },
      },
    });
  }

  function renderDepartmentChart(deptData) {
    const canvas = document.getElementById("departmentChart");
    if (!canvas) return;
    const depts = deptData.departments || [];
    const hasData = depts.length > 0;
    toggleEmpty("departmentChart", "department-empty", hasData);
    if (!hasData) return;

    const palette = [COLORS.amber, COLORS.amberBright, COLORS.goldMuted, "#94A3B8"];
    const barColors = depts.map((d, i) =>
      d.marked_records > 0 && d.attendance_pct < thresholdValue
        ? COLORS.coral
        : palette[i % palette.length]
    );

    if (deptChart) deptChart.destroy();
    deptChart = new Chart(canvas.getContext("2d"), {
      type: "bar",
      data: {
        labels: depts.map((d) => d.department_name),
        datasets: [
          {
            label: "Attendance %",
            data: depts.map((d) => d.attendance_pct),
            backgroundColor: barColors,
            borderRadius: 8,
            maxBarThickness: 46,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 600 },
        plugins: {
          legend: { display: false },
          tooltip: {
            ...baseTooltip,
            callbacks: {
              title: (items) => {
                const d = depts[items[0].dataIndex];
                return `${d.department_code} — ${d.department_name}`;
              },
              label: (ctx) => ` Attendance: ${ctx.parsed.y}%`,
              afterLabel: (ctx) => {
                const d = depts[ctx.dataIndex];
                return [
                  ` Active Students: ${d.student_count}`,
                  ` Marked Records: ${d.marked_records}`,
                ];
              },
            },
          },
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: {
              callback: function (_val, index) {
                const name = depts[index]?.department_name || "";
                return name.length > 22 ? depts[index].department_code : name;
              },
            },
          },
          y: {
            beginAtZero: true,
            max: 100,
            ticks: { callback: (v) => `${v}%` },
            grid: { color: COLORS.grid },
          },
        },
      },
    });
  }

  function updateSubjectSpotlight(subjects, selectedId) {
    const box = document.getElementById("subject-spotlight");
    if (!box) return;
    if (!subjects.length) {
      box.hidden = true;
      return;
    }
    const target = selectedId
      ? subjects.find((s) => String(s.subject_id) === String(selectedId)) || subjects[0]
      : subjects[0];

    box.hidden = false;
    document.getElementById("spot-subject").textContent = `${target.subject_code} · ${target.subject_name}`;
    document.getElementById("spot-enrolled").textContent = target.enrolled_count;
    document.getElementById("spot-marked").textContent = target.marked_count;
    const pctEl = document.getElementById("spot-pct");
    pctEl.textContent = `${target.avg_pct}%`;
    pctEl.style.color = target.below_threshold ? COLORS.coral : COLORS.present;
  }

  function renderSubjectChart(subjectData, selectedId = "") {
    const canvas = document.getElementById("subjectChart");
    if (!canvas) return;
    const subjects = subjectData.subjects || [];
    const hasData = subjects.length > 0;
    toggleEmpty("subjectChart", "subject-empty", hasData);
    updateSubjectSpotlight(subjects, selectedId);
    if (!hasData) return;

    const colors = subjects.map((s) => {
      if (s.below_threshold) return COLORS.coral;
      if (selectedId && String(s.subject_id) === String(selectedId)) return COLORS.amberBright;
      return COLORS.amber;
    });

    if (subjectChart) subjectChart.destroy();
    subjectChart = new Chart(canvas.getContext("2d"), {
      type: "bar",
      data: {
        labels: subjects.map((s) => `${s.subject_code} — ${s.subject_name}`),
        datasets: [
          {
            label: "Average Attendance %",
            data: subjects.map((s) => s.avg_pct),
            backgroundColor: colors,
            borderRadius: 8,
            maxBarThickness: 32,
          },
        ],
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 600 },
        plugins: {
          legend: { display: false },
          tooltip: {
            ...baseTooltip,
            callbacks: {
              title: (items) => {
                const s = subjects[items[0].dataIndex];
                return `${s.subject_code} — ${s.subject_name}`;
              },
              label: (ctx) => ` Avg Attendance: ${ctx.parsed.x}%`,
              afterLabel: (ctx) => {
                const s = subjects[ctx.dataIndex];
                return [
                  ` Enrolled Students: ${s.enrolled_count}`,
                  ` Marked Records: ${s.marked_count}`,
                  ` Faculty: ${s.faculty_name}`,
                  s.below_threshold ? ` Status: Below ${thresholdValue}% Threshold` : " Status: On Track",
                ];
              },
            },
          },
        },
        scales: {
          x: {
            beginAtZero: true,
            max: 100,
            ticks: { callback: (v) => `${v}%` },
            grid: { color: COLORS.grid },
          },
          y: {
            grid: { display: false },
            ticks: {
              callback: function (_val, index) {
                const s = subjects[index];
                if (!s) return "";
                const shortName = s.subject_name.length > 18 ? `${s.subject_name.slice(0, 17)}…` : s.subject_name;
                return `${s.subject_code} · ${shortName}`;
              },
            },
          },
        },
      },
    });
  }

  async function initDashboardCharts() {
    const shell = document.getElementById("analytics-section");
    if (!shell) return;

    try {
      const res = await fetch("/api/analytics/dashboard");
      const data = await res.json();
      if (!res.ok || !data.ok) {
        toggleEmpty("trendChart", "trend-empty", false);
        toggleEmpty("distributionChart", "distribution-empty", false);
        toggleEmpty("departmentChart", "department-empty", false);
        toggleEmpty("subjectChart", "subject-empty", false);
        return;
      }

      thresholdValue = data.threshold ?? 75;
      allSubjectsCache = data.subjects?.subjects || [];

      renderTrendChart(data.trend);
      renderDistributionChart(data.distribution);
      renderDepartmentChart(data.departments);
      renderSubjectChart(data.subjects);
    } catch (_err) {
      toggleEmpty("trendChart", "trend-empty", false);
    }
  }

  // Trend granularity segmented buttons (Daily / Weekly / Monthly)
  document.querySelectorAll("[data-trend-granularity]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const granularity = btn.getAttribute("data-trend-granularity");
      document.querySelectorAll("[data-trend-granularity]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      try {
        const res = await fetch(`/api/analytics/trend?granularity=${encodeURIComponent(granularity)}`);
        const data = await res.json();
        if (res.ok && data.ok) renderTrendChart(data);
      } catch (_err) {
        // Keep last rendered chart on transient error
      }
    });
  });

  // Department semester filter
  const deptSemSelect = document.getElementById("dept-semester-filter");
  if (deptSemSelect) {
    deptSemSelect.addEventListener("change", async () => {
      const sem = deptSemSelect.value;
      const qs = sem ? `?semester=${encodeURIComponent(sem)}` : "";
      try {
        const res = await fetch(`/api/analytics/departments${qs}`);
        const data = await res.json();
        if (res.ok && data.ok) renderDepartmentChart(data);
      } catch (_err) {
        // Ignore transient network errors
      }
    });
  }

  // Subject comparison selector
  const subjectFilterSelect = document.getElementById("subject-chart-filter");
  if (subjectFilterSelect) {
    subjectFilterSelect.addEventListener("change", async () => {
      const sid = subjectFilterSelect.value;
      if (!sid) {
        renderSubjectChart({ subjects: allSubjectsCache }, "");
        return;
      }
      try {
        const res = await fetch(`/api/analytics/subjects?subject_id=${encodeURIComponent(sid)}`);
        const data = await res.json();
        if (res.ok && data.ok) renderSubjectChart(data, sid);
      } catch (_err) {
        // Fallback to cached slice
        renderSubjectChart({ subjects: allSubjectsCache }, sid);
      }
    });
  }

  initDashboardCharts();
});
