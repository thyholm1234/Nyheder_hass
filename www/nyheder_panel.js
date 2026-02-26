document.addEventListener('DOMContentLoaded', async () => {
  const titleEl = document.getElementById('title');
  const pubEl = document.getElementById('pub');
  const playBtn = document.getElementById('playAll');

  async function fetchLatest() {
    try {
      const resp = await fetch('/api/states/sensor.nyheder_seneste');
      if (!resp.ok) return;
      const data = await resp.json();
      titleEl.textContent = data.state || 'Ingen nyheder';
      pubEl.textContent = data.attributes && data.attributes.pubDate ? data.attributes.pubDate : '';
    } catch (e) {
      console.error(e);
    }
  }

  playBtn.addEventListener('click', async () => {
    try {
      await fetch('/api/services/nyheder/stream_latest_all', { method: 'POST' });
      playBtn.textContent = 'Streaming...';
      setTimeout(() => (playBtn.textContent = 'Afspil på alle enheder'), 3000);
    } catch (e) {
      console.error(e);
    }
  });

  fetchLatest();
  setInterval(fetchLatest, 30000);
});
