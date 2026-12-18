// Shows one phase at a time. With scripts off, every phase stays on the page
// and the sidebar links jump to it.
(function () {
  var phases = [].slice.call(document.querySelectorAll('.phase'));
  var links = [].slice.call(document.querySelectorAll('.phases a'));
  var panel = document.querySelector('.panel');
  var action = document.querySelector('.btn-main');
  var label = document.getElementById('where');
  var start = +panel.getAttribute('data-start') || 0;
  document.documentElement.classList.add('js');

  function fromHash() {
    var id = location.hash.slice(1);
    for (var i = 0; i < phases.length; i++) if (phases[i].id === id) return i;
    return start;
  }
  function show(i, focus) {
    phases.forEach(function (p, n) { p.hidden = n !== i; });
    links.forEach(function (a, n) {
      if (n === i) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
    });
    label.textContent = 'Phase ' + (i + 1) + ' of ' + phases.length;
    document.getElementById('back').disabled = i === 0;
    document.getElementById('next').disabled = i === phases.length - 1;
    // the waiting checkpoint has its own button, so do not show the same action twice
    action.hidden = !!phases[i].querySelector('a.gate.is-now');
    // keep the active pill in view on a phone, with a peek at the one before it, without moving the page
    var nav = links[i].parentNode;
    nav.scrollLeft = links[i].offsetLeft - 72;
    if (focus) { scrollTo(0, 0); phases[i].querySelector('h1').focus({ preventScroll: true }); }
    current = i;
  }
  function go(i) { history.pushState(null, '', '#' + phases[i].id); show(i, true); }

  var current = 0;
  links.forEach(function (a, n) {
    a.addEventListener('click', function (e) {
      if (e.metaKey || e.ctrlKey || e.shiftKey) return;
      e.preventDefault(); go(n);
    });
  });
  document.getElementById('back').addEventListener('click', function () { go(current - 1); });
  document.getElementById('next').addEventListener('click', function () { go(current + 1); });
  addEventListener('popstate', function () { show(fromHash(), false); });
  addEventListener('hashchange', function () { show(fromHash(), false); });
  show(fromHash(), false);
})();
