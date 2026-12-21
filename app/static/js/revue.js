// Mode revue : capture la page, le module et l'élément pointé, puis enregistre l'observation.
(function () {
  "use strict";
  var panneau = document.getElementById("revue-panneau");
  if (!panneau) return;
  var champElement = document.getElementById("revue-element");
  var pointage = false, survol = null;

  function contexte() {
    document.getElementById("revue-page").value = window.location.pathname + window.location.search;
    document.getElementById("revue-titre").value = document.title;
    document.getElementById("revue-module").value = document.body.dataset.pageModule || "";
    document.getElementById("revue-contexte").textContent = "Page : " + document.title + " (" + window.location.pathname + ")";
  }
  function decrire(el) {
    var morceaux = [];
    var titre = el.closest(".carte, .kanban-colonne, section, table, form");
    var h = titre && titre.querySelector("h1, h2, h3");
    if (h) morceaux.push(h.textContent.trim());
    var lib = (el.getAttribute("aria-label") || el.textContent || el.getAttribute("name") || el.tagName).trim().replace(/\s+/g, " ");
    morceaux.push(lib.slice(0, 120));
    return morceaux.join(" › ");
  }
  document.getElementById("revue-ouvrir").addEventListener("click", function () { contexte(); panneau.hidden = false; });
  document.getElementById("revue-fermer").addEventListener("click", function () { panneau.hidden = true; });
  document.getElementById("revue-pointer").addEventListener("click", function () { pointage = true; panneau.hidden = true; document.body.style.cursor = "crosshair"; });
  document.addEventListener("mouseover", function (e) {
    if (!pointage) return;
    if (survol) survol.classList.remove("mode-revue-cible");
    survol = e.target; survol.classList.add("mode-revue-cible");
  });
  document.addEventListener("click", function (e) {
    if (!pointage) return;
    e.preventDefault(); e.stopPropagation();
    pointage = false; document.body.style.cursor = "";
    if (survol) survol.classList.remove("mode-revue-cible");
    champElement.value = decrire(e.target);
    panneau.hidden = false;
  }, true);
  document.getElementById("revue-form").addEventListener("submit", function (e) {
    e.preventDefault();
    var f = e.target;
    fetch(f.action, { method: "POST", body: new FormData(f), headers: { "X-Requested-With": "fetch" }, credentials: "same-origin" })
      .then(function (r) { if (!r.ok) throw new Error("Erreur " + r.status); return r.json(); })
      .then(function () { f.texte.value = ""; champElement.value = ""; var ok = document.getElementById("revue-ok"); ok.hidden = false; setTimeout(function () { ok.hidden = true; panneau.hidden = true; }, 1500); })
      .catch(function (err) { alert("Observation non enregistrée : " + err.message); });
  });
})();
