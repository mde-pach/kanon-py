// A documented name folds: its signature is the line that opens it, and a class's members start folded.
function kanonFold() {
  for (const object of document.querySelectorAll(".doc-object")) {
    const heading = object.querySelector(":scope > .doc-heading");
    const contents = object.querySelector(":scope > .doc-contents");
    if (!heading || !contents || contents.classList.contains("first") || object.querySelector(":scope > details.kanon-object")) {
      continue;
    }
    const signature = object.querySelector(":scope > .doc-signature");
    const fold = document.createElement("details");
    fold.className = "kanon-object";
    fold.open = !object.parentElement.closest(".doc-class");
    const summary = document.createElement("summary");
    summary.append(heading);
    if (signature) {
      summary.append(signature);
    }
    // Every name gets its permanent link at the same place, on the signature line.
    const permalink = heading.querySelector(".headerlink");
    if (permalink) {
      summary.append(permalink);
    }
    fold.append(summary, contents);
    object.append(fold);
  }
}

// A link to a step or a name opens it, and what holds it, so what it leads to shows.
function kanonOpenTarget() {
  const target = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
  for (const other of document.querySelectorAll("details.kanon-target")) {
    other.classList.remove("kanon-target");
  }
  if (!target) {
    return;
  }
  for (let fold = target.closest("details"); fold; fold = fold.parentElement.closest("details")) {
    fold.open = true;
  }
  const step = target.closest("details.kanon-step");
  if (step) {
    step.classList.add("kanon-target");
  }
  target.scrollIntoView({ block: "start" });
}

function kanonStart() {
  kanonFold();
  kanonOpenTarget();
}
window.addEventListener("hashchange", kanonOpenTarget);
if (typeof document$ !== "undefined") {
  document$.subscribe(kanonStart);
} else {
  window.addEventListener("DOMContentLoaded", kanonStart);
}
