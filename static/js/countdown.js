// Countdown timer flash sale SaveBite menuju 21:30 WIB
(function () {
  const el = document.getElementById('countdown-flash');
  if (!el) return;

  function updateCountdown() {
    const now = new Date();
    const wibString = now.toLocaleString('en-US', { timeZone: 'Asia/Jakarta' });
    const nowWib = new Date(wibString);

    const target = new Date(nowWib);
    target.setHours(21, 30, 0, 0);

    const diff = target - nowWib;
    if (diff <= 0) {
      el.textContent = 'Flash sale hari ini sudah berakhir (21:30 WIB)';
      return;
    }

    const jam = String(Math.floor(diff / 3600000)).padStart(2, '0');
    const menit = String(Math.floor((diff % 3600000) / 60000)).padStart(2, '0');
    const detik = String(Math.floor((diff % 60000) / 1000)).padStart(2, '0');
    el.textContent = `${jam}:${menit}:${detik} WIB`;
  }

  updateCountdown();
  setInterval(updateCountdown, 1000);
})();
