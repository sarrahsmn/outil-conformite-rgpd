// Graphiques Chart.js (bibliothèque locale). Données lues dans les attributs data-*.
(function () {
  "use strict";
  if (!window.Chart) return;
  var couleurs = ["#1f3a5f", "#3d7ab8", "#7fb0de", "#c8d9ec", "#8a6d3b", "#b35c44", "#5b8a72", "#999999"];
  document.querySelectorAll("canvas[data-valeurs]").forEach(function (c) {
    var type = c.dataset.type || "bar";
    new Chart(c, {
      type: type,
      data: { labels: JSON.parse(c.dataset.libelles), datasets: [{ label: c.dataset.titre || "Nombre", data: JSON.parse(c.dataset.valeurs), backgroundColor: type === "bar" ? "#3d7ab8" : couleurs }] },
      options: { plugins: { legend: { display: type !== "bar", position: "right" } }, scales: type === "bar" ? { y: { beginAtZero: true, ticks: { precision: 0 } } } : {} }
    });
  });
})();
