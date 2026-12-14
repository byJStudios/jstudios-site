<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/presentation/banner-dark.svg"><img src="docs/presentation/banner-light.svg" alt="jstudios-site – JStudios" width="900"></picture></p>

# JStudios

Eigenständige Softwareprojekte und praktische Werkzeuge für Alltag und Lernen.

[Website öffnen](https://jstudios.pages.dev/) · [Lizenzübersicht](https://jstudios.pages.dev/lizenzen/) · [Brand Kit](brand/README.md)

## Hauptprojekte

| Projekt | Beschreibung |
| --- | --- |
| [Skolary](https://github.com/byJStudios/Skolary) | Schulorganisation für Android, Windows und Browser · Android/Windows v1.0.3 Stable b83, PWA v1.0.4 Stable b84 · GPL-3.0-only |
| [LensLink](https://github.com/byJStudios/LensLink) | Android-Smartphone als Windows-Webcam · Apache-2.0 |
| [MetaClear](https://jstudios.pages.dev/projects/metaclear/) | Lokales Metadaten-Auditing und Dokumentbereinigung · persönliches Projekt |

## Produktprinzipien

JStudios entwickelt praktische Software für Alltag und Lernen. Skolary, LensLink und MetaClear sind gleichwertige Hauptprojekte. Bei Skolary sind Datenportabilität, unabhängig lesbare Schulunterlagen und bidirektionaler OneDrive-Abgleich zentrale Prinzipien. [Produktseite und Downloads](https://jstudios.pages.dev/skolary/). LensLink verbindet lokale Android-Kameras mit Windows; MetaClear untersucht Dokumente lokal und bereinigt getrennte validierte Kopien. Die jeweiligen Projektseiten erläutern Funktionen, Versionen, Validierung und Lizenzbedingungen.

## Weitere Projekte

- [Audio Analyzer](https://github.com/byJStudios/audio-analyzer)
- [CashTracker](https://github.com/byJStudios/cashtracker)
- [KalkulationWebBased](https://github.com/byJStudios/kalkulation-webbased)
- [Lyrics Merge](https://github.com/byJStudios/lyrics-merge)
- [Skolary Classic](https://github.com/byJStudios/skolary-classic)
- [Tarifvergleich Physik](https://github.com/byJStudios/tarifvergleich-physik)
- [VidMatch History Importer](https://github.com/byJStudios/vidmatch-history-importer)

## Entwicklung

Statische Website mit HTML, CSS und JavaScript. Lokale Vorschau aus dem Repository-Root:

```powershell
python -m http.server 8787 --bind 127.0.0.1 --directory site
```

Im Browser http://127.0.0.1:8787/ öffnen.

Cloudflare Pages: Branch `main`, kein Build-Befehl, Ausgabeordner `site/`. Bestehende Workers-Static-Assets-Konfiguration bleibt erhalten.

[Brand Kit](brand/README.md) · [Branding-Validierung](brand/VALIDATION.md) · [GitHub-Designstandard](docs/GITHUB-DESIGN.md)

## Branding und Deployment

Die originalen Glyphen und die freigegebene Erweiterung sind die verbindliche Designquelle. Alle Wortmarken verwenden ihre originalen Vektorpfade. Die Website enthält ausschließlich die öffentliche Produktpräsentation; private App-Quellen, Zugangsdaten und Nutzerinformationen gehören nicht in dieses Repository. Die Cloudflare-Workers-Static-Assets-Konfiguration bleibt während der Migration verfügbar. Es wird keine kostenpflichtige Domain oder Hosting-Infrastruktur vorausgesetzt.

## Lizenz & Kontakt

[Website-Lizenz](LICENSE) · [Projektlizenzen](https://jstudios.pages.dev/lizenzen/) · jstudios.development@gmail.com

Die Softwarelizenzen der einzelnen Projekte gelten separat; Website-Inhalte und JStudios-Branding unterliegen ihrer jeweiligen Lizenz.
