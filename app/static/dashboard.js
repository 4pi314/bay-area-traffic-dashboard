'use strict';
const byId = id => document.getElementById(id);
const kinds = {collision: {symbol: '×', label: 'Collision'}, closure: {symbol: '−', label: 'Closure'}, construction: {symbol: '▲', label: 'Road work'}, other: {symbol: '•', label: 'Other'}};
const bay = {center: [-122.22, 37.72], zoom: 8.65, pitch: 36, bearing: -12};
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
let mapView, pending, appliedQuery = new URLSearchParams(), pageOffset = 0;
let snapshot, displayed = [], selectedId, area, flightTimer, flightRunning = false, firstLoad = true;
let baseLayer = 'streets';
const points = new Map();

function savedIntro() { try { return sessionStorage.getItem('bay-intro-seen') === 'yes'; } catch { return false; } }
function rememberIntro() { try { sessionStorage.setItem('bay-intro-seen', 'yes'); } catch { /* Storage is optional. */ } }
function setMapNote(text) { byId('map-note').textContent = text; }
function rasterStyle() {
  return {version: 8, projection: {type: 'globe'}, sources: {
    streets: {type: 'raster', tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'], tileSize: 256, maxzoom: 19,
      attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'},
    aerial: {type: 'raster', tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'], tileSize: 256, maxzoom: 18,
      attribution: 'Imagery © Esri, Maxar, Earthstar Geographics and the GIS User Community'}},
    layers: [{id: 'background', type: 'background', paint: {'background-color': '#10283c'}},
      {id: 'streets', type: 'raster', source: 'streets', layout: {visibility: 'visible'}, paint: {'raster-fade-duration': 180}},
      {id: 'aerial', type: 'raster', source: 'aerial', layout: {visibility: 'none'}, paint: {'raster-fade-duration': 180}}]};
}
function setBase(name) {
  baseLayer = name;
  for (const id of ['streets', 'aerial']) byId(id).setAttribute('aria-pressed', String(id === name));
  if (!mapView) return;
  setMapNote('');
  if (mapView.engine === 'globe') {
    if (mapView.ready) for (const id of ['streets', 'aerial']) mapView.map.setLayoutProperty(id, 'visibility', id === name ? 'visible' : 'none');
  } else {
    for (const [id, layer] of Object.entries(mapView.layers)) {
      if (id === name) layer.addTo(mapView.map);
      else if (mapView.map.hasLayer(layer)) mapView.map.removeLayer(layer);
    }
  }
}
function finishFlight() {
  clearTimeout(flightTimer);
  flightRunning = false;
  byId('flight').hidden = true;
  if (mapView?.engine === 'globe') {
    mapView.map.stop();
    mapView.map.jumpTo(bay);
    setBase('streets');
  }
  rememberIntro();
}
function earthFlight() {
  if (mapView?.engine !== 'globe') return;
  if (reducedMotion) { finishFlight(); return; }
  clearTimeout(flightTimer);
  flightRunning = true;
  byId('flight').hidden = false;
  mapView.map.stop();
  setBase('aerial');
  mapView.map.jumpTo({center: [-113, 28], zoom: .8, pitch: 0, bearing: 0});
  // This is a camera animation over a geographic globe, not simulated live traffic.
  flightTimer = window.setTimeout(() => {
    mapView.map.flyTo({...bay, duration: 5500, essential: false, curve: 1.35});
    flightTimer = window.setTimeout(finishFlight, 5650);
  }, 650);
}
function noMap() {
  byId('map-panel').hidden = true;
  document.querySelector('.workspace').classList.add('list-only');
  setMapNote('Map unavailable. You can still browse and filter the incident list.');
}
function initializeLeaflet() {
  if (!window.L) { noMap(); return; }
  const m = L.map('map', {scrollWheelZoom: false, zoomControl: false}).setView([37.72, -122.22], 9);
  L.control.zoom({position: 'topright'}).addTo(m);
  const streets = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom: 19, attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'});
  const aerial = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {maxZoom: 18, attribution: 'Imagery © Esri, Maxar, Earthstar Geographics and the GIS User Community'});
  mapView = {engine: 'flat', map: m, layers: {streets, aerial}, ready: true};
  for (const layer of [streets, aerial]) layer.on('tileerror', () => setMapNote('Some map imagery is unavailable. Try the other basemap; incident reports remain available.'));
  setBase('streets');
  setMapNote('2D map · 3D globe is unavailable on this browser.');
}
function initializeMap() {
  if (!window.maplibregl) { initializeLeaflet(); return; }
  try {
    const m = new maplibregl.Map({container: 'map', style: rasterStyle(), ...bay, maxZoom: 17, attributionControl: true, cooperativeGestures: true});
    mapView = {engine: 'globe', map: m, ready: false};
    m.addControl(new maplibregl.NavigationControl({visualizePitch: true}), 'top-right');
    m.on('error', () => setMapNote('Some map imagery is unavailable. Try the other basemap; incident reports remain available.'));
    m.on('load', () => {
      mapView.ready = true;
      byId('globe').hidden = false;
      setBase(baseLayer);
      if (!reducedMotion && !savedIntro()) earthFlight();
      else rememberIntro();
    });
    m.getCanvas().addEventListener('webglcontextlost', () => {
      clearTimeout(flightTimer); flightRunning = false; byId('flight').hidden = true;
      for (const p of points.values()) p.marker.remove(); points.clear();
      m.remove(); byId('map').replaceChildren(); byId('globe').hidden = true;
      initializeLeaflet(); if (snapshot) renderReports(false);
    }, {once: true});
  } catch {
    mapView?.map?.remove(); byId('map').replaceChildren(); initializeLeaflet();
  }
}
function focusIncident(id, move = true) {
  selectedId = id;
  for (const row of byId('incidents').children) {
    row.classList.toggle('is-selected', row.dataset.id === id);
    row.querySelector('.incident-link')?.setAttribute('aria-pressed', String(row.dataset.id === id));
  }
  for (const [key, p] of points) p.element?.classList.toggle('is-selected', key === id);
  const entry = points.get(id);
  if (!entry || !mapView) return;
  if (flightRunning) finishFlight();
  if (mapView.engine === 'globe') {
    if (move) mapView.map.flyTo({center: entry.coords, zoom: Math.max(11, mapView.map.getZoom()), pitch: 40, duration: reducedMotion ? 0 : 700});
    if (!entry.marker.getPopup().isOpen()) entry.marker.togglePopup();
  } else {
    if (move) mapView.map.setView([entry.coords[1], entry.coords[0]], Math.max(11, mapView.map.getZoom()), {animate: !reducedMotion});
    entry.marker.openPopup();
  }
}
function addPoint(incident, kind) {
  const coords = [incident.longitude, incident.latitude];
  if (!mapView || !coords.every(Number.isFinite)) return;
  const popup = document.createElement('div');
  const road = document.createElement('strong'); road.textContent = incident.road;
  const detail = document.createElement('p'); detail.textContent = incident.headline;
  popup.append(road, detail);
  if (mapView.engine === 'globe') {
    const el = document.createElement('button'); el.type = 'button';
    el.className = 'incident-marker ' + kind; el.textContent = kinds[kind].symbol;
    el.setAttribute('aria-label', incident.road + ': ' + incident.headline);
    const marker = new maplibregl.Marker({element: el}).setLngLat(coords)
      .setPopup(new maplibregl.Popup({offset: 18, maxWidth: '320px'}).setDOMContent(popup)).addTo(mapView.map);
    el.addEventListener('click', () => focusIncident(incident.id, false));
    points.set(incident.id, {marker, element: el, coords});
  } else {
    const icon = L.divIcon({className: 'incident-marker ' + kind, html: kinds[kind].symbol, iconSize: [28, 28]});
    const marker = L.marker([coords[1], coords[0]], {icon, title: incident.headline, alt: incident.headline}).bindPopup(popup).addTo(mapView.map);
    marker.on('click', () => focusIncident(incident.id, false));
    points.set(incident.id, {marker, element: marker.getElement(), coords});
  }
}
function fitReports() {
  if (!mapView || !points.size) return;
  if (flightRunning) finishFlight();
  const coords = [...points.values()].map(p => p.coords);
  if (mapView.engine === 'globe') {
    const bounds = coords.reduce((b, p) => b.extend(p), new maplibregl.LngLatBounds(coords[0], coords[0]));
    mapView.map.fitBounds(bounds, {padding: {top: 90, bottom: 75, left: 45, right: 45}, maxZoom: 11, duration: reducedMotion ? 0 : 700});
  } else mapView.map.fitBounds(coords.map(p => [p[1], p[0]]), {padding: [50, 70], maxZoom: 11});
}
function inArea(item) {
  if (!area) return true;
  return Number.isFinite(item.latitude) && Number.isFinite(item.longitude) &&
    item.longitude >= area.west && item.longitude <= area.east && item.latitude >= area.south && item.latitude <= area.north;
}
function ageLabel(value) {
  if (!value) return 'Source update time unavailable';
  const date = new Date(value);
  if (!Number.isFinite(date.getTime())) return 'Source update time unavailable';
  return 'Source updated ' + date.toLocaleString([], {month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'});
}
function renderReports(fit = false) {
  if (!snapshot) return;
  const {items, total, offset, limit} = snapshot;
  const openId = selectedId;
  for (const point of points.values()) point.marker.remove(); points.clear();
  byId('incidents').replaceChildren();
  displayed = items.filter(inArea);
  const counts = {collision: 0, closure: 0, construction: 0, other: 0};
  for (const item of displayed) {
    const kind = Object.hasOwn(kinds, item.type) ? item.type : 'other'; counts[kind]++;
    const row = document.createElement('li'); row.dataset.kind = kind; row.dataset.id = item.id;
    const meta = document.createElement('div'); meta.className = 'report-meta';
    const road = document.createElement('span'); road.className = 'road-name'; road.textContent = item.road;
    const tag = document.createElement('span'); tag.className = 'kind ' + kind; tag.textContent = kinds[kind].symbol + ' ' + kinds[kind].label;
    const severity = document.createElement('span'); severity.className = 'severity ' + item.severity; severity.textContent = item.severity === 'unknown' ? 'Severity not provided' : item.severity;
    meta.append(road, tag, severity);
    const heading = document.createElement('h3');
    const title = document.createElement('button'); title.type = 'button'; title.className = 'incident-link'; title.textContent = item.headline; title.setAttribute('aria-pressed', 'false');
    title.addEventListener('click', () => focusIncident(item.id)); heading.append(title);
    const bottom = document.createElement('div'); bottom.className = 'report-bottom';
    const time = document.createElement('time'); time.textContent = ageLabel(item.source_updated_at); if (item.source_updated_at) time.dateTime = item.source_updated_at;
    const focus = document.createElement('span'); focus.className = 'map-focus'; focus.textContent = mapView && Number.isFinite(item.latitude) && Number.isFinite(item.longitude) ? 'Locate on map' : 'Location unavailable';
    bottom.append(time, focus); row.append(meta, heading, bottom); byId('incidents').append(row); addPoint(item, kind);
  }
  byId('stat-total').textContent = total;
  byId('list-count').textContent = displayed.length;
  for (const kind of Object.keys(counts)) byId('stat-' + kind).textContent = counts[kind];
  const partial = total > items.length;
  byId('scope-label').textContent = (appliedQuery.get('road') || 'All roads') + (area ? ' · selected map area' : partial ? ' · type counts for this page' : ' · matching snapshot');
  byId('result-count').textContent = !displayed.length ? 'No incidents match these filters.' : area ? 'Showing ' + displayed.length + ' reports in the selected map area' :
    (offset ? 'Showing ' + (offset + 1) + '–' : 'Showing ') + (offset + items.length) + ' of ' + total + ' matching incidents';
  byId('empty-state').hidden = displayed.length > 0;
  byId('map-count').textContent = points.size + ' of ' + displayed.length + ' displayed reports located';
  byId('page-warning').hidden = !partial;
  byId('page-warning').textContent = 'Type counts and map show this page only. Use Previous/Next for all ' + total + ' matching reports.';
  byId('previous').disabled = !offset; byId('next').disabled = offset + limit >= total;
  byId('page-nav').hidden = total <= limit;
  byId('previous').onclick = () => refresh(Math.max(0, pageOffset - limit));
  byId('next').onclick = () => refresh(pageOffset + limit);
  if (openId && displayed.some(i => i.id === openId)) focusIncident(openId, false);
  else selectedId = undefined;
  if (fit && !flightRunning && !firstLoad) fitReports();
  firstLoad = false;
}
function updateSource(meta) {
  const demo = meta.mode === 'demo';
  byId('mode').textContent = demo ? 'DEMO · Synthetic incidents' : '511 SF Bay · Reported incidents';
  byId('provider-link').hidden = demo;
  document.querySelector('.source-status').classList.toggle('is-stale', meta.stale || meta.collection_outcome !== 'success');
  const time = new Date(meta.fetched_at).toLocaleString([], {month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', timeZoneName: 'short'});
  byId('freshness').textContent = demo ? 'Fixed sample data · Recorded ' + time :
    (meta.stale ? 'Data may be outdated' : 'Recent data') + ' · Collected ' + time + (meta.collection_outcome !== 'success' ? ' · Updates delayed' : '');
}
async function refresh(offset = 0, background = false) {
  if (background && pending) return;
  pending?.abort(); const controller = new AbortController(); pending = controller;
  const params = new URLSearchParams(appliedQuery); params.set('offset', offset); params.set('limit', '200');
  if (!background) byId('result-count').textContent = 'Loading incidents…';
  byId('refresh').disabled = true;
  try {
    const response = await fetch('/api/incidents?' + params, {signal: controller.signal, cache: 'no-store'});
    if (!response.ok) throw new Error('Request failed');
    const data = await response.json();
    if (controller !== pending) return;
    if (offset && !data.items.length) return refresh(0);
    updateSource(data.meta); byId('data-link').href = '/api/incidents?' + params;
    if (background && snapshot?.meta.snapshot_id === data.meta.snapshot_id) return;
    snapshot = data; pageOffset = offset; renderReports(!background && !area);
  } catch (error) {
    if (error.name === 'AbortError') return;
    if (snapshot && background) { byId('freshness').textContent = 'Refresh delayed · Showing the last loaded snapshot'; document.querySelector('.source-status').classList.add('is-stale'); return; }
    snapshot = undefined; byId('incidents').replaceChildren(); for (const p of points.values()) p.marker.remove(); points.clear();
    byId('result-count').textContent = 'Incidents unavailable. Please try again.';
    byId('mode').textContent = 'Data unavailable'; byId('freshness').textContent = 'The latest request did not succeed.';
    byId('provider-link').hidden = true; byId('map-count').textContent = 'No snapshot loaded';
    byId('page-nav').hidden = true; byId('empty-state').hidden = true; byId('page-warning').hidden = true;
    for (const id of ['total', ...Object.keys(kinds)]) byId('stat-' + id).textContent = '—';
    byId('list-count').textContent = '—';
  } finally { if (controller === pending) { pending = undefined; byId('refresh').disabled = false; } }
}
function applyFilters() {
  appliedQuery = new URLSearchParams();
  for (const [key, value] of new FormData(byId('filters'))) if (value.trim()) appliedQuery.set(key, value.trim());
  for (const button of document.querySelectorAll('[data-road]')) button.setAttribute('aria-pressed', String(button.dataset.road === (appliedQuery.get('road') || '')));
  area = undefined; byId('area-filter').setAttribute('aria-pressed', 'false'); byId('area-filter').textContent = 'Search this map area'; refresh();
}
byId('filters-toggle').addEventListener('click', () => { const open = byId('filters').hidden; byId('filters').hidden = !open; byId('filters-toggle').setAttribute('aria-expanded', String(open)); if (open) byId('filters').elements.road.focus(); });
byId('filters').addEventListener('submit', e => {e.preventDefault(); applyFilters();});
byId('clear-filters').addEventListener('click', () => {byId('filters').reset(); applyFilters();});
for (const button of document.querySelectorAll('[data-road]')) button.addEventListener('click', () => {byId('filters').elements.road.value = button.dataset.road; applyFilters();});
for (const name of ['aerial', 'streets']) byId(name).addEventListener('click', () => {if (flightRunning) finishFlight(); setBase(name);});
byId('refresh').addEventListener('click', () => refresh(pageOffset, Boolean(snapshot)));
byId('fit-map').addEventListener('click', fitReports); byId('globe').addEventListener('click', earthFlight); byId('skip-flight').addEventListener('click', finishFlight);
byId('area-filter').addEventListener('click', () => {
  if (!mapView) return;
  if (flightRunning) finishFlight();
  const bounds = mapView.map.getBounds();
  area = area ? undefined : {west: Math.max(-180, bounds.getWest()), east: Math.min(180, bounds.getEast()), north: Math.min(90, bounds.getNorth()), south: Math.max(-90, bounds.getSouth())};
  if (area && area.west < area.east && area.south < area.north) appliedQuery.set('bbox', [area.west, area.south, area.east, area.north].join(','));
  else { area = undefined; appliedQuery.delete('bbox'); }
  byId('area-filter').setAttribute('aria-pressed', String(Boolean(area))); byId('area-filter').textContent = area ? 'Clear map area ×' : 'Search this map area'; refresh();
});
initializeMap(); refresh();
window.setInterval(() => {if (!document.hidden) refresh(pageOffset, true);}, 120000);
