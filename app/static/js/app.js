// Comportements communs. Aucun appel réseau autre que vers l'application elle-même.
(function () {
  "use strict";
  // Raccourci Ctrl+K / Cmd+K : recherche globale
  document.addEventListener("keydown", function (e) {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      var champ = document.getElementById("recherche-globale");
      if (champ) { e.preventDefault(); champ.focus(); champ.select(); }
    }
  });

  // Confirmation avant une action irréversible ou sensible
  document.addEventListener("submit", function (e) {
    var f = e.target;
    if (f.dataset && f.dataset.confirmer && !window.confirm(f.dataset.confirmer)) { e.preventDefault(); }
  });

  // Ajout d'une ligne dans un tableau éditable (gabarit <template>)
  document.addEventListener("click", function (e) {
    var bouton = e.target.closest("[data-ajouter-ligne]");
    if (!bouton) return;
    e.preventDefault();
    var table = document.getElementById(bouton.dataset.ajouterLigne);
    var gabarit = document.getElementById(bouton.dataset.ajouterLigne + "-gabarit");
    var compteur = document.querySelector("[name=nb_lignes][form='" + bouton.dataset.form + "']") || document.querySelector("input[name=nb_lignes]");
    var n = parseInt(compteur.value, 10) || 0;
    var html = gabarit.innerHTML.replace(/__N__/g, String(n));
    table.querySelector("tbody").insertAdjacentHTML("beforeend", html);
    compteur.value = n + 1;
  });

  // Bouton qui affiche ou masque un bloc (ligne d'édition, formulaire d'ajout)
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-basculer]");
    if (!b) return;
    e.preventDefault();
    var bloc = document.getElementById(b.dataset.basculer);
    if (!bloc) return;
    bloc.hidden = !bloc.hidden;
    if (!bloc.hidden) { var champ = bloc.querySelector("input[type=text], textarea"); if (champ) champ.focus(); }
  });

  // Case « non applicable » : affiche la justification
  document.addEventListener("change", function (e) {
    var c = e.target;
    if (c.matches && c.matches("[data-na]")) {
      var bloc = document.getElementById(c.dataset.na);
      if (bloc) bloc.hidden = !c.checked;
    }
  });

  // Ajout d'un élément de checklist dans un formulaire
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-ajouter-item]");
    if (!b) return;
    e.preventDefault();
    var liste = document.getElementById(b.dataset.ajouterItem);
    var li = document.createElement("div");
    li.className = "ligne-checklist";
    li.innerHTML = '<input type="checkbox" name="check_fait" value="' + liste.children.length + '"> <input type="text" name="check_libelle" placeholder="Élément de la checklist" style="width:80%">';
    liste.appendChild(li);
  });
})();

// Filtre d'une liste de cases à cocher (choix multiples) : on tape quelques mots, les autres choix se masquent.
document.addEventListener("input", function (e) {
  if (!e.target.classList || !e.target.classList.contains("filtre-choix")) return;
  var q = e.target.value.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  e.target.parentElement.querySelectorAll(".choix-liste label").forEach(function (l) {
    var t = l.textContent.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
    l.hidden = q && t.indexOf(q) === -1 && !l.querySelector("input").checked;
  });
});

// Liens : propositions d'éléments pendant la frappe (titre puis identifiant), sans avoir à connaître les codes.
(function () {
  var minuteur;
  document.addEventListener("input", function (e) {
    var champ = e.target;
    if (!champ.dataset || !champ.dataset.suggestions) return;
    clearTimeout(minuteur);
    minuteur = setTimeout(function () {
      var q = champ.value.trim();
      if (q.length < 2 || /\([A-Za-z0-9_-]+\)$/.test(q)) return;
      fetch("/liens/suggestions?q=" + encodeURIComponent(q), { credentials: "same-origin" })
        .then(function (r) { return r.ok ? r.json() : []; })
        .then(function (liste) {
          var dl = document.getElementById(champ.dataset.suggestions);
          if (!dl) return;
          dl.textContent = "";
          liste.forEach(function (x) { var o = document.createElement("option"); o.value = x.valeur; o.label = x.libelle; dl.appendChild(o); });
        }).catch(function () {});
    }, 250);
  });
})();

// Assistant en étapes : une section à la fois. Sans JavaScript, toutes les étapes restent visibles.
document.querySelectorAll("form[data-assistant]").forEach(function (form) {
  var etapes = form.querySelectorAll(".etape"), titres = form.querySelectorAll(".etapes-titres li"), i = 0;
  var prec = form.querySelector('[data-etape="-1"]'), suiv = form.querySelector('[data-etape="1"]'), creer = form.querySelector("[data-creer]");
  function montrer() {
    etapes.forEach(function (e, n) { e.hidden = n !== i; });
    titres.forEach(function (t, n) { t.classList.toggle("actif", n === i); t.classList.toggle("fait", n < i); });
    prec.hidden = i === 0; suiv.hidden = i === etapes.length - 1; creer.hidden = i !== etapes.length - 1;
  }
  form.addEventListener("click", function (e) {
    var b = e.target.closest("[data-etape]");
    if (!b) return;
    var pas = parseInt(b.dataset.etape, 10);
    if (pas > 0 && i === 0 && !form.intitule.reportValidity()) return;
    i = Math.max(0, Math.min(etapes.length - 1, i + pas));
    montrer();
    window.scrollTo({ top: 0 });
  });
  titres.forEach(function (t, n) { t.addEventListener("click", function () { if (n === 0 || form.intitule.value.trim()) { i = n; montrer(); } }); });
  montrer();
});
