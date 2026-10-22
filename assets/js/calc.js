(function () {
  var go = document.getElementById('a-go'); if (!go) return;
  go.onclick = function () {
    var v = +document.getElementById('a-v').value, d = +document.getElementById('a-d').value, g = v * d / 100 * 0.8, soju = 360 * 0.169 * 0.8;
    document.getElementById('a-out').innerHTML = '<b>순수 알코올 약 ' + Math.round(g) + 'g</b><br>소주 1병(360ml·16.9도, 약 ' + Math.round(soju) + 'g)의 약 ' + (g / soju).toFixed(1) + '배';
  };
})();
