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
