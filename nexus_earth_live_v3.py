#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🌍 NEXUS EARTH LIVE — v3.0.0 « SANS YOUTUBE »
Auteur : Aissa Mohammedi (DGK)

Description :
• TERRE 3D temps réel (Cesium, sans clé Ion) :
   - SAT LIVE GOES Est/Ouest (NOAA, image ~10 min, toujours la dernière)
   - SAT JOUR global NOAA-20 VIIRS (aujourd'hui, avec voyage dans le temps)
   - Lumières de nuit, satellite HD haute résolution (Esri), plan OSM
   - Radar de pluie LIVE (RainViewer), frontières + étiquettes, ombre jour/nuit solaire
• VIDÉO LIVE SANS YOUTUBE : NASA TV en direct (HLS public + repli officiel, hls.js) + accès NASA+
• Soleil temps réel (SDO/NASA), aurores boréales/australes (NOAA SWPC)
• Météo instantanée au clic (Open-Meteo) + carte météo interactive Windy intégrée
• Suivi ISS temps réel (wheretheiss.at) + trace orbitale, vol vers l'ISS
• Mesure de distance, recherche de lieux (Nominatim), coordonnées, niveaux de zoom
• MODE SYSTÈME SOLAIRE 3D (three.js) : Soleil, 8 planètes + Lune, textures réelles,
  orbites animées, fiches détaillées — « meilleure vision » des autres planètes
• 100 % Python standard (aucun paquet à installer) — python3 nexus_earth_live_v3.py
"""

import os
import sys
import json
import socket
import threading
import subprocess
import http.server
import socketserver
import webbrowser
import platform
from datetime import datetime

# ═══════════════════════════════════════════════════════════════════════════
# CONFIG
# ═══════════════════════════════════════════════════════════════════════════
VERSION = "3.0.0"
AUTEUR = "Aissa Mohammedi (DGK)"
PORT_BASE = 8080
HOST = "127.0.0.1"


# ═══════════════════════════════════════════════════════════════════════════
# FLUX LIVE PUBLIQUES (tous vérifiés, AUCUN YouTube)
# ═══════════════════════════════════════════════════════════════════════════
STREAMS = {
    # ── ESPACE : vidéo live HLS (officiel NASA, sans YouTube) ──
    "nasa_public": {
        "nom": "NASA TV — Canal public (LIVE)",
        "type": "hls",
        "url": "https://stream.nasatv.com.mk/hls/nasatv_live.m3u8",
        "fallback": "https://ntv1.akamaized.net/hls/live/2014075/NASA-NTV1-HLS/master.m3u8",
        "cat": "ESPACE",
        "desc": "Chaîne NASA officielle en direct : lancements, ISS, missions (HLS public, sans YouTube).",
    },
    "nasa_plus": {
        "nom": "NASA+ — chaîne officielle (site NASA)",
        "type": "link",
        "url": "https://plus.nasa.gov/nasa-live/",
        "cat": "ESPACE",
        "desc": "Vues ISS en direct et événements officiels sur NASA+ — hors YouTube, s'ouvre dans un onglet.",
    },

    # ── SOLEIL : images temps réel SDO/NASA ──
    "sun_193": {
        "nom": "Soleil — couronne (SDO AIA 193)",
        "type": "image",
        "url": "https://sdo.gsfc.nasa.gov/assets/img/latest/latest_512_0193.jpg",
        "cat": "SOLEIL",
        "desc": "Couronne solaire en ultraviolet, mise à jour en continu (NASA SDO)",
    },
    "sun_hmi": {
        "nom": "Soleil — champ magnétique (SDO HMI)",
        "type": "image",
        "url": "https://sdo.gsfc.nasa.gov/assets/img/latest/latest_512_HMIIF.jpg",
        "cat": "SOLEIL",
        "desc": "Carte du champ magnétique solaire (NASA SDO)",
    },

    # ── AURORES : NOAA SWPC ──
    "aurora_n": {
        "nom": "Aurores boréales — prévision Nord",
        "type": "image",
        "url": "https://services.swpc.noaa.gov/images/animations/ovation/north/latest.jpg",
        "cat": "AURORES",
        "desc": "Probabilité d'aurores en temps réel — hémisphère Nord (NOAA SWPC OVATION)",
    },
    "aurora_s": {
        "nom": "Aurores australes — prévision Sud",
        "type": "image",
        "url": "https://services.swpc.noaa.gov/images/animations/ovation/south/latest.jpg",
        "cat": "AURORES",
        "desc": "Probabilité d'aurores en temps réel — hémisphère Sud (NOAA SWPC OVATION)",
    },

    # ── MÉTÉO SATELLITE : images live ──
    "goes19_fd": {
        "nom": "GOES-19 (Est) — disque complet GEOCOLOR",
        "type": "image",
        "url": "https://cdn.star.nesdis.noaa.gov/GOES19/ABI/FD/GEOCOLOR/1808x1808.jpg",
        "cat": "MÉTÉO SATELLITE",
        "desc": "Amériques + Atlantique en couleur naturelle, rafraîchie ~10 min (NOAA)",
    },
    "goes18_fd": {
        "nom": "GOES-18 (Ouest) — disque complet GEOCOLOR",
        "type": "image",
        "url": "https://cdn.star.nesdis.noaa.gov/GOES18/ABI/FD/GEOCOLOR/1808x1808.jpg",
        "cat": "MÉTÉO SATELLITE",
        "desc": "Pacifique + Asie de l'Ouest en couleur naturelle, rafraîchie ~10 min (NOAA)",
    },
    "meteo_europe": {
        "nom": "Satellite — Europe",
        "type": "image",
        "url": "https://www.meteo60.fr/satellites/satellite-europe.jpg",
        "cat": "MÉTÉO SATELLITE",
        "desc": "Image satellite Europe (meteo60.fr)",
    },
    "meteo_france": {
        "nom": "Satellite — France",
        "type": "image",
        "url": "https://www.meteo60.fr/satellites/satellite-france.jpg",
        "cat": "MÉTÉO SATELLITE",
        "desc": "Image satellite France (meteo60.fr)",
    },

    # ── MÉTÉO INTERACTIVE : carte Windy intégrée (sans clé API) ──
    "windy_embed": {
        "nom": "Carte météo interactive (Windy)",
        "type": "windy",
        "url": "https://embed.windy.com/embed2.html",
        "cat": "MÉTÉO INTERACTIVE",
        "desc": "Vent, pluie, température, nuages — centré sur la vue actuelle",
    },
}


# ═══════════════════════════════════════════════════════════════════════════
# HTML — INTERFACE COMPLÈTE
# ═══════════════════════════════════════════════════════════════════════════
HTML = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="referrer" content="no-referrer">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>NEXUS EARTH LIVE — Terre temps réel + Système Solaire</title>
<script src="https://cesium.com/downloads/cesiumjs/releases/1.120/Build/Cesium/Cesium.js"></script>
<link href="https://cesium.com/downloads/cesiumjs/releases/1.120/Build/Cesium/Widgets/widgets.css" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/three@0.149.0/build/three.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/hls.js@1/dist/hls.min.js"></script>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
html, body { width: 100%; height: 100%; overflow: hidden; background: #000;
  font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, 'Courier New', monospace; }
#cesiumContainer { width: 100%; height: 100%; }
.mode-solar #cesiumContainer { display: none; }
#planetCanvasWrap { position: fixed; inset: 0; display: none; z-index: 5; background: #000005; }
.mode-solar #planetCanvasWrap { display: block; }
#planetCanvas { width: 100%; height: 100%; display: block; cursor: grab; }
#planetCanvas:active { cursor: grabbing; }
.earth-only { display: revert; }
.mode-solar .earth-only { display: none !important; }
.solar-only { display: none !important; }
.mode-solar .solar-only { display: revert !important; }

/* ═══ LOADING ═══ */
.loading { position: fixed; inset: 0; background: radial-gradient(ellipse at center, #0a0a18 0%, #000 100%);
  display: flex; align-items: center; justify-content: center; flex-direction: column;
  color: #00d4ff; z-index: 99999; transition: opacity 1s; }
.loading.hidden { opacity: 0; pointer-events: none; }
.loading-orb { width: 70px; height: 70px; border-radius: 50%;
  border: 2px solid #00d4ff; border-top-color: #ff2d55;
  animation: spin 1s linear infinite; margin-bottom: 22px;
  box-shadow: 0 0 40px rgba(0, 212, 255, 0.6); }
@keyframes spin { to { transform: rotate(360deg); } }
.loading-title { font-size: 22px; letter-spacing: 6px; font-weight: 700; margin-bottom: 10px;
  color: #fff; text-shadow: 0 0 20px rgba(0,212,255,.8); }
.loading-sub { font-size: 11px; letter-spacing: 2px; color: #7ee0ff; margin-bottom: 24px; }
.loading-skip { background: transparent; border: 1px solid rgba(0,212,255,.5); color: #00d4ff;
  padding: 8px 18px; border-radius: 8px; cursor: pointer; font-size: 11px; letter-spacing: 2px; }
.loading-skip:hover { background: rgba(0,212,255,.12); }

/* ═══ TOPBAR ═══ */
#topbar { position: fixed; top: 14px; left: 50%; transform: translateX(-50%);
  z-index: 1000; display: flex; gap: 8px; flex-wrap: wrap; justify-content: center;
  background: rgba(5, 8, 20, 0.88); padding: 10px 14px; border-radius: 14px;
  border: 1px solid rgba(0, 212, 255, 0.45);
  box-shadow: 0 0 30px rgba(0, 212, 255, 0.28), inset 0 0 20px rgba(0,212,255,.05);
  backdrop-filter: blur(20px); max-width: 96vw; align-items: center; }
#topbar .logo { color: #fff; font-weight: 800; font-size: 13px; letter-spacing: 2px;
  padding-right: 10px; border-right: 1px solid rgba(0,212,255,.25); white-space: nowrap; }
#topbar .logo span { color: #ff2d55; }
#search-input { background: rgba(255,255,255,0.08);
  border: 1px solid rgba(0, 212, 255, 0.5);
  color: #fff; padding: 10px 16px; border-radius: 8px;
  font-size: 13px; width: 250px; outline: none; font-family: inherit; }
#search-input:focus { border-color: #00d4ff; box-shadow: 0 0 20px rgba(0,212,255,0.6); }
#search-input::placeholder { color: #7a8aa0; }
.btn { background: linear-gradient(135deg, #00d4ff, #0870d0);
  border: none; color: #001; padding: 10px 14px; border-radius: 8px;
  font-size: 12px; font-weight: 700; cursor: pointer;
  font-family: inherit; transition: all 0.2s; white-space: nowrap; }
.btn:hover { transform: scale(1.06); box-shadow: 0 0 25px rgba(0,212,255,0.8); }
.btn.space { background: linear-gradient(135deg, #9d4edd, #ff2d55); color: #fff; }
.btn.live { background: linear-gradient(135deg, #ff0000, #ff2d55); color: #fff;
  animation: pulse 1.8s infinite; }
@keyframes pulse { 0%, 100% { box-shadow: 0 0 8px rgba(255,0,0,0.5); }
  50% { box-shadow: 0 0 28px rgba(255,0,0,0.9); } }
.btn.ghost { background: rgba(255,255,255,.08); color: #bfe6ff;
  border: 1px solid rgba(0,212,255,.35); }
.btn.ghost:hover { background: rgba(0,212,255,.18); }
.btn.active { outline: 2px solid #ff2d55; }

/* ═══ COUCHES ═══ */
#layers-panel { position: fixed; top: 84px; left: 14px; width: 268px;
  max-height: calc(100vh - 180px); overflow-y: auto;
  background: rgba(5, 8, 20, 0.92); border-radius: 14px;
  border: 1px solid rgba(0, 212, 255, 0.3);
  backdrop-filter: blur(15px); z-index: 1400; display: none; padding: 10px; }
#layers-panel.on { display: block; }
#layers-panel h3 { color: #00d4ff; font-size: 11px; padding: 8px 8px 6px;
  text-transform: uppercase; letter-spacing: 1.8px;
  border-bottom: 1px solid rgba(0, 212, 255, 0.2); margin-bottom: 8px; }
.layer-group { color: #9d4edd; font-size: 9px; letter-spacing: 1.6px; padding: 8px 8px 4px; }
.layer-row { display: flex; align-items: center; gap: 8px; padding: 6px 8px;
  border-radius: 7px; cursor: pointer; color: #cdd8ea; font-size: 12px; }
.layer-row:hover { background: rgba(0, 212, 255, 0.12); }
.layer-row input { accent-color: #00d4ff; }
.layer-row .sub { color: #6a7a92; font-size: 10px; margin-left: auto; white-space: nowrap; }
#day-slider-row { display: none; padding: 6px 8px 2px; color: #bfe6ff; font-size: 11px; }
#day-slider-row.on { display: block; }
#day-slider { width: 100%; accent-color: #ff2d55; }
.opacity-row { display: flex; align-items: center; gap: 8px; padding: 4px 8px; font-size: 10px; color: #8aa; }
.opacity-row input { flex: 1; accent-color: #00d4ff; }

/* ═══ LISTE DES FLUX ═══ */
#streams-list { position: fixed; top: 84px; left: 14px; width: 280px;
  max-height: calc(100vh - 180px); overflow-y: auto;
  background: rgba(5, 8, 20, 0.92); border-radius: 14px;
  border: 1px solid rgba(255, 0, 0, 0.35);
  backdrop-filter: blur(15px); z-index: 1500; display: none; padding: 8px; }
#streams-list.on { display: block; }
#streams-list h3 { color: #ff2d55; font-size: 11px; padding: 8px 10px 6px;
  text-transform: uppercase; letter-spacing: 1.8px;
  border-bottom: 1px solid rgba(255, 0, 0, 0.2); margin-bottom: 6px; }
.stream-item { padding: 8px 10px; border-radius: 7px; cursor: pointer;
  color: #cdd8ea; font-size: 11.5px; transition: all 0.15s;
  display: flex; align-items: center; gap: 8px; line-height: 1.35; }
.stream-item:hover { background: rgba(0, 212, 255, 0.15); color: #fff; }
.stream-item .icon { font-size: 13px; }
.stream-cat { color: #9d4edd; font-size: 9px; padding: 8px 10px 4px; letter-spacing: 1.6px; }

/* ═══ PANNEAU VIDÉO FLOTTANT ═══ */
#video-panel { position: fixed; top: 84px; right: 14px;
  width: 390px; max-width: 94vw; z-index: 2000;
  background: rgba(5, 8, 20, 0.95); border-radius: 14px;
  border: 1px solid rgba(255, 0, 0, 0.6);
  box-shadow: 0 0 40px rgba(255, 0, 0, 0.35);
  backdrop-filter: blur(20px); overflow: hidden; display: none; transition: all .25s; }
#video-panel.on { display: block; }
#video-panel.minimized { width: 230px; }
#video-panel.minimized .video-body, #video-panel.minimized .video-info { display: none; }
.video-header { padding: 10px 14px; background: rgba(255, 0, 0, 0.18);
  border-bottom: 1px solid rgba(255, 0, 0, 0.4);
  display: flex; align-items: center; gap: 8px; cursor: move; user-select: none; }
.video-header .live-dot { width: 8px; height: 8px; border-radius: 50%; background: #ff0000;
  animation: blink 1s infinite; flex-shrink: 0; }
@keyframes blink { 50% { opacity: 0.25; } }
.video-header .title { flex: 1; color: #fff; font-size: 12px; font-weight: 700;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.video-header .controls { display: flex; gap: 4px; }
.video-header .controls button { background: rgba(255,255,255,0.15); border: none;
  color: #fff; width: 22px; height: 22px; border-radius: 50%;
  cursor: pointer; font-size: 12px; line-height: 1;
  display: flex; align-items: center; justify-content: center; }
.video-header .controls button:hover { background: rgba(255,255,255,0.3); }
.video-body { width: 100%; aspect-ratio: 16/9; background: #000; position: relative; overflow: hidden; }
.video-body iframe, .video-body img, .video-body video {
  width: 100%; height: 100%; border: none; display: block; object-fit: cover; }
.video-body .windy-select-row { position: absolute; top: 6px; left: 6px; z-index: 5; }
.video-body .windy-select-row select { background: rgba(5,8,20,.85); color: #bfe6ff;
  border: 1px solid rgba(0,212,255,.4); border-radius: 6px; padding: 4px 8px; font-size: 11px; }
.video-info { padding: 8px 14px; color: #8fa2bb; font-size: 10px;
  border-top: 1px solid rgba(255, 255, 255, 0.1); }
.video-error { color: #ff8fa0; font-size: 12px; padding: 24px; text-align: center; line-height: 1.8; }
.video-error a { color: #00d4ff; }

/* ═══ PANNEAUX INFOS ═══ */
#coords-panel { position: fixed; bottom: 64px; left: 14px;
  background: rgba(5, 8, 20, 0.9); padding: 10px 14px; border-radius: 10px;
  border: 1px solid rgba(0, 212, 255, 0.4);
  color: #00d4ff; font-size: 11px; z-index: 1000;
  backdrop-filter: blur(15px); line-height: 1.7; min-width: 190px; }
#coords-panel .label { color: #5f6f88; }
#iss-fly { cursor: pointer; color: #9d4edd; }
#iss-fly:hover { text-decoration: underline; }
#zoom-level { position: fixed; top: 84px; right: 14px;
  background: rgba(5, 8, 20, 0.9); padding: 10px 14px; border-radius: 8px;
  border: 1px solid rgba(157, 78, 221, 0.4);
  color: #c9a0ff; font-size: 11px; z-index: 1000;
  backdrop-filter: blur(15px); letter-spacing: 1.4px; }
#hint { position: fixed; bottom: 64px; right: 14px;
  background: rgba(5, 8, 20, 0.9); padding: 10px 14px; border-radius: 8px;
  border: 1px solid rgba(255, 45, 85, 0.4);
  color: #ff8fa0; font-size: 10px; z-index: 1000;
  backdrop-filter: blur(15px); line-height: 1.7; }
#weather-card { position: fixed; bottom: 64px; right: 14px; width: 250px;
  background: rgba(5, 8, 20, 0.94); border: 1px solid rgba(0, 212, 255, 0.5);
  border-radius: 12px; padding: 12px 14px; color: #dbe7f5; font-size: 12px;
  z-index: 1800; backdrop-filter: blur(15px); display: none; line-height: 1.65; }
#weather-card.on { display: block; }
#weather-card .w-title { color: #00d4ff; font-size: 10px; letter-spacing: 1.5px;
  margin-bottom: 6px; display: flex; justify-content: space-between; align-items: center; }
#weather-card .w-close { cursor: pointer; color: #ff8fa0; font-size: 13px; }
#weather-card .w-temp { font-size: 24px; font-weight: 800; color: #fff; }
#weather-card .w-btn { margin-top: 8px; width: 100%; }

/* ═══ MODE SWITCH ═══ */
#mode-switch { position: fixed; bottom: 14px; left: 50%; transform: translateX(-50%);
  z-index: 1600; display: flex; gap: 6px; background: rgba(5, 8, 20, 0.9);
  padding: 6px; border-radius: 999px; border: 1px solid rgba(0, 212, 255, 0.4);
  backdrop-filter: blur(15px); }
#mode-switch button { border: none; background: transparent; color: #8fa2bb;
  font-family: inherit; font-size: 12px; font-weight: 700; padding: 9px 18px;
  border-radius: 999px; cursor: pointer; letter-spacing: 1px; transition: all .2s; }
#mode-switch button.active { background: linear-gradient(135deg, #00d4ff, #9d4edd); color: #001; }
#credits { position: fixed; bottom: 18px; left: 230px; color: #4a5870; font-size: 9px;
  z-index: 900; max-width: 40vw; }

/* ═══ SYSTÈME SOLAIRE ═══ */
#planets-list { position: fixed; top: 84px; left: 14px; width: 250px;
  max-height: calc(100vh - 200px); overflow-y: auto;
  background: rgba(5, 8, 20, 0.92); border-radius: 14px;
  border: 1px solid rgba(157, 78, 221, 0.45);
  backdrop-filter: blur(15px); z-index: 1400; padding: 10px; }
#planets-list h3 { color: #c9a0ff; font-size: 11px; padding: 8px 8px 6px;
  text-transform: uppercase; letter-spacing: 1.8px;
  border-bottom: 1px solid rgba(157, 78, 221, 0.25); margin-bottom: 8px; }
.planet-btn { display: flex; align-items: center; gap: 10px; width: 100%;
  background: transparent; border: 1px solid transparent; color: #cdd8ea;
  font-family: inherit; font-size: 12.5px; padding: 8px 10px; border-radius: 8px;
  cursor: pointer; text-align: left; }
.planet-btn:hover { background: rgba(157, 78, 221, 0.18); }
.planet-btn.active { border-color: #9d4edd; background: rgba(157, 78, 221, 0.22); color: #fff; }
.planet-btn .pdot { width: 13px; height: 13px; border-radius: 50%; flex-shrink: 0;
  box-shadow: 0 0 8px rgba(255,255,255,.35); }
#solar-ctrl { padding: 10px 8px 4px; color: #8fa2bb; font-size: 11px; }
#solar-ctrl label { display: flex; gap: 8px; align-items: center; margin: 6px 0; }
#solar-ctrl input[type=range] { width: 100%; accent-color: #9d4edd; }
#solar-speed-label { color: #c9a0ff; font-weight: 700; }
#solar-note { color: #4a5870; font-size: 9px; padding: 6px 8px; line-height: 1.5; }
#planet-info { position: fixed; bottom: 70px; left: 50%; transform: translateX(-50%);
  width: 430px; max-width: 94vw; max-height: 46vh; overflow-y: auto;
  background: rgba(5, 8, 20, 0.95); border: 1px solid rgba(157, 78, 221, 0.55);
  border-radius: 14px; padding: 14px 18px; color: #dbe7f5; font-size: 12px;
  z-index: 1900; backdrop-filter: blur(15px); display: none; line-height: 1.6; }
#planet-info.on { display: block; }
#planet-info h2 { color: #fff; font-size: 16px; margin-bottom: 2px; letter-spacing: 1px; }
#planet-info .p-type { color: #c9a0ff; font-size: 10px; letter-spacing: 1.5px;
  text-transform: uppercase; margin-bottom: 8px; }
#planet-info .p-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 14px; margin: 8px 0; }
#planet-info .p-grid div b { color: #00d4ff; font-weight: 600; }
#planet-info .p-desc { color: #a9b8cd; margin-top: 6px; }
#planet-info .p-close { position: absolute; top: 10px; right: 14px; cursor: pointer; color: #ff8fa0; }
#planet-info .p-btn { margin-top: 8px; width: 100%; }

/* ═══ TOASTS ═══ */
#toasts { position: fixed; top: 84px; left: 50%; transform: translateX(-50%);
  z-index: 3000; display: flex; flex-direction: column; gap: 8px; align-items: center; }
.toast { background: rgba(5, 8, 20, 0.95); color: #dbe7f5; font-size: 12px;
  border: 1px solid rgba(0, 212, 255, 0.5); border-radius: 10px;
  padding: 10px 16px; backdrop-filter: blur(15px);
  box-shadow: 0 4px 24px rgba(0,0,0,.5); animation: toastIn .3s ease;
  display: flex; gap: 12px; align-items: center; max-width: 90vw; }
.toast button { background: linear-gradient(135deg,#00d4ff,#0870d0); border: none;
  color: #001; font-weight: 700; padding: 6px 12px; border-radius: 7px;
  cursor: pointer; font-family: inherit; font-size: 11px; }
@keyframes toastIn { from { opacity: 0; transform: translateY(-8px); }
  to { opacity: 1; transform: none; } }

/* ═══ CREDITS CESIUM ═══ */
.cesium-widget-credits { font-size: 9px !important; }

/* ═══ MOBILE ═══ */
@media (max-width: 760px) {
  #search-input { width: 150px; font-size: 11px; padding: 8px 10px; }
  .btn { padding: 8px 10px; font-size: 10px; }
  #topbar .logo { display: none; }
  #video-panel { width: 94vw; top: auto; bottom: 70px; right: 3vw; }
  #streams-list, #layers-panel, #planets-list { width: 94vw; top: auto; bottom: 70px; max-height: 50vh; }
  #coords-panel, #hint, #zoom-level { font-size: 9px; padding: 7px; }
  #hint { display: none; }
  #credits { display: none; }
  #weather-card { width: 60vw; }
  #planet-info { bottom: 64px; }
}
</style>
</head>
<body class="mode-earth">

<div class="loading" id="loading">
  <div class="loading-orb"></div>
  <div class="loading-title">NEXUS EARTH LIVE</div>
  <div class="loading-sub">TERRE TEMPS RÉEL + SYSTÈME SOLAIRE — SANS YOUTUBE</div>
  <button class="loading-skip" onclick="skipIntro()">PASSER L'INTRO →</button>
</div>

<div id="cesiumContainer"></div>
<div id="planetCanvasWrap"><canvas id="planetCanvas"></canvas></div>

<!-- Barre supérieure -->
<div id="topbar">
  <div class="logo">NEXUS <span>EARTH</span> LIVE</div>
  <input type="text" id="search-input" class="earth-only" placeholder="Ville, lieu, ou lat,lng..." />
  <button class="btn earth-only" onclick="searchPlace()">ZOOMER</button>
  <button class="btn space earth-only" onclick="flyToSpace()">ESPACE</button>
  <button class="btn live" onclick="toggleStreamsList()">LIVE</button>
  <button class="btn ghost earth-only" onclick="toggleLayers()">COUCHES</button>
  <button class="btn ghost earth-only" id="measure-btn" onclick="toggleMeasure()">MESURE</button>
  <button class="btn ghost earth-only" id="iss-fly" onclick="flyISS()">ISS</button>
</div>

<!-- Couches (mode Terre) -->
<div id="layers-panel" class="earth-only">
  <h3>Couches d'imagerie</h3>
  <div class="layer-group">FOND (choisir un)</div>
  <label class="layer-row"><input type="radio" name="base" value="viirs" checked>
    SAT JOUR — aujourd'hui <span class="sub">NOAA-20</span></label>
  <label class="layer-row"><input type="radio" name="base" value="goes_e">
    SAT LIVE Est <span class="sub">GOES ~10 min</span></label>
  <label class="layer-row"><input type="radio" name="base" value="goes_w">
    SAT LIVE Ouest <span class="sub">GOES ~10 min</span></label>
  <label class="layer-row"><input type="radio" name="base" value="esri">
    SAT HD zoom max <span class="sub">Esri</span></label>
  <label class="layer-row"><input type="radio" name="base" value="osm">
    Plan des rues <span class="sub">OSM</span></label>
  <label class="layer-row"><input type="radio" name="base" value="nuit">
    Lumières de nuit <span class="sub">VIIRS</span></label>
  <div id="day-slider-row">
    <span id="day-slider-label">Date des images : Hier</span>
    <input type="range" id="day-slider" min="0" max="90" value="1">
  </div>
  <div class="layer-group">SUPERPOSITIONS</div>
  <label class="layer-row"><input type="checkbox" id="ov-radar"> Radar de pluie LIVE <span class="sub">RainViewer</span></label>
  <div class="opacity-row">Opacité radar <input type="range" id="radar-alpha" min="20" max="90" value="55"></div>
  <label class="layer-row"><input type="checkbox" id="ov-labels" checked> Étiquettes + frontières <span class="sub">GIBS</span></label>
  <label class="layer-row"><input type="checkbox" id="ov-features"> Côtes + rivières <span class="sub">GIBS</span></label>
  <label class="layer-row"><input type="checkbox" id="ov-light" checked> Ombre jour / nuit solaire</label>
</div>

<!-- Liste des flux -->
<div id="streams-list">
  <h3>Flux LIVE — sans YouTube</h3>
  <div id="streams-content"></div>
</div>

<!-- Panneau vidéo flottant -->
<div id="video-panel">
  <div class="video-header" id="video-header">
    <div class="live-dot"></div>
    <div class="title" id="video-title">—</div>
    <div class="controls">
      <button onclick="minimizeVideo()" title="Réduire">—</button>
      <button onclick="closeVideo()" title="Fermer">✕</button>
    </div>
  </div>
  <div class="video-body" id="video-body"></div>
  <div class="video-info" id="video-info">—</div>
</div>

<!-- Infos coordonnées -->
<div id="coords-panel" class="earth-only">
  <div><span class="label">Lat : </span><span id="coord-lat">--</span></div>
  <div><span class="label">Lng : </span><span id="coord-lng">--</span></div>
  <div><span class="label">Alt : </span><span id="coord-alt">--</span></div>
  <div><span class="label">ISS : </span><span id="coord-iss">--</span></div>
</div>

<!-- Niveau de zoom -->
<div id="zoom-level" class="earth-only"><span id="zoom-label">VUE : ESPACE</span></div>

<!-- Aide -->
<div id="hint" class="earth-only">
  Glisser : rotation · Molette : zoom<br>
  Double-clic : zoom direct<br>
  Clic : météo du point<br>
  MESURE : 2 clics = distance
</div>

<!-- Carte météo -->
<div id="weather-card">
  <div class="w-title"><span>MÉTÉO DU POINT</span><span class="w-close" onclick="closeWeather()">✕</span></div>
  <div id="weather-content">Chargement...</div>
  <button class="btn w-btn" onclick="openWindyAtClick()">Ouvrir la carte météo →</button>
</div>

<!-- Mode système solaire -->
<div id="planets-list" class="solar-only">
  <h3>Système Solaire</h3>
  <div id="planets-buttons"></div>
  <div id="solar-ctrl">
    <label>Vitesse du temps : <span id="solar-speed-label">×100</span></label>
    <input type="range" id="solar-speed" min="0" max="100" value="50">
    <label><input type="checkbox" id="sol-orbits" checked> Orbites</label>
    <label><input type="checkbox" id="sol-labels" checked> Étiquettes</label>
  </div>
  <div id="solar-note">Distances et tailles stylisées (non à l'échelle). Textures réelles NASA/JPL.
  Cliquez une planète ou son nom pour zoomer.</div>
</div>

<!-- Fiche planète -->
<div id="planet-info" class="solar-only">
  <div class="p-close" onclick="closePlanetInfo()">✕</div>
  <h2 id="pi-name">—</h2>
  <div class="p-type" id="pi-type">—</div>
  <div class="p-grid" id="pi-grid"></div>
  <div class="p-desc" id="pi-desc"></div>
  <button class="btn w-btn" id="pi-live-earth" style="display:none" onclick="setMode('earth')">VOIR LA TERRE EN LIVE →</button>
</div>

<!-- Switch de mode -->
<div id="mode-switch">
  <button id="mode-earth" class="active" onclick="setMode('earth')">TERRE LIVE</button>
  <button id="mode-solar" onclick="setMode('solar')">SYSTÈME SOLAIRE</button>
</div>

<div id="toasts"></div>
<div id="credits" class="earth-only">Sources live : NASA GIBS · NOAA GOES-19/18 · VIIRS NOAA-20 · RainViewer ·
Open-Meteo · wheretheiss.at · NASA HLS (sans YouTube) · SDO/NASA · NOAA SWPC · Esri · © OpenStreetMap</div>

<script>
// ═══════════════════════════════════════════════════════════════════════════
// FLUX (injectés par le serveur Python)
// ═══════════════════════════════════════════════════════════════════════════
const STREAMS = __STREAMS_JSON__;

// ═══════════════════════════════════════════════════════════════════════════
// INIT CESIUM — sans clé Ion (aucune dépendance payante)
// ═══════════════════════════════════════════════════════════════════════════
const viewer = new Cesium.Viewer('cesiumContainer', {
  baseLayer: false,
  baseLayerPicker: false,
  geocoder: false,
  homeButton: false,
  sceneModePicker: true,
  navigationHelpButton: false,
  animation: false,
  timeline: false,
  fullscreenButton: true,
  shouldAnimate: true,
  infoBox: false,
  selectionIndicator: false,
  requestRenderMode: true,
  maximumRenderTimeChange: 60
});
viewer.scene.globe.enableLighting = true;
viewer.scene.globe.dynamicAtmosphereLighting = true;
viewer.scene.globe.showGroundAtmosphere = true;
viewer.scene.skyAtmosphere.show = true;
viewer.scene.fog.enabled = true;
viewer.scene.globe.baseColor = Cesium.Color.fromCssColorString('#050510');
viewer.clock.shouldAnimate = true;

// ═══════════════════════════════════════════════════════════════════════════
// SONS
// ═══════════════════════════════════════════════════════════════════════════
let audioCtx = null;
function playWhoosh() {
  try {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const now = audioCtx.currentTime;
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.connect(gain); gain.connect(audioCtx.destination);
    osc.type = 'sine';
    osc.frequency.setValueAtTime(900, now);
    osc.frequency.exponentialRampToValueAtTime(150, now + 0.8);
    gain.gain.setValueAtTime(0.08, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.9);
    osc.start(now); osc.stop(now + 0.9);
  } catch (e) {}
}

// ═══════════════════════════════════════════════════════════════════════════
// COUCHES — NASA GIBS (motifs vérifiés dans les capabilities WMTS)
// ═══════════════════════════════════════════════════════════════════════════
const GIBS = 'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best';
const state = {
  base: 'viirs', dayOffset: 1, radarOn: false, radarPath: null,
  measureMode: false, measurePts: [], lastClick: null
};

function viirsDateStr(offset) {
  return new Date(Date.now() - offset * 86400000).toISOString().slice(0, 10);
}
function providerViirs() {
  return new Cesium.UrlTemplateImageryProvider({
    url: GIBS + '/VIIRS_NOAA20_CorrectedReflectance_TrueColor/default/{date}/GoogleMapsCompatible_Level9/{z}/{y}/{x}.jpg',
    maximumLevel: 9,
    credit: 'NASA GIBS / NOAA-20 VIIRS',
    customTags: { date: () => viirsDateStr(state.dayOffset) }
  });
}
function providerGoes(which) {
  const layer = which === 'w' ? 'GOES-West_ABI_GeoColor' : 'GOES-East_ABI_GeoColor';
  return new Cesium.UrlTemplateImageryProvider({
    url: GIBS + '/' + layer + '/default/default/GoogleMapsCompatible_Level7/{z}/{y}/{x}.png',
    maximumLevel: 7,
    credit: 'NASA GIBS / NOAA GOES'
  });
}
function providerEsri() {
  return new Cesium.UrlTemplateImageryProvider({
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    maximumLevel: 19,
    credit: 'Esri, Maxar, Earthstar Geographics'
  });
}
function providerOsm() {
  return new Cesium.UrlTemplateImageryProvider({
    url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
    maximumLevel: 18,
    credit: '© OpenStreetMap contributors'
  });
}
function providerNight() {
  return new Cesium.UrlTemplateImageryProvider({
    url: GIBS + '/VIIRS_SNPP_DayNightBand_ENCC/default/2023-07-07/GoogleMapsCompatible_Level8/{z}/{y}/{x}.png',
    maximumLevel: 8,
    credit: 'NASA GIBS / VIIRS DNB'
  });
}
function providerLabels() {
  return new Cesium.UrlTemplateImageryProvider({
    url: GIBS + '/Reference_Labels_15m/default/GoogleMapsCompatible_Level13/{z}/{y}/{x}.png',
    maximumLevel: 13,
    credit: 'NASA GIBS'
  });
}
function providerFeatures() {
  return new Cesium.UrlTemplateImageryProvider({
    url: GIBS + '/Reference_Features_15m/default/GoogleMapsCompatible_Level13/{z}/{y}/{x}.png',
    maximumLevel: 13,
    credit: 'NASA GIBS'
  });
}
function providerRadar() {
  return new Cesium.UrlTemplateImageryProvider({
    url: 'https://tilecache.rainviewer.com' + state.radarPath + '/256/{z}/{x}/{y}/2/1_1.png',
    maximumLevel: 10,
    credit: 'RainViewer'
  });
}

let baseLayer = null, radarLayer = null, labelsLayer = null, featuresLayer = null;
const BASE_FACTORIES = {
  viirs: providerViirs,
  goes_e: () => providerGoes('e'),
  goes_w: () => providerGoes('w'),
  esri: providerEsri,
  osm: providerOsm,
  nuit: providerNight
};

function setBase(key) {
  state.base = key;
  if (baseLayer) viewer.imageryLayers.remove(baseLayer, true);
  baseLayer = viewer.imageryLayers.addImageryProvider(BASE_FACTORIES[key](), 0);
  document.getElementById('day-slider-row').classList.toggle('on', key === 'viirs');
  viewer.scene.requestRender();
}
function ensureLabels() {
  if (labelsLayer) viewer.imageryLayers.remove(labelsLayer, true);
  labelsLayer = viewer.imageryLayers.addImageryProvider(providerLabels(), viewer.imageryLayers.length);
  labelsLayer.alpha = 0.95;
  viewer.scene.requestRender();
}
function ensureFeatures() {
  if (featuresLayer) viewer.imageryLayers.remove(featuresLayer, true);
  featuresLayer = viewer.imageryLayers.addImageryProvider(providerFeatures(), viewer.imageryLayers.length);
  featuresLayer.alpha = 0.8;
  viewer.scene.requestRender();
}

async function refreshRadar() {
  try {
    const r = await fetch('https://api.rainviewer.com/public/weather-maps.json');
    const j = await r.json();
    const frames = (j.radar && j.radar.past) || [];
    if (!frames.length) return;
    state.radarPath = frames[frames.length - 1].path;
    if (state.radarOn) {
      if (radarLayer) viewer.imageryLayers.remove(radarLayer, true);
      radarLayer = viewer.imageryLayers.addImageryProvider(providerRadar(), viewer.imageryLayers.length);
      radarLayer.alpha = parseInt(document.getElementById('radar-alpha').value, 10) / 100;
      viewer.scene.requestRender();
    }
  } catch (e) { console.warn('Radar pluie indisponible', e); }
}
setInterval(refreshRadar, 5 * 60 * 1000);

// Rafraîchissement auto : GOES toutes les 10 min, date VIIRS à minuit UTC
let lastViirsDate = viirsDateStr(state.dayOffset);
setInterval(() => {
  if (state.base.startsWith('goes')) setBase(state.base);
  const d = viirsDateStr(state.dayOffset);
  if (state.base === 'viirs' && d !== lastViirsDate) { lastViirsDate = d; setBase('viirs'); }
}, 10 * 60 * 1000);

// Contrôles du panneau COUCHES
document.querySelectorAll('input[name="base"]').forEach(r =>
  r.addEventListener('change', e => setBase(e.target.value)));
document.getElementById('ov-radar').addEventListener('change', e => {
  state.radarOn = e.target.checked;
  if (state.radarOn) refreshRadar();
  else if (radarLayer) { viewer.imageryLayers.remove(radarLayer, true); radarLayer = null; viewer.scene.requestRender(); }
});
document.getElementById('radar-alpha').addEventListener('input', e => {
  if (radarLayer) radarLayer.alpha = parseInt(e.target.value, 10) / 100;
});
document.getElementById('ov-labels').addEventListener('change', e => {
  if (e.target.checked) ensureLabels();
  else if (labelsLayer) { viewer.imageryLayers.remove(labelsLayer, true); labelsLayer = null; viewer.scene.requestRender(); }
});
document.getElementById('ov-features').addEventListener('change', e => {
  if (e.target.checked) ensureFeatures();
  else if (featuresLayer) { viewer.imageryLayers.remove(featuresLayer, true); featuresLayer = null; viewer.scene.requestRender(); }
});
document.getElementById('ov-light').addEventListener('change', e => {
  viewer.scene.globe.enableLighting = e.target.checked;
  viewer.scene.requestRender();
});
document.getElementById('day-slider').addEventListener('input', e => {
  state.dayOffset = parseInt(e.target.value, 10);
  document.getElementById('day-slider-label').textContent =
    state.dayOffset === 0 ? 'Date des images : Aujourd\u2019hui' :
    state.dayOffset === 1 ? 'Date des images : Hier' :
    'Date des images : J-' + state.dayOffset;
  if (state.base === 'viirs') setBase('viirs');
  viewer.scene.requestRender();
});

// ═══════════════════════════════════════════════════════════════════════════
// NAVIGATION
// ═══════════════════════════════════════════════════════════════════════════
function flyToSpace() {
  playWhoosh();
  viewer.camera.flyTo({
    destination: Cesium.Cartesian3.fromDegrees(0, 0, 40000000),
    orientation: { heading: 0, pitch: Cesium.Math.toRadians(-90), roll: 0 },
    duration: 4.0
  });
  document.getElementById('zoom-label').textContent = 'VUE : ESPACE PROFOND';
}
function flyToLocation(lat, lng, altitude = 5000) {
  playWhoosh();
  viewer.camera.flyTo({
    destination: Cesium.Cartesian3.fromDegrees(lng, lat, altitude),
    orientation: { heading: 0, pitch: Cesium.Math.toRadians(-45), roll: 0 },
    duration: 3.0
  });
}
async function searchPlace() {
  if (document.body.classList.contains('mode-solar')) return;
  const query = document.getElementById('search-input').value.trim();
  if (!query) return;
  const coordMatch = query.match(/^(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)$/);
  if (coordMatch) {
    const lat = parseFloat(coordMatch[1]);
    const lng = parseFloat(coordMatch[2]);
    if (lat >= -90 && lat <= 90 && lng >= -180 && lng <= 180) {
      flyToLocation(lat, lng, 5000);
      return;
    }
  }
  try {
    const response = await fetch('https://nominatim.openstreetmap.org/search?format=json&q=' +
      encodeURIComponent(query) + '&limit=1');
    const data = await response.json();
    if (data && data.length > 0) {
      const lat = parseFloat(data[0].lat);
      const lng = parseFloat(data[0].lon);
      flyToLocation(lat, lng, 6000);
      toast('📍 ' + (data[0].display_name || query).slice(0, 90));
    } else {
      toast('Lieu introuvable.');
    }
  } catch (e) {
    toast('Erreur de recherche.');
  }
}
document.getElementById('search-input').addEventListener('keypress', e => {
  if (e.key === 'Enter') searchPlace();
});

// ═══════════════════════════════════════════════════════════════════════════
// SUIVI COORDONNÉES + NIVEAU DE ZOOM
// ═══════════════════════════════════════════════════════════════════════════
const handler = new Cesium.ScreenSpaceEventHandler(viewer.scene.canvas);
handler.setInputAction(movement => {
  const cartesian = viewer.camera.pickEllipsoid(movement.endPosition, viewer.scene.globe.ellipsoid);
  if (!cartesian) return;
  const carto = Cesium.Cartographic.fromCartesian(cartesian);
  const lat = Cesium.Math.toDegrees(carto.latitude).toFixed(4);
  const lng = Cesium.Math.toDegrees(carto.longitude).toFixed(4);
  const height = viewer.camera.positionCartographic.height;
  document.getElementById('coord-lat').textContent = lat + '°';
  document.getElementById('coord-lng').textContent = lng + '°';
  let altText;
  if (height > 1000000) altText = (height / 1000000).toFixed(2) + ' Mm';
  else if (height > 1000) altText = (height / 1000).toFixed(1) + ' km';
  else altText = height.toFixed(0) + ' m';
  document.getElementById('coord-alt').textContent = altText;
  let label;
  if (height > 10000000) label = 'VUE : ESPACE PROFOND';
  else if (height > 1000000) label = 'VUE : ORBITE';
  else if (height > 100000) label = 'VUE : CONTINENT';
  else if (height > 10000) label = 'VUE : RÉGION';
  else if (height > 1000) label = 'VUE : VILLE';
  else if (height > 100) label = 'VUE : QUARTIER';
  else label = 'VUE : SURFACE';
  document.getElementById('zoom-label').textContent = label;
}, Cesium.ScreenSpaceEventType.MOUSE_MOVE);

handler.setInputAction(movement => {
  const cartesian = viewer.camera.pickEllipsoid(movement.position, viewer.scene.globe.ellipsoid);
  if (!cartesian) return;
  const carto = Cesium.Cartographic.fromCartesian(cartesian);
  const lat = Cesium.Math.toDegrees(carto.latitude);
  const lng = Cesium.Math.toDegrees(carto.longitude);
  flyToLocation(lat, lng, 800);
}, Cesium.ScreenSpaceEventType.LEFT_DOUBLE_CLICK);

// ═══════════════════════════════════════════════════════════════════════════
// MÉTÉO AU CLIC (Open-Meteo, sans clé) + MESURE DE DISTANCE
// ═══════════════════════════════════════════════════════════════════════════
const WMO = {0:'Ciel dégagé',1:'Peu nuageux',2:'Partiellement nuageux',3:'Couvert',
  45:'Brouillard',48:'Brouillard givrant',51:'Bruine légère',53:'Bruine',55:'Bruine dense',
  56:'Bruine verglaçante',57:'Bruine verglaçante',61:'Pluie légère',63:'Pluie',65:'Pluie forte',
  66:'Pluie verglaçante',67:'Pluie verglaçante forte',71:'Neige légère',73:'Neige',75:'Neige forte',
  77:'Grains de neige',80:'Averses légères',81:'Averses',82:'Averses violentes',
  85:'Averses de neige',86:'Averses de neige',95:'Orage',96:'Orage avec grêle',99:'Orage violent'};
let weatherMarker = null, measureEntities = [];

function setWeatherMarker(lat, lng) {
  if (weatherMarker) viewer.entities.remove(weatherMarker);
  weatherMarker = viewer.entities.add({
    position: Cesium.Cartesian3.fromDegrees(lng, lat),
    point: { pixelSize: 12, color: Cesium.Color.fromCssColorString('#00d4ff'),
      outlineColor: Cesium.Color.WHITE, outlineWidth: 2,
      disableDepthTestDistance: Number.POSITIVE_INFINITY }
  });
  viewer.scene.requestRender();
}
function closeWeather() {
  document.getElementById('weather-card').classList.remove('on');
  if (weatherMarker) { viewer.entities.remove(weatherMarker); weatherMarker = null; }
  viewer.scene.requestRender();
}
function showWeatherCard(lat, lng, data) {
  const c = document.getElementById('weather-card');
  const cur = data && data.current;
  const code = cur && WMO[cur.weather_code] !== undefined ? WMO[cur.weather_code] : '—';
  const elev = data && data.elevation !== undefined ? Math.round(data.elevation) + ' m' : '—';
  document.getElementById('weather-content').innerHTML =
    '<div class="w-temp">' + (cur ? cur.temperature_2m.toFixed(1) + ' °C' : '—') + '</div>' +
    '<div>' + code + '</div>' +
    '<div>Vent : ' + (cur ? cur.wind_speed_10m.toFixed(0) + ' km/h' : '—') + '</div>' +
    '<div>Altitude : ' + elev + '</div>' +
    '<div style="color:#5f6f88">' + lat.toFixed(3) + '°, ' + lng.toFixed(3) + '°</div>';
  c.classList.add('on');
}
async function clickWeather(lat, lng) {
  setWeatherMarker(lat, lng);
  state.lastClick = { lat, lng };
  document.getElementById('weather-content').innerHTML = 'Chargement...';
  document.getElementById('weather-card').classList.add('on');
  try {
    const r = await fetch('https://api.open-meteo.com/v1/forecast?latitude=' + lat +
      '&longitude=' + lng + '&current=temperature_2m,wind_speed_10m,weather_code');
    const j = await r.json();
    showWeatherCard(lat, lng, j);
  } catch (e) {
    document.getElementById('weather-content').innerHTML = 'Météo indisponible.';
  }
}
function openWindyAtClick() {
  const p = state.lastClick || cameraWindyCenter();
  openVideo('windy_embed', p);
}

function haversineKm(lat1, lng1, lat2, lng2) {
  const R = 6371;
  const dLat = (lat2 - lat1) * Math.PI / 180;
  const dLng = (lng2 - lng1) * Math.PI / 180;
  const a = Math.sin(dLat / 2) ** 2 +
    Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) * Math.sin(dLng / 2) ** 2;
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}
function clearMeasure() {
  measureEntities.forEach(e => viewer.entities.remove(e));
  measureEntities = [];
  state.measurePts = [];
  viewer.scene.requestRender();
}
function toggleMeasure() {
  state.measureMode = !state.measureMode;
  document.getElementById('measure-btn').classList.toggle('active', state.measureMode);
  if (state.measureMode) {
    clearMeasure();
    toast('📏 MESURE : cliquez 2 points sur le globe. Cliquez MESURE à nouveau pour quitter.');
  } else clearMeasure();
}
function measureClick(lat, lng) {
  if (state.measurePts.length === 0) {
    measureEntities.forEach(e => viewer.entities.remove(e));
    measureEntities = [];
  }
  state.measurePts.push({ lat, lng });
  measureEntities.push(viewer.entities.add({
    position: Cesium.Cartesian3.fromDegrees(lng, lat),
    point: { pixelSize: 10, color: Cesium.Color.fromCssColorString('#ff2d55'),
      disableDepthTestDistance: Number.POSITIVE_INFINITY }
  }));
  if (state.measurePts.length === 2) {
    const [a, b] = state.measurePts;
    const km = haversineKm(a.lat, a.lng, b.lat, b.lng);
    measureEntities.push(viewer.entities.add({
      polyline: {
        positions: Cesium.Cartesian3.fromDegreesArray([a.lng, a.lat, b.lng, b.lat]),
        width: 2,
        material: new Cesium.PolylineDashMaterialProperty({ color: Cesium.Color.fromCssColorString('#ff2d55') })
      }
    }));
    measureEntities.push(viewer.entities.add({
      position: Cesium.Cartesian3.fromDegrees((a.lng + b.lng) / 2, (a.lat + b.lat) / 2, 2000),
      label: {
        text: km >= 100 ? km.toFixed(0) + ' km' : km.toFixed(1) + ' km',
        font: 'bold 14px sans-serif', fillColor: Cesium.Color.WHITE,
        outlineColor: Cesium.Color.BLACK, outlineWidth: 3, style: Cesium.LabelStyle.FILL_AND_OUTLINE,
        disableDepthTestDistance: Number.POSITIVE_INFINITY,
        verticalOrigin: Cesium.VerticalOrigin.BOTTOM
      }
    }));
    toast('Distance : ' + (km >= 100 ? km.toFixed(0) + ' km' : km.toFixed(1) + ' km'));
    state.measurePts = [];
  }
  viewer.scene.requestRender();
}

handler.setInputAction(movement => {
  const cartesian = viewer.camera.pickEllipsoid(movement.position, viewer.scene.globe.ellipsoid);
  if (!cartesian) return;
  const carto = Cesium.Cartographic.fromCartesian(cartesian);
  const lat = Cesium.Math.toDegrees(carto.latitude);
  const lng = Cesium.Math.toDegrees(carto.longitude);
  if (state.measureMode) measureClick(lat, lng);
  else clickWeather(lat, lng);
}, Cesium.ScreenSpaceEventType.LEFT_CLICK);

// ═══════════════════════════════════════════════════════════════════════════
// ISS TEMPS RÉEL (wheretheiss.at, sans clé)
// ═══════════════════════════════════════════════════════════════════════════
const iss = { lat: null, lon: null, alt: null, vel: null, pos: null, trailC: [] };
function issIconCanvas() {
  const cv = document.createElement('canvas');
  cv.width = 96; cv.height = 96;
  const ctx = cv.getContext('2d');
  ctx.font = '64px serif';
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.fillText('🛰️', 48, 50);
  return cv;
}
viewer.entities.add({
  position: new Cesium.CallbackProperty(() => iss.pos || Cesium.Cartesian3.fromDegrees(0, 0, 420000), false),
  billboard: { image: issIconCanvas(), scale: 1.1, verticalOrigin: Cesium.VerticalOrigin.CENTER,
    disableDepthTestDistance: Number.POSITIVE_INFINITY },
  label: {
    text: new Cesium.CallbackProperty(() => iss.alt ? 'ISS — ' + Math.round(iss.alt) + ' km' : 'ISS', false),
    font: 'bold 12px sans-serif', fillColor: Cesium.Color.fromCssColorString('#c9a0ff'),
    outlineColor: Cesium.Color.BLACK, outlineWidth: 3, style: Cesium.LabelStyle.FILL_AND_OUTLINE,
    pixelOffset: new Cesium.Cartesian2(0, -46),
    disableDepthTestDistance: Number.POSITIVE_INFINITY
  }
});
viewer.entities.add({
  polyline: {
    positions: new Cesium.CallbackProperty(() => iss.trailC, false),
    width: 2,
    material: new Cesium.PolylineDashMaterialProperty({ color: Cesium.Color.fromCssColorString('#00d4ff').withAlpha(0.6) })
  }
});
async function pollISS() {
  try {
    const r = await fetch('https://api.wheretheiss.at/v1/satellites/25544');
    const j = await r.json();
    iss.lat = j.latitude; iss.lon = j.longitude;
    iss.alt = j.altitude; iss.vel = j.velocity;
    iss.pos = Cesium.Cartesian3.fromDegrees(j.longitude, j.latitude, j.altitude * 1000);
    iss.trailC.push(iss.pos);
    if (iss.trailC.length > 240) iss.trailC.shift();
    document.getElementById('coord-iss').innerHTML =
      '<span id="iss-fly" onclick="flyISS()">' + iss.lat.toFixed(1) + '°, ' + iss.lon.toFixed(1) +
      '° · ' + Math.round(iss.alt) + ' km · VOIR</span>';
    if (!document.body.classList.contains('mode-solar')) viewer.scene.requestRender();
  } catch (e) {}
}
function flyISS() {
  if (iss.lat === null) { toast('Position ISS en cours de chargement...'); return; }
  playWhoosh();
  viewer.camera.flyTo({
    destination: Cesium.Cartesian3.fromDegrees(iss.lon, iss.lat, 2200000),
    orientation: { heading: 0, pitch: Cesium.Math.toRadians(-30), roll: 0 },
    duration: 3.5
  });
}
setInterval(pollISS, 5000);

// ═══════════════════════════════════════════════════════════════════════════
// PANNEAU VIDÉO LIVE (HLS sans YouTube, images live, Windy)
// ═══════════════════════════════════════════════════════════════════════════
let currentStreamKey = null, hlsRef = null, imageTimer = null;

function stopVideoInternals() {
  if (hlsRef) { try { hlsRef.destroy(); } catch (e) {} hlsRef = null; }
  if (imageTimer) { clearInterval(imageTimer); imageTimer = null; }
}
function showVideoError(msg) {
  document.getElementById('video-body').innerHTML =
    '<div class="video-error">' + msg + '<br><a href="https://plus.nasa.gov" target="_blank" rel="noopener">Ouvrir NASA+ (site officiel)</a></div>';
}
function attachHLS(video, url, fallback) {
  const start = (src, isFallback) => {
    if (window.Hls && Hls.isSupported()) {
      const hls = new Hls({ lowLatencyMode: true, backBufferLength: 30 });
      hlsRef = hls;
      hls.loadSource(src);
      hls.attachMedia(video);
      hls.on(Hls.Events.ERROR, (evt, data) => {
        if (data.fatal) {
          if (!isFallback && fallback) { hls.destroy(); hlsRef = null; start(fallback, true); return; }
          stopVideoInternals();
          showVideoError('Flux momentanément indisponible. <a href="https://plus.nasa.gov" target="_blank" rel="noopener">Ouvrir NASA+ (site officiel)</a>');
        }
      });
    } else if (video.canPlayType('application/vnd.apple.mpegurl')) {
      video.src = src;
      video.onerror = () => showVideoError('Flux momentanément indisponible.');
    } else {
      showVideoError('HLS non supporté par ce navigateur.');
    }
  };
  start(url, false);
}
function cameraWindyCenter() {
  const c = viewer.camera.positionCartographic;
  return {
    lat: Cesium.Math.toDegrees(c.latitude),
    lng: Cesium.Math.toDegrees(c.longitude),
    h: c.height
  };
}
function windyZoomFromHeight(h) {
  return h < 1000 ? 11 : h < 3000 ? 10 : h < 10000 ? 9 : h < 30000 ? 8 :
         h < 100000 ? 7 : h < 400000 ? 6 : h < 1500000 ? 5 : 4;
}
function buildWindySrc(p, overlay) {
  return 'https://embed.windy.com/embed2.html?lat=' + p.lat.toFixed(2) + '&lon=' + p.lng.toFixed(2) +
    '&zoom=' + windyZoomFromHeight(p.h) + '&level=surface&overlay=' + overlay +
    '&location=coordinates&detailLat=' + p.lat.toFixed(2) + '&detailLon=' + p.lng.toFixed(2);
}
function setWindyOverlay(overlay) {
  const iframe = document.getElementById('windy-iframe');
  if (iframe && state.windyParams) iframe.src = buildWindySrc(state.windyParams, overlay);
}
function openVideo(key, forcedPos) {
  const s = STREAMS[key];
  if (!s) return;
  currentStreamKey = key;
  stopVideoInternals();
  document.getElementById('video-title').textContent = s.nom;
  document.getElementById('video-info').textContent = s.desc;
  const body = document.getElementById('video-body');
  const panel = document.getElementById('video-panel');
  panel.classList.add('on');
  panel.classList.remove('minimized');

  if (s.type === 'hls') {
    body.innerHTML = '<video id="live-video" autoplay muted playsinline controls></video>';
    const v = document.getElementById('live-video');
    attachHLS(v, s.url, s.fallback);
    v.play().catch(() => {});
  } else if (s.type === 'link') {
    body.innerHTML = '<div class="video-error" style="padding-top:44px">Chaîne officielle NASA (hors YouTube).<br><br>' +
      '<button class="btn" onclick="window.open(\'' + s.url + '\', \'_blank\')">OUVRIR NASA+ →</button></div>';
  } else if (s.type === 'image') {
    const setImage = () => {
      const img = document.getElementById('live-img');
      const info = document.getElementById('video-info');
      if (img) { img.style.display = 'block'; img.src = s.url + '?t=' + Date.now(); }
      else {
        body.innerHTML = '<img id="live-img" alt="Flux live" src="' + s.url + '?t=' + Date.now() +
          '" onerror="this.style.display=\'none\'">';
      }
      info.textContent = s.desc + ' — mis à jour à ' + new Date().toLocaleTimeString('fr-FR');
    };
    body.innerHTML = '<img id="live-img" alt="Flux live" src="' + s.url + '?t=' + Date.now() +
      '" onerror="this.style.display=\'none\'">';
    document.getElementById('video-info').textContent = s.desc + ' — mis à jour à ' + new Date().toLocaleTimeString('fr-FR');
    imageTimer = setInterval(setImage, 10 * 60 * 1000);
  } else if (s.type === 'windy') {
    state.windyParams = forcedPos || cameraWindyCenter();
    body.innerHTML =
      '<div class="windy-select-row"><select id="windy-overlay" onchange="setWindyOverlay(this.value)">' +
      '<option value="radar">Pluie / radar</option><option value="wind">Vent</option>' +
      '<option value="temperature">Température</option><option value="clouds">Nuages</option>' +
      '<option value="thunder">Orages</option></select></div>' +
      '<iframe id="windy-iframe" src="' + buildWindySrc(state.windyParams, 'radar') +
      '" allowfullscreen></iframe>';
    document.getElementById('video-info').textContent = s.desc;
  }
}
function closeVideo() {
  document.getElementById('video-panel').classList.remove('on');
  document.getElementById('video-body').innerHTML = '';
  stopVideoInternals();
  currentStreamKey = null;
}
function minimizeVideo() {
  document.getElementById('video-panel').classList.toggle('minimized');
}

// Drag du panneau vidéo
(function makeDraggable() {
  const panel = document.getElementById('video-panel');
  const header = document.getElementById('video-header');
  let isDown = false, offX = 0, offY = 0;
  function down(x, y) {
    isDown = true;
    offX = x - panel.offsetLeft; offY = y - panel.offsetTop;
    panel.style.transition = 'none';
  }
  function move(x, y) {
    if (!isDown) return;
    let nx = Math.max(0, Math.min(window.innerWidth - panel.offsetWidth, x - offX));
    let ny = Math.max(0, Math.min(window.innerHeight - 100, y - offY));
    panel.style.left = nx + 'px'; panel.style.top = ny + 'px';
    panel.style.right = 'auto'; panel.style.bottom = 'auto';
  }
  header.addEventListener('mousedown', e => {
    if (e.target.tagName === 'BUTTON') return;
    down(e.clientX, e.clientY);
  });
  document.addEventListener('mousemove', e => move(e.clientX, e.clientY));
  header.addEventListener('touchstart', e => {
    if (e.target.tagName === 'BUTTON') return;
    const t = e.touches[0]; down(t.clientX, t.clientY);
  }, { passive: true });
  document.addEventListener('touchmove', e => {
    if (!isDown) return;
    const t = e.touches[0]; move(t.clientX, t.clientY);
  }, { passive: true });
  document.addEventListener('mouseup', () => { isDown = false; panel.style.transition = ''; });
  document.addEventListener('touchend', () => { isDown = false; panel.style.transition = ''; });
})();

// ═══════════════════════════════════════════════════════════════════════════
// LISTE DES FLUX
// ═══════════════════════════════════════════════════════════════════════════
function toggleStreamsList() {
  const list = document.getElementById('streams-list');
  list.classList.toggle('on');
  if (list.classList.contains('on')) renderStreamsList();
}
function toggleLayers() {
  document.getElementById('layers-panel').classList.toggle('on');
  document.getElementById('streams-list').classList.remove('on');
}
function renderStreamsList() {
  const content = document.getElementById('streams-content');
  const cats = {};
  Object.entries(STREAMS).forEach(([key, s]) => {
    (cats[s.cat] = cats[s.cat] || []).push([key, s]);
  });
  let html = '';
  for (const [cat, items] of Object.entries(cats)) {
    html += '<div class="stream-cat">' + cat + '</div>';
    for (const [key, s] of items) {
      const icon = s.type === 'hls' ? '▶' : s.type === 'windy' ? '🗺' :
        s.type === 'link' ? '↗' : '🖼';
      html += '<div class="stream-item" onclick="openVideo(\'' + key + '\');toggleStreamsList();">' +
        '<span class="icon">' + icon + '</span><span>' + s.nom + '</span></div>';
    }
  }
  html += '<div class="stream-cat">ASTUCE</div>' +
    '<div style="color:#6a7a92;font-size:10px;padding:4px 10px 8px;line-height:1.5">' +
    'Ouvrez l\u2019ISS dans la carte via le bouton ISS, puis lancez NASA TV en vidéo flottante.</div>';
  content.innerHTML = html;
}

// ═══════════════════════════════════════════════════════════════════════════
// TOASTS
// ═══════════════════════════════════════════════════════════════════════════
function toast(msg, action) {
  const t = document.createElement('div');
  t.className = 'toast';
  const span = document.createElement('span');
  span.textContent = msg;
  t.appendChild(span);
  if (action && action.label) {
    const b = document.createElement('button');
    b.textContent = action.label;
    b.onclick = () => { action.cb(); t.remove(); };
    t.appendChild(b);
  }
  document.getElementById('toasts').appendChild(t);
  setTimeout(() => t.remove(), 6000);
}

// ═══════════════════════════════════════════════════════════════════════════
// MODE : TERRE ↔ SYSTÈME SOLAIRE
// ═══════════════════════════════════════════════════════════════════════════
let solarActive = false;
function setMode(m) {
  document.body.classList.toggle('mode-solar', m === 'solar');
  document.body.classList.toggle('mode-earth', m !== 'solar');
  document.getElementById('mode-earth').classList.toggle('active', m !== 'solar');
  document.getElementById('mode-solar').classList.toggle('active', m === 'solar');
  document.getElementById('layers-panel').classList.remove('on');
  document.getElementById('streams-list').classList.remove('on');
  solarActive = m === 'solar';
  if (solarActive) { initSolar(); resizeSolar(); }
  else viewer.scene.requestRender();
  playWhoosh();
}

// ═══════════════════════════════════════════════════════════════════════════
// SYSTÈME SOLAIRE 3D (three.js) — textures réelles, fiches détaillées
// ═══════════════════════════════════════════════════════════════════════════
const TEX = 'https://raw.githubusercontent.com/jeromeetienne/threex.planets/master/images/';
const dispR = km => 1.6 + 3.2 * Math.log10(km / 2439);
const PLANETS = [
  { key: 'soleil', nom: 'Soleil', tex: TEX + 'sunmap.jpg', r: 14, orbit: 0, period: 0,
    spin: 0.008, tilt: 0, color: '#ffb347',
    type: 'Étoile naine jaune (G2V)', rayon: '696 340 km', jour: '25-35 jours (rotation)', annee: '—',
    lunes: '—', temp: '5 500 °C en surface', grav: '274 m/s²',
    desc: 'Le cœur du système : 99,86 % de la masse totale. Son énergie vient de la fusion de l\u2019hydrogène en hélium. Son image temps réel est visible dans le panneau LIVE (SDO).' },
  { key: 'mercure', nom: 'Mercure', tex: TEX + 'mercurymap.jpg', r: dispR(2439), orbit: 26, period: 0.24,
    spin: 0.02, tilt: 0.03, color: '#b8b0a5',
    type: 'Planète tellurique', rayon: '2 439 km', jour: '58,6 jours terrestres', annee: '88 jours',
    lunes: '0', temp: '-173 à +427 °C', grav: '3,7 m/s²',
    desc: 'La plus petite et la plus rapide : elle boucle son orbite en 88 jours. Sans atmosphère, elle subit les plus grands écarts de température du système.' },
  { key: 'venus', nom: 'Vénus', tex: TEX + 'venusmap.jpg', r: dispR(6051), orbit: 34, period: 0.615,
    spin: -0.006, tilt: 3, color: '#e8cda2',
    type: 'Planète tellurique', rayon: '6 051 km', jour: '243 jours (rétrograde)', annee: '225 jours',
    lunes: '0', temp: '464 °C en surface', grav: '8,87 m/s²',
    desc: 'La plus chaude des planètes à cause d\u2019un effet de serre extrême. Elle tourne à l\u2019envers : le Soleil se lève à l\u2019ouest.' },
  { key: 'terre', nom: 'Terre', tex: TEX + 'earthmap1k.jpg', r: dispR(6371), orbit: 44, period: 1,
    spin: 0.6, tilt: 23.4, color: '#4fa3ff', clouds: TEX + 'earthcloudmap.jpg',
    type: 'Planète tellurique — habitée', rayon: '6 371 km', jour: '23 h 56 min', annee: '365,25 jours',
    lunes: '1 (la Lune)', temp: '15 °C en moyenne', grav: '9,81 m/s²',
    desc: 'La seule planète connue abritant la vie. Vue en direct jour par jour et heure par heure dans le mode TERRE LIVE de NEXUS.' },
  { key: 'lune', nom: 'Lune', tex: TEX + 'moonmap1k.jpg', r: dispR(1737) * 0.75, orbit: 0, period: 0,
    spin: 0.1, tilt: 6.7, color: '#cfcfcf', moonOf: 'terre', moonOrbit: 7, moonPeriod: 0.0748,
    type: 'Satellite naturel de la Terre', rayon: '1 737 km', jour: '27,3 jours', annee: '27,3 jours (autour de la Terre)',
    lunes: '—', temp: '-173 à +127 °C', grav: '1,62 m/s²',
    desc: 'À 384 400 km de nous, elle stabilise l\u2019axe de la Terre et provoque les marées. Même face toujours visible : rotation verrouillée.' },
  { key: 'mars', nom: 'Mars', tex: TEX + 'marsmap1k.jpg', r: dispR(3389), orbit: 54, period: 1.88,
    spin: 0.58, tilt: 25.2, color: '#ff7f50',
    type: 'Planète tellurique', rayon: '3 389 km', jour: '24 h 37 min', annee: '687 jours',
    lunes: '2 (Phobos, Déimos)', temp: '-63 °C en moyenne', grav: '3,71 m/s²',
    desc: 'Abrite Olympus Mons, le plus grand volcan connu (21,9 km d\u2019altitude), et Valles Marineris, un canyon de 4 000 km. Cible des prochains vols habités.' },
  { key: 'jupiter', nom: 'Jupiter', tex: TEX + 'jupitermap.jpg', r: dispR(69911), orbit: 70, period: 11.86,
    spin: 1.4, tilt: 3.1, color: '#e0b08a',
    type: 'Géante gazeuse', rayon: '69 911 km', jour: '9 h 56 min', annee: '11,9 ans',
    lunes: '95 confirmées', temp: '-110 °C (sommets nuageux)', grav: '24,79 m/s²',
    desc: 'La plus massive : 2,5 fois toutes les autres planètes réunies. La Grande Tache Rouge est une tempête plus large que la Terre, active depuis des siècles.' },
  { key: 'saturne', nom: 'Saturne', tex: TEX + 'saturnmap.jpg', r: dispR(58232), orbit: 88, period: 29.4,
    spin: 1.3, tilt: 26.7, color: '#e8d191', ring: true,
    type: 'Géante gazeuse — anneaux', rayon: '58 232 km', jour: '10 h 33 min', annee: '29,4 ans',
    lunes: '274 (2025)', temp: '-140 °C', grav: '10,44 m/s²',
    desc: 'Ses anneaux de glace et de roche s\u2019étendent sur 282 000 km mais sont épais de seulement quelques dizaines de mètres. Densité inférieure à l\u2019eau !' },
  { key: 'uranus', nom: 'Uranus', tex: TEX + 'uranusmap.jpg', r: dispR(25362), orbit: 104, period: 84,
    spin: -0.9, tilt: 97.8, color: '#9be3e8',
    type: 'Géante de glaces', rayon: '25 362 km', jour: '17 h 14 min (rétrograde)', annee: '84 ans',
    lunes: '28', temp: '-195 °C', grav: '8,87 m/s²',
    desc: 'Elle roule sur son orbite : son axe est couché à 98°, probablement après une collision géante. Ses saisons durent 21 ans chacune.' },
  { key: 'neptune', nom: 'Neptune', tex: TEX + 'neptunemap.jpg', r: dispR(24622), orbit: 118, period: 164.8,
    spin: 0.95, tilt: 28.3, color: '#5f8cff',
    type: 'Géante de glaces', rayon: '24 622 km', jour: '16 h 06 min', annee: '164,8 ans',
    lunes: '16', temp: '-200 °C', grav: '11,15 m/s²',
    desc: 'Les vents les plus violents du système : jusqu\u2019à 2 100 km/h. Découverte par le calcul avant d\u2019être observée, en 1846.' }
];
let solar = null;
function initSolar() {
  if (solar) return;
  const canvas = document.getElementById('planetCanvas');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 9000);
  scene.add(new THREE.AmbientLight(0x36405a, 0.55));
  const sunLight = new THREE.PointLight(0xffffff, 1.7, 0, 0);
  scene.add(sunLight);

  // Étoiles
  const starGeo = new THREE.BufferGeometry();
  const starPos = [];
  for (let i = 0; i < 3500; i++) {
    const r = 1800 + Math.random() * 1500;
    const th = Math.random() * Math.PI * 2;
    const ph = Math.acos(2 * Math.random() - 1);
    starPos.push(r * Math.sin(ph) * Math.cos(th), r * Math.cos(ph), r * Math.sin(ph) * Math.sin(th));
  }
  starGeo.setAttribute('position', new THREE.Float32BufferAttribute(starPos, 3));
  scene.add(new THREE.Points(starGeo, new THREE.PointsMaterial({ color: 0xffffff, size: 1.6, sizeAttenuation: false })));

  // Halo du Soleil
  function glowSprite() {
    const cv = document.createElement('canvas');
    cv.width = 256; cv.height = 256;
    const ctx = cv.getContext('2d');
    const g = ctx.createRadialGradient(128, 128, 8, 128, 128, 128);
    g.addColorStop(0, 'rgba(255,240,190,0.95)');
    g.addColorStop(0.25, 'rgba(255,190,80,0.55)');
    g.addColorStop(0.6, 'rgba(255,120,40,0.16)');
    g.addColorStop(1, 'rgba(255,90,30,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 256, 256);
    return new THREE.CanvasTexture(cv);
  }

  // Anneau de Saturne (texture procédurale : bande concentrique)
  function ringTexture() {
    const cv = document.createElement('canvas');
    cv.width = 512; cv.height = 512;
    const ctx = cv.getContext('2d');
    const cx = 256, cy = 256;
    const grad = ctx.createRadialGradient(cx, cy, 100, cx, cy, 250);
    grad.addColorStop(0.00, 'rgba(0,0,0,0)');
    grad.addColorStop(0.10, 'rgba(210,190,140,0.85)');
    grad.addColorStop(0.22, 'rgba(120,105,80,0.35)');
    grad.addColorStop(0.30, 'rgba(226,205,160,0.95)');
    grad.addColorStop(0.48, 'rgba(240,224,180,0.95)');
    grad.addColorStop(0.56, 'rgba(80,70,55,0.25)');
    grad.addColorStop(0.62, 'rgba(215,196,150,0.8)');
    grad.addColorStop(0.80, 'rgba(170,150,110,0.45)');
    grad.addColorStop(0.92, 'rgba(200,180,140,0.7)');
    grad.addColorStop(1.00, 'rgba(0,0,0,0)');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(cx, cy, 250, 0, Math.PI * 2);
    ctx.arc(cx, cy, 100, 0, Math.PI * 2, true);
    ctx.fill();
    return new THREE.CanvasTexture(cv);
  }

  function labelSprite(name) {
    const cv = document.createElement('canvas');
    cv.width = 256; cv.height = 64;
    const ctx = cv.getContext('2d');
    ctx.font = 'bold 30px sans-serif';
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = 'rgba(0,0,0,0.35)';
    ctx.fillRect(0, 12, 256, 40);
    ctx.fillStyle = '#cfe6ff';
    ctx.fillText(name, 128, 33);
    const tex = new THREE.CanvasTexture(cv);
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false }));
    sp.scale.set(9, 2.25, 1);
    return sp;
  }

  const loader = new THREE.TextureLoader();
  loader.setCrossOrigin('anonymous');
  const orbitGroup = new THREE.Group();
  scene.add(orbitGroup);
  const orbitLines = [], planetMeshes = [], allLabels = [];

  PLANETS.forEach(p => {
    const group = new THREE.Group();          // position orbitale
    const tiltGroup = new THREE.Group();      // inclinaison
    tiltGroup.rotation.z = Cesium.Math.toRadians(p.tilt);
    group.add(tiltGroup);
    let mesh;
    if (p.key === 'soleil') {
      mesh = new THREE.Mesh(new THREE.SphereGeometry(p.r, 48, 48),
        new THREE.MeshBasicMaterial({ map: loader.load(p.tex) }));
      const glow = new THREE.Sprite(new THREE.SpriteMaterial({
        map: glowSprite(), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
      glow.scale.set(p.r * 4.4, p.r * 4.4, 1);
      group.add(glow);
    } else {
      mesh = new THREE.Mesh(new THREE.SphereGeometry(p.r, 40, 40),
        new THREE.MeshPhongMaterial({ map: loader.load(p.tex), shininess: 6 }));
    }
    tiltGroup.add(mesh);
    mesh.userData.planet = p;
    planetMeshes.push(mesh);

    if (p.clouds) {
      const clouds = new THREE.Mesh(new THREE.SphereGeometry(p.r * 1.02, 40, 40),
        new THREE.MeshPhongMaterial({ map: loader.load(p.clouds), transparent: true, opacity: 0.55,
          blending: THREE.AdditiveBlending, depthWrite: false }));
      tiltGroup.add(clouds);
      p._clouds = clouds;
    }
    if (p.ring) {
      const ring = new THREE.Mesh(new THREE.RingGeometry(p.r * 1.35, p.r * 2.3, 96),
        new THREE.MeshBasicMaterial({ map: ringTexture(), transparent: true, side: THREE.DoubleSide, depthWrite: false }));
      ring.rotation.x = Math.PI / 2;
      tiltGroup.add(ring);
    }
    const label = labelSprite(p.nom);
    label.position.set(0, p.r + 2.4, 0);
    group.add(label);
    allLabels.push(label);

    let angle = Math.random() * Math.PI * 2;
    p._angle = angle;
    if (p.orbit > 0) {
      const pts = [];
      for (let i = 0; i <= 128; i++) {
        const a = i / 128 * Math.PI * 2;
        pts.push(new THREE.Vector3(Math.cos(a) * p.orbit, 0, Math.sin(a) * p.orbit));
      }
      const line = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(pts),
        new THREE.LineBasicMaterial({ color: 0x2a3a5a, transparent: true, opacity: 0.7 }));
      orbitGroup.add(line);
      orbitLines.push(line);
    }
    scene.add(group);
    p._group = group;
    p._mesh = mesh;
  });

  // Lune : orbite autour de la Terre
  const lune = PLANETS.find(p => p.key === 'lune');
  const terre = PLANETS.find(p => p.key === 'terre');
  const moonPivot = new THREE.Group();
  terre._group.add(moonPivot);
  lune._group = null; // position gérée par le pivot
  const luneMesh = lune._mesh;
  luneMesh.userData.planet = lune;
  moonPivot.add(luneMesh);
  luneMesh.position.set(lune.moonOrbit, 0, 0);
  const luneLabel = allLabels[PLANETS.indexOf(lune)];
  if (luneLabel) moonPivot.add(luneLabel), luneLabel.position.set(lune.moonOrbit, lune.r + 2.4, 0);

  // Contrôles caméra maison
  const ctl = {
    theta: 0.95, phi: 1.05, radius: 260,
    tTheta: 0.95, tPhi: 1.05, tRadius: 260,
    target: new THREE.Vector3(0, 0, 0), tTarget: new THREE.Vector3(0, 0, 0)
  };
  let dragging = false, px = 0, py = 0, downX = 0, downY = 0;
  canvas.addEventListener('pointerdown', e => {
    dragging = true; px = e.clientX; py = e.clientY; downX = e.clientX; downY = e.clientY;
  });
  window.addEventListener('pointermove', e => {
    if (!dragging) return;
    ctl.tTheta -= (e.clientX - px) * 0.005;
    ctl.tPhi = Math.max(0.08, Math.min(Math.PI - 0.08, ctl.tPhi + (e.clientY - py) * 0.005));
    px = e.clientX; py = e.clientY;
  });
  window.addEventListener('pointerup', e => {
    if (dragging && Math.abs(e.clientX - downX) < 4 && Math.abs(e.clientY - downY) < 4) {
      pickPlanet(e.clientX, e.clientY);
    }
    dragging = false;
  });
  canvas.addEventListener('wheel', e => {
    e.preventDefault();
    ctl.tRadius = Math.max(6, Math.min(900, ctl.tRadius * (1 + e.deltaY * 0.0011)));
  }, { passive: false });

  function worldPos(p) {
    if (p.moonOf) {
      const t = PLANETS.find(x => x.key === p.moonOf);
      return new THREE.Vector3().setFromMatrixPosition(luneMesh.matrixWorld);
    }
    return p._group.position.clone();
  }
  const raycaster = new THREE.Raycaster();
  const mouseV = new THREE.Vector2();
  function pickPlanet(cx, cy) {
    const rect = canvas.getBoundingClientRect();
    mouseV.x = ((cx - rect.left) / rect.width) * 2 - 1;
    mouseV.y = -((cy - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(mouseV, camera);
    const hits = raycaster.intersectObjects(planetMeshes, false);
    if (hits.length) selectPlanet(hits[0].object.userData.planet.key, false);
  }

  // Vitesse du temps
  let timeScale = 100;
  const speedInput = document.getElementById('solar-speed');
  const speedLabel = document.getElementById('solar-speed-label');
  function syncSpeed() {
    const v = parseInt(speedInput.value, 10);
    timeScale = v === 0 ? 0 : Math.pow(10, v / 25);
    speedLabel.textContent = timeScale === 0 ? 'PAUSE' : '×' +
      (timeScale >= 1000 ? timeScale.toFixed(0) : timeScale.toFixed(timeScale < 10 ? 1 : 0));
  }
  speedInput.addEventListener('input', syncSpeed);
  syncSpeed();
  document.getElementById('sol-orbits').addEventListener('change', e => {
    orbitLines.forEach(l => l.visible = e.target.checked);
  });
  document.getElementById('sol-labels').addEventListener('change', e => {
    allLabels.forEach(l => l.visible = e.target.checked);
  });

  // Liste de boutons
  const pb = document.getElementById('planets-buttons');
  pb.innerHTML = '';
  PLANETS.forEach(p => {
    const b = document.createElement('button');
    b.className = 'planet-btn';
    b.id = 'pb-' + p.key;
    b.innerHTML = '<span class="pdot" style="background:' + p.color + '"></span>' + p.nom;
    b.onclick = () => selectPlanet(p.key, true);
    pb.appendChild(b);
  });

  function selectPlanet(key, fly) {
    const p = PLANETS.find(x => x.key === key);
    if (!p) return;
    document.querySelectorAll('.planet-btn').forEach(b => b.classList.remove('active'));
    const btn = document.getElementById('pb-' + key);
    if (btn) btn.classList.add('active');
    ctl.tTarget = worldPos(p);
    ctl.tRadius = Math.max(p.r * 4, 10);
    if (fly) ctl.tPhi = 1.1;
    document.getElementById('pi-name').textContent = p.nom;
    document.getElementById('pi-type').textContent = p.type;
    document.getElementById('pi-grid').innerHTML =
      '<div><b>Rayon</b> : ' + p.rayon + '</div>' +
      '<div><b>Jour</b> : ' + p.jour + '</div>' +
      '<div><b>Année</b> : ' + p.annee + '</div>' +
      '<div><b>Lunes</b> : ' + p.lunes + '</div>' +
      '<div><b>Température</b> : ' + p.temp + '</div>' +
      '<div><b>Gravité</b> : ' + p.grav + '</div>';
    document.getElementById('pi-desc').textContent = p.desc;
    document.getElementById('pi-live-earth').style.display =
      p.key === 'terre' ? 'block' : 'none';
    document.getElementById('planet-info').classList.add('on');
  }
  window.selectPlanet = selectPlanet;
  function closePlanetInfo() {
    document.getElementById('planet-info').classList.remove('on');
  }
  window.closePlanetInfo = closePlanetInfo;

  // Boucle d'animation
  let last = performance.now();
  function animate(now) {
    if (!solarActive) return;
    const dt = Math.min((now - last) / 1000, 0.1);
    last = now;
    PLANETS.forEach(p => {
      if (p.key === 'lune') return;
      if (p.period > 0) {
        p._angle += dt * timeScale * (0.052 / p.period);
        p._group.position.set(Math.cos(p._angle) * p.orbit, 0, Math.sin(p._angle) * p.orbit);
      }
      p._mesh.rotation.y += p.spin * dt * timeScale * 0.02;
      if (p._clouds) p._clouds.rotation.y += p.spin * dt * timeScale * 0.026;
    });
    moonPivot.rotation.y += dt * timeScale * (0.052 / 0.0748);
    luneMesh.rotation.y += 0.05 * dt * timeScale;

    // caméra — lissage indépendant du framerate
    const selectedBtn = document.querySelector('.planet-btn.active');
    if (selectedBtn) {
      const key = selectedBtn.id.replace('pb-', '');
      const p = PLANETS.find(x => x.key === key);
      if (p && !p.moonOf) ctl.tTarget = worldPos(p);
      if (p && p.moonOf) ctl.tTarget = new THREE.Vector3().setFromMatrixPosition(luneMesh.matrixWorld);
    }
    const kA = 1 - Math.exp(-dt * 8);
    const kR = 1 - Math.exp(-dt * 6);
    ctl.theta += (ctl.tTheta - ctl.theta) * kA;
    ctl.phi += (ctl.tPhi - ctl.phi) * kA;
    ctl.radius += (ctl.tRadius - ctl.radius) * kR;
    ctl.target.lerp(ctl.tTarget, kR);
    camera.position.set(
      ctl.target.x + ctl.radius * Math.sin(ctl.phi) * Math.cos(ctl.theta),
      ctl.target.y + ctl.radius * Math.cos(ctl.phi),
      ctl.target.z + ctl.radius * Math.sin(ctl.phi) * Math.sin(ctl.theta));
    camera.lookAt(ctl.target);
    renderer.render(scene, camera);
    requestAnimationFrame(animate);
  }
  requestAnimationFrame(animate);
  solar = { renderer, scene, camera };
  selectPlanet('terre', false);
}
function resizeSolar() {
  if (!solar) return;
  const canvas = document.getElementById('planetCanvas');
  const w = window.innerWidth, h = window.innerHeight;
  solar.renderer.setSize(w, h, false);
  solar.camera.aspect = w / h;
  solar.camera.updateProjectionMatrix();
}
window.addEventListener('resize', resizeSolar);

// ═══════════════════════════════════════════════════════════════════════════
// CLAVIER
// ═══════════════════════════════════════════════════════════════════════════
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') {
    closeVideo(); closeWeather();
    if (state.measureMode) toggleMeasure();
    document.getElementById('planet-info').classList.remove('on');
  }
  if (e.key === 'Enter' && document.activeElement === document.getElementById('search-input')) searchPlace();
});

// ═══════════════════════════════════════════════════════════════════════════
// SÉQUENCE D'ACCUEIL
// ═══════════════════════════════════════════════════════════════════════════
let introDone = false;
function skipIntro() {
  introDone = true;
  document.getElementById('loading').classList.add('hidden');
  viewer.camera.setView({ destination: Cesium.Cartesian3.fromDegrees(-73.5674, 45.5019, 20000) });
}
setTimeout(() => {
  document.getElementById('loading').classList.add('hidden');
  if (introDone) return;
  viewer.camera.setView({ destination: Cesium.Cartesian3.fromDegrees(0, 0, 60000000) });
  setTimeout(() => {
    if (introDone) return;
    viewer.camera.flyTo({
      destination: Cesium.Cartesian3.fromDegrees(-73.5674, 45.5019, 5000000), duration: 4.5 });
  }, 1200);
  setTimeout(() => {
    if (introDone) return;
    viewer.camera.flyTo({
      destination: Cesium.Cartesian3.fromDegrees(-73.5674, 45.5019, 20000),
      orientation: { heading: 0, pitch: Cesium.Math.toRadians(-50), roll: 0 }, duration: 3.5 });
  }, 6200);
  setTimeout(() => {
    toast('Bienvenue sur NEXUS v3 — 100 % sans YouTube !',
      { label: 'FLUX LIVE', cb: () => toggleStreamsList() });
  }, 10000);
}, 2000);

pollISS();
setBase('viirs');
ensureLabels();
refreshRadar();
console.log('NEXUS EARTH LIVE v3.0.0 — actif (sans YouTube)');
console.log(Object.keys(STREAMS).length + ' flux live + 2 modes (Terre / Système Solaire)');
</script>

</body>
</html>
"""


# ═══════════════════════════════════════════════════════════════════════════
# SERVEUR HTTP
# ═══════════════════════════════════════════════════════════════════════════
def render_html():
    return HTML.replace("__STREAMS_JSON__", json.dumps(STREAMS, ensure_ascii=False))


class HandlerNexus(http.server.SimpleHTTPRequestHandler):

    def do_GET(self):
        path = self.path.split('?')[0]
        if path in ('/', '/index.html'):
            html = render_html()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Cache-Control', 'no-cache')
            self.end_headers()
            self.wfile.write(html.encode('utf-8'))
        elif path == '/streams.json':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(STREAMS, ensure_ascii=False, indent=2).encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"404 - Not Found")

    def log_message(self, fmt, *args):
        pass


# ═══════════════════════════════════════════════════════════════════════════
# UTILS
# ═══════════════════════════════════════════════════════════════════════════
def trouver_port_libre(base=PORT_BASE, max_offset=50):
    for offset in range(max_offset):
        p = base + offset
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind((HOST, p))
                return p
            except OSError:
                continue
    return None


def ouvrir_navigateur(url):
    systeme = platform.system()
    try:
        if systeme == "Darwin":
            subprocess.Popen(["open", url])
        elif systeme == "Windows":
            os.startfile(url)
        elif systeme == "Linux":
            for cmd in ["xdg-open", "firefox", "chromium", "google-chrome"]:
                try:
                    subprocess.Popen([cmd, url],
                                     stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL)
                    return True
                except FileNotFoundError:
                    continue
        else:
            webbrowser.open(url)
    except Exception:
        print(f"  Ouvre manuellement : {url}")


# ═══════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════
def main():
    print()
    print("=" * 70)
    print(f"  NEXUS EARTH LIVE v{VERSION} — 100% SANS YOUTUBE")
    print(f"  Auteur : {AUTEUR}")
    print("=" * 70)
    print()
    port = trouver_port_libre()
    if port is None:
        print("  Aucun port libre.")
        sys.exit(1)

    url = f"http://{HOST}:{port}/"
    print(f"  URL : {url}")
    print()
    print("  TERRE TEMPS RÉEL (meilleur qu'un globe statique) :")
    print("   - SAT LIVE GOES Est/Ouest : image ~10 min, toujours la dernière")
    print("   - SAT JOUR global NOAA-20 VIIRS (aujourd'hui) + voyage temporel")
    print("   - Radar de pluie LIVE, lumières de nuit, satellite HD Esri, plan OSM")
    print("   - Météo instantanée au clic + carte météo Windy intégrée")
    print("   - Suivi ISS temps réel + trace orbitale + mesure de distance")
    print()
    print("  VIDÉO LIVE SANS YOUTUBE :")
    print("   - NASA TV en direct (flux HLS public + repli officiel, hls.js)")
    print("   - Accès direct NASA+ (chaîne officielle, hors YouTube)")
    print("   - Soleil temps réel (SDO), aurores polaires (NOAA SWPC)")
    print("   - GOES-19/18 disque complet, satellite Europe/France")
    print()
    print("  SYSTÈME SOLAIRE 3D :")
    print("   - Soleil + 8 planètes + Lune, textures réelles NASA, orbites animées")
    print("   - Fiches détaillées, vitesse du temps réglable, clic pour zoomer")
    print()
    print(f"  Flux disponibles : {len(STREAMS)}")
    print("  Ctrl+C pour arrêter")
    print("=" * 70)
    print()

    httpd = socketserver.ThreadingTCPServer((HOST, port), HandlerNexus)
    httpd.allow_reuse_address = True
    httpd.daemon_threads = True

    def ouvrir_apres_delai():
        import time
        time.sleep(1.5)
        ouvrir_navigateur(url)

    threading.Thread(target=ouvrir_apres_delai, daemon=True).start()

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n  Arrêt...")
        httpd.shutdown()
        httpd.server_close()


if __name__ == "__main__":
    main()
