'use strict';
let map, markers, pending;
const $ = id => document.getElementById(id);
if (window.L) {
  map = L.map('map').setView([37.7, -122.15], 9);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 18, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(map);
  markers = L.layerGroup().addTo(map);
  $('map-note').textContent = 'Map tiles: OpenStreetMap. Incident list remains available if tiles cannot load.';
} else {
  $('map').hidden = true;
  document.querySelector('.workspace').classList.add('list-only');
  $('map-note').textContent = 'Map unavailable. You can still browse and filter the incident list.';
}
async function refresh(event) {
  event?.preventDefault();
  pending?.abort();
  const controller = new AbortController(); pending = controller;
  const button = $('filters').querySelector('button'); button.disabled = true;
  const params = new URLSearchParams();
  for (const [key, value] of new FormData($('filters'))) if (value.trim()) params.set(key, value.trim());
  $('result-count').textContent = 'Loading incidents…';
  $('incidents').replaceChildren(); markers?.clearLayers();
  try {
    const response = await fetch('/api/incidents?' + params, {signal: controller.signal});
    if (!response.ok) throw new Error('Request failed');
    const data = await response.json();
    $('mode').textContent = data.meta.mode === 'demo' ? 'DEMO — synthetic incidents, not live 511 data' : data.meta.source;
    $('provider-link').hidden = data.meta.mode !== 'live';
    const recorded = new Date(data.meta.fetched_at).toLocaleString();
    $('freshness').textContent = data.meta.mode === 'demo'
      ? `Fixed sample data · Snapshot recorded ${recorded}`
      : `${data.meta.stale ? 'Data may be outdated' : 'Recent data'} · Last collected ${recorded}${data.meta.collection_outcome !== 'success' ? ' · Updates delayed' : ''}`;
    $('result-count').textContent = data.total ? `Showing ${data.items.length} of ${data.total} matching incidents` : 'No incidents match these filters.';
    for (const incident of data.items) {
      const row = document.createElement('li');
      const tag = document.createElement('span'); tag.className = 'tag';
      tag.textContent = `${incident.road} · ${incident.type} · ${incident.severity}`;
      const title = document.createElement('h2'); title.textContent = incident.headline;
      row.append(tag, title); $('incidents').append(row);
      if (markers && incident.latitude !== null && incident.longitude !== null) {
        const popup = document.createElement('span'); popup.textContent = incident.headline;
        L.marker([incident.latitude, incident.longitude]).bindPopup(popup).addTo(markers);
      }
    }
  } catch (error) {
    if (error.name !== 'AbortError') {
      $('result-count').textContent = 'Incidents unavailable. Please try again.';
      $('mode').textContent = 'Data unavailable'; $('freshness').textContent = 'The latest request did not succeed.';
      $('provider-link').hidden = true;
    }
  } finally { if (pending === controller) button.disabled = false; }
}
$('filters').addEventListener('submit', refresh);
refresh();
