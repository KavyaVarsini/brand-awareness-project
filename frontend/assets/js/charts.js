/**
 * Chart.js Helper Utilities — Consistent Blue & White Research Theme
 */
(function () {
  const BLUE_PALETTE = [
    "#2563EB",
    "#38BDF8",
    "#1D4ED8",
    "#102A43",
    "#60A5FA",
    "#0284C7",
    "#93C5FD",
    "#1E40AF",
    "#0EA5E9",
    "#BFDBFE",
  ];

  const chartInstances = {};

  function getThemeColors() {
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    return {
      textColor: isDark ? "#E2E8F0" : "#172554",
      mutedColor: isDark ? "#94A3B8" : "#64748B",
      gridColor: isDark ? "rgba(148, 163, 184, 0.14)" : "rgba(37, 99, 235, 0.08)",
    };
  }

  function destroyChart(canvasId) {
    if (chartInstances[canvasId]) {
      chartInstances[canvasId].destroy();
      delete chartInstances[canvasId];
    }
  }

  function renderBarChart(canvasId, labels, data, labelTitle = "Count", horizontal = false, suffix = "") {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;
    destroyChart(canvasId);

    const colors = getThemeColors();
    chartInstances[canvasId] = new Chart(canvas, {
      type: "bar",
      data: {
        labels,
        datasets: [
          {
            label: labelTitle,
            data,
            backgroundColor: labels.map((_, idx) => BLUE_PALETTE[idx % BLUE_PALETTE.length]),
            borderRadius: 6,
            maxBarThickness: 38,
          },
        ],
      },
      options: {
        indexAxis: horizontal ? "y" : "x",
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) => `${ctx.dataset.label}: ${ctx.raw}${suffix}`,
            },
          },
        },
        scales: {
          x: {
            beginAtZero: true,
            grid: { color: horizontal ? colors.gridColor : "transparent" },
            ticks: { color: colors.mutedColor },
          },
          y: {
            beginAtZero: true,
            grid: { color: horizontal ? "transparent" : colors.gridColor },
            ticks: { color: colors.mutedColor },
          },
        },
      },
    });
    return chartInstances[canvasId];
  }

  function renderDoughnutChart(canvasId, labels, data, isPie = false) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;
    destroyChart(canvasId);

    const colors = getThemeColors();
    chartInstances[canvasId] = new Chart(canvas, {
      type: isPie ? "pie" : "doughnut",
      data: {
        labels,
        datasets: [
          {
            data,
            backgroundColor: labels.map((_, idx) => BLUE_PALETTE[idx % BLUE_PALETTE.length]),
            borderColor: document.documentElement.getAttribute("data-theme") === "dark" ? "#102A43" : "#FFFFFF",
            borderWidth: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: isPie ? "0%" : "62%",
        plugins: {
          legend: {
            position: "bottom",
            labels: {
              color: colors.textColor,
              boxWidth: 12,
              padding: 12,
            },
          },
        },
      },
    });
    return chartInstances[canvasId];
  }

  function renderGroupedBarChart(canvasId, labels, datasets, suffix = "%") {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;
    destroyChart(canvasId);

    const colors = getThemeColors();
    const styledDatasets = datasets.map((ds, idx) => ({
      label: ds.label,
      data: ds.data,
      backgroundColor: ds.color || BLUE_PALETTE[idx % BLUE_PALETTE.length],
      borderRadius: 6,
      maxBarThickness: 28,
    }));

    chartInstances[canvasId] = new Chart(canvas, {
      type: "bar",
      data: { labels, datasets: styledDatasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: "top",
            labels: { color: colors.textColor },
          },
          tooltip: {
            callbacks: {
              label: (ctx) => `${ctx.dataset.label}: ${ctx.raw}${suffix}`,
            },
          },
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { color: colors.mutedColor },
          },
          y: {
            beginAtZero: true,
            max: suffix === "%" ? 100 : undefined,
            grid: { color: colors.gridColor },
            ticks: { color: colors.mutedColor },
          },
        },
      },
    });
    return chartInstances[canvasId];
  }

  window.ChartHelper = {
    BLUE_PALETTE,
    destroyChart,
    renderBarChart,
    renderDoughnutChart,
    renderGroupedBarChart,
  };
})();
