// Vues de gestion de projet : Kanban (SortableJS), calendrier (FullCalendar), Gantt (Frappe Gantt).
(function () {
  "use strict";
  var csrf = document.body.dataset.csrf;

  function envoyer(url, donnees) {
    var corps = new URLSearchParams(donnees);
    return fetch(url, { method: "POST", headers: { "X-CSRF-Token": csrf, "Content-Type": "application/x-www-form-urlencoded" }, body: corps, credentials: "same-origin" })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.detail || "Erreur"); return j; }); });
  }

  // Kanban
  if (window.Sortable) {
    document.querySelectorAll(".kanban-liste").forEach(function (liste) {
      new Sortable(liste, {
        group: "kanban", animation: 150, filter: "[data-modifiable='0']",
        onEnd: function (evt) {
          var carte = evt.item;
          if (evt.from === evt.to && evt.oldIndex === evt.newIndex) return;
          envoyer("/taches/" + carte.dataset.id + "/statut", { statut_id: evt.to.dataset.statut, ordre: evt.newIndex, revision: carte.dataset.revision })
            .then(function (j) { carte.dataset.revision = j.revision; })
            .catch(function (e) { alert(e.message); window.location.reload(); });
        }
      });
    });
  }

  var bloc = document.getElementById("donnees-vue");
  var donnees = bloc ? JSON.parse(bloc.textContent) : [];

  // Calendrier
  var cal = document.getElementById("calendrier");
  if (cal && window.FullCalendar) {
    new FullCalendar.Calendar(cal, {
      initialView: "dayGridMonth", locale: "fr", firstDay: 1, height: "auto",
      headerToolbar: { left: "prev,next today", center: "title", right: "dayGridMonth,dayGridWeek,listMonth" },
      events: donnees
    }).render();
  }

  // Gantt
  var gantt = document.getElementById("gantt");
  if (gantt && window.Gantt) {
    if (!donnees.length) { gantt.outerHTML = "<p class='vide'>Aucune tâche avec des dates de début et de fin.</p>"; return; }
    new Gantt("#gantt", donnees, {
      view_mode: "Week", language: "fr",
      on_click: function (t) { window.location.href = "/taches/" + t.id; },
      on_date_change: function (t, debut, fin) {
        function iso(d) { return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0"); }
        envoyer("/taches/" + t.id + "/dates", { debut: iso(debut), fin: iso(fin) }).catch(function (e) { alert(e.message); window.location.reload(); });
      }
    });
  }
})();
