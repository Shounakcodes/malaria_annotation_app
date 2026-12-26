// mode.js - pick Detection or Classification before uploading.
// It only shows / hides elements that already exist. app.js is not touched.
// Every name here starts with mode_ so it never clashes with app.js.

var mode_chosen = "detection";     // which task is picked
var viz_chosen=null

// Click on a task card: remember it and highlight it
function mode_pick(mode, viz) {
  if (viz ==null){mode_chosen= mode}
  if (viz){viz_chosen= mode_chosen+ ' '+'visualization'}
  console.log('mode', mode_chosen, 'viz', viz_chosen)
  document.querySelector('.mode-opt[data-mode="detection"]').setAttribute("aria-checked", mode == "detection");
  document.querySelector('.mode-opt[data-mode="classification"]').setAttribute("aria-checked", mode == "classification");
}

// "Continue" button: show one task, hide the other, go to the upload card
function mode_continue() {
  var det = (mode_chosen == "detection");

  document.querySelector("div.Cells").hidden = !det;

  // Classification pieces: only visible in classification
  var cls = document.querySelectorAll(".hint, .row.pRBC, .row.RBC");
  for (var i = 0; i < cls.length; i++) {''
    cls[i].hidden = det;
  }

  // header badge
  document.body.setAttribute("data-mode", mode_chosen);
  if (det) {
    document.getElementById("modeBadgeText").textContent = "Detection mode";
    if (viz_chosen){ document.getElementById("modeBadgeText").textContent = "Detection visualization"}
  } else {
    document.getElementById("modeBadgeText").textContent = "Classification mode";
    if (viz_chosen){ document.getElementById("modeBadgeText").textContent = "Classification visualization"}
  }
  document.getElementById("modeBadge").hidden = false;
  document.getElementById("modeBackStrip").hidden = false;

  // go to the upload card
  document.getElementById("modeBox").hidden = true;
  document.getElementById("uploadBox").hidden = false;
}

// "Change task" button: back to the picker
function mode_back() {
  document.getElementById("uploadBox").hidden = true;
  document.getElementById("modeBadge").hidden = true;
  document.getElementById("modeBox").hidden = false;
  viz_chosen=null

}

// Which task was picked (for later code)
function getAnnotationMode() {
  return mode_chosen;
}

// When the page loads: show the picker first
document.getElementById("uploadBox").hidden = true;
document.getElementById("modeBox").hidden = false;