class NyhederCard extends HTMLElement {
  setConfig(config) {
    this.config = config || {};
    if (!this.shadowRoot) this.attachShadow({ mode: 'open' });
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  getCardSize() {
    return 3;
  }

  _render() {
    if (!this.shadowRoot) return;
    if (!this._hass) {
      this.shadowRoot.innerHTML = `<div>Loading...</div>`;
      return;
    }

    const entityId = this.config.entity || 'sensor.nyheder_seneste';
    const sensor = this._hass.states[entityId];
    const title = (sensor && sensor.state) || 'Ingen nyheder';
    const attrs = (sensor && sensor.attributes) || {};
    const pub = attrs.pubDate || '';

    const mediaPlayers = Object.values(this._hass.states).filter(s => s.entity_id.startsWith('media_player.'));

    const playersOptions = mediaPlayers.map(p => `<option value="${p.entity_id}">${p.attributes.friendly_name || p.entity_id}</option>`).join('');

    this.shadowRoot.innerHTML = `
      <style>
        :host{display:block;font-family:Arial,Helvetica,sans-serif}
        .card{padding:12px;border-radius:6px;background:var(--card-background-color,#fff);color:var(--primary-text-color,#000);box-shadow:var(--ha-card-box-shadow,0 1px 3px rgba(0,0,0,.3))}
        h3{margin:0 0 6px 0}
        p{margin:0 0 8px 0;color:var(--secondary-text-color,#666)}
        button{padding:6px 10px;margin-right:8px}
        select{margin-right:8px}
      </style>
      <div class="card">
        <h3>${title}</h3>
        <p>${pub}</p>
        <div>
          <button id="playAll">Afspil på alle enheder</button>
          <select id="playerSelect">
            <option value="">Vælg en enhed…</option>
            ${playersOptions}
          </select>
          <button id="playSelected">Afspil på enhed</button>
        </div>
      </div>
    `;

    this.shadowRoot.getElementById('playAll').addEventListener('click', () => {
      this._hass.callService('nyheder', 'stream_latest_all', {});
    });
    this.shadowRoot.getElementById('playSelected').addEventListener('click', () => {
      const sel = this.shadowRoot.getElementById('playerSelect');
      const id = sel.value;
      if (!id) return;
      this._hass.callService('nyheder', 'play_latest', { entity_id: id });
    });
  }
}

customElements.define('nyheder-card', NyhederCard);

// Allow usage as 'custom:nyheder-card' in Lovelace resources (type: module)
