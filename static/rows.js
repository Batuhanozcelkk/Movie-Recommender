// Arrow buttons for the horizontal rows (the only script on the site).
// Each click scrolls the row by about one screen width; an arrow is hidden
// when there is nothing more to see in its direction.
document.querySelectorAll(".row-wrap").forEach(function (wrap) {
  var track = wrap.querySelector(".row-track");
  var left = wrap.querySelector(".row-arrow.left");
  var right = wrap.querySelector(".row-arrow.right");

  function update() {
    var max = track.scrollWidth - track.clientWidth;
    left.hidden = track.scrollLeft <= 4;
    right.hidden = track.scrollLeft >= max - 4;
  }
  function move(direction) {
    track.scrollBy({ left: direction * track.clientWidth * 0.85 });
  }

  left.addEventListener("click", function () { move(-1); });
  right.addEventListener("click", function () { move(1); });
  track.addEventListener("scroll", update, { passive: true });
  window.addEventListener("resize", update);
  update();
});
