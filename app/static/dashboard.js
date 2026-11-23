'use strict';

const byId = id => document.getElementById(id);
let map;
let markers;
let pending;
let appliedQuery = new URLSearchParams();
let pageOffset = 0;
let renderedSnapshot;
const mapSymbols = {collision: '×', closure: '−', construction: '▲', other: '•'};

function initializeMap() {
  if (!window.L) {
    byId('map-panel').hidden = true;
    document.querySelector('.workspace').classList.add('list-only');
    byId('map-note').textContent = 'Map unavailable. You can still browse and filter the incident list.';
    return;
  }
  map = L.map('map', {scrollWheelZoom: false}).setView([37.72, -122.2], 9);
  const aerial = L.tileLayer('https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}', {
    maxNativeZoom: 16, maxZoom: 18,
    attribution: 'Imagery: USDA, <a href="https://www.usgs.gov/programs/national-geospatial-program/national-map">USGS The National Map</a>'
  });
  const streets = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 18, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  });
  const layers = {aerial, streets};
  for (const [name, layer] of Object.entries(layers)) {
    layer.on('tileerror', () => {
      if (map.hasLayer(layer)) byId('map-note').textContent = 'Some map tiles are unavailable. Try the other map view.';
    });
    byId(name).addEventListener('click', () => {
      for (const [id, choice] of Object.entries(layers)) {
        byId(id).setAttribute('aria-pressed', String(id === name));
        if (id !== name && map.hasLayer(choice)) map.removeLayer(choice);
      }
      byId('map-note').textContent = '';
      layer.addTo(map);
    });
  }
  aerial.addTo(map);
  markers = L.featureGroup().addTo(map);
}

function renderIncident(incident) {
  const row = document.createElement('li');
  const kind = Object.hasOwn(mapSymbols, incident.type) ? incident.type : 'other';
  row.dataset.kind = kind;
  const tag = document.createElement('span');
  tag.className = 'tag';
  tag.textContent = [incident.road, incident.type, incident.severity].join(' · ');
  const title = document.createElement('h2');
  row.append(tag, title);
  byId('incidents').append(row);
  if (!map || !Number.isFinite(incident.latitude) || !Number.isFinite(incident.longitude)) {
    title.textContent = incident.headline;
    return;
  }
  const icon = L.divIcon({className: 'incident-marker ' + kind, html: mapSymbols[kind], iconSize: [28, 28]});
  const point = L.marker([incident.latitude, incident.longitude], {icon, title: incident.headline, alt: incident.headline});
  const popup = document.createElement('span');
  popup.textContent = incident.road + ' · ' + incident.headline;
  point.bindPopup(popup).addTo(markers);
  const focus = document.createElement('button');
  focus.className = 'incident-link';
  focus.textContent = incident.headline;
  focus.addEventListener('click', () => {
    byId('map-panel').scrollIntoView({block: 'nearest'});
    map.setView(point.getLatLng(), Math.max(11, map.getZoom()));
    point.openPopup();
  });
  title.append(focus);
}

async function refresh(offset = 0, background = false) {
  if (background && pending) return;
  pending?.abort();
  const controller = new AbortController();
  pending = controller;
  const params = new URLSearchParams(appliedQuery);
  params.set('offset', offset);
  const url = '/api/incidents?' + params;
  if (!background) {
    byId('page-nav').hidden = true;
    byId('result-count').textContent = 'Loading incidents…';
    byId('incidents').replaceChildren();
    markers?.clearLayers();
    renderedSnapshot = undefined;
  }
  try {
    const response = await fetch(url, {signal: controller.signal});
    if (!response.ok) throw new Error('Request failed');
    const data = await response.json();
    if (controller !== pending) return;
    if (offset > 0 && !data.items.length) return refresh(0);
    pageOffset = offset;
    byId('data-link').href = url;
    const demo = data.meta.mode === 'demo';
    byId('mode').textContent = demo ? 'DEMO · Synthetic incidents' : data.meta.source;
    byId('provider-link').hidden = demo;
    const recorded = new Date(data.meta.fetched_at).toLocaleString();
    byId('freshness').textContent = demo ? 'Fixed sample data · Snapshot recorded ' + recorded :
      (data.meta.stale ? 'Data may be outdated' : 'Recent data') + ' · Last collected ' + recorded +
      (data.meta.collection_outcome !== 'success' ? ' · Updates delayed' : '');
    if (background && renderedSnapshot === data.meta.snapshot_id) return;
    renderedSnapshot = data.meta.snapshot_id;
    byId('incidents').replaceChildren();
    markers?.clearLayers();
    byId('result-count').textContent = data.total ? (offset ? 'Showing ' + (offset + 1) + '–' : 'Showing ') +
      (offset + data.items.length) + ' of ' + data.total + ' matching incidents' : 'No incidents match these filters.';
    data.items.forEach(renderIncident);
    const bounds = markers?.getBounds();
    if (!background && bounds?.isValid()) map.fitBounds(bounds, {padding: [30, 30], maxZoom: 12});
    byId('previous').disabled = !offset;
    byId('next').disabled = offset + data.limit >= data.total;
    byId('page-nav').hidden = data.total <= data.limit;
    byId('previous').onclick = () => refresh(Math.max(0, pageOffset - data.limit));
    byId('next').onclick = () => refresh(pageOffset + data.limit);
  } catch (error) {
    if (error.name === 'AbortError') return;
    if (background && renderedSnapshot) {
      byId('freshness').textContent = 'Refresh delayed · Showing the last loaded snapshot';
      return;
    }
    byId('result-count').textContent = 'Incidents unavailable. Please try again.';
    byId('mode').textContent = 'Data unavailable';
    byId('freshness').textContent = 'The latest request did not succeed.';
    byId('provider-link').hidden = true;
  } finally {
    if (controller === pending) pending = undefined;
  }
}

byId('filters').addEventListener('submit', event => {
  event.preventDefault();
  appliedQuery = new URLSearchParams();
  for (const [key, value] of new FormData(event.currentTarget)) {
    if (value.trim()) appliedQuery.set(key, value.trim());
  }
  refresh();
});
initializeMap();
refresh();

window.setInterval(() => {
  if (!document.hidden) refresh(pageOffset, true);
}, 120000);
