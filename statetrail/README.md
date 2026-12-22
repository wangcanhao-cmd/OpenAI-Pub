# StateTrail — 美国足迹
A local-first, installable static web app for collecting all 50 US states, recording GPS samples at 10-minute or 1-hour intervals (1-minute test option), and viewing sampled routes and a state pin collection.

## Install
Deploy this directory to GitHub Pages with HTTPS. Open the Pages URL with Safari on iPhone, then Share → Add to Home Screen. Launch once while online to cache the application. No accounts, backend, API keys, or subscriptions are required.

## Tracking
- Tap **开始记录** to give location permission and take an initial GPS fix. Automatic records are taken while the page remains active; reopening resumes tracking when enabled.
- iOS Safari and standalone web apps cannot reliably use geolocation in the background, including while locked. Gaps are marked as separate path segments. Native iOS background location or exporting/importing GPS logs from another app is needed for continuous locked-screen recording.
- Position fixes with accuracy worse than 1 km are not saved. State recognition uses local point-in-polygon against the simplified US Census boundaries, not an online geocoding service. Border-area fixes may need manual correction. DC and territories do not count among the 50 states. GPS routes connect sampled points with straight lines and are not road-matched. Distances exclude gaps.
- Blue indicates visited, gold indicates a confirmed physical souvenir Pin, gray indicates unvisited. GPS and GPX only mark visits. Confirm physical Pins manually in the state dialog. Legacy records count as visits only. JSON v2 includes Pin confirmations and accepts v1 backups.
- Data stays on the current browser's IndexedDB. Export JSON regularly, especially before clearing browser/site data or moving devices. Import merges by point ID and retains the earliest visit date. CSV and GPX exports are also supported. Import timestamped GPX track points from another GPS app, merge duplicates, and unlock states from imported positions. Imported fixes without accuracy information are labeled unknown. This is an alternative to native background GPS tracking in StateTrail itself. Data are never committed to GitHub or transmitted to a server.

## Map
The bundled TopoJSON is derived from `us-atlas@3/states-10m.json` (US Census cartographic boundaries, 1:10m scale, simplified; 50-state subset). Alaska and Hawaii appear in insets. See LICENSE-us-atlas.txt for attribution and license. The map and polygon lookup work offline once cached.

## Verification
Automated browser testing used a mobile-sized Chromium viewport and simulated GPS: 50 state map paths, state recognition for seven sample locations (Mississippi, California, Hawaii, Alaska, New York, Texas, and outside the US), GPS visit detection, manual collection, reload persistence, service-worker offline reload, and GPX import. Actual iPhone Safari background behavior and installation on a physical device still need device testing.
