# Nyheder Home Assistant integration

Kort integration til at hente `catalog.json` fra din Nyheder-app og afspille lokal audio via Home Assistant `media_player` enheder.

Installation
- HACS: tilføj repo som "Integration" (repository skal være sat op med `hacs.json`). Installer via HACS.
- Manuel: kopier indholdet til `custom_components/nyheder` i din Home Assistant konfiguration.

Konfiguration (configuration.yaml)
```yaml
nyheder:
  base_url: "https://din-nyheder-app.example"
```

Hvis din Nyheder-server kræver autentificering for at hente katalog eller audio, tilføj `username` og `password` til konfigurationen. Brug gerne Home Assistant `secrets:` for at undgå klartekst i `configuration.yaml`:

```yaml
nyheder:
  base_url: "https://din-nyheder-app.example"
  username: !secret nyheder_user
  password: !secret nyheder_pass
```

Hvordan auth håndteres
- Hvis `username`/`password` er sat, vil integrationen bruge dem til at hente `catalog.json` fra din server.
- For at media players kan afspille lyd uden at håndtere autentificering, opretter integrationen en lokal proxy endpoint:

  `/api/nyheder/audio/{filename}`

  Kort sagt: integrationen henter den beskyttede fil fra din server (med credentials) og streamer den videre til klienten, inklusive `Range`-header understøttelse til seek/resume.

Bemærkninger om sikkerhed
- Credentials gemmes i Home Assistant-konfiguration (brug `secrets:`). Overvej at bruge API-nøgler eller tokens på serversiden i stedet for brugernavne/adgangskoder.

UI-opsætning
- Integration understøtter nu opsætning via Home Assistants UI (Settings -> Devices & Services -> Add integration -> Nyheder).
- Ved opsætning i UI gemmes `base_url`, `username` og `password` i en config entry og integrationen aktiveres automatisk.

Services
- `nyheder.play_latest` (kræver `entity_id`)
  Eksempel (Developer Tools -> Services):
```yaml
service: nyheder.play_latest
data:
  entity_id: media_player.stue
```
- `nyheder.stream_latest_all` — streamer seneste audio til alle `media_player` enheder
```yaml
service: nyheder.stream_latest_all
```
- `nyheder.stream_url_all` — streamer en given `url` til alle enheder
```yaml
service: nyheder.stream_url_all
data:
  url: "https://eksempel.com/path/to/audio.mp3"
```

Panel / simpel UI
Filerne `www/nyheder_panel.html` og `www/nyheder_panel.js` leveres i pakken og kan placeres i din `/config/www/` (disse er allerede i repo under `www/`). Du kan åbne panelet direkte via:

`https://{your-home-assistant}/local/nyheder_panel.html`

For at tilføje som sidebar-panel i Home Assistant, tilføj i `configuration.yaml` og genstart:
```yaml
panel_custom:
  - name: nyheder-panel
    sidebar_title: "Nyheder"
    sidebar_icon: mdi:podcast
    js_url: /local/nyheder_panel.js
    embed_iframe: true
    url_path: nyheder
```

Lovelace (custom card)
Du kan også bruge et Lovelace-kort. Tilføj først resource i din Lovelace-konfiguration (Settings -> Dashboards -> Resources) eller i `configuration.yaml`:

```yaml
resources:
  - url: /local/nyheder_card.js
    type: module
```

Eksempel-kort (raw Lovelace YAML):

```yaml
- type: 'custom:nyheder-card'
  entity: sensor.nyheder_seneste
```

Kortet viser seneste titel og publiceringsdato, en knap til at "Afspil på alle enheder" og en dropdown til at vælge én `media_player` og afspille der.

Bemærkninger
- Genstart Home Assistant efter du har tilføjet filer eller ændret `configuration.yaml`.
- `www/` mappen svarer til Home Assistants `/local/` URL.

Bidrag
- Pull requests er velkomne for forbedringer: panel UI, device-udvælgelse, eller config flow.
