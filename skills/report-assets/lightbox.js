(function () {
  function buildOverlay() {
    var overlay = document.createElement('div');
    overlay.id = 'lightbox-overlay';
    var img = document.createElement('img');
    overlay.appendChild(img);
    overlay.addEventListener('click', function () {
      overlay.classList.remove('open');
    });
    document.body.appendChild(overlay);
    return overlay;
  }

  document.addEventListener('DOMContentLoaded', function () {
    var overlay = buildOverlay();
    var overlayImg = overlay.querySelector('img');
    document.querySelectorAll('.shot img, .inline-shot').forEach(function (img) {
      img.addEventListener('click', function (e) {
        e.stopPropagation();
        overlayImg.src = img.src;
        overlay.classList.add('open');
      });
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') overlay.classList.remove('open');
    });
  });
})();
