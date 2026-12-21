#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Générateur de l'application web (PWA) autonome pour les Internes du Service de Radiologie B
Hôpital Cochin (AP-HP) — Semestre Hiver 2026–2027 (Pr A. Feydy)
Répertoire : /Users/thomaslefevre/Documents/planning-interne/
Aucune donnée patient n'est incluse ni autorisée dans cette application.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import stat

from build_internes_data import (
    BASE_DIR,
    CLOUD_PROP_KEY,
    DATA_FILE,
    ICON_FILE,
    INDEX_FILE,
    INTERNES_SHEET_ID,
    LAUNCHER_FILE,
    MANIFEST_FILE,
    SW_FILE,
    WEBHOOK_URL,
    assert_zero_patient_data,
    build_full_dataset,
    push_to_prod_github,
    sync_initial_state_to_cloud,
)


def js_json(obj) -> str:
    return (
        json.dumps(obj, ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-status-bar-style" content="default" />
  <meta name="apple-mobile-web-app-title" content="Planning Radio B" />
  <meta name="application-name" content="Planning Radio B — Cochin" />
  <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate" />
  <meta http-equiv="Pragma" content="no-cache" />
  <meta http-equiv="Expires" content="0" />
  <meta name="theme-color" content="#F8FAFC" id="metaThemeColor" />
  <link rel="manifest" href="manifest.json?v=9" />
  <link rel="icon" type="image/svg+xml" sizes="any" href="icon.svg?v=9" />
  <link rel="apple-touch-icon" href="icon.svg?v=9" />
  <title>Radio B Cochin — Planning Internes & Chefs</title>
  <script>
    (function() {
      try {
        var savedTheme = localStorage.getItem("cochin_theme_mode_v1");
        if (savedTheme === "dark") {
          document.documentElement.setAttribute("data-theme", "dark");
          var m = document.getElementById("metaThemeColor");
          if (m) m.setAttribute("content", "#0B1120");
        }
        if ("serviceWorker" in navigator) {
          navigator.serviceWorker.getRegistrations().then(function(regs) {
            regs.forEach(function(r) { r.unregister(); });
          });
        }
        if ("caches" in window) {
          caches.keys().then(function(keys) {
            keys.forEach(function(k) { caches.delete(k); });
          });
        }
      } catch (e) {}
    })();
  </script>
  <style>
    :root {
      --bg: #F8FAFC;
      --bg-card: #FFFFFF;
      --bg-elevated: #F1F5F9;
      --border: #E2E8F0;
      --text: #0F172A;
      --text-muted: #64748B;
      --primary: #0284C7;
      --primary-dark: #0369A1;
      --tdm: #D97706;
      --irm: #7C3AED;
      --echo: #0D9488;
      --gestes: #E11D48;
      --cs: #2563EB;
      --off: #64748B;
      --vac: #16A34A;
      --rg: #DC2626;
      --safe-top: env(safe-area-inset-top, 0px);
      --safe-bottom: env(safe-area-inset-bottom, 0px);
    }

    * {
      box-sizing: border-box;
      -webkit-tap-highlight-color: transparent;
    }

    html, body {
      margin: 0;
      padding: 0;
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      font-size: 14px;
      line-height: 1.4;
      min-height: 100vh;
      overflow-y: auto;
      overflow-x: hidden;
    }

    /* En-tête épuré */
    .app-header {
      position: sticky;
      top: 0;
      z-index: 100;
      padding: calc(var(--safe-top) + 10px) 16px 10px;
      background: rgba(255, 255, 255, 0.96);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
    }

    .header-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      max-width: 1120px;
      margin: 0 auto;
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
    }

    .brand-logo {
      width: 42px;
      height: 42px;
      min-width: 42px;
      min-height: 42px;
      border-radius: 11px;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      overflow: hidden;
      box-shadow: 0 3px 10px rgba(2, 132, 199, 0.28), 0 1px 2px rgba(15, 23, 42, 0.12);
      transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.2s ease;
    }

    .brand-logo:hover {
      transform: translateY(-1px) scale(1.03);
      box-shadow: 0 5px 14px rgba(2, 132, 199, 0.36), 0 2px 4px rgba(15, 23, 42, 0.15);
    }

    .brand-logo svg {
      width: 42px;
      height: 42px;
      min-width: 42px;
      min-height: 42px;
      flex-shrink: 0;
      display: block;
    }

    .brand-title {
      font-size: 15px;
      font-weight: 800;
      color: #0F172A;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .brand-sub {
      font-size: 11.5px;
      color: var(--text-muted);
    }

    .header-actions {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-shrink: 0;
    }

    .btn {
      border: 1px solid #CBD5E1;
      background: #FFFFFF;
      color: #0F172A;
      padding: 8px 13px;
      border-radius: 9px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      text-decoration: none;
      transition: background 0.15s ease, border-color 0.15s ease;
    }

    .btn:hover {
      background: #F1F5F9;
      border-color: #94A3B8;
    }

    .btn-sm {
      padding: 5px 10px;
      font-size: 12px;
      border-radius: 7px;
    }

    .btn-primary {
      background: var(--primary);
      border-color: var(--primary);
      color: #FFFFFF;
      font-weight: 700;
    }
    .btn-primary:hover {
      background: var(--primary-dark);
      border-color: var(--primary-dark);
      color: #FFFFFF;
    }

    /* Barre de sélection simple (2 listes déroulantes ou boutons clairs) */
    .selector-bar {
      max-width: 1120px;
      margin: 10px auto 0;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
    }

    .person-chips {
      display: flex;
      align-items: center;
      gap: 5px;
      overflow-x: auto;
      padding-bottom: 2px;
      scrollbar-width: none;
      flex: 1;
    }
    .person-chips::-webkit-scrollbar { display: none; }

    .chip {
      border: 1px solid #CBD5E1;
      background: #FFFFFF;
      color: #334155;
      padding: 5px 11px;
      border-radius: 999px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }

    .chip:hover {
      background: #F1F5F9;
    }

    .chip .dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      flex-shrink: 0;
    }

    .chip.active {
      background: #E0F2FE;
      color: #0369A1;
      border-color: #0284C7;
      font-weight: 700;
    }

    /* Conteneur principal */
    .container {
      max-width: 1120px;
      margin: 0 auto;
      padding: 12px 16px calc(var(--safe-bottom) + 80px);
    }

    /* Barre de progression du semestre (compacte) */
    .sem-progress {
      display: flex; align-items: center; gap: 10px;
      padding: 6px 2px; margin: -2px 0 10px;
      font-size: 11.5px; color: var(--text-muted); font-weight: 600;
    }
    .sem-progress-label { white-space: nowrap; font-variant-numeric: tabular-nums; }
    .sem-progress-label strong { color: var(--text); font-weight: 800; }
    .sem-track-wrap { position: relative; flex: 1; min-width: 60px; height: 10px; margin: 0 5px; display: flex; align-items: center; }
    .sem-track { position: relative; width: 100%; height: 4px; border-radius: 999px; background: var(--border); overflow: hidden; }
    .sem-fill {
      position: absolute; inset: 0 auto 0 0; border-radius: 999px;
      background: linear-gradient(90deg, #0EA5E9, #2DD4BF 60%, #A78BFA);
      transition: width 0.9s cubic-bezier(.2,.8,.2,1);
    }
    .sem-step {
      position: absolute; top: 50%; width: 8px; height: 8px; border-radius: 50%;
      transform: translate(-50%, -50%);
      background: var(--bg-card, #FFFFFF); border: 2px solid var(--border);
    }
    .sem-step.reached { background: #0EA5E9; border-color: #0EA5E9; }
    .sem-step.next { border-color: #0EA5E9; }
    .sem-step.now {
      width: 10px; height: 10px; border: 2px solid #FFFFFF; background: #0284C7;
      box-shadow: 0 0 0 3px rgba(14,165,233,0.25);
    }
    .sem-progress-pct {
      font-weight: 900; font-size: 12.5px; white-space: nowrap; font-variant-numeric: tabular-nums;
      background: linear-gradient(90deg, #0EA5E9, #2DD4BF); -webkit-background-clip: text; background-clip: text; color: transparent;
    }
    .sem-progress-next { white-space: nowrap; }
    @media (max-width: 640px) { .sem-progress-next { display: none; } }
    @media (prefers-reduced-motion: reduce) { .sem-fill { transition: none; } }
    html[data-theme="dark"] .sem-step.now { border-color: #0F172A; }

    /* Jours avec ≥ 2 internes absents (liste compacte, clair/sombre) */
    .crowd-list { display: flex; flex-direction: column; gap: 6px; }
    .crowd-row {
      display: grid; grid-template-columns: auto auto 1fr; align-items: center; gap: 4px 10px;
      padding: 8px 10px; border-radius: 10px; cursor: pointer; touch-action: manipulation;
      background: rgba(234, 88, 12, 0.08); border: 1px solid rgba(234, 88, 12, 0.25);
      color: var(--text); font-size: 12.5px; min-width: 0;
    }
    .crowd-row.crowd-crit { background: rgba(220, 38, 38, 0.10); border-color: rgba(220, 38, 38, 0.35); }
    .crowd-date { font-weight: 700; white-space: nowrap; }
    .crowd-badge {
      background: #EA580C; color: #FFFFFF; font-weight: 800; font-size: 11px;
      padding: 2px 8px; border-radius: 999px; white-space: nowrap;
    }
    .crowd-crit .crowd-badge { background: #DC2626; }
    .crowd-names { min-width: 0; overflow-wrap: anywhere; color: var(--text); }
    .crowd-names span { color: var(--text-muted); opacity: 1 !important; }
    @media (max-width: 520px) {
      .crowd-row { grid-template-columns: 1fr auto; }
      .crowd-names { grid-column: 1 / -1; font-size: 12px; }
    }

    /* Bandeau résumé compact */
    .summary-strip {
      background: #FFFFFF;
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 10px 14px;
      margin-bottom: 12px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }

    .summary-left {
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }

    .avatar-sm {
      width: 32px;
      height: 32px;
      border-radius: 8px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-weight: 800;
      font-size: 12px;
      color: #fff;
      flex-shrink: 0;
    }

    .summary-title {
      font-size: 14px;
      font-weight: 800;
      color: #0F172A;
    }

    .summary-sub {
      font-size: 12.5px;
      color: var(--text-muted);
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
    }

    .summary-stats {
      display: flex;
      align-items: center;
      gap: 14px;
      font-size: 12.5px;
      color: var(--text-muted);
      flex-wrap: wrap;
    }

    .summary-stats strong {
      color: #0F172A;
      font-weight: 800;
    }

    /* Sélecteur de planning interne bien en évidence */
    .interne-picker-wrap {
      width: 100%;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .interne-picker-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      flex-wrap: wrap;
    }

    .interne-picker-title {
      font-size: 13.5px;
      font-weight: 800;
      color: #0F172A;
      display: flex;
      align-items: center;
      gap: 6px;
    }

    .interne-picker-all-btn {
      border: 1.5px solid #CBD5E1;
      background: #F8FAFC;
      color: #334155;
      padding: 6px 12px;
      border-radius: 9px;
      font-size: 12.5px;
      font-weight: 700;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: all 0.15s ease;
    }

    .interne-picker-all-btn:hover {
      background: #E2E8F0;
      border-color: #94A3B8;
    }

    .interne-picker-all-btn.active {
      background: #0284C7;
      border-color: #0284C7;
      color: #FFFFFF;
      box-shadow: 0 2px 6px rgba(2, 132, 199, 0.25);
    }

    .interne-picker-grid {
      display: grid;
      grid-template-columns: repeat(6, minmax(0, 1fr));
      gap: 8px;
      width: 100%;
    }

    .interne-pick-btn {
      border: 1.5px solid #CBD5E1;
      background: #F8FAFC;
      color: #0F172A;
      padding: 9px 10px;
      border-radius: 10px;
      font-size: 13.5px;
      font-weight: 800;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      transition: all 0.15s ease;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
      min-width: 0;
    }

    .interne-pick-btn:hover {
      background: #F0F9FF;
      border-color: #0284C7;
      transform: translateY(-1px);
    }

    .interne-pick-btn.active {
      background: #E0F2FE;
      border-color: #0284C7;
      color: #0369A1;
      box-shadow: 0 0 0 1.5px #0284C7, 0 3px 8px rgba(2, 132, 199, 0.18);
    }

    .interne-pick-avatar {
      width: 24px;
      height: 24px;
      border-radius: 7px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      font-size: 10.5px;
      font-weight: 800;
      color: #FFFFFF;
      flex-shrink: 0;
    }

    .interne-pick-name {
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .interne-moi-tous-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
      width: 100%;
    }

    .profile-modal-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
      margin: 10px 0 12px;
    }

    .profile-choice-btn {
      border: 1.5px solid #CBD5E1;
      background: #F8FAFC;
      color: #0F172A;
      padding: 12px 12px;
      border-radius: 11px;
      font-size: 13.5px;
      font-weight: 800;
      cursor: pointer;
      display: flex;
      align-items: center;
      gap: 10px;
      text-align: left;
      transition: all 0.15s ease;
    }

    .profile-choice-btn:hover {
      background: #F0F9FF;
      border-color: #0284C7;
      transform: translateY(-1px);
    }

    .profile-choice-btn.active {
      background: #E0F2FE;
      border-color: #0284C7;
      color: #0369A1;
      box-shadow: 0 0 0 1.5px #0284C7;
    }

    .profile-chef-btn {
      width: 100%;
      border: 2px solid #0284C7;
      background: linear-gradient(135deg, #F0F9FF 0%, #E0F2FE 100%);
      color: #0369A1;
      padding: 13px 14px;
      border-radius: 12px;
      font-size: 13.5px;
      font-weight: 800;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      text-align: left;
      transition: all 0.15s ease;
    }

    .profile-chef-btn:hover {
      background: #BAE6FD;
      border-color: #0369A1;
    }

    .profile-chef-btn.active {
      background: #0284C7;
      border-color: #0284C7;
      color: #FFFFFF;
    }

    @media (max-width: 768px) {
      .interne-picker-grid {
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 6px;
      }
      .interne-pick-btn {
        padding: 8px 6px;
        font-size: 12.5px;
        gap: 6px;
      }
      .interne-pick-avatar {
        width: 22px;
        height: 22px;
        font-size: 10px;
      }
    }

    /* Onglets principaux courts et lisibles */
    .main-tabs {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 4px;
      background: #E2E8F0;
      padding: 4px;
      border-radius: 11px;
      margin-bottom: 12px;
    }

    .tab-btn {
      border: none;
      background: transparent;
      color: #475569;
      padding: 8px 6px;
      border-radius: 8px;
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
      text-align: center;
      transition: all 0.15s ease;
    }

    .tab-btn.active {
      background: #FFFFFF;
      color: #0F172A;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.08);
    }

    /* Barre d'outils du planning */
    .planning-toolbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 10px;
    }

    .segmented {
      display: inline-flex;
      background: #E2E8F0;
      border-radius: 9px;
      padding: 3px;
      gap: 2px;
    }

    .seg-btn {
      border: none;
      background: transparent;
      color: #475569;
      padding: 6px 11px;
      border-radius: 7px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
    }

    .seg-btn.active {
      background: #FFFFFF;
      color: #0F172A;
      font-weight: 700;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.06);
    }

    .date-nav {
      display: flex;
      align-items: center;
      gap: 6px;
    }

    .date-label {
      font-size: 13.5px;
      font-weight: 800;
      min-width: 150px;
      text-align: center;
    }

    /* Jours de la semaine : Lun-Ven en grand + Sam/Dim en petit avec juste les gardes */
    .day-strip {
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr)) repeat(2, minmax(0, 0.74fr));
      gap: 5px;
      margin-bottom: 10px;
      align-items: stretch;
    }

    .day-pill {
      padding: 6px 4px;
      border-radius: 9px;
      background: #FFFFFF;
      border: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 2px;
      cursor: pointer;
      font-size: 12px;
      font-weight: 700;
      text-align: center;
      min-width: 0;
    }

    .day-pill .dp-top {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 3px;
      white-space: nowrap;
      line-height: 1.15;
    }

    .day-pill .dp-dow {
      font-weight: 800;
      color: #0F172A;
    }

    .day-pill .dp-date {
      font-weight: 700;
      color: #475569;
      font-size: 11px;
    }

    .day-pill .dp-sub {
      font-size: 9.5px;
      font-weight: 700;
      color: #64748B;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      max-width: 100%;
      line-height: 1.1;
    }

    .day-pill.weekend-pill {
      padding: 4px 2px;
      background: #FFF5F5;
      border: 1px dashed #FCA5A5;
      border-radius: 8px;
    }

    .day-pill.weekend-pill .dp-dow {
      font-size: 9.5px;
      color: #991B1B;
      text-transform: uppercase;
    }

    .day-pill.weekend-pill .dp-date {
      font-size: 9px;
      color: #B91C1C;
    }

    .day-pill.weekend-pill .dp-garde {
      font-size: 9.5px;
      font-weight: 800;
      color: #B91C1C;
      background: #FEE2E2;
      border-radius: 4px;
      padding: 1px 4px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      max-width: 100%;
      line-height: 1.15;
    }

    .day-pill.active {
      background: #E0F2FE;
      border-color: var(--primary);
      border-style: solid;
      color: #0369A1;
      box-shadow: 0 0 0 1px var(--primary);
    }

    .day-pill.active .dp-dow,
    .day-pill.active .dp-date {
      color: #0369A1;
    }

    /* Bandeau compact Samedi & Dimanche (Gardes uniquement) */
    .weekend-gardes-compact {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 6px;
      padding: 7px 10px;
      background: #FFF5F5;
      border-top: 1px dashed #FCA5A5;
    }

    .weekend-garde-mini {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      padding: 4px 8px;
      border-radius: 7px;
      background: #FFFFFF;
      border: 1px solid #FECACA;
      font-size: 11px;
      cursor: pointer;
      min-width: 0;
    }

    .weekend-garde-mini .wg-day {
      font-weight: 800;
      color: #7F1D1D;
      font-size: 10.5px;
      white-space: nowrap;
    }

    .weekend-garde-mini .wg-doc {
      font-weight: 800;
      color: #B91C1C;
      background: #FEE2E2;
      padding: 1px 6px;
      border-radius: 5px;
      font-size: 10.5px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    /* Grille 5 colonnes Lun-Ven pour Mon Planning */
    .perso-week-grid {
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 10px;
    }

    .perso-day-card {
      margin: 0;
      padding: 12px 10px;
      border-radius: 12px;
      background: #FFFFFF;
      border: 1.5px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: 10px;
      cursor: default;
      transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }

    .perso-day-card:hover {
      border-color: #94A3B8;
    }

    .perso-day-card.active-day {
      background: #F0F9FF;
      border-color: var(--primary);
      box-shadow: 0 0 0 1px var(--primary);
    }

    .perso-day-card.garde-day {
      background: #FFFDFD;
      border-color: #FCA5A5;
    }

    .perso-day-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      padding-bottom: 8px;
      border-bottom: 1px solid #E2E8F0;
    }

    .perso-day-title {
      display: flex;
      align-items: baseline;
      gap: 5px;
    }

    .perso-day-dow {
      font-size: 13.5px;
      font-weight: 800;
      color: #0F172A;
    }

    .perso-day-date {
      font-size: 12px;
      font-weight: 700;
      color: #64748B;
    }

    .perso-day-card.active-day .perso-day-dow,
    .perso-day-card.active-day .perso-day-date {
      color: #0369A1;
    }

    .perso-day-slots {
      display: flex;
      flex-direction: column;
      gap: 8px;
      flex: 1;
    }

    .perso-slot-block {
      display: flex;
      flex-direction: column;
      gap: 3px;
    }

    .perso-slot-label {
      font-size: 10px;
      font-weight: 800;
      color: #64748B;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }

    .perso-vac-pill {
      display: flex !important;
      align-items: center;
      justify-content: center;
      gap: 6px;
      width: 100%;
      padding: 8px 8px !important;
      font-size: 13px !important;
      font-weight: 800 !important;
      border-radius: 8px !important;
      text-align: center;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .perso-chef-initials {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      padding: 1px 5px;
      border-radius: 4px;
      font-size: 10.5px;
      font-weight: 800;
      line-height: 1.25;
      background: rgba(15, 23, 42, 0.11);
      color: inherit;
      letter-spacing: 0.02em;
      flex-shrink: 0;
    }

    .perso-garde-pill {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 4px;
      padding: 3px 8px;
      border-radius: 999px;
      font-size: 10.5px;
      font-weight: 800;
      background: #FEE2E2;
      color: #B91C1C;
      border: 1px solid #FCA5A5;
      white-space: nowrap;
    }

    /* Badges de postes */
    .poste-pill {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 3px 8px;
      border-radius: 6px;
      font-size: 11.5px;
      font-weight: 700;
      border: 1px solid transparent;
      white-space: nowrap;
    }

    .poste-tdm { background: #FEF3C7; color: #B45309; border-color: #FCD34D; }
    .poste-tdm-sau { background: #FEF3C7; color: #B45309; border-color: #FCD34D; }
    .poste-achard { background: #FFEDD5; color: #C2410C; border-color: #FDBA74; }
    .poste-tdm-ollier { background: #E0F2FE; color: #0369A1; border-color: #7DD3FC; }
    .poste-irm { background: #F3E8FF; color: #6D28D9; border-color: #D8B4FE; }
    .poste-echo { background: #CCFBF1; color: #0F766E; border-color: #5EEAD4; }
    .poste-gestes { background: #FFE4E6; color: #BE123C; border-color: #FDA4AF; }
    .poste-cs { background: #DBEAFE; color: #1D4ED8; border-color: #93C5FD; }
    .poste-lecture { background: #E0E7FF; color: #4338CA; border-color: #A5B4FC; }
    .poste-off { background: #F1F5F9; color: #475569; border-color: #CBD5E1; }
    .poste-vac { background: #DCFCE7; color: #15803D; border-color: #86EFAC; }
    .poste-rg { background: #FEE2E2; color: #B91C1C; border-color: #FCA5A5; }
    .poste-closed {
      background: #FEF2F2;
      color: #B91C1C;
      border: 1px dashed #EF4444;
      font-weight: 700;
    }

    .tag-sm {
      display: inline-block;
      padding: 1px 5px;
      border-radius: 4px;
      font-size: 9.5px;
      font-weight: 800;
      background: #EDE9FE;
      color: #6D28D9;
      text-transform: uppercase;
    }

    .tag-dj {
      display: inline-block;
      padding: 1px 5px;
      border-radius: 4px;
      font-size: 9.5px;
      font-weight: 800;
      background: #DCFCE7;
      color: #15803D;
      border: 1px solid #86EFAC;
      text-transform: uppercase;
    }

    .pres-type-switcher {
      display: inline-flex;
      background: #F1F5F9;
      border: 1px solid #CBD5E1;
      border-radius: 7px;
      padding: 2px;
      gap: 2px;
      margin-top: 4px;
    }

    .pres-type-btn {
      border: none;
      background: transparent;
      color: #475569;
      padding: 3px 7px;
      border-radius: 5px;
      font-size: 10.5px;
      font-weight: 700;
      cursor: pointer;
      white-space: nowrap;
      transition: all 0.12s ease;
    }

    .pres-type-btn:hover {
      background: #E2E8F0;
      color: #0F172A;
    }

    .pres-type-btn.active-cas {
      background: #F3E8FF;
      color: #6D28D9;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08);
    }

    .pres-type-btn.active-biblio {
      background: #FEF3C7;
      color: #B45309;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08);
    }

    .pres-type-btn.active-cours {
      background: #DBEAFE;
      color: #1D4ED8;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08);
    }

    .tag-binome {
      display: inline-block;
      padding: 1px 5px;
      border-radius: 4px;
      font-size: 9.5px;
      font-weight: 700;
      background: #FEF3C7;
      color: #B45309;
    }

    /* Cartes & Tableaux */
    .card {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px;
      margin-bottom: 12px;
    }

    .card-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 10px;
      flex-wrap: wrap;
    }

    .card-title {
      font-size: 14px;
      font-weight: 800;
      color: #0F172A;
    }

    .week-table-wrap {
      overflow-x: auto;
      border-radius: 10px;
      border: 1px solid var(--border);
    }

    table.planning-table {
      width: 100%;
      border-collapse: collapse;
      min-width: 640px;
      background: #FFFFFF;
    }

    table.planning-table.week-5col {
      table-layout: fixed;
      min-width: 0;
      width: 100%;
    }

    table.planning-table.week-5col th.col-poste {
      width: 140px;
      vertical-align: middle;
    }

    table.planning-table.week-5col th.th-day-col {
      padding: 4px;
      background: #F1F5F9;
      vertical-align: middle;
      text-transform: none;
    }

    table.planning-table.week-5col th.th-day-col .day-pill {
      width: 100%;
      height: 100%;
      margin: 0;
      box-sizing: border-box;
      transition: all 0.12s ease;
    }

    table.planning-table.week-5col th.th-day-col .day-pill:hover {
      border-color: var(--primary);
      background: #F0F9FF;
    }

    table.planning-table.week-5col th.th-day-col .day-pill.active:hover {
      background: #E0F2FE;
    }

    .weekend-garde-mini:hover {
      border-color: #F87171;
      background: #FFF1F2;
    }

    .weekend-garde-mini.active {
      background: #E0F2FE;
      border-color: var(--primary);
      box-shadow: 0 0 0 1px var(--primary);
    }

    table.planning-table th,
    table.planning-table td {
      border-bottom: 1px solid var(--border);
      border-right: 1px solid var(--border);
      padding: 7px 9px;
      text-align: left;
      vertical-align: top;
      font-size: 12px;
    }

    table.planning-table th {
      background: #F8FAFC;
      color: #475569;
      font-weight: 700;
      font-size: 11px;
      text-transform: uppercase;
    }

    table.planning-table tr.period-divider td {
      background: #F1F5F9;
      color: #0F172A;
      font-weight: 800;
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.03em;
      padding: 5px 10px;
    }

    .poste-cell-wrap {
      display: flex;
      flex-direction: column;
      align-items: flex-start;
      gap: 2px;
    }

    .poste-horaire-sub {
      font-size: 10px;
      font-weight: 600;
      color: #64748B;
      line-height: 1.15;
      padding-left: 2px;
    }

    .interne-badge {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 3px 7px;
      border-radius: 6px;
      font-size: 11.5px;
      font-weight: 600;
      margin: 2px 3px 2px 0;
      background: #F8FAFC;
      color: #0F172A;
      border: 1px solid #CBD5E1;
      cursor: default;
    }
    .interne-badge:hover {
      background: #E2E8F0;
    }

    .interne-badge.highlight-me {
      background: #E0F2FE;
      color: #0369A1;
      border-color: var(--primary);
      font-weight: 800;
    }

    /* Grille mois */
    .month-grid {
      display: grid;
      grid-template-columns: repeat(5, 1fr);
      gap: 8px;
    }

    /* ADAPTATION MOBILE : Semaine Lun-Ven entière à l'écran + Sam/Dim en petit avec juste les gardes */
    @media (max-width: 768px) {
      .container {
        padding: 8px 6px calc(var(--safe-bottom) + 74px);
      }
      .top-header {
        padding: 8px 10px;
      }
      .brand-title {
        font-size: 13.5px;
      }
      .brand-sub {
        display: none;
      }
      .brand > div:not(.brand-logo) {
        display: none;
      }
      .header-actions {
        gap: 5px;
        min-width: 0;
      }
      .header-actions .btn {
        padding: 6px 8px;
        font-size: 11.5px;
        white-space: nowrap;
      }
      .summary-strip {
        padding: 8px 10px;
        gap: 8px;
      }
      .main-tabs {
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 2px;
        padding: 3px;
      }
      .tab-btn {
        font-size: 11px;
        padding: 6px 2px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .planning-toolbar {
        gap: 5px;
      }
      .seg-btn {
        padding: 5px 7px;
        font-size: 11px;
      }
      .date-label {
        font-size: 12px;
        min-width: 115px;
      }
      .day-strip {
        grid-template-columns: repeat(5, minmax(0, 1fr)) repeat(2, minmax(0, 0.72fr));
        gap: 3px;
        margin-bottom: 8px;
      }
      .day-pill {
        padding: 4px 2px;
        border-radius: 7px;
        font-size: 10.5px;
      }
      .day-pill .dp-top {
        flex-direction: column;
        gap: 0px;
      }
      .day-pill .dp-dow {
        font-size: 10px;
      }
      .day-pill .dp-date {
        font-size: 9.5px;
      }
      .day-pill .dp-sub {
        font-size: 8px;
      }
      .day-pill.weekend-pill {
        padding: 3px 1px;
      }
      .day-pill.weekend-pill .dp-dow {
        font-size: 8.5px;
      }
      .day-pill.weekend-pill .dp-date {
        font-size: 8px;
      }
      .day-pill.weekend-pill .dp-garde {
        font-size: 8px;
        padding: 1px 2px;
      }
      table.planning-table.week-5col th.col-poste {
        width: 54px;
      }
      table.planning-table.week-5col th.th-day-col {
        padding: 2px 1.5px;
      }
      table.planning-table.week-5col th,
      table.planning-table.week-5col td {
        padding: 4px 2px;
        font-size: 9.5px;
        word-break: normal;
        overflow-wrap: anywhere;
        hyphens: auto;
      }
      table.planning-table.week-5col th {
        font-size: 9.5px;
        text-align: center;
      }
      table.planning-table.week-5col tr.period-divider td {
        font-size: 9.5px;
        padding: 4px 6px;
      }
      table.planning-table.week-5col .poste-pill {
        font-size: 8.5px;
        padding: 2px 3.5px;
        white-space: normal;
        line-height: 1.1;
      }
      table.planning-table.week-5col .poste-horaire-sub {
        font-size: 7.5px !important;
        line-height: 1.05;
        margin-top: 1px;
      }
      /* Prénoms toujours sur une seule ligne : badge pleine largeur, tags masqués */
      table.planning-table.week-5col .interne-badge {
        display: flex;
        font-size: 8.5px;
        padding: 2px 2px;
        gap: 2px;
        margin: 0 0 2px 0;
        max-width: 100%;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        line-height: 1.15;
        letter-spacing: -0.01em;
      }
      table.planning-table.week-5col .interne-badge > span:first-of-type:not(.drag-grip),
      table.planning-table.week-5col .interne-badge .drag-grip + span {
        width: 4px !important;
        height: 4px !important;
        flex-shrink: 0;
      }
      table.planning-table.week-5col .interne-badge .tag-sm,
      table.planning-table.week-5col .interne-badge .tag-dj,
      table.planning-table.week-5col .interne-badge .tag-binome,
      table.planning-table.week-5col .interne-badge .drag-grip {
        display: none;
      }
      table.planning-table.week-5col .garde-dr {
        display: none;
      }
      table.planning-table.week-5col .garde-name {
        display: block;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        font-size: 8.5px;
      }
      .perso-week-grid {
        grid-template-columns: 1fr;
        gap: 8px;
      }
      .perso-week-grid .perso-day-card {
        padding: 10px 12px !important;
        border-radius: 10px !important;
        gap: 8px !important;
      }
      .perso-week-grid .perso-day-slots {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 8px;
      }
      .perso-week-grid .perso-day-card .perso-vac-pill {
        font-size: 12.5px !important;
        padding: 7px 8px !important;
        white-space: nowrap !important;
      }
      .weekend-gardes-compact {
        padding: 5px 6px;
        gap: 4px;
      }
      .weekend-garde-mini {
        padding: 3px 6px;
        font-size: 9.5px;
      }
      .weekend-garde-mini .wg-day,
      .weekend-garde-mini .wg-doc {
        font-size: 9.5px;
      }
      .month-grid {
        grid-template-columns: repeat(2, 1fr);
      }
    }

    .month-cell {
      background: #FFFFFF;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 8px;
      min-height: 92px;
      display: flex;
      flex-direction: column;
      gap: 4px;
      cursor: pointer;
    }

    .month-cell:hover {
      border-color: var(--primary);
    }

    .month-cell.today {
      border-color: var(--primary);
      background: #F0F9FF;
    }

    /* Modales */
    .modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(15, 23, 42, 0.45);
      backdrop-filter: blur(3px);
      z-index: 300;
      display: none;
      align-items: center;
      justify-content: center;
      padding: 16px;
    }

    .modal-backdrop.open {
      display: flex;
    }

    /* Alerte vacations sans interne */
    .unc-box { max-width: 460px; border: 2px solid #F59E0B; }
    .unc-title { font-size: 17px; font-weight: 800; color: #B45309; margin-bottom: 6px; }
    .unc-sub { font-size: 13px; line-height: 1.4; color: var(--text-muted); margin-bottom: 12px; }
    .unc-list { display: flex; flex-direction: column; gap: 6px; }
    .unc-when { font-size: 13px; font-weight: 700; color: #0F172A; }
    .unc-compact { display: flex; flex-direction: column; gap: 4px; font-size: 12.5px; line-height: 1.35; padding: 8px 10px; border-radius: 9px; background: #FFFBEB; border: 1px solid #FCD34D; }
    html[data-theme="dark"] .unc-compact { background: rgba(245, 158, 11, 0.12); border-color: rgba(245, 158, 11, 0.5); }
    html[data-theme="dark"] .unc-when { color: #F1F5F9; }
    .unc-day { font-size: 12px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.4px; margin-bottom: 4px; }
    .unc-row { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; padding: 8px 10px; border-radius: 9px; background: #FFFBEB; border: 1px solid #FCD34D; margin-bottom: 4px; }
    .unc-row.irm { background: #FEF2F2; border-color: #F87171; }
    .unc-poste { font-weight: 800; font-size: 14px; color: #0F172A; }
    .unc-doc { font-size: 12px; color: #475569; }
    .unc-actions { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 8px; margin: 14px -16px -16px; padding: 12px 16px calc(12px + env(safe-area-inset-bottom)); position: sticky; bottom: -16px; background: inherit; border-top: 1px solid var(--border); }
    .unc-actions .btn { touch-action: manipulation; }
    .unc-force { background: #B45309 !important; border-color: #B45309 !important; }
    html[data-theme="dark"] .unc-row { background: rgba(245, 158, 11, 0.12); border-color: rgba(245, 158, 11, 0.5); }
    html[data-theme="dark"] .unc-row.irm { background: rgba(248, 113, 113, 0.14); border-color: rgba(248, 113, 113, 0.6); }
    html[data-theme="dark"] .unc-poste { color: #F1F5F9; }
    html[data-theme="dark"] .unc-doc { color: #CBD5E1; }
    html[data-theme="dark"] .unc-title { color: #FBBF24; }

    .modal-box {
      background: #FFFFFF;
      border: 1px solid var(--border);
      border-radius: 14px;
      width: 100%;
      max-width: 480px;
      max-height: 90vh;
      overflow-y: auto;
      padding: 16px;
      box-shadow: 0 16px 40px rgba(15, 23, 42, 0.18);
    }

    .action-choice-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
    }

    .choice-btn {
      border: 1px solid var(--border);
      background: #F8FAFC;
      border-radius: 10px;
      padding: 12px 10px;
      text-align: left;
      cursor: pointer;
      transition: all 0.15s ease;
    }

    .choice-btn:hover {
      background: #E0F2FE;
      border-color: var(--primary);
    }

    .choice-btn strong {
      display: block;
      font-size: 13px;
      color: #0F172A;
      margin-bottom: 2px;
    }

    .choice-btn span {
      font-size: 11.5px;
      color: var(--text-muted);
    }

    .form-group {
      margin-bottom: 10px;
    }

    .form-group label {
      display: block;
      font-size: 12px;
      font-weight: 700;
      color: var(--text-muted);
      margin-bottom: 4px;
    }

    .form-control {
      width: 100%;
      padding: 8px 10px;
      border-radius: 8px;
      border: 1px solid #CBD5E1;
      background: #F8FAFC;
      color: #0F172A;
      font-size: 13px;
      font-family: inherit;
    }

    .note-box {
      padding: 8px 11px;
      border-radius: 8px;
      font-size: 12px;
      margin-bottom: 10px;
      background: #F1F5F9;
      color: #334155;
      border: 1px solid #CBD5E1;
    }

    .toast {
      position: fixed;
      bottom: calc(var(--safe-bottom) + 18px);
      left: 50%;
      transform: translateX(-50%);
      background: #0F172A;
      color: #FFFFFF;
      font-weight: 700;
      font-size: 12.5px;
      padding: 8px 16px;
      border-radius: 999px;
      z-index: 400;
      display: none;
    }

    /* Mode Chef de Planning & Drag and Drop */
    .btn-chef-lock {
      border-color: #CBD5E1;
      background: #F8FAFC;
      color: #334155;
    }
    .btn-chef-lock.unlocked {
      background: #FEF3C7;
      border-color: #F59E0B;
      color: #92400E;
      font-weight: 800;
      box-shadow: 0 0 0 2px rgba(245, 158, 11, 0.2);
    }

    .chef-mode-banner {
      background: linear-gradient(90deg, #FEF3C7 0%, #FFFBEB 100%);
      border: 1.5px solid #F59E0B;
      border-radius: 12px;
      padding: 10px 14px;
      margin-bottom: 12px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }

    .chef-mode-title {
      font-size: 13.5px;
      font-weight: 800;
      color: #92400E;
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .chef-mode-sub {
      font-size: 12px;
      color: #B45309;
      margin-top: 2px;
    }

    .chef-mode-actions {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }

    .interne-badge.draggable-interne {
      cursor: grab;
      border: 1.5px solid #94A3B8;
      background: #FFFFFF;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.08);
      user-select: none;
      -webkit-user-select: none;
      transition: transform 0.12s ease, box-shadow 0.12s ease, border-color 0.12s ease;
    }
    .interne-badge.draggable-interne:hover {
      border-color: var(--primary);
      background: #F0F9FF;
      transform: translateY(-1px);
      box-shadow: 0 3px 6px rgba(2, 132, 199, 0.16);
    }
    .interne-badge.draggable-interne:active {
      cursor: grabbing;
    }
    .interne-badge.dragging {
      opacity: 0.45;
      transform: scale(0.96);
      border-style: dashed;
    }
    .interne-badge.selected-for-move {
      background: #FEF3C7 !important;
      border: 2px solid #D97706 !important;
      color: #92400E !important;
      box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.28);
      font-weight: 800;
    }

    .drag-grip {
      font-size: 11px;
      color: #64748B;
      margin-right: 1px;
      letter-spacing: -1px;
      font-weight: 900;
    }

    td.drop-zone-cell {
      transition: background 0.12s ease, outline 0.12s ease;
      position: relative;
      min-height: 38px;
    }
    td.drop-zone-cell.drag-over {
      background: #E0F2FE !important;
      outline: 2px dashed #0284C7;
      outline-offset: -2px;
    }
    td.drop-zone-cell.tap-target-ready {
      cursor: pointer;
    }
    td.drop-zone-cell.tap-target-ready:hover {
      background: #FEF3C7 !important;
      outline: 1.5px dashed #D97706;
      outline-offset: -2px;
    }

    /* Pastilles de notification & Espace Chef simplifié */
    .notif-badge {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-width: 18px;
      height: 18px;
      padding: 0 5px;
      border-radius: 999px;
      background: #DC2626;
      color: #FFFFFF;
      font-size: 10.5px;
      font-weight: 800;
      line-height: 1;
      margin-left: 4px;
    }

    .notif-badge.warn {
      background: #D97706;
    }

    .chef-simple-panel {
      background: #FFFFFF;
      border: 1.5px solid #CBD5E1;
      border-left: 4px solid #0284C7;
      border-radius: 12px;
      padding: 10px 14px;
      margin-bottom: 12px;
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.05);
    }

    .chef-simple-panel.unlocked {
      border-left-color: #D97706;
    }

    .chef-simple-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
    }

    .chef-simple-title {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      font-size: 13.5px;
      font-weight: 800;
      color: #0F172A;
    }

    .chef-simple-actions {
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
    }

    .chef-simple-empty {
      font-size: 12px;
      color: #15803D;
      font-weight: 600;
      margin-top: 6px;
      padding-top: 6px;
      border-top: 1px solid #F1F5F9;
    }

    .chef-simple-list {
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin-top: 8px;
      padding-top: 8px;
      border-top: 1px solid #E2E8F0;
    }

    .chef-simple-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
      padding: 7px 10px;
      border-radius: 8px;
      background: #F8FAFC;
      border: 1px solid #E2E8F0;
      font-size: 12px;
    }

    .chef-simple-row-left {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      color: #1E293B;
      line-height: 1.35;
    }

    .chef-row-tag {
      display: inline-block;
      padding: 2px 7px;
      border-radius: 5px;
      font-size: 10px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.02em;
      white-space: nowrap;
    }
    .chef-row-tag.warn {
      background: #FEF3C7;
      color: #92400E;
      border: 1px solid #FDE68A;
    }
    .chef-row-tag.info {
      background: #E0F2FE;
      color: #0369A1;
      border: 1px solid #BAE6FD;
    }
    .chef-row-tag.danger {
      background: #FEE2E2;
      color: #B91C1C;
      border: 1px solid #FECACA;
    }

    .chef-decision-btns {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 5px;
    }

    .btn-approve {
      background: #16A34A;
      border: 1px solid #15803D;
      color: #FFFFFF;
      font-weight: 700;
      font-size: 11px;
      padding: 4px 9px;
      border-radius: 6px;
      cursor: pointer;
    }\n    .btn-approve:hover {
      background: #15803D;
      border-color: #166534;
      color: #FFFFFF;
    }

    .btn-reject {
      background: #FEF2F2;
      border: 1px solid #FCA5A5;
      color: #B91C1C;
      font-weight: 700;
      font-size: 11px;
      padding: 4px 9px;
      border-radius: 6px;
      cursor: pointer;
    }
    .btn-reject:hover {
      background: #FEE2E2;
      border-color: #F87171;
      color: #991B1B;
    }

    .btn-decide {
      background: #EFF6FF;
      border: 1px solid #93C5FD;
      color: #1D4ED8;
      font-weight: 700;
      font-size: 11px;
      padding: 4px 8px;
      border-radius: 6px;
      cursor: pointer;
    }
    .btn-decide:hover {
      background: #DBEAFE;
      border-color: #3B82F6;
    }

    .day-pill.blocking-day {
      border-color: #DC2626 !important;
      background: #FEF2F2;
    }

    td.cell-blocking-alert {
      background: #FEF2F2 !important;
      outline: 1.5px dashed #DC2626;
      outline-offset: -2px;
    }

    td.cell-mandatory-vacation {
      background: #FFF5F5;
      box-shadow: inset 3px 0 0 #FCA5A5;
    }

    td.cell-chef-without-interne {
      background: #FEF3C7 !important;
      box-shadow: inset 3px 0 0 #F59E0B;
    }

    .poste-pill.poste-mandatory-slot {
      box-shadow: 0 0 0 1.5px #FCA5A5;
      background: #FFF1F2;
      color: #9F1239;
      border-color: #FECDD3;
    }

    .mandatory-dot {
      display: inline-block;
      width: 5px;
      height: 5px;
      border-radius: 50%;
      background: #F87171;
      flex-shrink: 0;
    }

    .status-pill-pending {
      display: inline-block;
      padding: 2px 7px;
      border-radius: 999px;
      font-size: 10.5px;
      font-weight: 800;
      background: #FEF3C7;
      color: #92400E;
      border: 1px solid #FCD34D;
      white-space: nowrap;
    }
    .status-pill-approved {
      display: inline-block;
      padding: 2px 7px;
      border-radius: 999px;
      font-size: 10.5px;
      font-weight: 800;
      background: #DCFCE7;
      color: #166534;
      border: 1px solid #86EFAC;
      white-space: nowrap;
    }
    .status-pill-rejected {
      display: inline-block;
      padding: 2px 7px;
      border-radius: 999px;
      font-size: 10.5px;
      font-weight: 800;
      background: #F1F5F9;
      color: #64748B;
      border: 1px solid #CBD5E1;
      text-decoration: line-through;
      white-space: nowrap;
    }

    .week-status-strip {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      flex-wrap: wrap;
      padding: 6px 12px;
      border-radius: 9px;
      margin-bottom: 8px;
      font-size: 11.5px;
      font-weight: 700;
      border: 1px solid #CBD5E1;
      background: #F8FAFC;
      color: #334155;
    }

    .week-status-strip.locked {
      background: #F0FDF4;
      border-color: #86EFAC;
      color: #166534;
    }

    .btn-fix-week {
      background: #16A34A;
      border: 1px solid #15803D;
      color: #FFFFFF;
      font-weight: 700;
      font-size: 11.5px;
      padding: 4px 10px;
      border-radius: 7px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }
    .btn-fix-week:hover {
      background: #15803D;
      border-color: #166534;
      color: #FFFFFF;
    }

    .btn-unfix-week {
      background: #FFFFFF;
      border: 1px solid #F59E0B;
      color: #B45309;
      font-weight: 700;
      font-size: 11px;
      padding: 4px 9px;
      border-radius: 7px;
      cursor: pointer;
    }
    .btn-unfix-week:hover {
      background: #FEF3C7;
    }

    .btn-export-pdf {
      background: #0284C7;
      border: 1px solid #0369A1;
      color: #FFFFFF;
      font-weight: 700;
      font-size: 11.5px;
      padding: 4px 10px;
      border-radius: 7px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 4px;
      transition: background 0.12s ease, border-color 0.12s ease;
    }
    .btn-export-pdf:hover {
      background: #0369A1;
      border-color: #075985;
      color: #FFFFFF;
    }

    /* Résumé Off & Vacations en Mode Chef */
    .chef-offvac-section {
      margin-top: 9px;
      padding-top: 9px;
      border-top: 1px solid #E2E8F0;
    }

    .chef-offvac-bar-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 7px;
      font-size: 11.5px;
      color: #334155;
    }

    .chef-offvac-grid {
      display: grid;
      grid-template-columns: repeat(6, minmax(0, 1fr));
      gap: 6px;
    }

    .chef-offvac-card {
      background: #F8FAFC;
      border: 1px solid #CBD5E1;
      border-radius: 9px;
      padding: 6px 8px;
      display: flex;
      flex-direction: column;
      gap: 4px;
      cursor: pointer;
      transition: border-color 0.12s ease, background 0.12s ease, box-shadow 0.12s ease;
      min-width: 0;
    }

    .chef-offvac-card:hover {
      border-color: var(--primary);
      background: #F0F9FF;
      box-shadow: 0 2px 5px rgba(2, 132, 199, 0.1);
    }

    .chef-offvac-card.warn-quota {
      border-color: #F59E0B;
      background: #FFFBEB;
    }

    .chef-offvac-card.danger-quota {
      border-color: #EF4444;
      background: #FEF2F2;
    }

    .chef-offvac-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      min-width: 0;
    }

    .chef-offvac-name {
      display: flex;
      align-items: center;
      gap: 5px;
      font-weight: 800;
      font-size: 12.5px;
      color: #0F172A;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .chef-offvac-badges {
      display: flex;
      align-items: center;
      gap: 4px;
      flex-wrap: wrap;
    }

    .offvac-pill {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 3px;
      padding: 2px 6.5px;
      border-radius: 6px;
      font-size: 10.5px;
      font-weight: 800;
      white-space: nowrap;
    }

    .offvac-pill.off-ok {
      background: #DCFCE7;
      color: #166534;
      border: 1px solid #86EFAC;
    }

    .offvac-pill.off-warn {
      background: #FEF3C7;
      color: #92400E;
      border: 1px solid #FCD34D;
    }

    .offvac-pill.off-danger {
      background: #FEE2E2;
      color: #991B1B;
      border: 1px solid #FCA5A5;
    }

    .offvac-pill.vac-count {
      background: #E0F2FE;
      color: #0369A1;
      border: 1px solid #BAE6FD;
    }

    .offvac-pill.conges-count {
      background: #F3E8FF;
      color: #6D28D9;
      border: 1px solid #D8B4FE;
    }

    .chef-offvac-slots {
      font-size: 10.5px;
      color: #475569;
      font-weight: 600;
      line-height: 1.3;
      border-top: 1px dashed #E2E8F0;
      padding-top: 4px;
      margin-top: 1px;
    }

    .chef-offvac-sem {
      font-size: 10px;
      color: #64748B;
      border-top: 1px dashed #E2E8F0;
      padding-top: 3px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 4px;
      flex-wrap: wrap;
    }

    .chef-offvac-sem strong {
      color: #1E293B;
      font-weight: 800;
    }

    /* Tableau de décompte de la semaine & du semestre */
    .decompte-card {
      padding: 16px;
    }

    .decompte-quotas-strip {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      padding: 7px 11px;
      margin-bottom: 10px;
      background: #F8FAFC;
      border: 1px solid #E2E8F0;
      border-radius: 8px;
      font-size: 11.5px;
      color: #475569;
    }

    .decompte-quotas-strip strong {
      color: #0F172A;
    }

    .decompte-rule-chip {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 2px 7px;
      border-radius: 999px;
      background: #FFFFFF;
      border: 1px solid #CBD5E1;
      font-size: 11px;
      font-weight: 700;
      color: #334155;
      white-space: nowrap;
    }

    table.decompte-table {
      width: 100%;
      border-collapse: separate;
      border-spacing: 0;
      min-width: 980px;
      background: #FFFFFF;
    }

    table.decompte-table th,
    table.decompte-table td {
      border-bottom: 1px solid #E2E8F0;
      border-right: 1px solid #E2E8F0;
      padding: 8px 7px;
      text-align: center;
      vertical-align: middle;
      font-size: 12px;
    }

    table.decompte-table th:last-child,
    table.decompte-table td:last-child {
      border-right: none;
    }

    table.decompte-table tr.decompte-group-row th {
      padding: 5px 8px;
      font-size: 10.5px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      border-bottom: 1px solid #CBD5E1;
    }

    table.decompte-table tr.decompte-group-row th.grp-synthese {
      background: #EFF6FF;
      color: #1E40AF;
    }

    table.decompte-table tr.decompte-group-row th.grp-tdm {
      background: #FFFBEB;
      color: #92400E;
    }

    table.decompte-table tr.decompte-group-row th.grp-irm {
      background: #FAF5FF;
      color: #6B21A8;
    }

    table.decompte-table tr.decompte-group-row th.grp-clinique {
      background: #F0FDFA;
      color: #115E59;
    }

    table.decompte-table tr.decompte-group-row th.grp-gardes {
      background: #FFF1F2;
      color: #9F1239;
    }

    table.decompte-table tr.decompte-col-row th {
      background: #F8FAFC;
      color: #334155;
      font-weight: 800;
      font-size: 11px;
      text-transform: none;
      white-space: nowrap;
      padding: 7px 7px;
      border-bottom: 2px solid #CBD5E1;
    }

    table.decompte-table th.col-interne-sticky,
    table.decompte-table td.col-interne-sticky {
      position: sticky;
      left: 0;
      z-index: 2;
      text-align: left;
      min-width: 132px;
      padding: 9px 11px;
      border-right: 2px solid #CBD5E1;
      background: #FFFFFF;
    }

    table.decompte-table thead th.col-interne-sticky {
      background: #F1F5F9;
      z-index: 3;
      font-size: 11.5px;
      font-weight: 800;
      color: #0F172A;
      text-transform: uppercase;
      letter-spacing: 0.03em;
      border-bottom: 2px solid #CBD5E1;
    }

    table.decompte-table tbody tr:nth-child(even) {
      background: #FCFDFE;
    }

    table.decompte-table tbody tr:nth-child(even) td.col-interne-sticky {
      background: #F8FAFC;
    }

    table.decompte-table tbody tr:hover td {
      background: #F0F9FF !important;
    }

    table.decompte-table th.grp-end,
    table.decompte-table td.grp-end {
      border-right: 2px solid #CBD5E1;
    }

    table.decompte-table tfoot tr.decompte-total-row td {
      background: #F1F5F9;
      font-weight: 800;
      color: #0F172A;
      border-top: 2px solid #94A3B8;
      border-bottom: none;
      padding: 8px 7px;
      font-size: 12px;
    }

    table.decompte-table tfoot tr.decompte-total-row td.col-interne-sticky {
      background: #E2E8F0;
    }

    .decompte-cell-stack {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 3px;
    }

    .decompte-zero {
      color: #CBD5E1;
      font-weight: 600;
      font-size: 13px;
      user-select: none;
    }

    .decompte-quota-zero {
      display: inline-flex;
      align-items: center;
      padding: 1.5px 6px;
      border-radius: 5px;
      font-size: 10.5px;
      font-weight: 700;
      background: #F8FAFC;
      color: #94A3B8;
      border: 1px solid #E2E8F0;
    }

    .decompte-mod-pill {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-width: 24px;
      padding: 2px 7px;
      border-radius: 6px;
      font-size: 11.5px;
      font-weight: 800;
      border: 1px solid transparent;
      white-space: nowrap;
    }

    .decompte-sub {
      font-size: 10px;
      font-weight: 700;
      color: #64748B;
      white-space: nowrap;
      line-height: 1.15;
    }

    .decompte-slots-wrap {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      gap: 2.5px;
      margin-top: 1px;
      max-width: 125px;
    }

    .decompte-slot-chip {
      display: inline-block;
      padding: 1px 5px;
      border-radius: 4px;
      font-size: 9.5px;
      font-weight: 700;
      white-space: nowrap;
      line-height: 1.25;
      background: #F1F5F9;
      color: #334155;
      border: 1px solid #CBD5E1;
    }

    .decompte-slot-chip.slot-am {
      background: #F0F9FF;
      color: #0369A1;
      border-color: #BAE6FD;
    }

    .decompte-slot-chip.slot-pm {
      background: #EEF2FF;
      color: #4338CA;
      border-color: #C7D2FE;
    }

    .decompte-slot-chip.slot-garde {
      background: #FEF2F2;
      color: #B91C1C;
      border-color: #FECACA;
    }

    @media (max-width: 960px) {
      .chef-offvac-grid {
        grid-template-columns: repeat(3, minmax(0, 1fr));
      }
    }

    @media (max-width: 560px) {
      .chef-offvac-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
    }

    /* Bouton Mode Sombre / Clair */
    .btn-theme-toggle {
      min-width: 34px;
    }

    @media (max-width: 768px) {
      .theme-btn-label {
        display: none;
      }
    }

    /* =========================================================================
     * MODE SOMBRE (DARK MODE)
     * ========================================================================= */
    html[data-theme="dark"] {
      --bg: #0B1120;
      --bg-card: #131C31;
      --bg-elevated: #1E293B;
      --border: #26334D;
      --text: #F1F5F9;
      --text-muted: #94A3B8;
      --primary: #38BDF8;
      --primary-dark: #0284C7;
      color-scheme: dark;
    }

    html[data-theme="dark"] .app-header {
      background: rgba(11, 17, 32, 0.92);
      border-bottom-color: var(--border);
    }

    html[data-theme="dark"] .brand-title,
    html[data-theme="dark"] .summary-title,
    html[data-theme="dark"] .summary-stats strong,
    html[data-theme="dark"] .card-title,
    html[data-theme="dark"] .perso-day-dow,
    html[data-theme="dark"] .day-pill .dp-dow,
    html[data-theme="dark"] .choice-btn strong,
    html[data-theme="dark"] .chef-simple-title,
    html[data-theme="dark"] .chef-offvac-name,
    html[data-theme="dark"] .decompte-quotas-strip strong {
      color: #F8FAFC;
    }

    html[data-theme="dark"] .btn {
      background: #1E293B;
      border-color: #334155;
      color: #E2E8F0;
    }

    html[data-theme="dark"] .btn:hover {
      background: #283548;
      border-color: #475569;
    }

    html[data-theme="dark"] .btn-primary {
      background: #0284C7;
      border-color: #38BDF8;
      color: #FFFFFF;
    }

    html[data-theme="dark"] .btn-primary:hover {
      background: #0369A1;
      border-color: #38BDF8;
      color: #FFFFFF;
    }

    html[data-theme="dark"] .btn-theme-toggle {
      background: #1E293B;
      border-color: #38BDF8;
      color: #FDE047;
    }

    html[data-theme="dark"] .chip {
      background: #1E293B;
      border-color: #334155;
      color: #CBD5E1;
    }

    html[data-theme="dark"] .chip:hover {
      background: #283548;
    }

    html[data-theme="dark"] .chip.active {
      background: rgba(56, 189, 248, 0.18);
      color: #38BDF8;
      border-color: #38BDF8;
    }

    html[data-theme="dark"] .interne-picker-title {
      color: #F8FAFC;
    }

    html[data-theme="dark"] .interne-picker-all-btn {
      background: #1E293B;
      border-color: #334155;
      color: #E2E8F0;
    }

    html[data-theme="dark"] .interne-picker-all-btn:hover {
      background: #283548;
      border-color: #475569;
    }

    html[data-theme="dark"] .interne-picker-all-btn.active {
      background: #0284C7;
      border-color: #38BDF8;
      color: #FFFFFF;
    }

    html[data-theme="dark"] .interne-pick-btn {
      background: #1E293B;
      border-color: #334155;
      color: #F1F5F9;
    }

    html[data-theme="dark"] .interne-pick-btn:hover {
      background: #283548;
      border-color: #38BDF8;
    }

    html[data-theme="dark"] .interne-pick-btn.active {
      background: rgba(2, 132, 199, 0.28);
      border-color: #38BDF8;
      color: #7DD3FC;
      box-shadow: 0 0 0 1.5px #38BDF8;
    }

    html[data-theme="dark"] .profile-choice-btn {
      background: #1E293B;
      border-color: #334155;
      color: #F1F5F9;
    }

    html[data-theme="dark"] .profile-choice-btn:hover {
      background: #283548;
      border-color: #38BDF8;
    }

    html[data-theme="dark"] .profile-choice-btn.active {
      background: rgba(2, 132, 199, 0.28);
      border-color: #38BDF8;
      color: #7DD3FC;
      box-shadow: 0 0 0 1.5px #38BDF8;
    }

    html[data-theme="dark"] .profile-chef-btn {
      background: rgba(2, 132, 199, 0.18);
      border-color: #38BDF8;
      color: #7DD3FC;
    }

    html[data-theme="dark"] .profile-chef-btn:hover {
      background: rgba(2, 132, 199, 0.3);
      border-color: #7DD3FC;
    }

    html[data-theme="dark"] .profile-chef-btn.active {
      background: #0284C7;
      border-color: #38BDF8;
      color: #FFFFFF;
    }

    html[data-theme="dark"] .summary-strip,
    html[data-theme="dark"] .card,
    html[data-theme="dark"] .modal-box {
      background: var(--bg-card);
      border-color: var(--border);
    }

    html[data-theme="dark"] .main-tabs,
    html[data-theme="dark"] .segmented {
      background: #1E293B;
    }

    html[data-theme="dark"] .tab-btn,
    html[data-theme="dark"] .seg-btn {
      color: #94A3B8;
    }

    html[data-theme="dark"] .tab-btn.active,
    html[data-theme="dark"] .seg-btn.active {
      background: #0F172A;
      color: #F8FAFC;
      box-shadow: 0 1px 3px rgba(0, 0, 0, 0.4);
    }

    html[data-theme="dark"] .day-pill {
      background: #1E293B;
      border-color: #334155;
      color: #E2E8F0;
    }

    html[data-theme="dark"] .day-pill .dp-date,
    html[data-theme="dark"] .day-pill .dp-sub {
      color: #94A3B8;
    }

    html[data-theme="dark"] .day-pill.weekend-pill {
      background: rgba(153, 27, 27, 0.22);
      border-color: rgba(248, 113, 113, 0.45);
    }

    html[data-theme="dark"] .day-pill.weekend-pill .dp-dow,
    html[data-theme="dark"] .day-pill.weekend-pill .dp-date {
      color: #FCA5A5;
    }

    html[data-theme="dark"] .day-pill.weekend-pill .dp-garde {
      background: rgba(220, 38, 38, 0.28);
      color: #FECACA;
    }

    html[data-theme="dark"] .day-pill.active {
      background: rgba(2, 132, 199, 0.28);
      border-color: #38BDF8;
      color: #7DD3FC;
      box-shadow: 0 0 0 1px #38BDF8;
    }

    html[data-theme="dark"] .day-pill.active .dp-dow,
    html[data-theme="dark"] .day-pill.active .dp-date {
      color: #7DD3FC;
    }

    html[data-theme="dark"] .weekend-gardes-compact {
      background: rgba(127, 29, 29, 0.2);
      border-top-color: rgba(248, 113, 113, 0.35);
    }

    html[data-theme="dark"] .weekend-garde-mini {
      background: #1E293B;
      border-color: rgba(248, 113, 113, 0.35);
    }

    html[data-theme="dark"] .weekend-garde-mini:hover {
      background: rgba(153, 27, 27, 0.28);
      border-color: #F87171;
    }

    html[data-theme="dark"] .weekend-garde-mini .wg-day {
      color: #FCA5A5;
    }

    html[data-theme="dark"] .weekend-garde-mini .wg-doc {
      background: rgba(220, 38, 38, 0.25);
      color: #FECACA;
    }

    html[data-theme="dark"] .perso-day-card {
      background: #131C31;
      border-color: var(--border);
    }

    html[data-theme="dark"] .perso-day-card:hover {
      border-color: #475569;
    }

    html[data-theme="dark"] .perso-day-card.active-day {
      background: rgba(2, 132, 199, 0.16);
      border-color: #38BDF8;
      box-shadow: 0 0 0 1px #38BDF8;
    }

    html[data-theme="dark"] .perso-day-card.active-day .perso-day-dow,
    html[data-theme="dark"] .perso-day-card.active-day .perso-day-date {
      color: #7DD3FC;
    }

    html[data-theme="dark"] .perso-day-card.garde-day {
      background: rgba(127, 29, 29, 0.16);
      border-color: rgba(248, 113, 113, 0.45);
    }

    html[data-theme="dark"] .perso-day-header {
      border-bottom-color: var(--border);
    }

    html[data-theme="dark"] .perso-garde-pill {
      background: rgba(220, 38, 38, 0.25);
      color: #FECACA;
      border-color: rgba(248, 113, 113, 0.5);
    }

    /* Badges de postes en mode sombre */
    html[data-theme="dark"] .poste-tdm,
    html[data-theme="dark"] .poste-tdm-sau {
      background: rgba(217, 119, 6, 0.22);
      color: #FDE68A;
      border-color: rgba(251, 191, 36, 0.4);
    }
    html[data-theme="dark"] .poste-achard {
      background: rgba(234, 88, 12, 0.22);
      color: #FDBA74;
      border-color: rgba(251, 146, 60, 0.4);
    }
    html[data-theme="dark"] .poste-tdm-ollier {
      background: rgba(2, 132, 199, 0.22);
      color: #7DD3FC;
      border-color: rgba(56, 189, 248, 0.4);
    }
    html[data-theme="dark"] .poste-irm {
      background: rgba(124, 58, 237, 0.25);
      color: #DDD6FE;
      border-color: rgba(167, 139, 250, 0.45);
    }
    html[data-theme="dark"] .poste-echo {
      background: rgba(13, 148, 136, 0.24);
      color: #99F6E4;
      border-color: rgba(45, 212, 191, 0.4);
    }
    html[data-theme="dark"] .poste-gestes {
      background: rgba(225, 29, 72, 0.24);
      color: #FECDD3;
      border-color: rgba(251, 113, 133, 0.45);
    }
    html[data-theme="dark"] .poste-cs {
      background: rgba(37, 99, 235, 0.25);
      color: #BFDBFE;
      border-color: rgba(96, 165, 250, 0.45);
    }
    html[data-theme="dark"] .poste-lecture {
      background: rgba(79, 70, 229, 0.25);
      color: #C7D2FE;
      border-color: rgba(129, 140, 248, 0.45);
    }
    html[data-theme="dark"] .poste-off {
      background: #1E293B;
      color: #94A3B8;
      border-color: #334155;
    }
    html[data-theme="dark"] .poste-vac {
      background: rgba(22, 163, 74, 0.22);
      color: #BBF7D0;
      border-color: rgba(74, 222, 128, 0.4);
    }
    html[data-theme="dark"] .poste-rg {
      background: rgba(220, 38, 38, 0.25);
      color: #FECACA;
      border-color: rgba(248, 113, 113, 0.45);
    }
    html[data-theme="dark"] .poste-closed {
      background: rgba(127, 29, 29, 0.28);
      color: #FCA5A5;
      border-color: #EF4444;
    }

    html[data-theme="dark"] .tag-sm {
      background: rgba(124, 58, 237, 0.28);
      color: #DDD6FE;
    }
    html[data-theme="dark"] .tag-dj {
      background: rgba(22, 163, 74, 0.25);
      color: #BBF7D0;
      border-color: rgba(74, 222, 128, 0.4);
    }
    html[data-theme="dark"] .tag-binome {
      background: rgba(217, 119, 6, 0.25);
      color: #FDE68A;
    }
    html[data-theme="dark"] .perso-chef-initials {
      background: rgba(255, 255, 255, 0.18);
    }

    /* Tableaux du planning en mode sombre */
    html[data-theme="dark"] table.planning-table {
      background: var(--bg-card);
    }

    html[data-theme="dark"] table.planning-table th {
      background: #0F172A;
      color: #94A3B8;
    }

    html[data-theme="dark"] table.planning-table.week-5col th.th-day-col {
      background: #0F172A;
    }

    html[data-theme="dark"] table.planning-table.week-5col th.th-day-col .day-pill:hover {
      background: #283548;
      border-color: #38BDF8;
    }

    html[data-theme="dark"] table.planning-table tr.period-divider td {
      background: #1E293B;
      color: #E2E8F0;
    }

    html[data-theme="dark"] .interne-badge {
      background: #1E293B;
      color: #F1F5F9;
      border-color: #334155;
    }

    html[data-theme="dark"] .interne-badge:hover {
      background: #283548;
    }

    html[data-theme="dark"] .interne-badge.highlight-me {
      background: rgba(2, 132, 199, 0.28);
      color: #7DD3FC;
      border-color: #38BDF8;
    }

    html[data-theme="dark"] .interne-badge.draggable-interne {
      background: #1E293B;
      border-color: #475569;
    }

    html[data-theme="dark"] .interne-badge.draggable-interne:hover {
      background: rgba(2, 132, 199, 0.22);
      border-color: #38BDF8;
    }

    html[data-theme="dark"] td.cell-mandatory-vacation {
      background: rgba(153, 27, 27, 0.12);
      box-shadow: inset 3px 0 0 rgba(248, 113, 113, 0.55);
    }

    html[data-theme="dark"] td.cell-chef-without-interne {
      background: rgba(217, 119, 6, 0.18) !important;
      box-shadow: inset 3px 0 0 #F59E0B;
    }

    html[data-theme="dark"] td.cell-blocking-alert {
      background: rgba(220, 38, 38, 0.22) !important;
      outline-color: #F87171;
    }

    html[data-theme="dark"] td.drop-zone-cell.drag-over {
      background: rgba(2, 132, 199, 0.28) !important;
      outline-color: #38BDF8;
    }

    html[data-theme="dark"] .month-cell {
      background: var(--bg-card);
      border-color: var(--border);
    }

    html[data-theme="dark"] .month-cell.today {
      background: rgba(2, 132, 199, 0.16);
      border-color: #38BDF8;
    }

    /* Modales et formulaires en mode sombre */
    html[data-theme="dark"] .modal-backdrop {
      background: rgba(2, 6, 23, 0.72);
    }

    html[data-theme="dark"] .choice-btn {
      background: #1E293B;
      border-color: #334155;
    }

    html[data-theme="dark"] .choice-btn:hover {
      background: rgba(2, 132, 199, 0.22);
      border-color: #38BDF8;
    }

    html[data-theme="dark"] .form-control {
      background: #0F172A;
      border-color: #334155;
      color: #F1F5F9;
    }

    html[data-theme="dark"] .note-box {
      background: #1E293B;
      border-color: #334155;
      color: #CBD5E1;
    }

    html[data-theme="dark"] .toast {
      background: #38BDF8;
      color: #0F172A;
    }

    /* Espace Chef et Décompte en mode sombre */
    html[data-theme="dark"] .btn-chef-lock {
      background: #1E293B;
      border-color: #334155;
      color: #CBD5E1;
    }

    html[data-theme="dark"] .btn-chef-lock.unlocked {
      background: rgba(217, 119, 6, 0.25);
      border-color: #F59E0B;
      color: #FDE68A;
    }

    html[data-theme="dark"] .chef-simple-panel {
      background: var(--bg-card);
      border-color: #334155;
      border-left-color: #38BDF8;
    }

    html[data-theme="dark"] .chef-simple-panel.unlocked {
      border-left-color: #F59E0B;
    }

    html[data-theme="dark"] .chef-simple-empty {
      color: #4ADE80;
      border-top-color: var(--border);
    }

    html[data-theme="dark"] .chef-simple-list,
    html[data-theme="dark"] .chef-offvac-section {
      border-top-color: var(--border);
    }

    html[data-theme="dark"] .chef-simple-row {
      background: #1E293B;
      border-color: #334155;
    }

    html[data-theme="dark"] .chef-simple-row-left,
    html[data-theme="dark"] .chef-offvac-bar-header {
      color: #E2E8F0;
    }

    html[data-theme="dark"] .chef-offvac-card {
      background: #1E293B;
      border-color: #334155;
    }

    html[data-theme="dark"] .chef-offvac-card:hover {
      background: #283548;
      border-color: #38BDF8;
    }

    html[data-theme="dark"] .chef-offvac-card.warn-quota {
      background: rgba(217, 119, 6, 0.16);
      border-color: #F59E0B;
    }

    html[data-theme="dark"] .chef-offvac-card.danger-quota {
      background: rgba(220, 38, 38, 0.16);
      border-color: #EF4444;
    }

    html[data-theme="dark"] .chef-offvac-slots,
    html[data-theme="dark"] .chef-offvac-sem {
      border-top-color: #334155;
      color: #94A3B8;
    }

    html[data-theme="dark"] .chef-offvac-sem strong {
      color: #F1F5F9;
    }

    html[data-theme="dark"] .offvac-pill.off-ok,
    html[data-theme="dark"] .status-pill-approved {
      background: rgba(22, 163, 74, 0.22);
      color: #86EFAC;
      border-color: rgba(74, 222, 128, 0.4);
    }

    html[data-theme="dark"] .offvac-pill.off-warn,
    html[data-theme="dark"] .status-pill-pending {
      background: rgba(217, 119, 6, 0.25);
      color: #FDE68A;
      border-color: rgba(251, 191, 36, 0.45);
    }

    html[data-theme="dark"] .offvac-pill.off-danger {
      background: rgba(220, 38, 38, 0.25);
      color: #FCA5A5;
      border-color: rgba(248, 113, 113, 0.45);
    }

    html[data-theme="dark"] .offvac-pill.vac-count {
      background: rgba(2, 132, 199, 0.25);
      color: #7DD3FC;
      border-color: rgba(56, 189, 248, 0.4);
    }

    html[data-theme="dark"] .offvac-pill.conges-count {
      background: rgba(124, 58, 237, 0.25);
      color: #DDD6FE;
      border-color: rgba(167, 139, 250, 0.4);
    }

    html[data-theme="dark"] .week-status-strip {
      background: #1E293B;
      border-color: #334155;
      color: #CBD5E1;
    }

    html[data-theme="dark"] .week-status-strip.locked {
      background: rgba(22, 163, 74, 0.16);
      border-color: rgba(74, 222, 128, 0.4);
      color: #86EFAC;
    }

    html[data-theme="dark"] .decompte-quotas-strip {
      background: #1E293B;
      border-color: #334155;
      color: #CBD5E1;
    }

    html[data-theme="dark"] .decompte-rule-chip {
      background: #0F172A;
      border-color: #334155;
      color: #E2E8F0;
    }

    html[data-theme="dark"] table.decompte-table {
      background: var(--bg-card);
    }

    html[data-theme="dark"] table.decompte-table th,
    html[data-theme="dark"] table.decompte-table td {
      border-bottom-color: var(--border);
      border-right-color: var(--border);
    }

    html[data-theme="dark"] table.decompte-table tr.decompte-group-row th.grp-synthese {
      background: rgba(37, 99, 235, 0.2);
      color: #93C5FD;
    }
    html[data-theme="dark"] table.decompte-table tr.decompte-group-row th.grp-tdm {
      background: rgba(217, 119, 6, 0.2);
      color: #FDE68A;
    }
    html[data-theme="dark"] table.decompte-table tr.decompte-group-row th.grp-irm {
      background: rgba(124, 58, 237, 0.2);
      color: #DDD6FE;
    }
    html[data-theme="dark"] table.decompte-table tr.decompte-group-row th.grp-clinique {
      background: rgba(13, 148, 136, 0.2);
      color: #99F6E4;
    }
    html[data-theme="dark"] table.decompte-table tr.decompte-group-row th.grp-gardes {
      background: rgba(225, 29, 72, 0.2);
      color: #FECDD3;
    }

    html[data-theme="dark"] table.decompte-table tr.decompte-col-row th {
      background: #0F172A;
      color: #CBD5E1;
      border-bottom-color: #334155;
    }

    html[data-theme="dark"] table.decompte-table th.col-interne-sticky,
    html[data-theme="dark"] table.decompte-table td.col-interne-sticky {
      background: #131C31;
      border-right-color: #334155;
    }

    html[data-theme="dark"] table.decompte-table thead th.col-interne-sticky {
      background: #0F172A;
      color: #F8FAFC;
      border-bottom-color: #334155;
    }

    html[data-theme="dark"] table.decompte-table tbody tr:nth-child(even) {
      background: #162038;
    }

    html[data-theme="dark"] table.decompte-table tbody tr:nth-child(even) td.col-interne-sticky {
      background: #162038;
    }

    html[data-theme="dark"] table.decompte-table tbody tr:hover td {
      background: #1E293B !important;
    }

    html[data-theme="dark"] table.decompte-table th.grp-end,
    html[data-theme="dark"] table.decompte-table td.grp-end {
      border-right-color: #334155;
    }

    html[data-theme="dark"] table.decompte-table tfoot tr.decompte-total-row td {
      background: #0F172A;
      color: #F8FAFC;
      border-top-color: #475569;
    }

    html[data-theme="dark"] table.decompte-table tfoot tr.decompte-total-row td.col-interne-sticky {
      background: #0F172A;
    }

    html[data-theme="dark"] .decompte-zero {
      color: #475569;
    }

    html[data-theme="dark"] .decompte-quota-zero {
      background: #1E293B;
      color: #64748B;
      border-color: #334155;
    }

    html[data-theme="dark"] .decompte-slot-chip {
      background: #1E293B;
      color: #CBD5E1;
      border-color: #334155;
    }

    html[data-theme="dark"] .decompte-slot-chip.slot-am {
      background: rgba(2, 132, 199, 0.22);
      color: #7DD3FC;
      border-color: rgba(56, 189, 248, 0.4);
    }

    html[data-theme="dark"] .decompte-slot-chip.slot-pm {
      background: rgba(79, 70, 229, 0.22);
      color: #C7D2FE;
      border-color: rgba(129, 140, 248, 0.4);
    }

    html[data-theme="dark"] .decompte-slot-chip.slot-garde {
      background: rgba(220, 38, 38, 0.22);
      color: #FCA5A5;
      border-color: rgba(248, 113, 113, 0.4);
    }

    html[data-theme="dark"] .garde-name {
      color: #FCA5A5 !important;
    }

    @media print {
      @page {
        size: A4 landscape;
        margin: 8mm;
      }
      html, body {
        background: #FFFFFF !important;
        color: #0F172A !important;
        font-size: 11px !important;
        overflow: visible !important;
      }
      .app-header,
      .planning-toolbar,
      .chef-simple-panel,
      .week-status-strip,
      .weekend-gardes-compact,
      .chef-offvac-section,
      .decompte-card,
      .modal-backdrop,
      .toast-container {
        display: none !important;
      }
      .card,
      .week-table-wrap {
        border: none !important;
        box-shadow: none !important;
        overflow: visible !important;
        padding: 0 !important;
        margin: 0 !important;
      }
      table.planning-table.week-5col {
        width: 100% !important;
        table-layout: fixed !important;
        border-collapse: collapse !important;
      }
      table.planning-table.week-5col th,
      table.planning-table.week-5col td,
      table.planning-table.week-5col .poste-pill,
      table.planning-table.week-5col .interne-badge,
      table.planning-table.week-5col .garde-name {
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
        word-break: normal !important;
        overflow-wrap: break-word !important;
      }
    }
  </style>
</head>
<body>

  <header class="app-header">
    <div class="header-top">
      <div class="brand">
        <div class="brand-logo" title="Radio B Cochin — Imagerie Ostéo-Articulaire">
          <svg xmlns="http://www.w3.org/2000/svg" width="42" height="42" viewBox="0 0 256 256" role="img" aria-label="COCHIN OS">
            <defs>
              <linearGradient id="hdrBg" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stop-color="#0EA5E9"/>
                <stop offset="48%" stop-color="#0284C7"/>
                <stop offset="100%" stop-color="#1E3A8A"/>
              </linearGradient>
              <radialGradient id="hdrGlow" cx="25%" cy="18%" r="75%">
                <stop offset="0%" stop-color="#7DD3FC" stop-opacity="0.45"/>
                <stop offset="55%" stop-color="#0284C7" stop-opacity="0"/>
              </radialGradient>
              <linearGradient id="hdrRingCyan" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stop-color="#BAE6FD"/>
                <stop offset="100%" stop-color="#38BDF8"/>
              </linearGradient>
              <linearGradient id="hdrRingAccent" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stop-color="#2DD4BF"/>
                <stop offset="50%" stop-color="#38BDF8"/>
                <stop offset="100%" stop-color="#A78BFA"/>
              </linearGradient>
            </defs>
            <rect width="256" height="256" rx="56" fill="url(#hdrBg)"/>
            <rect width="256" height="256" rx="56" fill="url(#hdrGlow)"/>
            <rect x="7" y="7" width="242" height="242" rx="50" fill="none" stroke="#FFFFFF" stroke-opacity="0.22" stroke-width="4"/>
            <!-- Anneau de gantry Scanner / IRM -->
            <circle cx="128" cy="128" r="104" fill="none" stroke="#FFFFFF" stroke-opacity="0.16" stroke-width="11"/>
            <circle cx="128" cy="128" r="104" fill="none" stroke="url(#hdrRingAccent)" stroke-width="11" stroke-linecap="round" stroke-dasharray="205 75 165 95" transform="rotate(-40 128 128)"/>
            <!-- Tunnel central sombre avec repères laser -->
            <circle cx="128" cy="128" r="94" fill="#070B14" fill-opacity="0.78" stroke="#7DD3FC" stroke-opacity="0.45" stroke-width="3"/>
            <!-- Texte COCHIN OS très grand et lisible -->
            <text x="128" y="106" text-anchor="middle" fill="#FFFFFF" font-family="-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Segoe UI', sans-serif" font-weight="900" font-size="45" letter-spacing="-0.5">COCHIN</text>
            <text x="128" y="182" text-anchor="middle" fill="#38BDF8" font-family="-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Segoe UI', sans-serif" font-weight="900" font-size="92" letter-spacing="-2">OS</text>
            <!-- Repères Planning (TDM / IRM / Écho) -->
            <rect x="86" y="198" width="22" height="8" rx="4" fill="#FBBF24"/>
            <rect x="117" y="198" width="22" height="8" rx="4" fill="#A78BFA"/>
            <rect x="148" y="198" width="22" height="8" rx="4" fill="#2DD4BF"/>
          </svg>
        </div>
        <div>
          <div class="brand-title">COCHIN OS</div>
          <div class="brand-sub">Hiver 2026–2027 • Sans donnée patient</div>
        </div>
      </div>
      <div class="header-actions">
        <button class="btn btn-sm btn-theme-toggle" onclick="toggleDarkMode()" id="themeToggleBtn" title="Basculer le mode sombre / clair" aria-label="Basculer le mode sombre">
          <span id="themeToggleIcon">🌙</span>
          <span class="theme-btn-label" id="themeToggleText">Sombre</span>
        </button>
        <button class="btn btn-sm btn-chef-lock" onclick="toggleChefPlanningMode()" id="chefModeBtn" title="Accéder à l'Espace Chef">
          <span id="chefModeBtnText">🔒 Espace Chef</span>
        </button>
        <button class="btn btn-sm" onclick="syncWithCloud(true)" id="syncBtn">
          <span id="syncStatusText">Synchroniser</span>
        </button>
        <button class="btn btn-primary" onclick="openQuickAddModal()">
          + Ajouter
        </button>
      </div>
    </div>
  </header>

  <main class="container">
    <!-- Barre de progression du semestre -->
    <section class="sem-progress" id="semesterProgress" aria-label="Progression du semestre"></section>

    <!-- Bandeau Espace Chef (affiché uniquement dans l'Espace Chef) -->
    <div id="chefPlanningBanner" style="display:none;"></div>

    <!-- Bandeau résumé sur 1 ligne -->
    <section class="summary-strip" id="personalBanner"></section>

    <!-- 4 Onglets au texte court et sans icône -->
    <nav class="main-tabs">
      <button class="tab-btn active" data-tab="planning" id="tabBtnPlanning" onclick="switchTab('planning')">Planning</button>
      <button class="tab-btn" data-tab="vacances" id="tabBtnVacances" onclick="switchTab('vacances')">Congés</button>
      <button class="tab-btn" data-tab="presentations" onclick="switchTab('presentations')">Cours & Cas</button>
      <button class="tab-btn" data-tab="reunions" onclick="switchTab('reunions')">Réunions</button>
    </nav>

    <!-- Contenu de l'onglet -->
    <div id="tabContent"></div>
  </main>

  <!-- Modal : Choix du profil à la connexion (mémorisé sur le téléphone) -->
  <div class="modal-backdrop" id="modalUserProfile">
    <div class="modal-box" style="max-width:440px;">
      <div class="card-header">
        <div class="card-title">👋 Qui êtes-vous ?</div>
        <button class="btn btn-sm" id="modalUserProfileCloseBtn" style="display:none;" onclick="closeModal('modalUserProfile')">Fermer</button>
      </div>
      <div class="note-box" style="margin-bottom:10px;">
        Choisissez votre nom : <strong>votre téléphone le gardera en mémoire</strong> pour ne pas avoir à le refaire à chaque connexion.
      </div>
      <div id="modalUserProfileBody"></div>
    </div>
  </div>

  <!-- Modal : Déverrouillage Espace Chef (code cocochin) -->
  <div class="modal-backdrop" id="modalChefAuth">
    <div class="modal-box" style="max-width:390px;">
      <div class="card-header">
        <div class="card-title">🔓 Espace Chef</div>
        <button class="btn btn-sm" onclick="closeModal('modalChefAuth')">Fermer</button>
      </div>
      <div class="note-box">
        Entrez le code Chef pour valider les modifications, fixer la semaine ou déplacer un interne.
      </div>
      <div class="form-group">
        <label>Code Chef</label>
        <input
          type="password"
          id="chefCodeInput"
          class="form-control"
          placeholder="Code espace chef..."
          autocomplete="off"
          onkeydown="if(event.key==='Enter') submitChefAuth()"
        />
      </div>
      <div id="chefCodeError" class="note-box" style="display:none; background:#FEE2E2; border-color:#FCA5A5; color:#B91C1C; font-weight:700;">
        Code incorrect. Veuillez réessayer.
      </div>
      <div style="display:flex; justify-content:flex-end; gap:8px; margin-top:12px;">
        <button class="btn" onclick="closeModal('modalChefAuth')">Annuler</button>
        <button class="btn btn-primary" onclick="submitChefAuth()">Déverrouiller</button>
      </div>
    </div>
  </div>

  <!-- Menu unique "+ Ajouter" regroupant toutes les actions -->
  <div class="modal-backdrop" id="modalQuickAdd">
    <div class="modal-box">
      <div class="card-header">
        <div class="card-title">Que souhaitez-vous faire ?</div>
        <button class="btn btn-sm" onclick="closeModal('modalQuickAdd')">Fermer</button>
      </div>
      <div class="action-choice-grid">
        <button class="choice-btn" onclick="closeModal('modalQuickAdd'); openAbsenceModal();">
          <strong>Demander un congé</strong>
          <span>Congés annuels, formation ou autre absence</span>
        </button>
        <button class="choice-btn" onclick="closeModal('modalQuickAdd'); openInternePresSignupModal();">
          <strong>S'inscrire à un Cas ou Biblio (Échange)</strong>
          <span>Choisir une date de Cas (mardi) ou Biblio (vendredi) — échange automatique</span>
        </button>
        <button class="choice-btn" id="quickAddMeetingBtn" style="display:none;" onclick="closeModal('modalQuickAdd'); openMeetingModal();">
          <strong>Ajouter une réunion (Chef)</strong>
          <span>Staff ou information du service</span>
        </button>
      </div>
    </div>
  </div>

  <!-- Modal : Demander un congé -->
  <div class="modal-backdrop" id="modalAbsence">
    <div class="modal-box">
      <div class="card-header">
        <div class="card-title">Demander un congé</div>
        <button class="btn btn-sm" onclick="closeModal('modalAbsence')">Fermer</button>
      </div>
      <div class="note-box">
        Règle : max 2 internes absents en même temps. Éviter mardi/vendredi pour les jours isolés.
      </div>
      <div class="form-group">
        <label>Interne</label>
        <select id="absInterneSelect" class="form-control" onchange="previewAbsenceRuleWarning()"></select>
      </div>
      <div class="form-group">
        <label>Motif</label>
        <select id="absTypeSelect" class="form-control" onchange="previewAbsenceRuleWarning()">
          <option value="CA 1">Congés Annuels (CA 1)</option>
          <option value="CA 2">Congés Annuels (CA 2)</option>
          <option value="CF">Congé Formation / Congrès (CF)</option>
          <option value="Autre">Autre absence</option>
        </select>
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
        <div class="form-group">
          <label>Début</label>
          <input type="date" id="absStartDate" class="form-control" min="2026-11-02" max="2027-05-02" onchange="previewAbsenceRuleWarning()" />
        </div>
        <div class="form-group">
          <label>Fin (incluse)</label>
          <input type="date" id="absEndDate" class="form-control" min="2026-11-02" max="2027-05-02" onchange="previewAbsenceRuleWarning()" />
        </div>
      </div>
      <div class="form-group">
        <label>Note (optionnel)</label>
        <input type="text" id="absComment" class="form-control" placeholder="Ex: Garde du dimanche, JFR..." />
      </div>
      <div id="absRuleWarning" class="note-box" style="display:none;"></div>
      <div style="display:flex; justify-content:flex-end; gap:8px; margin-top:12px;">
        <button class="btn" onclick="closeModal('modalAbsence')">Annuler</button>
        <button class="btn btn-primary" onclick="saveAbsenceForm()">Soumettre la demande</button>
      </div>
    </div>
  </div>

  <!-- Modal : Cas / Biblio (Inscription & Échange) / Cours -->
  <div class="modal-backdrop" id="modalPresentation">
    <div class="modal-box">
      <div class="card-header">
        <div class="card-title" id="presModalTitle">S'inscrire à un Cas / Biblio</div>
        <button class="btn btn-sm" onclick="closeModal('modalPresentation')">Fermer</button>
      </div>
      <input type="hidden" id="presIdInput" />
      <div class="form-group" id="presTypeSwitchGroup">
        <label>Type de séance</label>
        <div class="segmented" style="display:grid; grid-template-columns:1fr 1fr;">
          <button type="button" class="seg-btn" id="presTypeBtnCas" onclick="switchPresModalType('cas_mardi')">Cas des internes (Mardi)</button>
          <button type="button" class="seg-btn" id="presTypeBtnBiblio" onclick="switchPresModalType('biblio_vendredi')">Biblio (Vendredi)</button>
        </div>
      </div>
      <div class="form-group" id="presInterneGroup">
        <label>Interne qui s'inscrit</label>
        <select id="presInterneSelect" class="form-control" onchange="onPresInterneChange()"></select>
      </div>
      <div class="form-group">
        <label id="presDateLabel">Date souhaitée</label>
        <select id="presDateSelect" class="form-control" onchange="onPresDateChange(this.value)"></select>
      </div>
      <div class="form-group" id="presSwapGroup" style="display:none;">
        <label id="presSwapLabel">Date à échanger (comme toutes les dates sont déjà attribuées)</label>
        <select id="presSwapSelect" class="form-control" onchange="updatePresSwapPreview()"></select>
        <div id="presSwapPreviewBox" class="note-box" style="margin-top:8px; margin-bottom:0;"></div>
      </div>
      <div class="form-group" id="presChefGroup" style="display:none;">
        <label>Chef / Intervenant</label>
        <input type="text" id="presChefInput" class="form-control" placeholder="Ex: Dr T. Lefèvre" />
      </div>
      <div class="form-group">
        <label id="presSujetLabel">Sujet (optionnel)</label>
        <input type="text" id="presSujetInput" class="form-control" placeholder="Sujet du cas ou article de biblio..." />
      </div>
      <div style="display:flex; justify-content:flex-end; gap:8px; margin-top:12px;">
        <button class="btn" onclick="closeModal('modalPresentation')">Annuler</button>
        <button class="btn btn-primary" id="presSaveBtn" onclick="savePresentationForm()">Valider l'inscription</button>
      </div>
    </div>
  </div>

  <!-- Modal : Modifier / Échanger un poste -->
  <div class="modal-backdrop" id="modalVacationEdit">
    <div class="modal-box">
      <div class="card-header">
        <div class="card-title">Modifier un poste</div>
        <button class="btn btn-sm" onclick="closeModal('modalVacationEdit')">Fermer</button>
      </div>
      <div class="note-box">
        Règles : <strong>Pas le même poste toute la journée (Matin ≠ Après-midi)</strong> • <strong>Max 1 IRM d'après-midi / semaine</strong> (sauf exception) • 2 demi-offs max / semaine • Pas de demi-off mardi PM ni vendredi PM.
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
        <div class="form-group">
          <label>Date</label>
          <input type="date" id="vacEditDate" class="form-control" onchange="refreshVacationModalFields()" />
        </div>
        <div class="form-group">
          <label>Interne</label>
          <select id="vacEditInterneId" class="form-control" onchange="refreshVacationModalFields()"></select>
        </div>
      </div>
      <input type="hidden" id="vacEditHeader" />
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
        <div class="form-group">
          <label>Matin</label>
          <select id="vacEditAm" class="form-control" onchange="refreshVacationModalSummary()"></select>
        </div>
        <div class="form-group">
          <label>Après-midi</label>
          <select id="vacEditPm" class="form-control" onchange="refreshVacationModalSummary()"></select>
        </div>
      </div>
      <div id="vacEditLiveSummary" class="note-box" style="margin-bottom:10px;"></div>
      <div class="form-group">
        <label>Note</label>
        <input type="text" id="vacEditNote" class="form-control" placeholder="Ex: Échange avec Noé..." />
      </div>
      <div style="display:flex; justify-content:space-between; gap:8px; margin-top:12px;">
        <button class="btn btn-sm" onclick="resetSingleVacation()">Par défaut</button>
        <div style="display:flex; gap:8px;">
          <button class="btn" onclick="closeModal('modalVacationEdit')">Annuler</button>
          <button class="btn btn-primary" onclick="saveSingleVacation()">Valider</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Modal : Ajouter une réunion -->
  <div class="modal-backdrop" id="modalMeeting">
    <div class="modal-box">
      <div class="card-header">
        <div class="card-title">Nouvelle réunion</div>
        <button class="btn btn-sm" onclick="closeModal('modalMeeting')">Fermer</button>
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:10px;">
        <div class="form-group">
          <label>Type</label>
          <select id="meetCategory" class="form-control" onchange="onMeetCategoryChange(this.value)">
            <option value="Bone Club">Bone Club</option>
            <option value="CRA">CRA (Anapath)</option>
            <option value="Autre">Autre réunion</option>
          </select>
        </div>
        <div class="form-group">
          <label>Date</label>
          <input type="date" id="meetDate" class="form-control" value="2026-11-25" />
        </div>
        <div class="form-group">
          <label>Horaire</label>
          <input type="text" id="meetHoraire" class="form-control" placeholder="18h00 – 20h00" />
        </div>
      </div>
      <div class="form-group">
        <label>Titre / Session</label>
        <input type="text" id="meetTitle" class="form-control" placeholder="Ex: Bone Club Cochin — Session..." />
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
        <div class="form-group">
          <label>Modération / Intervenants</label>
          <input type="text" id="meetSender" class="form-control" value="Pr J-L. Drapé & Pr A. Feydy" />
        </div>
        <div class="form-group">
          <label>Salle</label>
          <input type="text" id="meetLocation" class="form-control" value="Amphithéâtre Luton (Cochin)" />
        </div>
      </div>
      <div class="form-group">
        <label>Détails</label>
        <textarea id="meetDesc" class="form-control" rows="2"></textarea>
      </div>
      <div style="display:flex; justify-content:flex-end; gap:8px; margin-top:12px;">
        <button class="btn" onclick="closeModal('modalMeeting')">Annuler</button>
        <button class="btn btn-primary" onclick="saveMeetingForm()">Enregistrer</button>
      </div>
    </div>
  </div>

  <div class="toast" id="toastBox">Enregistré</div>

  <script>
    const INITIAL_DATA = __INITIAL_DATA_JSON__;
    const WEBHOOK_URL = __WEBHOOK_URL_JSON__;
    const INTERNES_SHEET_ID = __INTERNES_SHEET_ID_JSON__;
    const CLOUD_PROP_KEY = __CLOUD_PROP_KEY_JSON__;
    const LOCAL_STORAGE_KEY = "cochin_internes_app_state_v2";
    const SELECTED_INTERNE_KEY = "cochin_internes_selected_id_v1";
    const USER_PROFILE_KEY = "cochin_user_profile_v1";
    const CHEF_MODE_STORAGE_KEY = "cochin_chef_planning_unlocked_v1";
    const THEME_STORAGE_KEY = "cochin_theme_mode_v1";
    const CHEF_SECRET_CODE = "cocochin";

    function readCookieVal(name) {
      try {
        const match = document.cookie.match(new RegExp("(?:^|; )" + name.replace(/([.$?*|{}()[\]\\/+^])/g, "\\$1") + "=([^;]*)"));
        return match ? decodeURIComponent(match[1]) : null;
      } catch (e) {
        return null;
      }
    }

    function writePersistentVal(key, val) {
      try { localStorage.setItem(key, val); } catch (e) {}
      try {
        document.cookie = `${key}=${encodeURIComponent(val)}; path=/; max-age=31536000; SameSite=Lax`;
      } catch (e) {}
    }

    function readPersistentVal(key) {
      try {
        const ls = localStorage.getItem(key);
        if (ls) return ls;
      } catch (e) {}
      return readCookieVal(key);
    }

    function removePersistentVal(key) {
      try { localStorage.removeItem(key); } catch (e) {}
      try { sessionStorage.removeItem(key); } catch (e) {}
      try {
        document.cookie = `${key}=; path=/; max-age=0; SameSite=Lax`;
      } catch (e) {}
    }

    let STATE = loadInitialState();

    function getValidProfileId(val) {
      if (!val) return null;
      if (val === "chef") return "chef";
      if (STATE && Array.isArray(STATE.internes) && STATE.internes.some(i => i.id === val)) {
        return val;
      }
      return null;
    }

    let currentTab = "planning";
    let isChefPlanningMode = readPersistentVal(CHEF_MODE_STORAGE_KEY) === "1" || sessionStorage.getItem(CHEF_MODE_STORAGE_KEY) === "1";
    let myProfileId = getValidProfileId(readPersistentVal(USER_PROFILE_KEY)) || (isChefPlanningMode ? "chef" : null);
    let selectedInterneId = (() => {
      const savedSel = readPersistentVal(SELECTED_INTERNE_KEY);
      if (myProfileId === "chef" || isChefPlanningMode) {
        return savedSel || "all";
      }
      if (myProfileId) {
        return (savedSel === "all" || savedSel === "all_chefs") ? savedSel : myProfileId;
      }
      return savedSel || "all";
    })();
    let planningScope = (selectedInterneId === "all") ? "internes" : (selectedInterneId === "all_chefs" ? "chefs" : "perso"); // 'internes' | 'perso' | 'chefs' | 'combined'
    let planningMode = "week";      // 'week' | 'month'
    let currentDateIso = (() => {
      // Ouvre le planning sur la semaine en cours (bornée au semestre 02/11/2026 → 02/05/2027)
      const t = new Date();
      const iso = `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
      if (iso < "2026-11-02") return "2026-11-02";
      if (iso > "2027-05-02") return "2027-05-02";
      return iso;
    })();
    let presFilter = "cas_mardi"; // 'cas_mardi' | 'biblio_vendredi' | 'cours_internes'
    let reunionsFilter = "bone_cra"; // 'bone_cra' | 'staffs_hebdo'
    let vacFilter = "all"; // 'all' | 'conges' | 'rg' | 'gardes'
    let showStatsTable = false;
    let statsTableTab = "semaine"; // 'semaine' | 'total'
    let showChefOffVacSummary = true;
    let isDarkMode = localStorage.getItem(THEME_STORAGE_KEY) === "dark";
    let activeDragPayload = null;
    let selectedForMove = null; // { dIso, periodKey, interneId, fromPoste }
    let chefHistoryStack = [];
    let pendingChefActionCallback = null;

    function applyThemeMode(dark) {
      isDarkMode = Boolean(dark);
      if (isDarkMode) {
        document.documentElement.setAttribute("data-theme", "dark");
      } else {
        document.documentElement.removeAttribute("data-theme");
      }
      const metaTheme = document.getElementById("metaThemeColor");
      if (metaTheme) {
        metaTheme.setAttribute("content", isDarkMode ? "#0B1120" : "#F8FAFC");
      }
      const iconEl = document.getElementById("themeToggleIcon");
      const textEl = document.getElementById("themeToggleText");
      const btnEl = document.getElementById("themeToggleBtn");
      if (iconEl) iconEl.textContent = isDarkMode ? "☀️" : "🌙";
      if (textEl) textEl.textContent = isDarkMode ? "Clair" : "Sombre";
      if (btnEl) {
        btnEl.title = isDarkMode ? "Passer en mode clair" : "Passer en mode sombre";
        btnEl.setAttribute("aria-label", btnEl.title);
      }
    }

    function toggleDarkMode() {
      applyThemeMode(!isDarkMode);
      try {
        localStorage.setItem(THEME_STORAGE_KEY, isDarkMode ? "dark" : "light");
      } catch (e) {}
      renderAll();
    }

    function mergePresentationsList(baseList, savedList) {
      const rgSet = new Set(
        ((INITIAL_DATA && INITIAL_DATA.absences) || [])
          .filter(a => a && a.type === "Repos de garde")
          .map(a => a.date + "__" + a.interneId)
      );
      const map = {};
      (baseList || []).forEach(p => { if (p && p.id) map[p.id] = Object.assign({}, p); });
      (savedList || []).forEach(p => {
        if (!p || !p.id || !map[p.id]) return;
        const baseP = map[p.id];
        if (baseP.updatedAt && p.updatedAt && baseP.updatedAt > p.updatedAt) return;
        if (baseP.type === "cours_internes") {
          if (p.userEditedCours) {
            if (p.chefIntervenant !== undefined) baseP.chefIntervenant = p.chefIntervenant;
            if (p.coursChef !== undefined) baseP.coursChef = p.coursChef;
            if (p.sujet !== undefined) baseP.sujet = p.sujet;
            baseP.pasDeCours = (baseP.coursChef === "Pas de cours" || baseP.sujet === "Pas de cours");
            baseP.userEditedCours = true;
            if (p.updatedAt) baseP.updatedAt = p.updatedAt;
          }
          return;
        }
        if (p.sujet !== undefined && (p.sujet !== "Dossier ostéo-articulaire inaugural (choix libre)") && (p.sujet || p.userEditedPres || p.isUserSwap)) {
          baseP.sujet = p.sujet;
        }
        const isExplicitSwap = Boolean(p.isUserSwap || p.updatedAt);
        if (p.userEditedPres && (isExplicitSwap || !(p.interneId && rgSet.has(baseP.date + "__" + p.interneId) && !p.sujet))) {
          if (p.interneId) baseP.interneId = p.interneId;
          if (p.interneName) baseP.interneName = p.interneName;
          baseP.userEditedPres = true;
          if (p.isUserSwap) baseP.isUserSwap = true;
          if (p.updatedAt) baseP.updatedAt = p.updatedAt;
        }
      });
      return Object.values(map).sort((a, b) => a.date.localeCompare(b.date) || a.type.localeCompare(b.type));
    }

    function mergeMeetingsList(baseList, savedList) {
      const obsoleteTitles = new Set(["Bone Club — Novembre", "Bone Club — Janvier", "Confrontation Radio-Anatomo-Pathologique (Janvier)", "BONE CLUB Cochin — Session de Décembre"]);
      const legacyRemovedIds = new Set([
        "reunion-2026-11-02-cafe",
        "reunion-2026-11-02-formation",
        "reunion-2026-11-04-accueil",
        "reunion-2026-11-09-externes",
        "reunion-2026-11-19-ecos",
        "reunion-2026-11-24-dmu",
        "reunion-2026-12-02-boneclub",
        "reunion-2026-12-18-vaccin",
        "reunion-2026-12-21-noel",
        "reunion-2027-02-26-seminaire-cochin"
      ]);
      const map = {};
      (baseList || []).forEach(m => { if (m && m.id) map[m.id] = Object.assign({}, m); });
      (savedList || []).forEach(m => {
        if (!m || !m.id || obsoleteTitles.has(m.title) || legacyRemovedIds.has(m.id)) return;
        if (!map[m.id]) map[m.id] = m;
      });
      return Object.values(map).sort((a, b) => a.date.localeCompare(b.date));
    }

    function normalizeAbsencesList(list) {
      return (list || []).map(a => {
        if (!a) return a;
        const copy = Object.assign({}, a);
        if (!copy.status) copy.status = (copy.type === "Repos de garde" && copy.isOfficialGardeRg) ? "approved" : "pending";
        return copy;
      });
    }

    let localMutationSeq = 0;

    function mergeAbsencesList(baseList, savedList, deletedIds) {
      const delSet = new Set(deletedIds || []);
      const mapByPair = {};
      normalizeAbsencesList(baseList || []).forEach(a => {
        if (!a || !a.date || !a.interneId || delSet.has(a.id)) return;
        mapByPair[a.date + "__" + a.interneId] = Object.assign({}, a);
      });
      normalizeAbsencesList(savedList || []).forEach(a => {
        if (!a || !a.date || !a.interneId || delSet.has(a.id)) return;
        const k = a.date + "__" + a.interneId;
        const existing = mapByPair[k];
        // RG officiel obsolète (garde échangée/supprimée) : absent du planning de gardes actuel
        if (a.isOfficialGardeRg && !(existing && existing.id === a.id && existing.isOfficialGardeRg)) return;
        if (existing && existing.isOfficialGardeRg) {
          // Conserver le Repos de garde officiel (sauf si son statut a été explicitement modifié en rejected)
          if (a.status === "rejected") {
            existing.status = "rejected";
            existing.validatedBy = a.validatedBy || "Chef";
            existing.validatedAt = a.validatedAt || new Date().toISOString();
          } else if (a.status === "approved" && a.validatedAt) {
            existing.status = "approved";
            existing.validatedBy = a.validatedBy || "Chef";
            existing.validatedAt = a.validatedAt;
          }
          return;
        }
        if (existing) {
          // Une validation ou un refus par le Chef ("approved" / "rejected") prime toujours sur un statut "pending"
          const exDecided = existing.status === "approved" || existing.status === "rejected";
          const inDecided = a.status === "approved" || a.status === "rejected";
          if (exDecided && !inDecided) {
            return;
          }
          if (exDecided && inDecided && existing.validatedAt && a.validatedAt && existing.validatedAt > a.validatedAt) {
            return;
          }
        }
        mapByPair[k] = Object.assign({}, existing || {}, a);
      });
      return Object.values(mapByPair).sort((a, b) => a.date.localeCompare(b.date) || a.interneId.localeCompare(b.interneId));
    }

    function markChefValidationStamp() {
      const nowIso = new Date().toISOString();
      STATE.chefValidatedAt = nowIso;
      STATE.chefRevision = (Number(STATE.chefRevision) || 0) + 1;
      return nowIso;
    }

    function loadInitialState() {
      const base = JSON.parse(JSON.stringify(INITIAL_DATA));
      base.deletedAbsenceIds = Array.isArray(base.deletedAbsenceIds) ? base.deletedAbsenceIds : [];
      base.deletedCustomKeys = Array.isArray(base.deletedCustomKeys) ? base.deletedCustomKeys : [];
      base.deletedCustomAt = Object.assign({}, base.deletedCustomAt || {});
      base.absences = mergeAbsencesList(base.absences, [], base.deletedAbsenceIds);
      base.interneGardes = Object.assign({}, base.interneGardes || {});
      base.customVacations = Object.assign({}, base.customVacations || {});
      base.chefDecisions = Object.assign({}, base.chefDecisions || {});
      base.lockedWeeks = Object.assign({}, base.lockedWeeks || {});
      base.chefValidatedAt = base.chefValidatedAt || null;
      base.chefRevision = Number(base.chefRevision) || 0;
      try {
        const raw = localStorage.getItem(LOCAL_STORAGE_KEY);
        if (raw) {
          const saved = JSON.parse(raw);
          if (Array.isArray(saved.deletedAbsenceIds)) {
            saved.deletedAbsenceIds.forEach(id => {
              if (id && !base.deletedAbsenceIds.includes(id)) base.deletedAbsenceIds.push(id);
            });
          }
          if (saved.deletedCustomAt && typeof saved.deletedCustomAt === "object") {
            base.deletedCustomAt = Object.assign({}, base.deletedCustomAt || {}, saved.deletedCustomAt);
          }
          if (Array.isArray(saved.deletedCustomKeys)) {
            saved.deletedCustomKeys.forEach(k => {
              if (k && !base.deletedCustomKeys.includes(k)) base.deletedCustomKeys.push(k);
            });
          }
          if (Array.isArray(saved.absences)) {
            base.absences = mergeAbsencesList(base.absences, saved.absences, base.deletedAbsenceIds);
          }
          if (saved.interneGardes && typeof saved.interneGardes === "object") {
            base.interneGardes = Object.assign({}, base.interneGardes, saved.interneGardes);
          }
          if (saved.customVacations) {
            Object.keys(saved.customVacations).forEach(cKey => {
              if (base.deletedCustomKeys.includes(cKey)) return;
              const sv = saved.customVacations[cKey];
              const bv = base.customVacations[cKey];
              if (!bv) {
                base.customVacations[cKey] = sv;
              } else if (bv.status === "approved" && sv.status !== "approved") {
                // Conserver la version validée par le chef
              } else if (sv.validatedAt && bv.validatedAt && sv.validatedAt < bv.validatedAt) {
                // Conserver la version plus récente
              } else {
                base.customVacations[cKey] = sv;
              }
            });
          }
          base.deletedCustomKeys.forEach(cKey => {
            delete base.customVacations[cKey];
          });
          if (saved.chefDecisions) base.chefDecisions = Object.assign({}, base.chefDecisions || {}, saved.chefDecisions);
          if (saved.lockedWeeks) base.lockedWeeks = Object.assign({}, base.lockedWeeks || {}, saved.lockedWeeks);
          if (saved.chefValidatedAt && (!base.chefValidatedAt || saved.chefValidatedAt > base.chefValidatedAt)) {
            base.chefValidatedAt = saved.chefValidatedAt;
          }
          if (Number(saved.chefRevision) > base.chefRevision) {
            base.chefRevision = Number(saved.chefRevision);
          }
          if (Array.isArray(saved.presentations) && saved.presentations.length > 0) {
            base.presentations = mergePresentationsList(base.presentations, saved.presentations);
          }
          if (Array.isArray(saved.meetings) && saved.meetings.length > 0) {
            base.meetings = mergeMeetingsList(base.meetings, saved.meetings);
          }
        }
      } catch (e) {}
      recomputeScheduleInPlace(base);
      return base;
    }

    function saveStateLocal() {
      localMutationSeq++;
      recomputeScheduleInPlace(STATE);
      try {
        localStorage.setItem(LOCAL_STORAGE_KEY, JSON.stringify({
          updatedAt: new Date().toISOString(),
          chefValidatedAt: STATE.chefValidatedAt || null,
          chefRevision: Number(STATE.chefRevision) || 0,
          deletedAbsenceIds: STATE.deletedAbsenceIds || [],
          deletedCustomKeys: STATE.deletedCustomKeys || [],
          deletedCustomAt: STATE.deletedCustomAt || {},
          absences: STATE.absences,
          interneGardes: STATE.interneGardes || {},
          customVacations: STATE.customVacations || {},
          chefDecisions: STATE.chefDecisions || {},
          lockedWeeks: STATE.lockedWeeks || {},
          presentations: STATE.presentations,
          meetings: STATE.meetings
        }));
      } catch (e) {}
    }

    function showToast(msg) {
      const el = document.getElementById("toastBox");
      el.textContent = msg;
      el.style.display = "block";
      clearTimeout(window.__toastTimer);
      window.__toastTimer = setTimeout(() => { el.style.display = "none"; }, 2500);
    }

    function getInterneById(iid) {
      return STATE.internes.find(x => x.id === iid) || STATE.internes[0];
    }

    function getInterneGardeInfo(iso) {
      if (!STATE.interneGardes || !STATE.interneGardes[iso]) return null;
      return STATE.interneGardes[iso];
    }

    function getInterneGardeName(iso) {
      const g = getInterneGardeInfo(iso);
      if (!g) return "";
      if (g.isRadioB && g.interneId) {
        const i = STATE.internes.find(x => x.id === g.interneId);
        if (i) return i.shortName || i.name || g.interneName || "";
      }
      return g.interneName || g.nom || g.rawName || g.rawLabel || "";
    }

    function renderChefGardePill(iso, small = false) {
      const nom = getInterneGardeName(iso);
      const style = small ? ' style="padding:1px 6px; font-size:9.5px;"' : '';
      return `<span class="perso-garde-pill"${style} title="${nom ? 'Interne de garde avec vous : ' + nom : 'Interne de garde non renseigné'}">🌙 Garde${nom ? ' · avec ' + nom : ''}</span>`;
    }

    function renderInterneGardeCellHtml(iso, compact = false) {
      const g = getInterneGardeInfo(iso);
      if (!g || !getInterneGardeName(iso)) return `<span style="color:#CBD5E1">—</span>`;
      if (g.isRadioB && g.interneId) {
        const iObj = getInterneById(g.interneId);
        const isMe = (selectedInterneId !== "all" && g.interneId === selectedInterneId) ? "highlight-me" : "";
        const rgTag = g.rgIsWorkingDay ? `<span class="tag-binome" title="Repos de garde le lendemain (${formatDateFr(g.rgDate)})">RG J+1</span>` : "";
        if (compact) {
          return `<span style="display:inline-flex; align-items:center; gap:4px; font-weight:800; color:${iObj.color};">
            <span style="width:6px;height:6px;border-radius:50%;background:${iObj.color};display:inline-block;"></span>
            ${iObj.shortName}
          </span>`;
        }
        return `<span class="interne-badge ${isMe}" onclick="selectInterne('${iObj.id}')" title="Garde d'interne : ${iObj.fullName}${g.rgDate ? ' • Repos de garde le ' + formatDateFr(g.rgDate) : ''}">
          <span style="width:6px;height:6px;border-radius:50%;background:${iObj.color};display:inline-block;"></span>
          <strong>🌙 ${iObj.shortName}</strong>
          ${rgTag}
        </span>`;
      }
      return `<span style="font-size:11px; font-weight:600; color:#475569;" title="Interne de garde Cochin (hors Radio B) : ${getInterneGardeName(iso)}">🌙 ${getInterneGardeName(iso)}</span>`;
    }

    function getPosteClass(poste) {
      const p = String(poste || "").toUpperCase();
      if (p.includes("FERMÉ") || p.includes("FERME") || p.includes("MAINTENANCE")) return "poste-closed";
      if (p.includes("VACANCES") || p.includes("CA") || p.includes("CF")) return "poste-vac";
      if (p === "RG" || p.includes("REPOS") || p.includes("GARDE") || p.includes("FÉRIÉ")) return "poste-rg";
      if (p.includes("LIBRE")) return "poste-off";
      if (p.includes("FORMATION") || p.includes("ACCUEIL")) return "poste-cs";
      if (p.includes("IRM")) return "poste-irm";
      if (p.includes("ECHO") || p.includes("ÉCHO")) return "poste-echo";
      if (p.includes("ACHARD")) return "poste-achard";
      if (p.includes("OLLIER DIAG") || p.includes("OLLIER 3") || p === "TDM OLLIER" || p === "SCAN OLLIER") return "poste-tdm-ollier";
      if (p.includes("SAU") || p.includes("OLLIER 4")) return "poste-tdm-sau";
      if (p.includes("GESTES") || p.includes("ALLURA")) return "poste-gestes";
      if (p.includes("CONSULT") || p === "CS") return "poste-cs";
      if (p.includes("LECTURE")) return "poste-lecture";
      return "poste-tdm";
    }

    function getPosteHoraire(poste, periodKey) {
      const p = String(poste || "").toUpperCase();
      if (p.includes("FORMATION") || p.includes("ACCUEIL")) return "08h15 – 12h00";
      if (p.includes("IRM")) {
        return periodKey === "am" ? "dès 07h45" : (periodKey === "pm" ? "dès 13h00" : "dès 07h45");
      }
      if (p.includes("ECHO") || p.includes("ÉCHO") || p.includes("GESTES")) {
        return periodKey === "am" ? "dès 09h00" : (periodKey === "pm" ? "dès 14h00" : "dès 09h00");
      }
      if (p.includes("SAU") || p.includes("OLLIER 4")) {
        return periodKey === "am" ? "08h00 – 13h00" : (periodKey === "pm" ? "fin à 18h30" : "08h00 – 18h30");
      }
      if (p.includes("CONSULT") || p === "CS") {
        return periodKey === "pm" ? "14h00 – 15h00" : "";
      }
      if (p.includes("LECTURE")) {
        return periodKey === "pm" ? "14h00 – 16h00" : "";
      }
      return "";
    }

    function getPosteWithTimeLabel(poste, periodKey) {
      let shortName = poste === "1/2 journée libre" ? "Demi-off" : (poste === "FORMATION / ACCUEIL" ? "Accueil & Formation" : poste);
      if (shortName === "TDM OLLIER DIAG") shortName = "SCAN OLLIER";
      if (shortName === "LECTURE/CS") shortName = "LECTURE";
      if (shortName === "IRM" && periodKey === "pm") shortName = "IRM PM";
      const p = String(poste || "").toUpperCase();
      let h = "";
      if (p.includes("FORMATION") || p.includes("ACCUEIL")) h = "08h15–12h00";
      else if (p.includes("IRM")) h = periodKey === "am" ? "7h45" : (periodKey === "pm" ? "13h00" : "");
      else if (p.includes("ECHO") || p.includes("ÉCHO") || p.includes("GESTES")) h = periodKey === "am" ? "9h00" : (periodKey === "pm" ? "14h00" : "");
      else if (p.includes("CONSULT") || p === "CS") h = periodKey === "pm" ? "14h–15h" : "";
      else if (p.includes("LECTURE")) h = periodKey === "pm" ? "14h–16h" : "";
      else if (p.includes("SAU") || p.includes("OLLIER 4")) h = periodKey === "am" ? "dès 8h00" : (periodKey === "pm" ? "fin 18h30" : "8h00–18h30");
      return h ? `${shortName} <span style="opacity:0.85; font-weight:600; font-size:10px;">(${h})</span>` : shortName;
    }

    function getPosteCleanLabel(poste, periodKey) {
      if (!poste || poste === "—") return "—";
      if (poste === "1/2 journée libre") return "Demi-off";
      if (poste === "FORMATION / ACCUEIL") return "Accueil";
      if (poste === "TDM OLLIER DIAG" || poste === "TDM OLLIER" || poste === "TDM OLLIER 3") return "SCAN OLLIER";
      if (poste === "TDM OLLIER 4 (SAU)") return "TDM SAU";
      if (poste === "TDM ACHARD 1") return "SCAN ACHARD";
      if (poste === "LECTURE/CS") return "LECTURE";
      if (poste === "VACANCES") return "Congés";
      if (poste === "FÉRIÉ") return "Férié";
      return poste;
    }

    function renderPosteCellLabel(poste, periodKey) {
      let shortName = poste === "1/2 journée libre" ? "Demi-off" : poste;
      if (shortName === "FORMATION / ACCUEIL") shortName = "ACCUEIL / FORM.";
      if (shortName === "TDM OLLIER DIAG" || shortName === "TDM OLLIER" || shortName === "TDM OLLIER 3") shortName = "SCAN OLLIER";
      if (shortName === "TDM OLLIER 4 (SAU)") shortName = "TDM SAU";
      if (shortName === "TDM ACHARD 1") shortName = "SCAN ACHARD";
      if (shortName === "LECTURE/CS") shortName = "LECTURE";
      if (shortName === "IRM" && periodKey === "pm") shortName = "IRM PM";
      const horaire = getPosteHoraire(poste, periodKey);
      const pillHtml = `<span class="poste-pill ${getPosteClass(poste)}">${shortName.replace("/", "/<wbr>")}</span>`;
      if (!horaire) return pillHtml;
      return `<div class="poste-cell-wrap">${pillHtml}<span class="poste-horaire-sub">${horaire}</span></div>`;
    }

    const MANDATORY_WEEKLY_POSTES_MAP = {
      "1_am": ["ECHO"],
      "1_pm": ["IRM"],
      "2_am": ["GESTES (C)", "IRM 3T", "IRM 1,5T"],
      "2_pm": ["LECTURE"],
      "3_am": ["IRM 3T", "IRM 1,5T", "TDM OLLIER DIAG", "ECHO"],
      "3_pm": ["GESTES (C)", "IRM", "SCAN ACHARD", "ECHO"],
      "4_am": ["ECHO", "GESTES (C)"],
      "4_pm": ["IRM"],
      "5_am": ["IRM 3T"],
      "5_pm": []
    };

    const CHEF_TO_INTERNE_POSTE_MAP = {
      "TDM OLLIER 4 (SAU)": "TDM SAU",
      "TDM OLLIER 4": "TDM SAU",
      "ECHO": "ECHO",
      "GESTES (C)": "GESTES (C)",
      "POSTE C": "GESTES (C)",
      "TDM ACHARD 1": "SCAN ACHARD",
      "TDM OLLIER 3": "TDM OLLIER DIAG",
      "IRM 3T": "IRM 3T",
      "IRM 1,5T": "IRM 1,5T",
      "IRM": "IRM",
      "ALLURA": "ALLURA"
    };

    function isNoDrapeRelectureTuesday(iso, jsDay) {
      if (!iso) return false;
      if (jsDay === undefined || jsDay === null) {
        const [yy, mm, dd] = String(iso).split("-").map(Number);
        jsDay = new Date(yy, mm - 1, dd).getDay();
      }
      return jsDay === 2 && String(iso).startsWith("2026-12") && String(iso) > "2026-12-06";
    }

    function getOpenMandatoryPostesForHalfDay(iso, halfKey, stRef) {
      stRef = stRef || STATE;
      if (!iso || !stRef) return new Set();
      if (iso === "2026-11-02" && halfKey === "am") return new Set(["FORMATION / ACCUEIL"]);
      const dObj = stRef.schedule ? stRef.schedule[iso] : null;
      if (dObj && dObj.holiday) return new Set();
      const [yy, mm, dd] = iso.split("-").map(Number);
      const jsDay = new Date(yy, mm - 1, dd).getDay();
      if (jsDay < 1 || jsDay > 5) return new Set();
      const noInterneTheveninNov = (halfKey === "am" && jsDay === 3 && iso.startsWith("2026-11"));
      const noDrapeTueDec = (halfKey === "pm" && isNoDrapeRelectureTuesday(iso, jsDay));
      const baseReq = new Set(MANDATORY_WEEKLY_POSTES_MAP[`${jsDay}_${halfKey}`] || []);
      if (noInterneTheveninNov) baseReq.delete("ECHO");
      if (noDrapeTueDec) baseReq.delete("LECTURE");
      const chDay = (stRef.chefsPlanning || {})[iso];
      if (!chDay || !Array.isArray(chDay[halfKey])) {
        baseReq.add("TDM SAU");
        return baseReq;
      }
      const openPostes = new Set();
      chDay[halfKey].forEach(entry => {
        const docVal = String(entry.doc || "").trim();
        const pChef = String(entry.poste || "").trim();
        const isClosed = Boolean(entry.closed) || docVal.toUpperCase().startsWith("FERM") || docVal.toUpperCase() === "MAINTENANCE";
        if (isClosed) return;
        if (CHEF_TO_INTERNE_POSTE_MAP[pChef]) {
          openPostes.add(CHEF_TO_INTERNE_POSTE_MAP[pChef]);
        } else if (pChef === "CONSULTATION" && halfKey === "pm" && (jsDay === 2 || jsDay === 5)) {
          openPostes.add("CONSULTATION");
          if (!noDrapeTueDec) openPostes.add("LECTURE");
        }
      });
      if (halfKey === "pm" && (jsDay === 2 || jsDay === 5) && !noDrapeTueDec) {
        openPostes.add("LECTURE");
      }
      const res = new Set(["TDM SAU"]);
      baseReq.forEach(p => {
        if (openPostes.has(p)) res.add(p);
      });
      return res;
    }

    function isMandatoryVacationSlot(iso, halfKey, posteName, stRef) {
      if (!posteName || !iso || !halfKey) return false;
      const reqSet = getOpenMandatoryPostesForHalfDay(iso, halfKey, stRef);
      return reqSet.has(posteName);
    }

    function getOpenChefDocsForInternePoste(iso, halfKey, posteName, stRef) {
      stRef = stRef || STATE;
      if (!iso || !halfKey || !posteName || !stRef) return [];
      const dObj = stRef.schedule ? stRef.schedule[iso] : null;
      if (dObj && dObj.holiday) return [];
      const [yy, mm, dd] = iso.split("-").map(Number);
      const jsDay = new Date(yy, mm - 1, dd).getDay();
      if (jsDay < 1 || jsDay > 5) return [];
      const chDay = (stRef.chefsPlanning || {})[iso];
      if (!chDay || !Array.isArray(chDay[halfKey])) return [];
      const docs = [];
      chDay[halfKey].forEach(entry => {
        const docVal = String(entry.doc || "").trim();
        const pChef = String(entry.poste || "").trim();
        const isClosed = Boolean(entry.closed) || docVal.toUpperCase().startsWith("FERM") || docVal.toUpperCase() === "MAINTENANCE";
        if (isClosed || !docVal) return;
        let mappedPoste = CHEF_TO_INTERNE_POSTE_MAP[pChef] || null;
        if (!mappedPoste && pChef === "CONSULTATION" && halfKey === "pm" && (jsDay === 2 || jsDay === 5)) {
          mappedPoste = "CONSULTATION";
        }
        if (mappedPoste === posteName) {
          docs.push(docVal);
        }
      });
      return docs;
    }

    function getChefWithoutInterneDocsForPoste(iso, halfKey, posteName, stRef) {
      stRef = stRef || STATE;
      const docs = getOpenChefDocsForInternePoste(iso, halfKey, posteName, stRef);
      if (!docs.length) return [];
      const dObj = (stRef && stRef.schedule) ? stRef.schedule[iso] : null;
      const periodList = (dObj && Array.isArray(dObj[halfKey])) ? dObj[halfKey] : [];
      const noDrapeTueDec = (halfKey === "pm" && isNoDrapeRelectureTuesday(iso));
      const hasInterne = periodList.some(x => !x.closed && x.interneId && (
        x.poste === posteName ||
        (posteName === "CONSULTATION" && x.poste === "LECTURE" && !noDrapeTueDec)
      ));
      return hasInterne ? [] : docs;
    }

    const CHEF_TOKEN_TO_INITIALS = {
      "TL": "TL", "HM": "HM", "MH": "MH", "SL": "SL", "YA": "YA",
      "MP": "MP", "AL": "AL", "AC": "AC", "MD": "MD",
      "MIHOUBI": "FM", "FEYDY": "AF", "DRAPE": "JD", "DRAPÉ": "JD",
      "YANG": "YG", "THEVENIN": "FT", "THÉVENIN": "FT",
      "MOUTOUNET": "LM", "RUBINI": "AR", "SEROR": "PS",
      "HAMMOUD": "SH", "GUERINI": "HG"
    };

    function formatDocStringToChefInitials(docStr) {
      const cleaned = String(docStr || "").replace(/\([^)]*\)/g, "").trim();
      if (!cleaned) return [];
      const parts = cleaned.split(/\s*(?:\/|\bET\b)\s*/i);
      const res = [];
      parts.forEach(p => {
        const up = p.trim().toUpperCase();
        if (!up || up === "INTERNES" || up === "INTERNE" || up.startsWith("FERM") || up === "MAINTENANCE") return;
        const ini = CHEF_TOKEN_TO_INITIALS[up] || up;
        if (!res.includes(ini)) res.push(ini);
      });
      return res;
    }

    function getChefInitialsInfoForInternePoste(iso, halfKey, posteName, stRef) {
      stRef = stRef || STATE;
      if (!iso || !halfKey || !posteName || !stRef) return null;
      const dObj = stRef.schedule ? stRef.schedule[iso] : null;
      if (dObj && dObj.holiday) return null;
      const [yy, mm, dd] = iso.split("-").map(Number);
      const jsDay = new Date(yy, mm - 1, dd).getDay();
      if (jsDay < 1 || jsDay > 5) return null;
      const chDay = (stRef.chefsPlanning || {})[iso];
      if (!chDay || !Array.isArray(chDay[halfKey])) return null;
      const noDrapeTueDec = (halfKey === "pm" && isNoDrapeRelectureTuesday(iso, jsDay));
      const initials = [];
      const rawDocs = [];
      chDay[halfKey].forEach(entry => {
        const docVal = String(entry.doc || "").trim();
        const pChef = String(entry.poste || "").trim();
        const isClosed = Boolean(entry.closed) || docVal.toUpperCase().startsWith("FERM") || docVal.toUpperCase() === "MAINTENANCE";
        if (isClosed || !docVal) return;
        let mappedPoste = CHEF_TO_INTERNE_POSTE_MAP[pChef] || null;
        if (!mappedPoste && pChef === "CONSULTATION") {
          if (posteName === "CONSULTATION") {
            mappedPoste = "CONSULTATION";
          } else if (posteName === "LECTURE" && halfKey === "pm" && jsDay === 2 && !noDrapeTueDec) {
            mappedPoste = "LECTURE";
          }
        }
        if (mappedPoste === posteName) {
          rawDocs.push(docVal);
          formatDocStringToChefInitials(docVal).forEach(ini => {
            if (!initials.includes(ini)) initials.push(ini);
          });
        }
      });
      if (!initials.length) return null;
      return {
        initialsLabel: initials.join("/"),
        rawLabel: rawDocs.join(", ")
      };
    }

    function renderPosteWithChefInitials(iso, halfKey, posteName) {
      const label = getPosteCleanLabel(posteName, halfKey);
      const chInfo = getChefInitialsInfoForInternePoste(iso, halfKey, posteName);
      if (!chInfo || !chInfo.initialsLabel) return `<span>${label}</span>`;
      const safeTitle = String(chInfo.rawLabel || chInfo.initialsLabel).replace(/"/g, "&quot;");
      return `<span>${label}</span><span class="perso-chef-initials" title="Chef : ${safeTitle}">${chInfo.initialsLabel}</span>`;
    }

    function recomputeScheduleInPlace(st) {
      st = st || STATE;
      if (!st) return;
      // Utiliser baseSchedule (pré-équilibré autour des Repos de garde officiels, avec preRgAm/preRgPm en cas d'annulation)
      const baseSched = INITIAL_DATA.baseSchedule || INITIAL_DATA.schedule;
      const absLookup = {};
      (st.absences || []).forEach(a => {
        if (!a || !a.date || !a.interneId) return;
        if (a.status === "rejected") return; // Les vacances refusées par le chef ne bloquent plus le planning
        absLookup[a.date + "__" + a.interneId] = {
          type: a.type || "CA 1",
          status: a.status || "pending",
          comment: a.comment || "",
          id: a.id
        };
      });
      const custom = st.customVacations || {};
      const lockedWeeks = st.lockedWeeks || {};
      const seniorIds = ["gabriel", "marwane", "milan", "nathanael", "oussama"];
      const phDocTokens = new Set([
        "FEYDY", "DRAPE", "DRAPÉ", "MIHOUBI", "MD", "AL", "LAPORTE",
        "AC", "COSTEA", "YANG", "RUBINI", "SEROR", "MOUTOUNET", "HAMMOUD"
      ]);
      const chefToInterneMap = {
        "TDM OLLIER 4 (SAU)": "TDM SAU",
        "TDM OLLIER 4": "TDM SAU",
        "ECHO": "ECHO",
        "GESTES (C)": "GESTES (C)",
        "POSTE C": "GESTES (C)",
        "TDM ACHARD 1": "SCAN ACHARD",
        "TDM OLLIER 3": "TDM OLLIER DIAG",
        "IRM 3T": "IRM 3T",
        "IRM 1,5T": "IRM 1,5T",
        "IRM": "IRM",
        "ALLURA": "ALLURA"
      };
      const mandatoryWeeklyPostes = {
        "1_am": ["ECHO"],
        "1_pm": ["IRM"],
        "2_am": ["GESTES (C)", "IRM 3T", "IRM 1,5T"],
        "2_pm": ["LECTURE"],
        "3_am": ["IRM 3T", "IRM 1,5T", "TDM OLLIER DIAG", "ECHO"],
        "3_pm": ["GESTES (C)", "IRM", "SCAN ACHARD", "ECHO"],
        "4_am": ["ECHO", "GESTES (C)"],
        "4_pm": ["IRM"],
        "5_am": ["IRM 3T"],
        "5_pm": []
      };
      const fixedOffHalfDays = {
        oussama: "1_am", // Lundi matin
        gabriel: "2_am", // Mardi matin
        marwane: "4_am"  // Jeudi matin
      };
      function isProtectedFixedOff(iid, dIso, halfKey) {
        if (!dIso || dIso < "2026-11-09") return false;
        const target = fixedOffHalfDays[iid];
        if (!target) return false;
        const [yyF, mmF, ddF] = dIso.split("-").map(Number);
        const jsDayF = new Date(yyF, mmF - 1, ddF).getDay();
        return `${jsDayF}_${halfKey}` === target;
      }
      function getPhInternePostesForHalfDay(iso, halfKey, jsDay) {
        const noInterneTheveninNov = (halfKey === "am" && jsDay === 3 && iso.startsWith("2026-11"));
        const noDrapeTueDec = (halfKey === "pm" && isNoDrapeRelectureTuesday(iso, jsDay));
        const baseReq = new Set(mandatoryWeeklyPostes[`${jsDay}_${halfKey}`] || []);
        if (noInterneTheveninNov) baseReq.delete("ECHO");
        if (noDrapeTueDec) baseReq.delete("LECTURE");
        const chDay = (st.chefsPlanning || {})[iso];
        if (!chDay || !Array.isArray(chDay[halfKey])) return baseReq;
        const openPostes = new Set();
        chDay[halfKey].forEach(entry => {
          const docVal = String(entry.doc || "").trim();
          const pChef = String(entry.poste || "").trim();
          const isClosed = Boolean(entry.closed) || docVal.toUpperCase().startsWith("FERM") || docVal.toUpperCase() === "MAINTENANCE";
          if (isClosed) return;
          if (chefToInterneMap[pChef]) {
            openPostes.add(chefToInterneMap[pChef]);
          } else if (pChef === "CONSULTATION" && halfKey === "pm" && (jsDay === 2 || jsDay === 5)) {
            openPostes.add("CONSULTATION");
            if (!noDrapeTueDec) openPostes.add("LECTURE");
          }
        });
        if (halfKey === "pm" && (jsDay === 2 || jsDay === 5) && !noDrapeTueDec) {
          openPostes.add("LECTURE");
        }
        const phSet = new Set();
        baseReq.forEach(p => {
          if (openPostes.has(p)) phSet.add(p);
        });
        return phSet;
      }

      // 1. Appliquer customVacations et absences jour par jour
      const weeksMap = {};
      const weekHasLeaveChange = {};
      Object.keys(baseSched).sort().forEach(iso => {
        const dayObj = JSON.parse(JSON.stringify(baseSched[iso]));
        const [yy, mm, dd] = iso.split("-").map(Number);
        const dt = new Date(yy, mm - 1, dd);
        const jsDay = dt.getDay(); // 1=Mon, 2=Tue, ..., 5=Fri
        const monIso = getMondayOfWeek(iso);
        const isWeekLocked = Boolean(lockedWeeks[monIso] && lockedWeeks[monIso].locked);
        if (!weeksMap[monIso]) weeksMap[monIso] = [];
        weeksMap[monIso].push(iso);

        let dayHasLeaveChange = false;

        if (!dayObj.holiday && dayObj.byInterne) {
          Object.keys(dayObj.byInterne).forEach(iid => {
            const intObj = st.internes.find(x => x.id === iid);
            const origSlot = dayObj.byInterne[iid] || {};
            const cKey = iso + "__" + iid;
            const noDrapeTueDec = isNoDrapeRelectureTuesday(iso, jsDay);
            let am = origSlot.am === "LECTURE/CS" ? "LECTURE" : origSlot.am;
            let pm = origSlot.pm === "LECTURE/CS" ? ((jsDay === 5 || noDrapeTueDec) ? "CONSULTATION" : "LECTURE") : origSlot.pm;
            let noteAm = origSlot.noteAm || "";
            let notePm = origSlot.notePm || "";
            let note = origSlot.note || noteAm || notePm || "";
            let absStatus = (am === "RG" || pm === "RG" || am === "VACANCES" || pm === "VACANCES") ? "approved" : null;
            const isSocle = Boolean(origSlot.isSocle || (intObj && intObj.isSocle));

            // Si un Repos de garde officiel avait été pré-intégré mais a été supprimé/refusé, restaurer le poste pré-RG (sauf semaine déjà validée/fixée)
            if (!isWeekLocked && !absLookup[cKey] && origSlot.am === "RG" && origSlot.preRgAm) {
              am = origSlot.preRgAm === "LECTURE/CS" ? "LECTURE" : origSlot.preRgAm;
              const rawPrePm = origSlot.preRgPm || origSlot.preRgAm;
              pm = rawPrePm === "LECTURE/CS" ? ((jsDay === 5 || noDrapeTueDec) ? "CONSULTATION" : "LECTURE") : rawPrePm;
              note = "";
              noteAm = "";
              notePm = "";
              absStatus = null;
              dayHasLeaveChange = true;
              weekHasLeaveChange[monIso] = true;
            }

            if (custom[cKey]) {
              const [yyC, mmC, ddC] = iso.split("-").map(Number);
              const jsDayC = new Date(yyC, mmC - 1, ddC).getDay();
              const isChefCustom = Boolean(custom[cKey].status === "approved" || custom[cKey].validatedBy === "Chef");
              if (custom[cKey].am) {
                am = custom[cKey].am === "LECTURE/CS" ? "LECTURE" : custom[cKey].am;
              }
              if (custom[cKey].pm && (isChefCustom || !((jsDayC === 2 || jsDayC === 5) && custom[cKey].pm === "1/2 journée libre"))) {
                pm = custom[cKey].pm === "LECTURE/CS" ? ((jsDayC === 5 || noDrapeTueDec) ? "CONSULTATION" : "LECTURE") : custom[cKey].pm;
              }
              if (custom[cKey].note !== undefined) {
                note = custom[cKey].note;
                noteAm = custom[cKey].note;
              }
              absStatus = (am === "RG" || pm === "RG" || am === "VACANCES" || pm === "VACANCES") ? (custom[cKey].status || "approved") : null;
            }

            // Si la semaine est déjà validée et fixée par le Chef, un congé posé ne modifie pas le planning validé de la semaine
            if (!isWeekLocked && absLookup[cKey]) {
              const absInfo = absLookup[cKey];
              const hasApprovedCustomOverride = Boolean(
                custom[cKey] &&
                custom[cKey].status === "approved" &&
                custom[cKey].am !== "VACANCES" &&
                custom[cKey].pm !== "VACANCES" &&
                (absInfo.status !== "approved" || (custom[cKey].validatedAt && (!absInfo.validatedAt || custom[cKey].validatedAt > absInfo.validatedAt)))
              );
              if (!hasApprovedCustomOverride) {
                const at = absInfo.type;
                const badge = (at.toLowerCase().includes("garde") || at.toUpperCase() === "RG") ? "RG" : "VACANCES";
                if (origSlot.am !== badge || origSlot.pm !== badge) {
                  dayHasLeaveChange = true;
                  weekHasLeaveChange[monIso] = true;
                }
                am = badge;
                pm = badge;
                absStatus = absInfo.status || "pending";
                const noteTxt = (badge === "RG" && absInfo.comment) ? absInfo.comment : at;
                note = noteTxt;
                noteAm = noteTxt;
                notePm = noteTxt;
              }
            }

            dayObj.byInterne[iid] = { am, pm, note, noteAm, notePm, isSocle, absStatus };
          });

          if (!isWeekLocked && dayHasLeaveChange) {
            // Garantie impérative : il doit TOUJOURS y avoir au moins un interne senior au Scanner du SAU (TDM SAU) Matin & Après-midi
            // (sauf le Mardi matin où Noé assure le TDM SAU en solo sans doublure avec Dr Macil HAMADOUCHE, sauf absence/RG de Noé)
            // en prélevant d'abord sur une vacation non obligatoire (hors 13 vacations prioritaires), sans écraser les postes validés par le Chef
            const baseSauDonors = ["ALLURA", "TDM OLLIER DIAG", "IRM 1,5T", "SCAN ACHARD", "GESTES (C)", "ECHO", "IRM 3T", "IRM", "CONSULTATION", "LECTURE"];
            ["am", "pm"].forEach(hSau => {
              if (iso === "2026-11-02" && hSau === "am") return;
              if (jsDay === 2 && hSau === "am" && dayObj.byInterne.noe && !["RG", "VACANCES"].includes(dayObj.byInterne.noe.am)) {
                const cKeyNoe = iso + "__noe";
                if (!(custom[cKeyNoe] && custom[cKeyNoe].am)) {
                  dayObj.byInterne.noe.am = "TDM SAU";
                  dayObj.byInterne.noe.noteAm = "Avec Dr Macil HAMADOUCHE (MH) — Solo SAU (exceptionnellement sans doublure)";
                  if (!dayObj.byInterne.noe.note) dayObj.byInterne.noe.note = dayObj.byInterne.noe.noteAm;
                }
              }
              const noeSoloTueAm = (jsDay === 2 && hSau === "am" && dayObj.byInterne.noe && dayObj.byInterne.noe.am === "TDM SAU");
              const hasSauSenior = noeSoloTueAm || seniorIds.some(sId => dayObj.byInterne[sId] && dayObj.byInterne[sId][hSau] === "TDM SAU");
              if (!hasSauSenior) {
                const nkSau = hSau === "am" ? "noteAm" : "notePm";
                const phSauSet = getPhInternePostesForHalfDay(iso, hSau, jsDay);
                const sauDonorOrder = [
                  ...baseSauDonors.filter(d => !phSauSet.has(d)),
                  ...baseSauDonors.filter(d => phSauSet.has(d)),
                  "1/2 journée libre"
                ];
                let replacedSau = false;
                for (const donorP of sauDonorOrder) {
                  for (const sId of seniorIds) {
                    const cKeySau = iso + "__" + sId;
                    if (custom[cKeySau] && custom[cKeySau][hSau]) continue;
                    const sl = dayObj.byInterne[sId];
                    if (sl && sl[hSau] === donorP) {
                      sl[hSau] = "TDM SAU";
                      sl[nkSau] = "Remplacement TDM SAU (permanence obligatoire)";
                      if (!sl.note) sl.note = sl[nkSau];
                      replacedSau = true;
                      break;
                    }
                  }
                  if (replacedSau) break;
                }
              }
            });

            // Si un Repos de garde (RG) supplémentaire est posé un Mardi ou Vendredi, couvrir automatiquement LECTURE (Mardi) / CONSULTATION (Vendredi)
            // en prélevant d'abord sur une vacation non obligatoire
            if (jsDay === 2 && !isNoDrapeRelectureTuesday(iso, jsDay)) {
              const hasTueCs = Object.keys(dayObj.byInterne).some(sId => dayObj.byInterne[sId] && dayObj.byInterne[sId].pm === "LECTURE");
              const anyRgToday = seniorIds.some(sId => dayObj.byInterne[sId] && dayObj.byInterne[sId].pm === "RG");
              const anyVacToday = seniorIds.some(sId => dayObj.byInterne[sId] && dayObj.byInterne[sId].pm === "VACANCES");
              if (!hasTueCs && anyRgToday && !anyVacToday) {
                const phTuePm = getPhInternePostesForHalfDay(iso, "pm", jsDay);
                const tueDonors = ["GESTES (C)", "ECHO", "SCAN ACHARD", "CONSULTATION"];
                const orderedTueDonors = [...tueDonors.filter(d => !phTuePm.has(d)), ...tueDonors.filter(d => phTuePm.has(d))];
                for (const donorP of orderedTueDonors) {
                  let rep = false;
                  for (const sId of seniorIds) {
                    if (custom[iso + "__" + sId] && custom[iso + "__" + sId].pm) continue;
                    const sl = dayObj.byInterne[sId];
                    if (sl && sl.pm === donorP) {
                      sl.pm = "LECTURE";
                      sl.notePm = "Relecture avec Pr Drapé (systématique)";
                      if (!sl.note) sl.note = sl.notePm;
                      rep = true;
                      break;
                    }
                  }
                  if (rep) break;
                }
              }
            }
            if (jsDay === 5) {
              const hasFriCs = seniorIds.some(sId => dayObj.byInterne[sId] && dayObj.byInterne[sId].pm === "CONSULTATION");
              const anyRgToday = seniorIds.some(sId => dayObj.byInterne[sId] && dayObj.byInterne[sId].pm === "RG");
              if (!hasFriCs && anyRgToday) {
                const phFriPm = getPhInternePostesForHalfDay(iso, "pm", jsDay);
                for (const donorP of ["GESTES (C)", "IRM", "SCAN ACHARD", "LECTURE"]) {
                  if (phFriPm.has(donorP)) continue;
                  let rep = false;
                  for (const sId of seniorIds) {
                    if (custom[iso + "__" + sId] && custom[iso + "__" + sId].pm) continue;
                    const sl = dayObj.byInterne[sId];
                    if (sl && sl.pm === donorP) {
                      sl.pm = "CONSULTATION";
                      sl.notePm = "Consultation Internes (Vendredi PM)";
                      if (!sl.note) sl.note = sl.notePm;
                      rep = true;
                      break;
                    }
                  }
                  if (rep) break;
                }
              }
            }
          }
        }
        st.schedule[iso] = dayObj;
      });

      // 2. Garantie hebdomadaire :
      //    - Couverture stricte du TDM SAU permanent et des 13 vacations obligatoires prioritaires
      //    - Pose des 2 demi-offs en fonction (avec demi-journée fixe pour Oussama Lundi AM, Gabriel Mardi AM, Marwane Jeudi AM)
      //    - Isolation par semaine : un congé posé sur une semaine X ne modifie jamais une semaine déjà validée ni une autre semaine Y != X
      const nonMandatoryPriority = [
        "ALLURA",
        "GESTES (C)",
        "ECHO",
        "IRM 1,5T",
        "SCAN ACHARD",
        "TDM OLLIER DIAG",
        "IRM 3T",
        "IRM",
        "CONSULTATION",
        "LECTURE"
      ];
      const nonActivePostes = ["1/2 journée libre", "RG", "VACANCES", "FÉRIÉ", "FORMATION / ACCUEIL"];
      const carryOverOffs = {};
      const totalAmOffs = {};
      const totalPmOffs = {};
      const totalSauAmCounts = {};
      const totalSauPmCounts = {};
      const totalGestesCounts = {};
      const totalGestesAmCounts = {};
      const totalGestesPmCounts = {};
      const totalCsCounts = {};
      const totalLectureCounts = {};
      (st.internes || []).forEach(intObj => {
        carryOverOffs[intObj.id] = 0;
        totalAmOffs[intObj.id] = 0;
        totalPmOffs[intObj.id] = 0;
        totalSauAmCounts[intObj.id] = 0;
        totalSauPmCounts[intObj.id] = 0;
        totalGestesCounts[intObj.id] = 0;
        totalGestesAmCounts[intObj.id] = 0;
        totalGestesPmCounts[intObj.id] = 0;
        totalCsCounts[intObj.id] = 0;
        totalLectureCounts[intObj.id] = 0;
      });

      Object.keys(weeksMap).sort().forEach(monIso => {
        const isWeekLocked = Boolean(lockedWeeks[monIso] && lockedWeeks[monIso].locked);
        const shouldRebalanceWeek = !isWeekLocked && Boolean(weekHasLeaveChange[monIso]);
        const activeIsos = weeksMap[monIso].filter(dIso => st.schedule[dIso] && !st.schedule[dIso].holiday && st.schedule[dIso].byInterne);
        const countWeekHalfOffsJs = (interneId, halfKey) => {
          let cnt = 0;
          activeIsos.forEach(dChk => {
            const sl = st.schedule[dChk] && st.schedule[dChk].byInterne && st.schedule[dChk].byInterne[interneId];
            if (sl && sl[halfKey] === "1/2 journée libre") cnt++;
          });
          return cnt;
        };

        // 2A. Couverture des vacations obligatoires (TDM SAU + 13 vacations) sur chaque jour de la semaine (uniquement si semaine non verrouillée et modifiée par un congé/RG)
        if (shouldRebalanceWeek) {
          activeIsos.forEach(iso => {
            const dayObj = st.schedule[iso];
            const [yy, mm, dd] = iso.split("-").map(Number);
            const jsDay = new Date(yy, mm - 1, dd).getDay();
            ["am", "pm"].forEach(h => {
              if (iso === "2026-11-02" && h === "am") return;
              const nk = h === "am" ? "noteAm" : "notePm";
              const phSet = getPhInternePostesForHalfDay(iso, h, jsDay);
              const noeSoloTueAm2A = (jsDay === 2 && h === "am" && dayObj.byInterne.noe && dayObj.byInterne.noe.am === "TDM SAU");
              const hasSeniorSau = noeSoloTueAm2A || seniorIds.some(sId => dayObj.byInterne[sId] && dayObj.byInterne[sId][h] === "TDM SAU");
              if (!hasSeniorSau) {
                const finalSauDonors = [
                  ...nonMandatoryPriority.filter(d => !phSet.has(d)),
                  "1/2 journée libre",
                  ...nonMandatoryPriority.filter(d => phSet.has(d))
                ];
                const orderedSeniors = [
                  ...seniorIds.filter(sId => !isProtectedFixedOff(sId, iso, h)),
                  ...seniorIds.filter(sId => isProtectedFixedOff(sId, iso, h))
                ];
                let replaced = false;
                for (const donorP of finalSauDonors) {
                  for (const sId of orderedSeniors) {
                    const cKeySau = iso + "__" + sId;
                    if (custom[cKeySau] && custom[cKeySau][h]) continue;
                    const sl = dayObj.byInterne[sId];
                    if (sl && sl[h] === donorP) {
                      sl[h] = "TDM SAU";
                      sl[nk] = "Remplacement TDM SAU (permanence obligatoire)";
                      if (!sl.note) sl.note = sl[nk];
                      replaced = true;
                      break;
                    }
                  }
                  if (replaced) break;
                }
              }

              if (!(iso === "2026-11-02" && h === "am")) {
                Array.from(phSet).sort().forEach(phPoste => {
                  const allIds = Object.keys(dayObj.byInterne);
                  const isCovered = allIds.some(anyId => dayObj.byInterne[anyId] && dayObj.byInterne[anyId][h] === phPoste);
                  if (isCovered) return;
                  let reassignedPh = false;
                  const candIids = (phPoste !== "TDM SAU" && !(jsDay === 2 && h === "am")) ? [...seniorIds, "noe"] : [...seniorIds];
                  // A) Prélever sur une vacation non obligatoire
                  for (const donorP of nonMandatoryPriority) {
                    if (phSet.has(donorP)) continue;
                    for (const candId of candIids) {
                      if (custom[iso + "__" + candId] && custom[iso + "__" + candId][h]) continue;
                      const sl = dayObj.byInterne[candId];
                      if (sl && sl[h] === donorP) {
                        sl[h] = phPoste;
                        sl[nk] = `Vacation obligatoire (${phPoste})`;
                        if (!sl.note) sl.note = sl[nk];
                        reassignedPh = true;
                        break;
                      }
                    }
                    if (reassignedPh) break;
                  }
                  // B) Binôme au TDM SAU (en respectant les vacations fixées par le Chef)
                  if (!reassignedPh && phPoste !== "TDM SAU") {
                    const sauSeniors = seniorIds.filter(sId => dayObj.byInterne[sId] && dayObj.byInterne[sId][h] === "TDM SAU");
                    const movableSauSeniors = sauSeniors.filter(sId => !(custom[iso + "__" + sId] && custom[iso + "__" + sId][h]));
                    if (sauSeniors.length >= 2 && movableSauSeniors.length >= 1) {
                      const donorSid = movableSauSeniors[movableSauSeniors.length - 1];
                      dayObj.byInterne[donorSid][h] = phPoste;
                      dayObj.byInterne[donorSid][nk] = `Vacation obligatoire (${phPoste})`;
                      reassignedPh = true;
                    } else if (!(jsDay === 2 && h === "am") && sauSeniors.length >= 1 && dayObj.byInterne.noe && dayObj.byInterne.noe[h] === "TDM SAU" && !(custom[iso + "__noe"] && custom[iso + "__noe"][h])) {
                      if (["ECHO", "IRM 3T", "IRM 1,5T", "IRM", "TDM OLLIER DIAG"].includes(phPoste)) {
                        dayObj.byInterne.noe[h] = phPoste;
                        dayObj.byInterne.noe[nk] = `Vacation obligatoire (${phPoste})`;
                        reassignedPh = true;
                      }
                    }
                  }
                  // C) Demi-off disponible (en sollicitant d'abord un interne ayant >1 off sur cette période AM/PM ou 2 offs le même jour)
                  if (!reassignedPh) {
                    const otherH = h === "am" ? "pm" : "am";
                    const orderedOffCands = candIids
                      .filter(cid => dayObj.byInterne[cid] && dayObj.byInterne[cid][h] === "1/2 journée libre")
                      .sort((a, b) => {
                        const pa = isProtectedFixedOff(a, iso, h) ? 1 : 0;
                        const pb = isProtectedFixedOff(b, iso, h) ? 1 : 0;
                        if (pa !== pb) return pa - pb;
                        const sa = dayObj.byInterne[a][otherH] === "1/2 journée libre" ? 0 : 1;
                        const sb = dayObj.byInterne[b][otherH] === "1/2 journée libre" ? 0 : 1;
                        if (sa !== sb) return sa - sb;
                        const diffA = countWeekHalfOffsJs(a, h) - countWeekHalfOffsJs(a, otherH);
                        const diffB = countWeekHalfOffsJs(b, h) - countWeekHalfOffsJs(b, otherH);
                        return diffB - diffA;
                      });
                    for (const candId of orderedOffCands) {
                      if (custom[iso + "__" + candId] && custom[iso + "__" + candId][h]) continue;
                      const sl = dayObj.byInterne[candId];
                      if (sl && sl[h] === "1/2 journée libre") {
                        sl[h] = phPoste;
                        sl[nk] = `Vacation obligatoire (${phPoste})`;
                        if (!sl.note) sl.note = sl[nk];
                        reassignedPh = true;
                        break;
                      }
                    }
                  }
                });
              }
            });
          });
        }

        // 2B. Ajustement des demi-offs (maximum 2 demi-offs par semaine par interne, en alternant Matin / Après-midi : 1 AM + 1 PM)
        if (shouldRebalanceWeek) {
          (st.internes || []).forEach(intObj => {
            const iid = intObj.id;
            let vacHalfDays = 0;
            let offCnt = 0;
            activeIsos.forEach(dIso => {
              const slot = st.schedule[dIso].byInterne[iid];
              if (!slot) return;
              ["am", "pm"].forEach(h => {
                if (slot[h] === "VACANCES" || slot[h] === "RG") vacHalfDays++;
                else if (slot[h] === "1/2 journée libre") offCnt++;
              });
            });
            const targetOffs = vacHalfDays >= 6 ? 0 : 2;

            // Si l'interne dépasse 2 demi-offs (ou targetOffs), remplacer les demi-offs en excès par un poste actif ouvert
            if (offCnt > targetOffs) {
              const excessSlots = [];
              activeIsos.forEach(dIso => {
                if (dIso === "2026-11-02") return;
                const slot = st.schedule[dIso].byInterne[iid];
                if (!slot) return;
                ["am", "pm"].forEach(h => {
                  if (slot[h] === "1/2 journée libre" && !(custom[dIso + "__" + iid] && custom[dIso + "__" + iid][h])) {
                    excessSlots.push([dIso, h]);
                  }
                });
              });
              excessSlots.sort((a, b) => {
                const fixA = isProtectedFixedOff(iid, a[0], a[1]) ? 1 : 0;
                const fixB = isProtectedFixedOff(iid, b[0], b[1]) ? 1 : 0;
                return fixA - fixB;
              });
              for (const [dIso, h] of excessSlots) {
                if (offCnt <= targetOffs) break;
                const [yy, mm, dd] = dIso.split("-").map(Number);
                const jsDay = new Date(yy, mm - 1, dd).getDay();
                const otherH = h === "am" ? "pm" : "am";
                const byInt = st.schedule[dIso].byInterne;
                const slot = byInt[iid];
                const otherP = slot[otherH];
                const usedSet = new Set(Object.values(byInt).map(s => s && s[h]).filter(Boolean));
                const phSet = getPhInternePostesForHalfDay(dIso, h, jsDay);
                const noDrapeTueDec = (h === "pm" && isNoDrapeRelectureTuesday(dIso, jsDay));
                const candPostes = [...Array.from(phSet), ...nonMandatoryPriority].filter(p => !(noDrapeTueDec && p === "LECTURE"));
                const chosen = candPostes.find(p => !usedSet.has(p) && p !== otherP) || candPostes.find(p => p !== otherP) || "TDM OLLIER DIAG";
                const nk = h === "am" ? "noteAm" : "notePm";
                slot[h] = chosen;
                slot[nk] = "";
                offCnt--;
              }
            }

            if (vacHalfDays >= 6) return;

            while (offCnt < targetOffs) {
              let freed = false;
              const wAm = countWeekHalfOffsJs(iid, "am");
              const wPm = countWeekHalfOffsJs(iid, "pm");
              let preferredH = "pm";
              if (wAm < wPm) preferredH = "am";
              else if (wPm < wAm) preferredH = "pm";
              else if ((totalAmOffs[iid] || 0) + wAm < (totalPmOffs[iid] || 0) + wPm) preferredH = "am";
              else if ((totalPmOffs[iid] || 0) + wPm < (totalAmOffs[iid] || 0) + wAm) preferredH = "pm";
              else preferredH = fixedOffHalfDays[iid] ? "am" : "pm";

              const rawCands = [];
              for (let i = activeIsos.length - 1; i >= 0; i--) {
                const dIso = activeIsos[i];
                if (dIso === "2026-11-02") continue;
                const [yy, mm, dd] = dIso.split("-").map(Number);
                const jsDay = new Date(yy, mm - 1, dd).getDay();
                for (const h of ["pm", "am"]) {
                  if (h === "pm" && (jsDay === 2 || jsDay === 5)) continue;
                  if (iid === "noe" && jsDay === 2 && h === "am") continue;
                  const slChk = st.schedule[dIso].byInterne[iid];
                  if (!slChk || nonActivePostes.includes(slChk[h])) continue;
                  rawCands.push([dIso, h, jsDay]);
                }
              }

              const slotCandidates = rawCands.slice().sort((a, b) => {
                const othA = a[1] === "am" ? "pm" : "am";
                const othB = b[1] === "am" ? "pm" : "am";
                const sameDayA = st.schedule[a[0]].byInterne[iid][othA] === "1/2 journée libre" ? 1 : 0;
                const sameDayB = st.schedule[b[0]].byInterne[iid][othB] === "1/2 journée libre" ? 1 : 0;
                if (sameDayA !== sameDayB) return sameDayA - sameDayB;
                const prefA = a[1] === preferredH ? 0 : 1;
                const prefB = b[1] === preferredH ? 0 : 1;
                if (prefA !== prefB) return prefA - prefB;
                const fixA = isProtectedFixedOff(iid, a[0], a[1]) ? 0 : 1;
                const fixB = isProtectedFixedOff(iid, b[0], b[1]) ? 0 : 1;
                return fixA - fixB;
              });

              for (const [dIso, h, jsDay] of slotCandidates) {
                const cKey = dIso + "__" + iid;
                if (custom[cKey] && custom[cKey][h]) continue;
                const phSet = getPhInternePostesForHalfDay(dIso, h, jsDay);
                const byInt = st.schedule[dIso].byInterne;
                const slot = byInt[iid];
                if (!slot || nonActivePostes.includes(slot[h])) continue;

                // Passe 1 : libérer directement une vacation non obligatoire
                for (const candPoste of nonMandatoryPriority) {
                  if (phSet.has(candPoste)) continue;
                  if (slot[h] === candPoste) {
                    const nk = h === "am" ? "noteAm" : "notePm";
                    slot[h] = "1/2 journée libre";
                    slot[nk] = isProtectedFixedOff(iid, dIso, h)
                      ? "Demi-journée off fixe hebdomadaire"
                      : "Demi-off hebdomadaire (hors vacations obligatoires)";
                    if (!slot.note) slot.note = slot[nk];
                    offCnt++;
                    freed = true;
                    break;
                  }
                }
                if (freed) break;

                // Passe 2 : échanger sur la même demi-journée avec un co-interne senior occupant une vacation non obligatoire
                if (seniorIds.includes(iid)) {
                  for (const candNonMand of nonMandatoryPriority) {
                    if (phSet.has(candNonMand)) continue;
                    for (const otherId of seniorIds) {
                      if (otherId === iid) continue;
                      if (custom[dIso + "__" + otherId] && custom[dIso + "__" + otherId][h]) continue;
                      if (byInt[otherId] && byInt[otherId][h] === candNonMand) {
                        const nk = h === "am" ? "noteAm" : "notePm";
                        byInt[otherId][h] = slot[h];
                        slot[h] = "1/2 journée libre";
                        slot[nk] = isProtectedFixedOff(iid, dIso, h)
                          ? "Demi-journée off fixe hebdomadaire"
                          : "Demi-off hebdomadaire (équilibré)";
                        if (!slot.note) slot.note = slot[nk];
                        offCnt++;
                        freed = true;
                        break;
                      }
                    }
                    if (freed) break;
                  }
                }
                if (freed) break;
              }
              if (!freed) break;
            }
          });

          // 2B-bis. Quotas hebdomadaires (TDM SAU & IRM d'après-midi max 1/sem) + Règle Matin != Après-midi :
          //   - 2 TDM SAU / semaine pour les 5 internes seniors (3 uniquement à titre exceptionnel en cas de congés/RG)
          //   - 3 TDM SAU / semaine pour Noé (Phase Socle), plus uniquement exceptionnellement
          //   - Maximum 1 IRM d'après-midi ("IRM" en PM) par semaine par interne (sauf exception)
          //   - Interdiction pour un interne de faire le même poste toute la journée (am !== pm)
          const countWeekSauJs = (interneId) => {
            let cnt = 0;
            activeIsos.forEach(dChk => {
              const sl = st.schedule[dChk] && st.schedule[dChk].byInterne && st.schedule[dChk].byInterne[interneId];
              if (!sl) return;
              if (sl.am === "TDM SAU") cnt++;
              if (sl.pm === "TDM SAU") cnt++;
            });
            return cnt;
          };

          const countWeekSauHalfJs = (interneId, halfKey) => {
            let cnt = 0;
            activeIsos.forEach(dChk => {
              const sl = st.schedule[dChk] && st.schedule[dChk].byInterne && st.schedule[dChk].byInterne[interneId];
              if (sl && sl[halfKey] === "TDM SAU") cnt++;
            });
            return cnt;
          };

          const countWeekIrmPmJs = (interneId) => {
            let cnt = 0;
            activeIsos.forEach(dChk => {
              const sl = st.schedule[dChk] && st.schedule[dChk].byInterne && st.schedule[dChk].byInterne[interneId];
              if (sl && sl.pm === "IRM") cnt++;
            });
            return cnt;
          };

          const isSamePosteDayJs = (pAm, pPm) => {
            if (!pAm || !pPm || nonActivePostes.includes(pAm) || nonActivePostes.includes(pPm)) return false;
            return pAm === pPm;
          };

          for (let iter = 0; iter < 25; iter++) {
            const sauCounts = {};
            seniorIds.forEach(sId => { sauCounts[sId] = countWeekSauJs(sId); });
            const overSids = seniorIds.filter(sId => sauCounts[sId] > 2).sort((a, b) => sauCounts[b] - sauCounts[a]);
            if (!overSids.length) break;
            let swappedSau = false;

            for (const overSid of overSids) {
              let underSids = seniorIds.filter(sId => sauCounts[sId] < 2).sort((a, b) => sauCounts[a] - sauCounts[b]);
              if (sauCounts[overSid] > 3) {
                underSids = [...underSids, ...seniorIds.filter(sId => sauCounts[sId] === 2)];
              }
              const overHalves = countWeekSauHalfJs(overSid, "am") >= countWeekSauHalfJs(overSid, "pm") ? ["am", "pm"] : ["pm", "am"];
              // 1. Échange direct sur la même demi-journée
              for (const underSid of underSids) {
                for (const dIso of activeIsos) {
                  if (dIso === "2026-11-02") continue;
                  const byInt = st.schedule[dIso].byInterne;
                  for (const h of overHalves) {
                    const otherH = h === "am" ? "pm" : "am";
                    if (custom[dIso + "__" + overSid] && custom[dIso + "__" + overSid][h]) continue;
                    if (custom[dIso + "__" + underSid] && custom[dIso + "__" + underSid][h]) continue;
                    if (!byInt[overSid] || byInt[overSid][h] !== "TDM SAU") continue;
                    const otherP = byInt[underSid] ? byInt[underSid][h] : "";
                    if (!otherP || nonActivePostes.includes(otherP) || otherP === "TDM SAU") continue;
                    if (isSamePosteDayJs(otherP, byInt[overSid][otherH]) || isSamePosteDayJs("TDM SAU", byInt[underSid][otherH])) continue;
                    if (h === "pm" && otherP === "IRM" && countWeekIrmPmJs(overSid) >= 1) continue;
                    const nk = h === "am" ? "noteAm" : "notePm";
                    const otherNote = byInt[underSid][nk] || "";
                    byInt[overSid][h] = otherP;
                    byInt[overSid][nk] = otherNote;
                    byInt[underSid][h] = "TDM SAU";
                    byInt[underSid][nk] = "";
                    swappedSau = true;
                    break;
                  }
                  if (swappedSau) break;
                }
                if (swappedSau) break;
              }
              if (swappedSau) break;

              // 2. Échange en 2 étapes via un senior intermédiaire (midSid)
              for (const underSid of underSids) {
                for (const midSid of seniorIds) {
                  if (midSid === overSid || midSid === underSid) continue;
                  let step1 = null;
                  for (const dIso of activeIsos) {
                    if (dIso === "2026-11-02") continue;
                    const byInt = st.schedule[dIso].byInterne;
                    for (const h of overHalves) {
                      const otherH = h === "am" ? "pm" : "am";
                      if (custom[dIso + "__" + overSid] && custom[dIso + "__" + overSid][h]) continue;
                      if (custom[dIso + "__" + midSid] && custom[dIso + "__" + midSid][h]) continue;
                      if (byInt[overSid] && byInt[overSid][h] === "TDM SAU" && byInt[midSid] && !nonActivePostes.includes(byInt[midSid][h]) && byInt[midSid][h] !== "TDM SAU") {
                        const pMid = byInt[midSid][h];
                        if (isSamePosteDayJs(pMid, byInt[overSid][otherH]) || isSamePosteDayJs("TDM SAU", byInt[midSid][otherH])) continue;
                        if (h === "pm" && pMid === "IRM" && countWeekIrmPmJs(overSid) >= 1) continue;
                        step1 = [dIso, h];
                        break;
                      }
                    }
                    if (step1) break;
                  }
                  if (!step1) continue;
                  let step2 = null;
                  for (const dIso of activeIsos) {
                    if (dIso === "2026-11-02") continue;
                    const byInt = st.schedule[dIso].byInterne;
                    for (const h of ["am", "pm"]) {
                      if (dIso === step1[0] && h === step1[1]) continue;
                      const otherH = h === "am" ? "pm" : "am";
                      if (custom[dIso + "__" + midSid] && custom[dIso + "__" + midSid][h]) continue;
                      if (custom[dIso + "__" + underSid] && custom[dIso + "__" + underSid][h]) continue;
                      if (byInt[midSid] && byInt[midSid][h] === "TDM SAU" && byInt[underSid] && !nonActivePostes.includes(byInt[underSid][h]) && byInt[underSid][h] !== "TDM SAU") {
                        const pUnd = byInt[underSid][h];
                        if (isSamePosteDayJs(pUnd, byInt[midSid][otherH]) || isSamePosteDayJs("TDM SAU", byInt[underSid][otherH])) continue;
                        if (h === "pm" && pUnd === "IRM" && countWeekIrmPmJs(midSid) >= 1) continue;
                        step2 = [dIso, h];
                        break;
                      }
                    }
                    if (step2) break;
                  }
                  if (step1 && step2) {
                    const [d1, h1] = step1;
                    const nk1 = h1 === "am" ? "noteAm" : "notePm";
                    const by1 = st.schedule[d1].byInterne;
                    const p1 = by1[midSid][h1], n1 = by1[midSid][nk1] || "";
                    by1[overSid][h1] = p1;
                    by1[overSid][nk1] = n1;
                    by1[midSid][h1] = "TDM SAU";
                    by1[midSid][nk1] = "";

                    const [d2, h2] = step2;
                    const nk2 = h2 === "am" ? "noteAm" : "notePm";
                    const by2 = st.schedule[d2].byInterne;
                    const p2 = by2[underSid][h2], n2 = by2[underSid][nk2] || "";
                    by2[midSid][h2] = p2;
                    by2[midSid][nk2] = n2;
                    by2[underSid][h2] = "TDM SAU";
                    by2[underSid][nk2] = "";
                    swappedSau = true;
                    break;
                  }
                }
                if (swappedSau) break;
              }
              if (swappedSau) break;
            }
            if (!swappedSau) break;
          }

          // 2B-ter. Règle des IRM d'après-midi : maximum 1 IRM PM par semaine par interne (sauf exception)
          const allIidsJs = (st.internes || []).map(x => x.id);
          for (let iterIrm = 0; iterIrm < 20; iterIrm++) {
            const irmCounts = {};
            allIidsJs.forEach(id => { irmCounts[id] = countWeekIrmPmJs(id); });
            const overIrmIds = allIidsJs.filter(id => irmCounts[id] > 1);
            if (!overIrmIds.length) break;
            let swappedIrm = false;
            for (const overId of overIrmIds) {
              const zeroIrmIds = allIidsJs.filter(id => irmCounts[id] === 0 && id !== overId);
              for (const dIso of activeIsos) {
                if (dIso === "2026-11-02") continue;
                if (custom[dIso + "__" + overId] && custom[dIso + "__" + overId].pm) continue;
                const byInt = st.schedule[dIso].byInterne;
                if (!byInt[overId] || byInt[overId].pm !== "IRM") continue;
                for (const candId of zeroIrmIds) {
                  if (custom[dIso + "__" + candId] && custom[dIso + "__" + candId].pm) continue;
                  if (!byInt[candId]) continue;
                  const candPm = byInt[candId].pm;
                  if (!candPm || nonActivePostes.includes(candPm) || candPm === "IRM") continue;
                  if (candPm === "TDM SAU" && (candId === "noe" || overId === "noe" || countWeekSauJs(overId) >= 2)) continue;
                  if (isSamePosteDayJs(byInt[overId].am, candPm) || isSamePosteDayJs(byInt[candId].am, "IRM")) continue;
                  const nOver = byInt[overId].notePm || "";
                  const nCand = byInt[candId].notePm || "";
                  byInt[overId].pm = candPm;
                  byInt[overId].notePm = nCand;
                  byInt[candId].pm = "IRM";
                  byInt[candId].notePm = nOver;
                  swappedIrm = true;
                  break;
                }
                if (swappedIrm) break;
              }
              if (swappedIrm) break;
            }
            if (!swappedIrm) break;
          }

          // 2B-quater. Règle stricte : un interne ne peut pas faire le même poste toute la journée (am !== pm)
          for (let iterSame = 0; iterSame < 25; iterSame++) {
            let fixedSame = false;
            for (const dIso of activeIsos) {
              const byInt = st.schedule[dIso].byInterne;
              for (const iid of allIidsJs) {
                const sl = byInt[iid];
                if (!sl || !isSamePosteDayJs(sl.am, sl.pm)) continue;
                for (const h of ["pm", "am"]) {
                  if (dIso === "2026-11-02" && h === "am") continue;
                  if (custom[dIso + "__" + iid] && custom[dIso + "__" + iid][h]) continue;
                  const otherH = h === "am" ? "pm" : "am";
                  const curP = sl[h];
                  const swapPool = seniorIds.includes(iid) ? seniorIds : allIidsJs;
                  for (const otherId of swapPool) {
                    if (otherId === iid) continue;
                    if (custom[dIso + "__" + otherId] && custom[dIso + "__" + otherId][h]) continue;
                    const oSl = byInt[otherId];
                    if (!oSl) continue;
                    const candP = oSl[h];
                    if (!candP || nonActivePostes.includes(candP) || candP === curP) continue;
                    if ((curP === "TDM SAU" || candP === "TDM SAU") && (iid === "noe" || otherId === "noe")) continue;
                    if (isSamePosteDayJs(candP, sl[otherH]) || isSamePosteDayJs(curP, oSl[otherH])) continue;
                    if (h === "pm" && candP === "IRM" && countWeekIrmPmJs(iid) >= 1) continue;
                    if (h === "pm" && curP === "IRM" && countWeekIrmPmJs(otherId) >= 1) continue;
                    const nk = h === "am" ? "noteAm" : "notePm";
                    const n1 = sl[nk] || "";
                    const n2 = oSl[nk] || "";
                    sl[h] = candP;
                    sl[nk] = n2;
                    oSl[h] = curP;
                    oSl[nk] = n1;
                    fixedSame = true;
                    break;
                  }
                  if (fixedSame) break;
                }
                if (fixedSame) break;
              }
              if (fixedSame) break;
            }
            if (!fixedSame) break;
          }

          // 2B-quinquies. Équilibrage des vacations TDM SAU Matin (am) et Après-midi (pm) dans la limite du possible
          const canSwapSauHalfJs = (dIso, hKey, fromSid, toSid) => {
            if (dIso === "2026-11-02") return false;
            if (custom[dIso + "__" + fromSid] && custom[dIso + "__" + fromSid][hKey]) return false;
            if (custom[dIso + "__" + toSid] && custom[dIso + "__" + toSid][hKey]) return false;
            const byS = st.schedule[dIso].byInterne;
            if (!byS[fromSid] || byS[fromSid][hKey] !== "TDM SAU" || !byS[toSid]) return false;
            const otherP = byS[toSid][hKey];
            if (!otherP || nonActivePostes.includes(otherP) || otherP === "TDM SAU") return false;
            const otherH = hKey === "am" ? "pm" : "am";
            if (isSamePosteDayJs(otherP, byS[fromSid][otherH]) || isSamePosteDayJs("TDM SAU", byS[toSid][otherH])) return false;
            if (hKey === "pm" && otherP === "IRM" && countWeekIrmPmJs(fromSid) >= 1) return false;
            return true;
          };
          const execSwapSauHalfJs = (dIso, hKey, fromSid, toSid) => {
            const byS = st.schedule[dIso].byInterne;
            const nk = hKey === "am" ? "noteAm" : "notePm";
            const pOther = byS[toSid][hKey];
            const nOther = byS[toSid][nk] || "";
            byS[fromSid][hKey] = pOther;
            byS[fromSid][nk] = nOther;
            byS[toSid][hKey] = "TDM SAU";
            byS[toSid][nk] = "";
          };
          for (let iterSauBal = 0; iterSauBal < 20; iterSauBal++) {
            let swappedBal = false;
            for (const sidA of seniorIds) {
              const wAmA = countWeekSauHalfJs(sidA, "am");
              const wPmA = countWeekSauHalfJs(sidA, "pm");
              if (wAmA - wPmA < 2) continue;
              for (const sidB of seniorIds) {
                if (sidB === sidA) continue;
                const wAmB = countWeekSauHalfJs(sidB, "am");
                const wPmB = countWeekSauHalfJs(sidB, "pm");
                if (wPmB - wAmB < 2) continue;
                const dAm = activeIsos.find(d => canSwapSauHalfJs(d, "am", sidA, sidB));
                if (!dAm) continue;
                const dPm = activeIsos.find(d => d !== dAm && canSwapSauHalfJs(d, "pm", sidB, sidA));
                if (dAm && dPm) {
                  execSwapSauHalfJs(dAm, "am", sidA, sidB);
                  execSwapSauHalfJs(dPm, "pm", sidB, sidA);
                  swappedBal = true;
                  break;
                }
              }
              if (swappedBal) break;
            }
            if (!swappedBal) break;
          }

          // 2B-sexies. Équilibrage des vacations de Poste C (GESTES (C) / RI) entre les internes
          const countWeekGestesJs = (interneId) => {
            let cnt = 0;
            activeIsos.forEach(dChk => {
              const sl = st.schedule[dChk] && st.schedule[dChk].byInterne && st.schedule[dChk].byInterne[interneId];
              if (!sl) return;
              if (sl.am === "GESTES (C)" || sl.am === "ALLURA") cnt++;
              if (sl.pm === "GESTES (C)" || sl.pm === "ALLURA") cnt++;
            });
            return cnt;
          };
          const countWeekGestesHalfJs = (interneId, halfKey) => {
            let cnt = 0;
            activeIsos.forEach(dChk => {
              const sl = st.schedule[dChk] && st.schedule[dChk].byInterne && st.schedule[dChk].byInterne[interneId];
              if (sl && sl[halfKey] === "GESTES (C)") cnt++;
            });
            return cnt;
          };
          const canSwapGestesSlotJs = (dIso, hKey, fromSid, toSid) => {
            if (dIso === "2026-11-02") return false;
            if (custom[dIso + "__" + fromSid] && custom[dIso + "__" + fromSid][hKey]) return false;
            if (custom[dIso + "__" + toSid] && custom[dIso + "__" + toSid][hKey]) return false;
            const byS = st.schedule[dIso].byInterne;
            if (!byS[fromSid] || byS[fromSid][hKey] !== "GESTES (C)" || !byS[toSid]) return false;
            const otherP = byS[toSid][hKey];
            if (!otherP || nonActivePostes.includes(otherP) || ["TDM SAU", "GESTES (C)", "ALLURA"].includes(otherP)) return false;
            const otherH = hKey === "am" ? "pm" : "am";
            if (isSamePosteDayJs(otherP, byS[fromSid][otherH]) || isSamePosteDayJs("GESTES (C)", byS[toSid][otherH])) return false;
            if (hKey === "pm" && otherP === "IRM" && countWeekIrmPmJs(fromSid) >= 1) return false;
            return true;
          };
          const execSwapGestesSlotJs = (dIso, hKey, fromSid, toSid) => {
            const byS = st.schedule[dIso].byInterne;
            const nk = hKey === "am" ? "noteAm" : "notePm";
            const pOther = byS[toSid][hKey];
            const nFrom = byS[fromSid][nk] || "";
            const nTo = byS[toSid][nk] || "";
            byS[fromSid][hKey] = pOther;
            byS[fromSid][nk] = nTo;
            byS[toSid][hKey] = "GESTES (C)";
            byS[toSid][nk] = nFrom;
          };
          for (let iterG = 0; iterG < 30; iterG++) {
            let swappedG = false;
            const sortedSeniorsG = seniorIds.slice().sort((a, b) => {
              const wa = countWeekGestesJs(a), wb = countWeekGestesJs(b);
              const hiA = wa >= 2 ? 1 : 0, hiB = wb >= 2 ? 1 : 0;
              if (hiA !== hiB) return hiB - hiA;
              const ca = (totalGestesCounts[a] || 0) + wa, cb = (totalGestesCounts[b] || 0) + wb;
              if (ca !== cb) return cb - ca;
              return wb - wa;
            });
            for (const sidOver of sortedSeniorsG) {
              const wOver = countWeekGestesJs(sidOver);
              if (wOver === 0) continue;
              const cOver = (totalGestesCounts[sidOver] || 0) + wOver;
              for (let uIdx = sortedSeniorsG.length - 1; uIdx >= 0; uIdx--) {
                const sidUnder = sortedSeniorsG[uIdx];
                if (sidUnder === sidOver) continue;
                const wUnder = countWeekGestesJs(sidUnder);
                const cUnder = (totalGestesCounts[sidUnder] || 0) + wUnder;
                if (!(
                  (wOver >= 2 && wUnder === 0 && cOver >= cUnder) ||
                  (wOver >= 3 && wUnder <= 1) ||
                  (cOver >= cUnder + 2 && wUnder + 1 <= Math.max(2, wOver))
                )) continue;
                const overAmDiff = ((totalGestesAmCounts[sidOver] || 0) + countWeekGestesHalfJs(sidOver, "am")) - ((totalGestesPmCounts[sidOver] || 0) + countWeekGestesHalfJs(sidOver, "pm"));
                const underAmDiff = ((totalGestesAmCounts[sidUnder] || 0) + countWeekGestesHalfJs(sidUnder, "am")) - ((totalGestesPmCounts[sidUnder] || 0) + countWeekGestesHalfJs(sidUnder, "pm"));
                const prefHalves = overAmDiff >= underAmDiff ? ["am", "pm"] : ["pm", "am"];
                for (const hG of prefHalves) {
                  for (const dIso of activeIsos) {
                    if (canSwapGestesSlotJs(dIso, hG, sidOver, sidUnder)) {
                      execSwapGestesSlotJs(dIso, hG, sidOver, sidUnder);
                      swappedG = true;
                      break;
                    }
                  }
                  if (swappedG) break;
                }
                if (swappedG) break;
              }
              if (swappedG) break;
            }
            if (!swappedG) break;
          }

        }

        // Accumuler les compteurs inter-semaines sur baseSched (et non st.schedule)
        // afin qu'un congé posé sur une semaine X ne modifie jamais le planning d'une autre semaine Y != X.
        (st.internes || []).forEach(intObj => {
          const iid = intObj.id;
          let bVacHalf = 0, bOffAm = 0, bOffPm = 0, bSauAm = 0, bSauPm = 0, bGestes = 0, bGestesAm = 0, bGestesPm = 0, bCs = 0, bLecture = 0;
          activeIsos.forEach(dChk => {
            const bSl = baseSched[dChk] && baseSched[dChk].byInterne && baseSched[dChk].byInterne[iid];
            if (!bSl) return;
            if (bSl.am === "VACANCES" || bSl.am === "RG") bVacHalf++;
            else if (bSl.am === "1/2 journée libre") bOffAm++;
            if (bSl.pm === "VACANCES" || bSl.pm === "RG") bVacHalf++;
            else if (bSl.pm === "1/2 journée libre") bOffPm++;
            if (bSl.am === "TDM SAU") bSauAm++;
            if (bSl.pm === "TDM SAU") bSauPm++;
            if (bSl.am === "GESTES (C)" || bSl.am === "ALLURA") bGestes++;
            if (bSl.pm === "GESTES (C)" || bSl.pm === "ALLURA") bGestes++;
            if (bSl.am === "GESTES (C)") bGestesAm++;
            if (bSl.pm === "GESTES (C)") bGestesPm++;
            if (bSl.am === "CONSULTATION" || bSl.pm === "CONSULTATION") bCs++;
            if (bSl.am === "LECTURE" || bSl.pm === "LECTURE") bLecture++;
          });
          const bOffTotal = bOffAm + bOffPm;
          totalAmOffs[iid] = (totalAmOffs[iid] || 0) + bOffAm;
          totalPmOffs[iid] = (totalPmOffs[iid] || 0) + bOffPm;
          if (bVacHalf < 6) {
            carryOverOffs[iid] = Math.max(0, (carryOverOffs[iid] || 0) + (2 - bOffTotal));
          }
          totalSauAmCounts[iid] = (totalSauAmCounts[iid] || 0) + bSauAm;
          totalSauPmCounts[iid] = (totalSauPmCounts[iid] || 0) + bSauPm;
          totalGestesCounts[iid] = (totalGestesCounts[iid] || 0) + bGestes;
          totalGestesAmCounts[iid] = (totalGestesAmCounts[iid] || 0) + bGestesAm;
          totalGestesPmCounts[iid] = (totalGestesPmCounts[iid] || 0) + bGestesPm;
          totalCsCounts[iid] = (totalCsCounts[iid] || 0) + bCs;
          totalLectureCounts[iid] = (totalLectureCounts[iid] || 0) + bLecture;
        });

        // 2C. Mise à jour des notes de binôme de Noé (Phase Socle) — uniquement sur semaine non verrouillée
        if (!isWeekLocked) {
          activeIsos.forEach(iso => {
            const dayObj = st.schedule[iso];
            const [yy, mm, dd] = iso.split("-").map(Number);
            const jsDay = new Date(yy, mm - 1, dd).getDay();
            ["am", "pm"].forEach(h => {
              const nk = h === "am" ? "noteAm" : "notePm";
              if (!dayObj.byInterne.noe) return;
              const noeSlot = dayObj.byInterne.noe;
              const noeP = noeSlot[h];
              if (!noeP || nonActivePostes.includes(noeP)) return;
              if (noeP === "TDM SAU") {
                const sauPartners = seniorIds
                  .filter(sId => dayObj.byInterne[sId] && dayObj.byInterne[sId][h] === "TDM SAU")
                  .map(sId => {
                    const iObj = (st.internes || []).find(x => x.id === sId);
                    return iObj ? iObj.shortName : sId;
                  });
                if (sauPartners.length > 0) {
                  const pStr = sauPartners.join(" & ");
                  if (h === "am" && (jsDay === 2 || jsDay === 4)) {
                    noeSlot[nk] = `Avec Dr Macil HAMADOUCHE (MH) • Binôme SAU avec ${pStr}`;
                  } else {
                    noeSlot[nk] = `Posté Socle Urgences • Binôme SAU avec ${pStr}`;
                  }
                } else if (jsDay === 2 && h === "am") {
                  noeSlot[nk] = "Avec Dr Macil HAMADOUCHE (MH) — Solo SAU (exceptionnellement sans doublure)";
                }
              }
            });
            if (dayObj.byInterne.noe) {
              const noeSlot = dayObj.byInterne.noe;
              const cKeyNoe = iso + "__noe";
              if (iso !== "2026-11-02" && !nonActivePostes.includes(noeSlot.am) && !nonActivePostes.includes(noeSlot.pm) && !(custom[cKeyNoe] && custom[cKeyNoe].note)) {
                noeSlot.note = [noeSlot.noteAm, noeSlot.notePm].filter(Boolean).join(" • ");
              }
            }
          });
        }
      });

      // 2D. Équilibrage global des Consultations (CONSULTATION : max 1/semaine, Noé uniquement les 2 derniers mois Mars-Avril, égalisation totale et équilibre Mardi/Vendredi)
      //     et 2E. Équilibrage global des vacations d'ÉCHOGRAPHIE et d'IRM sur les semaines non verrouillées
      {
        const allIidsGlobal = (st.internes || []).map(x => x.id);
        const seniorIidsGlobal = allIidsGlobal.filter(x => x !== "noe");
        const targetCsGlobal = (iid) => (iid === "noe" ? 3 : 9);
        const isSamePosteDayGlobal = (p1, p2) => {
          if (!p1 || !p2) return false;
          if (nonActivePostes.includes(p1) || nonActivePostes.includes(p2)) return false;
          if (p1 === p2) return true;
          const irmSet = ["IRM", "IRM 1,5T", "IRM 3T"];
          if (irmSet.includes(p1) && irmSet.includes(p2)) return true;
          return false;
        };
        const formatPmNoteForPosteGlobal = (dIso, iid, pCode) => {
          const [yy, mm, dd] = dIso.split("-").map(Number);
          const jsDay = new Date(yy, mm - 1, dd).getDay();
          if (pCode === "CONSULTATION") {
            return jsDay === 2 ? "Consultation Internes (Mardi PM)" : "Consultation Internes (Vendredi PM)";
          }
          if (pCode === "LECTURE") {
            if (jsDay === 2 && !isNoDrapeRelectureTuesday(dIso, jsDay)) return iid === "noe" ? "Relecture avec Pr Drapé" : "Relecture avec Pr Drapé (systématique)";
            return "Lecture (Vendredi PM)";
          }
          if (iid === "noe") return `Phase Socle (${pCode})`;
          return "";
        };
        const unlockedWeekMons = Object.keys(weeksMap).sort().filter(monIso => {
          return !(st.lockedWeeks && st.lockedWeeks[monIso] && st.lockedWeeks[monIso].locked);
        });
        // Si un Vendredi PM n'a pas de CONSULTATION mais a une LECTURE disponible (ex: interne en VACANCES), convertir LECTURE -> CONSULTATION
        unlockedWeekMons.forEach(monIso => {
          weeksMap[monIso].forEach(dIso => {
            if (!st.schedule[dIso] || st.schedule[dIso].holiday) return;
            const [yy, mm, dd] = dIso.split("-").map(Number);
            const jsDay = new Date(yy, mm - 1, dd).getDay();
            if (jsDay !== 5) return;
            const byS = st.schedule[dIso].byInterne;
            const hasCs = allIidsGlobal.some(iid => byS[iid] && byS[iid].pm === "CONSULTATION");
            if (!hasCs) {
              for (const iid of allIidsGlobal) {
                if (iid === "noe" && dIso < "2027-03-01") continue;
                if (custom[dIso + "__" + iid] && custom[dIso + "__" + iid].pm) continue;
                const sl = byS[iid];
                if (sl && sl.pm === "LECTURE" && !isSamePosteDayGlobal(sl.am, "CONSULTATION")) {
                  sl.pm = "CONSULTATION";
                  sl.notePm = formatPmNoteForPosteGlobal(dIso, iid, "CONSULTATION");
                  if (!(custom[dIso + "__" + iid] && custom[dIso + "__" + iid].note)) {
                    sl.note = [sl.noteAm, sl.notePm].filter(Boolean).join(" • ");
                  }
                  break;
                }
              }
            }
          });
        });
        const getWeekCsCountGlobal = (monIso, iid) => {
          let c = 0;
          (weeksMap[monIso] || []).forEach(dIso => {
            if (!st.schedule[dIso] || st.schedule[dIso].holiday) return;
            const sl = st.schedule[dIso].byInterne && st.schedule[dIso].byInterne[iid];
            if (!sl) return;
            if (sl.am === "CONSULTATION") c++;
            if (sl.pm === "CONSULTATION") c++;
          });
          return c;
        };
        const getTotalCsCountGlobal = (iid) => {
          let c = 0;
          Object.keys(st.schedule).forEach(dIso => {
            if (!st.schedule[dIso] || st.schedule[dIso].holiday) return;
            const sl = st.schedule[dIso].byInterne && st.schedule[dIso].byInterne[iid];
            if (!sl) return;
            if (sl.am === "CONSULTATION") c++;
            if (sl.pm === "CONSULTATION") c++;
          });
          return c;
        };
        const getTotalCsDayCountGlobal = (iid, targetJsDay) => {
          let c = 0;
          Object.keys(st.schedule).forEach(dIso => {
            if (!st.schedule[dIso] || st.schedule[dIso].holiday) return;
            const [yy, mm, dd] = dIso.split("-").map(Number);
            if (new Date(yy, mm - 1, dd).getDay() !== targetJsDay) return;
            const sl = st.schedule[dIso].byInterne && st.schedule[dIso].byInterne[iid];
            if (!sl) return;
            if (sl.am === "CONSULTATION") c++;
            if (sl.pm === "CONSULTATION") c++;
          });
          return c;
        };
        const canSwapCsGlobal = (dIso, fromId, toId, allowedPostes) => {
          if (dIso === "2026-11-02") return false;
          if (toId === "noe" && dIso < "2027-03-01") return false;
          if (!st.schedule[dIso] || st.schedule[dIso].holiday) return false;
          if (custom[dIso + "__" + fromId] && custom[dIso + "__" + fromId].pm) return false;
          if (custom[dIso + "__" + toId] && custom[dIso + "__" + toId].pm) return false;
          const [yy, mm, dd] = dIso.split("-").map(Number);
          const jsDay = new Date(yy, mm - 1, dd).getDay();
          const byS = st.schedule[dIso].byInterne;
          if (!byS[fromId] || byS[fromId].pm !== "CONSULTATION" || !byS[toId]) return false;
          const pOther = byS[toId].pm;
          if (!pOther || !allowedPostes.includes(pOther)) return false;
          if (jsDay === 2 && pOther === "LECTURE" && fromId === "noe") return false;
          if ((fromId === "noe" || toId === "noe") && pOther !== "LECTURE" && fromId !== "noe") {
            if (seniorIidsGlobal.some(sId => sId !== fromId && byS[sId] && byS[sId].pm === pOther)) return false;
          }
          if (isSamePosteDayGlobal(byS[fromId].am, pOther) || isSamePosteDayGlobal(byS[toId].am, "CONSULTATION")) return false;
          return true;
        };
        const execSwapCsGlobal = (dIso, fromId, toId) => {
          const byS = st.schedule[dIso].byInterne;
          const pOther = byS[toId].pm;
          byS[fromId].pm = pOther;
          byS[fromId].notePm = formatPmNoteForPosteGlobal(dIso, fromId, pOther);
          if (!(custom[dIso + "__" + fromId] && custom[dIso + "__" + fromId].note)) {
            byS[fromId].note = [byS[fromId].noteAm, byS[fromId].notePm].filter(Boolean).join(" • ");
          }
          byS[toId].pm = "CONSULTATION";
          byS[toId].notePm = formatPmNoteForPosteGlobal(dIso, toId, "CONSULTATION");
          if (!(custom[dIso + "__" + toId] && custom[dIso + "__" + toId].note)) {
            byS[toId].note = [byS[toId].noteAm, byS[toId].notePm].filter(Boolean).join(" • ");
          }
        };

        // 0) Avant le 01/03/2027, Noé ne fait pas de consultation : transférer vers un senior
        unlockedWeekMons.forEach(monIso => {
          (weeksMap[monIso] || []).forEach(dIso => {
            if (dIso >= "2027-03-01" || !st.schedule[dIso] || st.schedule[dIso].holiday) return;
            const byS = st.schedule[dIso].byInterne;
            if (!byS || !byS.noe || byS.noe.pm !== "CONSULTATION") return;
            let swN = false;
            const candsS = seniorIidsGlobal
              .filter(s => getWeekCsCountGlobal(monIso, s) === 0)
              .sort((a, b) => getTotalCsCountGlobal(a) - getTotalCsCountGlobal(b));
            for (const allowedList of [["LECTURE"], ["LECTURE", "ECHO", "SCAN ACHARD", "TDM OLLIER DIAG"]]) {
              for (const uId of candsS) {
                if (canSwapCsGlobal(dIso, "noe", uId, allowedList)) {
                  execSwapCsGlobal(dIso, "noe", uId);
                  swN = true;
                  break;
                }
              }
              if (swN) break;
              for (const midS of seniorIidsGlobal) {
                if (getWeekCsCountGlobal(monIso, midS) !== 1 || !canSwapCsGlobal(dIso, "noe", midS, allowedList)) continue;
                const d2 = (weeksMap[monIso] || []).find(dt => dt !== dIso && st.schedule[dt] && !st.schedule[dt].holiday && st.schedule[dt].byInterne[midS] && st.schedule[dt].byInterne[midS].pm === "CONSULTATION");
                if (!d2) continue;
                for (const uId of candsS) {
                  if (canSwapCsGlobal(d2, midS, uId, allowedList)) {
                    execSwapCsGlobal(d2, midS, uId);
                    execSwapCsGlobal(dIso, "noe", midS);
                    swN = true;
                    break;
                  }
                }
                if (swN) break;
              }
              if (swN) break;
            }
          });
        });

        // 1) Éliminer les semaines avec >= 2 consultations pour un même interne
        unlockedWeekMons.forEach(monIso => {
          for (let it = 0; it < 10; it++) {
            let sw = false;
            for (const allowedList of [["LECTURE"], ["LECTURE", "ECHO", "SCAN ACHARD", "TDM OLLIER DIAG"]]) {
              for (const overId of allIidsGlobal) {
                if (getWeekCsCountGlobal(monIso, overId) < 2) continue;
                const underCandidates = allIidsGlobal
                  .filter(u => u !== overId && getWeekCsCountGlobal(monIso, u) === 0 && !(u === "noe" && monIso < "2027-03-01"))
                  .sort((a, b) => (getTotalCsCountGlobal(a) - targetCsGlobal(a)) - (getTotalCsCountGlobal(b) - targetCsGlobal(b)));
                for (const underId of underCandidates) {
                  for (const dIso of weeksMap[monIso]) {
                    if (canSwapCsGlobal(dIso, overId, underId, allowedList)) {
                      execSwapCsGlobal(dIso, overId, underId);
                      sw = true;
                      break;
                    }
                  }
                  if (sw) break;
                }
                if (sw) break;
              }
              if (sw) break;
            }
            if (!sw) break;
          }
        });

        // 2) Égaliser le total de CONSULTATION sur le semestre (cible 8-9 pour les seniors, 3 pour Noé sur les 2 derniers mois)
        for (let iterG = 0; iterG < 80; iterG++) {
          let swappedG = false;
          const counts = {}, eff = {};
          allIidsGlobal.forEach(iid => {
            counts[iid] = getTotalCsCountGlobal(iid);
            eff[iid] = counts[iid] - targetCsGlobal(iid);
          });
          const sortedIids = allIidsGlobal.slice().sort((a, b) => {
            if (eff[b] !== eff[a]) return eff[b] - eff[a];
            if ((a === "noe") !== (b === "noe")) return a === "noe" ? -1 : 1;
            return counts[b] - counts[a];
          });
          if (eff[sortedIids[0]] - eff[sortedIids[sortedIids.length - 1]] <= 1 && counts.noe <= 3) break;

          for (const allowedList of [["LECTURE"], ["LECTURE", "ECHO", "SCAN ACHARD", "TDM OLLIER DIAG"]]) {
            for (const overId of sortedIids) {
              for (let uIdx = sortedIids.length - 1; uIdx >= 0; uIdx--) {
                const underId = sortedIids[uIdx];
                if (underId === overId) continue;
                if (underId === "noe" && counts.noe >= 3) continue;
                const diffEff = eff[overId] - eff[underId];
                if (!(diffEff >= 2 || (overId === "noe" && counts.noe > 3 && diffEff >= 1))) continue;
                for (const monIso of unlockedWeekMons) {
                  if (underId === "noe" && monIso < "2027-03-01") continue;
                  if (getWeekCsCountGlobal(monIso, overId) === 0 || getWeekCsCountGlobal(monIso, underId) > 0) continue;
                  for (const dIso of weeksMap[monIso]) {
                    if (canSwapCsGlobal(dIso, overId, underId, allowedList)) {
                      execSwapCsGlobal(dIso, overId, underId);
                      swappedG = true;
                      break;
                    }
                  }
                  if (swappedG) break;
                }
                if (swappedG) break;
              }
              if (swappedG) break;
            }
            if (swappedG) break;
          }
          if (!swappedG) break;
        }

        // 3) Équilibrer Mardi PM vs Vendredi PM sans dégrader le total par interne
        for (let iterTF = 0; iterTF < 40; iterTF++) {
          let swappedTF = false;
          const totalC = {}, tueC = {}, friC = {};
          allIidsGlobal.forEach(iid => {
            totalC[iid] = getTotalCsCountGlobal(iid);
            tueC[iid] = getTotalCsDayCountGlobal(iid, 2);
            friC[iid] = getTotalCsDayCountGlobal(iid, 5);
          });
          for (const allowedList of [["LECTURE"], ["LECTURE", "ECHO", "SCAN ACHARD", "TDM OLLIER DIAG"]]) {
            for (const overTueId of allIidsGlobal) {
              if (tueC[overTueId] < friC[overTueId]) continue;
              for (const overFriId of allIidsGlobal) {
                if (overFriId === overTueId) continue;
                if (friC[overFriId] < tueC[overFriId]) continue;
                if ((tueC[overTueId] - friC[overTueId]) + (friC[overFriId] - tueC[overFriId]) < 4) continue;
                if (Math.abs((totalC[overTueId] - targetCsGlobal(overTueId)) - (totalC[overFriId] - targetCsGlobal(overFriId))) > 1) continue;
                for (const monTue of unlockedWeekMons) {
                  if (overFriId === "noe" && monTue < "2027-03-01") continue;
                  if (getWeekCsCountGlobal(monTue, overTueId) === 0 || getWeekCsCountGlobal(monTue, overFriId) > 0) continue;
                  const tueDay = weeksMap[monTue].find(d => {
                    const [y, m, dd] = d.split("-").map(Number);
                    return new Date(y, m - 1, dd).getDay() === 2 && canSwapCsGlobal(d, overTueId, overFriId, allowedList);
                  });
                  if (!tueDay) continue;
                  for (const monFri of unlockedWeekMons) {
                    if (overTueId === "noe" && monFri < "2027-03-01") continue;
                    if (monFri === monTue) continue;
                    if (getWeekCsCountGlobal(monFri, overFriId) === 0 || getWeekCsCountGlobal(monFri, overTueId) > 0) continue;
                    const friDay = weeksMap[monFri].find(d => {
                      const [y, m, dd] = d.split("-").map(Number);
                      return new Date(y, m - 1, dd).getDay() === 5 && canSwapCsGlobal(d, overFriId, overTueId, allowedList);
                    });
                    if (!friDay) continue;
                    execSwapCsGlobal(tueDay, overTueId, overFriId);
                    execSwapCsGlobal(friDay, overFriId, overTueId);
                    swappedTF = true;
                    break;
                  }
                  if (swappedTF) break;
                }
                if (swappedTF) break;
              }
              if (swappedTF) break;
            }
            if (swappedTF) break;
          }
          if (!swappedTF) break;
        }

        // 4) Équilibrage global des vacations d'ÉCHOGRAPHIE (ECHO) et d'IRM (IRM 3T, IRM 1,5T, IRM PM)
        const diagPostesGlobal = ["ECHO", "IRM 3T", "IRM 1,5T", "IRM", "SCAN ACHARD", "TDM OLLIER DIAG"];
        const getWeekIrmPmCntGlobal = (monIso, iid) => {
          let c = 0;
          (weeksMap[monIso] || []).forEach(dIso => {
            if (!st.schedule[dIso] || st.schedule[dIso].holiday) return;
            const sl = st.schedule[dIso].byInterne && st.schedule[dIso].byInterne[iid];
            if (sl && sl.pm === "IRM") c++;
          });
          return c;
        };
        const canSwapDiagGlobal = (monIso, dIso, hKey, i1, i2) => {
          if (dIso === "2026-11-02" || !st.schedule[dIso] || st.schedule[dIso].holiday) return false;
          if (custom[dIso + "__" + i1] && custom[dIso + "__" + i1][hKey]) return false;
          if (custom[dIso + "__" + i2] && custom[dIso + "__" + i2][hKey]) return false;
          const byS = st.schedule[dIso].byInterne;
          if (!byS[i1] || !byS[i2]) return false;
          const p1 = byS[i1][hKey], p2 = byS[i2][hKey];
          if (!p1 || !p2 || p1 === p2 || !diagPostesGlobal.includes(p1) || !diagPostesGlobal.includes(p2)) return false;
          if (i1 === "noe" || i2 === "noe") {
            const senId = i1 === "noe" ? i2 : i1;
            const pNoe = i1 === "noe" ? p1 : p2;
            if (seniorIidsGlobal.some(sOth => sOth !== senId && byS[sOth] && byS[sOth][hKey] === pNoe)) return false;
          }
          const othH = hKey === "am" ? "pm" : "am";
          if (isSamePosteDayGlobal(p2, byS[i1][othH]) || isSamePosteDayGlobal(p1, byS[i2][othH])) return false;
          if (hKey === "pm") {
            if (p2 === "IRM" && p1 !== "IRM" && getWeekIrmPmCntGlobal(monIso, i1) >= 1) return false;
            if (p1 === "IRM" && p2 !== "IRM" && getWeekIrmPmCntGlobal(monIso, i2) >= 1) return false;
          }
          return true;
        };
        const execSwapDiagGlobal = (dIso, hKey, i1, i2) => {
          const byS = st.schedule[dIso].byInterne;
          const nk = hKey === "am" ? "noteAm" : "notePm";
          const p1 = byS[i1][hKey], p2 = byS[i2][hKey];
          byS[i1][hKey] = p2;
          byS[i1][nk] = i1 === "noe" ? `Phase Socle (${p2})` : "";
          if (!(custom[dIso + "__" + i1] && custom[dIso + "__" + i1].note)) {
            byS[i1].note = [byS[i1].noteAm, byS[i1].notePm].filter(Boolean).join(" • ");
          }
          byS[i2][hKey] = p1;
          byS[i2][nk] = i2 === "noe" ? `Phase Socle (${p1})` : "";
          if (!(custom[dIso + "__" + i2] && custom[dIso + "__" + i2].note)) {
            byS[i2].note = [byS[i2].noteAm, byS[i2].notePm].filter(Boolean).join(" • ");
          }
        };
        const evalGlobalDiagScore = (phaseTwo = false) => {
          const echoAm = {}, echoPm = {}, irmAm = {}, irm3t = {}, irm15t = {}, irmPm = {}, ach = {}, oll = {};
          allIidsGlobal.forEach(i => { echoAm[i] = 0; echoPm[i] = 0; irmAm[i] = 0; irm3t[i] = 0; irm15t[i] = 0; irmPm[i] = 0; ach[i] = 0; oll[i] = 0; });
          let wPen = 0;
          Object.keys(weeksMap).forEach(monIso => {
            const we = {}, wi = {};
            allIidsGlobal.forEach(i => { we[i] = 0; wi[i] = 0; });
            (weeksMap[monIso] || []).forEach(dIso => {
              if (!st.schedule[dIso] || st.schedule[dIso].holiday) return;
              const byS = st.schedule[dIso].byInterne;
              ["am", "pm"].forEach(hK => {
                allIidsGlobal.forEach(i => {
                  const v = byS[i] && byS[i][hK];
                  if (v === "ECHO") {
                    if (hK === "am") echoAm[i]++; else echoPm[i]++;
                    we[i]++;
                  } else if ((v === "IRM 3T" || v === "IRM 1,5T") && hK === "am") {
                    irmAm[i]++;
                    if (v === "IRM 3T") irm3t[i]++; else irm15t[i]++;
                    wi[i]++;
                  } else if (v === "IRM" && hK === "pm") {
                    irmPm[i]++;
                    wi[i]++;
                  } else if (v === "SCAN ACHARD") {
                    ach[i]++;
                  } else if (v === "TDM OLLIER DIAG") {
                    oll[i]++;
                  }
                });
              });
            });
            const n = allIidsGlobal.length || 1;
            const me = allIidsGlobal.reduce((s, i) => s + we[i], 0) / n;
            const mi = allIidsGlobal.reduce((s, i) => s + wi[i], 0) / n;
            allIidsGlobal.forEach(i => { wPen += (we[i] - me) ** 2 + (wi[i] - mi) ** 2; });
          });
          const varArr = (arr) => {
            const m = arr.reduce((s, x) => s + x, 0) / (arr.length || 1);
            return arr.reduce((s, x) => s + (x - m) ** 2, 0);
          };
          const echoTot = allIidsGlobal.map(i => echoAm[i] + echoPm[i]);
          const irmTot = allIidsGlobal.map(i => irmAm[i] + irmPm[i]);
          if (phaseTwo) {
            return (
              80 * varArr(echoTot) +
              80 * varArr(irmTot) +
              25 * varArr(allIidsGlobal.map(i => irmAm[i])) +
              25 * varArr(allIidsGlobal.map(i => irmPm[i])) +
              4 * varArr(allIidsGlobal.map(i => echoAm[i])) +
              4 * varArr(allIidsGlobal.map(i => echoPm[i])) +
              3 * varArr(allIidsGlobal.map(i => irm3t[i])) +
              3 * varArr(allIidsGlobal.map(i => irm15t[i])) +
              12 * varArr(allIidsGlobal.map(i => ach[i])) +
              12 * varArr(allIidsGlobal.map(i => oll[i])) +
              4 * varArr(allIidsGlobal.map(i => ach[i] + oll[i])) +
              1.5 * wPen
            );
          }
          return (
            16 * varArr(echoTot) +
            16 * varArr(irmTot) +
            10 * varArr(allIidsGlobal.map(i => irmAm[i])) +
            10 * varArr(allIidsGlobal.map(i => irmPm[i])) +
            3 * varArr(allIidsGlobal.map(i => echoAm[i])) +
            3 * varArr(allIidsGlobal.map(i => echoPm[i])) +
            2 * varArr(allIidsGlobal.map(i => irm3t[i])) +
            2 * varArr(allIidsGlobal.map(i => irm15t[i])) +
            4 * varArr(seniorIidsGlobal.map(s => ach[s])) +
            4 * varArr(seniorIidsGlobal.map(s => oll[s])) +
            1.5 * varArr(allIidsGlobal.map(i => ach[i])) +
            1.5 * varArr(allIidsGlobal.map(i => oll[i])) +
            1.5 * wPen
          );
        };
        for (let iterD = 0; iterD < 80; iterD++) {
          let impD = false;
          let curScoreD = evalGlobalDiagScore(false);
          for (const monIso of unlockedWeekMons) {
            for (const dIso of (weeksMap[monIso] || [])) {
              if (!st.schedule[dIso] || st.schedule[dIso].holiday) continue;
              for (const hK of ["am", "pm"]) {
                for (let idx1 = 0; idx1 < allIidsGlobal.length; idx1++) {
                  for (let idx2 = idx1 + 1; idx2 < allIidsGlobal.length; idx2++) {
                    const i1 = allIidsGlobal[idx1], i2 = allIidsGlobal[idx2];
                    if (canSwapDiagGlobal(monIso, dIso, hK, i1, i2)) {
                      execSwapDiagGlobal(dIso, hK, i1, i2);
                      const newScoreD = evalGlobalDiagScore(false);
                      if (newScoreD < curScoreD - 1e-6) {
                        curScoreD = newScoreD;
                        impD = true;
                      } else {
                        execSwapDiagGlobal(dIso, hK, i1, i2);
                      }
                    }
                  }
                }
              }
            }
          }
          if (!impD) break;
        }

        // 4bis) Équilibrage global des vacations de LECTURE et de SCAN ACHARD (notamment pour Noé)
        const getTotalLecCountGlobal = (iid) => {
          let c = 0;
          Object.keys(st.schedule).forEach(dIso => {
            if (!st.schedule[dIso] || st.schedule[dIso].holiday) return;
            const sl = st.schedule[dIso].byInterne && st.schedule[dIso].byInterne[iid];
            if (!sl) return;
            if (sl.am === "LECTURE") c++;
            if (sl.pm === "LECTURE") c++;
          });
          return c;
        };
        const getTotalAchCountGlobal = (iid) => {
          let c = 0;
          Object.keys(st.schedule).forEach(dIso => {
            if (!st.schedule[dIso] || st.schedule[dIso].holiday) return;
            const sl = st.schedule[dIso].byInterne && st.schedule[dIso].byInterne[iid];
            if (!sl) return;
            if (sl.am === "SCAN ACHARD") c++;
            if (sl.pm === "SCAN ACHARD") c++;
          });
          return c;
        };
        const getWeekLecCountGlobal = (monIso, iid) => {
          let c = 0;
          (weeksMap[monIso] || []).forEach(dIso => {
            if (!st.schedule[dIso] || st.schedule[dIso].holiday) return;
            const sl = st.schedule[dIso].byInterne && st.schedule[dIso].byInterne[iid];
            if (!sl) return;
            if (sl.am === "LECTURE") c++;
            if (sl.pm === "LECTURE") c++;
          });
          return c;
        };
        const getWeekAchCountGlobal = (monIso, iid) => {
          let c = 0;
          (weeksMap[monIso] || []).forEach(dIso => {
            if (!st.schedule[dIso] || st.schedule[dIso].holiday) return;
            const sl = st.schedule[dIso].byInterne && st.schedule[dIso].byInterne[iid];
            if (!sl) return;
            if (sl.am === "SCAN ACHARD") c++;
            if (sl.pm === "SCAN ACHARD") c++;
          });
          return c;
        };
        for (let iterNL = 0; iterNL < 15; iterNL++) {
          const lecC = {}, achC = {};
          allIidsGlobal.forEach(i => { lecC[i] = getTotalLecCountGlobal(i); achC[i] = getTotalAchCountGlobal(i); });
          if ((lecC["noe"] || 0) >= 8) break;
          let bestCand = null;
          let bestSc = -999999;
          for (const monIso of unlockedWeekMons) {
            if (getWeekLecCountGlobal(monIso, "noe") >= 1) continue;
            const noeWAch = getWeekAchCountGlobal(monIso, "noe");
            for (const dIso of (weeksMap[monIso] || [])) {
              if (dIso === "2026-11-02" || !st.schedule[dIso] || st.schedule[dIso].holiday) continue;
              const [yy, mm, dd] = dIso.split("-").map(Number);
              const jsDay = new Date(yy, mm - 1, dd).getDay();
              if (jsDay !== 2 && jsDay !== 5) continue;
              if (custom[dIso + "__noe"] && custom[dIso + "__noe"].pm) continue;
              const byS = st.schedule[dIso].byInterne;
              if (!byS["noe"] || byS["noe"].pm !== "SCAN ACHARD") continue;
              if (isSamePosteDayGlobal(byS["noe"].am, "LECTURE")) continue;
              for (const sId of seniorIidsGlobal) {
                if (custom[dIso + "__" + sId] && custom[dIso + "__" + sId].pm) continue;
                if (!byS[sId] || byS[sId].pm !== "LECTURE") continue;
                if (isSamePosteDayGlobal(byS[sId].am, "SCAN ACHARD")) continue;
                if (seniorIidsGlobal.some(oId => oId !== sId && byS[oId] && byS[oId].pm === "SCAN ACHARD")) continue;
                const sc = 10 * lecC[sId] - 6 * achC[sId] + 3 * noeWAch - 2 * getWeekAchCountGlobal(monIso, sId);
                if (sc > bestSc) {
                  bestSc = sc;
                  bestCand = [dIso, sId];
                }
              }
            }
          }
          if (!bestCand) break;
          const [dSw, sSw] = bestCand;
          const byS = st.schedule[dSw].byInterne;
          byS["noe"].pm = "LECTURE";
          byS["noe"].notePm = formatPmNoteForPosteGlobal(dSw, "noe", "LECTURE");
          if (!(custom[dSw + "__noe"] && custom[dSw + "__noe"].note)) {
            byS["noe"].note = [byS["noe"].noteAm, byS["noe"].notePm].filter(Boolean).join(" • ");
          }
          byS[sSw].pm = "SCAN ACHARD";
          byS[sSw].notePm = formatPmNoteForPosteGlobal(dSw, sSw, "SCAN ACHARD");
          if (!(custom[dSw + "__" + sSw] && custom[dSw + "__" + sSw].note)) {
            byS[sSw].note = [byS[sSw].noteAm, byS[sSw].notePm].filter(Boolean).join(" • ");
          }
        }
        for (let iterEqL = 0; iterEqL < 30; iterEqL++) {
          const lecC = {}, achC = {};
          allIidsGlobal.forEach(i => { lecC[i] = getTotalLecCountGlobal(i); achC[i] = getTotalAchCountGlobal(i); });
          let swappedL = false;
          const overL = allIidsGlobal.filter(i => lecC[i] >= 8).sort((a, b) => (lecC[b] - lecC[a]) || (achC[a] - achC[b]));
          const underL = allIidsGlobal.filter(i => lecC[i] <= 7).sort((a, b) => (lecC[a] - lecC[b]) || (achC[b] - achC[a]));
          for (const oId of overL) {
            for (const uId of underL) {
              if (lecC[oId] - lecC[uId] < 2 && !(lecC[oId] >= 9 && lecC[uId] <= 7)) continue;
              for (const donorP of ["SCAN ACHARD", "ECHO", "TDM OLLIER DIAG"]) {
                for (const monIso of unlockedWeekMons) {
                  if (getWeekLecCountGlobal(monIso, uId) >= 1) continue;
                  for (const dIso of (weeksMap[monIso] || [])) {
                    if (dIso === "2026-11-02" || !st.schedule[dIso] || st.schedule[dIso].holiday) continue;
                    const [yy, mm, dd] = dIso.split("-").map(Number);
                    const jsDay = new Date(yy, mm - 1, dd).getDay();
                    if (jsDay !== 2 && jsDay !== 5) continue;
                    if (custom[dIso + "__" + oId] && custom[dIso + "__" + oId].pm) continue;
                    if (custom[dIso + "__" + uId] && custom[dIso + "__" + uId].pm) continue;
                    const byS = st.schedule[dIso].byInterne;
                    if (!byS[oId] || byS[oId].pm !== "LECTURE" || !byS[uId] || byS[uId].pm !== donorP) continue;
                    if (isSamePosteDayGlobal(byS[oId].am, donorP) || isSamePosteDayGlobal(byS[uId].am, "LECTURE")) continue;
                    if (oId === "noe" || uId === "noe") {
                      if (allIidsGlobal.some(k => k !== oId && k !== uId && byS[k] && byS[k].pm === donorP)) continue;
                    }
                    byS[oId].pm = donorP;
                    byS[oId].notePm = formatPmNoteForPosteGlobal(dIso, oId, donorP);
                    if (!(custom[dIso + "__" + oId] && custom[dIso + "__" + oId].note)) {
                      byS[oId].note = [byS[oId].noteAm, byS[oId].notePm].filter(Boolean).join(" • ");
                    }
                    byS[uId].pm = "LECTURE";
                    byS[uId].notePm = formatPmNoteForPosteGlobal(dIso, uId, "LECTURE");
                    if (!(custom[dIso + "__" + uId] && custom[dIso + "__" + uId].note)) {
                      byS[uId].note = [byS[uId].noteAm, byS[uId].notePm].filter(Boolean).join(" • ");
                    }
                    swappedL = true;
                    break;
                  }
                  if (swappedL) break;
                }
                if (swappedL) break;
              }
              if (swappedL) break;
            }
            if (swappedL) break;
          }
          if (!swappedL) break;
        }

        // 4ter) Second passage d'équilibrage diagnostique intégrant le lissage SCAN ACHARD / TDM OLLIER DIAG
        for (let iterD2 = 0; iterD2 < 80; iterD2++) {
          let impD2 = false;
          let curScoreD2 = evalGlobalDiagScore(true);
          for (const monIso of unlockedWeekMons) {
            for (const dIso of (weeksMap[monIso] || [])) {
              if (!st.schedule[dIso] || st.schedule[dIso].holiday) continue;
              for (const hK of ["am", "pm"]) {
                for (let idx1 = 0; idx1 < allIidsGlobal.length; idx1++) {
                  for (let idx2 = idx1 + 1; idx2 < allIidsGlobal.length; idx2++) {
                    const i1 = allIidsGlobal[idx1], i2 = allIidsGlobal[idx2];
                    if (canSwapDiagGlobal(monIso, dIso, hK, i1, i2)) {
                      execSwapDiagGlobal(dIso, hK, i1, i2);
                      const newScoreD2 = evalGlobalDiagScore(true);
                      if (newScoreD2 < curScoreD2 - 1e-6) {
                        curScoreD2 = newScoreD2;
                        impD2 = true;
                      } else {
                        execSwapDiagGlobal(dIso, hK, i1, i2);
                      }
                    }
                  }
                }
              }
            }
          }
          if (!impD2) break;
        }

        // 4ter-bis) Second passage LECTURE <-> SCAN ACHARD après le lissage diagnostique
        for (let iterNL2 = 0; iterNL2 < 15; iterNL2++) {
          const lecC = {}, achC = {};
          allIidsGlobal.forEach(i => { lecC[i] = getTotalLecCountGlobal(i); achC[i] = getTotalAchCountGlobal(i); });
          if ((lecC["noe"] || 0) >= 8) break;
          let bestCand = null;
          let bestSc = -999999;
          for (const monIso of unlockedWeekMons) {
            if (getWeekLecCountGlobal(monIso, "noe") >= 1) continue;
            const noeWAch = getWeekAchCountGlobal(monIso, "noe");
            for (const dIso of (weeksMap[monIso] || [])) {
              if (dIso === "2026-11-02" || !st.schedule[dIso] || st.schedule[dIso].holiday) continue;
              const [yy, mm, dd] = dIso.split("-").map(Number);
              const jsDay = new Date(yy, mm - 1, dd).getDay();
              if (jsDay !== 2 && jsDay !== 5) continue;
              if (custom[dIso + "__noe"] && custom[dIso + "__noe"].pm) continue;
              const byS = st.schedule[dIso].byInterne;
              if (!byS["noe"] || byS["noe"].pm !== "SCAN ACHARD") continue;
              if (isSamePosteDayGlobal(byS["noe"].am, "LECTURE")) continue;
              for (const sId of seniorIidsGlobal) {
                if (custom[dIso + "__" + sId] && custom[dIso + "__" + sId].pm) continue;
                if (!byS[sId] || byS[sId].pm !== "LECTURE") continue;
                if (isSamePosteDayGlobal(byS[sId].am, "SCAN ACHARD")) continue;
                if (seniorIidsGlobal.some(oId => oId !== sId && byS[oId] && byS[oId].pm === "SCAN ACHARD")) continue;
                const sc = 10 * lecC[sId] - 6 * achC[sId] + 3 * noeWAch - 2 * getWeekAchCountGlobal(monIso, sId);
                if (sc > bestSc) {
                  bestSc = sc;
                  bestCand = [dIso, sId];
                }
              }
            }
          }
          if (!bestCand) break;
          const [dSw, sSw] = bestCand;
          const byS = st.schedule[dSw].byInterne;
          byS["noe"].pm = "LECTURE";
          byS["noe"].notePm = formatPmNoteForPosteGlobal(dSw, "noe", "LECTURE");
          if (!(custom[dSw + "__noe"] && custom[dSw + "__noe"].note)) {
            byS["noe"].note = [byS["noe"].noteAm, byS["noe"].notePm].filter(Boolean).join(" • ");
          }
          byS[sSw].pm = "SCAN ACHARD";
          byS[sSw].notePm = formatPmNoteForPosteGlobal(dSw, sSw, "SCAN ACHARD");
          if (!(custom[dSw + "__" + sSw] && custom[dSw + "__" + sSw].note)) {
            byS[sSw].note = [byS[sSw].noteAm, byS[sSw].notePm].filter(Boolean).join(" • ");
          }
        }
        for (let iterEqL2 = 0; iterEqL2 < 30; iterEqL2++) {
          const lecC = {}, achC = {};
          allIidsGlobal.forEach(i => { lecC[i] = getTotalLecCountGlobal(i); achC[i] = getTotalAchCountGlobal(i); });
          let swappedL = false;
          const overL = allIidsGlobal.filter(i => lecC[i] >= 8).sort((a, b) => (lecC[b] - lecC[a]) || (achC[a] - achC[b]));
          const underL = allIidsGlobal.filter(i => lecC[i] <= 8).sort((a, b) => (lecC[a] - lecC[b]) || (achC[b] - achC[a]));
          for (const oId of overL) {
            for (const uId of underL) {
              if (lecC[oId] - lecC[uId] < 2 && !(lecC[oId] >= 9 && lecC[uId] <= 7)) continue;
              for (const donorP of ["SCAN ACHARD", "ECHO", "TDM OLLIER DIAG"]) {
                for (const monIso of unlockedWeekMons) {
                  if (getWeekLecCountGlobal(monIso, uId) >= 1) continue;
                  for (const dIso of (weeksMap[monIso] || [])) {
                    if (dIso === "2026-11-02" || !st.schedule[dIso] || st.schedule[dIso].holiday) continue;
                    const [yy, mm, dd] = dIso.split("-").map(Number);
                    const jsDay = new Date(yy, mm - 1, dd).getDay();
                    if (jsDay !== 2 && jsDay !== 5) continue;
                    if (custom[dIso + "__" + oId] && custom[dIso + "__" + oId].pm) continue;
                    if (custom[dIso + "__" + uId] && custom[dIso + "__" + uId].pm) continue;
                    const byS = st.schedule[dIso].byInterne;
                    if (!byS[oId] || byS[oId].pm !== "LECTURE" || !byS[uId] || byS[uId].pm !== donorP) continue;
                    if (isSamePosteDayGlobal(byS[oId].am, donorP) || isSamePosteDayGlobal(byS[uId].am, "LECTURE")) continue;
                    if (oId === "noe" || uId === "noe") {
                      if (allIidsGlobal.some(k => k !== oId && k !== uId && byS[k] && byS[k].pm === donorP)) continue;
                    }
                    byS[oId].pm = donorP;
                    byS[oId].notePm = formatPmNoteForPosteGlobal(dIso, oId, donorP);
                    if (!(custom[dIso + "__" + oId] && custom[dIso + "__" + oId].note)) {
                      byS[oId].note = [byS[oId].noteAm, byS[oId].notePm].filter(Boolean).join(" • ");
                    }
                    byS[uId].pm = "LECTURE";
                    byS[uId].notePm = formatPmNoteForPosteGlobal(dIso, uId, "LECTURE");
                    if (!(custom[dIso + "__" + uId] && custom[dIso + "__" + uId].note)) {
                      byS[uId].note = [byS[uId].noteAm, byS[uId].notePm].filter(Boolean).join(" • ");
                    }
                    swappedL = true;
                    break;
                  }
                  if (swappedL) break;
                }
                if (swappedL) break;
              }
              if (swappedL) break;
            }
            if (swappedL) break;
          }
          if (!swappedL) break;
        }

        // 4quater) Lissage fin GESTES (C) <-> SCAN ACHARD entre seniors lorsque l'écart combiné est >= 2
        for (let iterGA = 0; iterGA < 10; iterGA++) {
          const gestC = {}, achC = {};
          seniorIidsGlobal.forEach(s => {
            let gc = 0;
            Object.keys(st.schedule).forEach(dIso => {
              if (!st.schedule[dIso] || st.schedule[dIso].holiday) return;
              const sl = st.schedule[dIso].byInterne && st.schedule[dIso].byInterne[s];
              if (!sl) return;
              if (sl.am === "GESTES (C)" || sl.am === "ALLURA") gc++;
              if (sl.pm === "GESTES (C)" || sl.pm === "ALLURA") gc++;
            });
            gestC[s] = gc;
            achC[s] = getTotalAchCountGlobal(s);
          });
          let swappedGA = false;
          const overGList = [...seniorIidsGlobal].sort((a, b) => gestC[b] - gestC[a]);
          const underGList = [...seniorIidsGlobal].sort((a, b) => gestC[a] - gestC[b]);
          for (const overG of overGList) {
            for (const underG of underGList) {
              if (gestC[overG] - gestC[underG] < 2 || achC[underG] - achC[overG] < 2) continue;
              for (const monIso of unlockedWeekMons) {
                let wGU = 0;
                (weeksMap[monIso] || []).forEach(dIso => {
                  if (!st.schedule[dIso] || st.schedule[dIso].holiday) return;
                  const sl = st.schedule[dIso].byInterne && st.schedule[dIso].byInterne[underG];
                  if (!sl) return;
                  if (sl.am === "GESTES (C)" || sl.am === "ALLURA") wGU++;
                  if (sl.pm === "GESTES (C)" || sl.pm === "ALLURA") wGU++;
                });
                if (wGU >= 2) continue;
                for (const dIso of (weeksMap[monIso] || [])) {
                  if (dIso === "2026-11-02" || !st.schedule[dIso] || st.schedule[dIso].holiday) continue;
                  const byS = st.schedule[dIso].byInterne;
                  for (const hK of ["am", "pm"]) {
                    if (custom[dIso + "__" + overG] && custom[dIso + "__" + overG][hK]) continue;
                    if (custom[dIso + "__" + underG] && custom[dIso + "__" + underG][hK]) continue;
                    if (!byS[overG] || byS[overG][hK] !== "GESTES (C)" || !byS[underG] || byS[underG][hK] !== "SCAN ACHARD") continue;
                    const othH = hK === "am" ? "pm" : "am";
                    if (isSamePosteDayGlobal(byS[overG][othH], "SCAN ACHARD") || isSamePosteDayGlobal(byS[underG][othH], "GESTES (C)")) continue;
                    const nk = hK === "am" ? "noteAm" : "notePm";
                    byS[overG][hK] = "SCAN ACHARD";
                    byS[overG][nk] = "";
                    if (!(custom[dIso + "__" + overG] && custom[dIso + "__" + overG].note)) {
                      byS[overG].note = [byS[overG].noteAm, byS[overG].notePm].filter(Boolean).join(" • ");
                    }
                    byS[underG][hK] = "GESTES (C)";
                    byS[underG][nk] = "";
                    if (!(custom[dIso + "__" + underG] && custom[dIso + "__" + underG].note)) {
                      byS[underG].note = [byS[underG].noteAm, byS[underG].notePm].filter(Boolean).join(" • ");
                    }
                    swappedGA = true;
                    break;
                  }
                  if (swappedGA) break;
                }
                if (swappedGA) break;
              }
              if (swappedGA) break;
            }
            if (swappedGA) break;
          }
          if (!swappedGA) break;
        }
      }

      // 3. Reconstruire dayObj.am, dayObj.pm et dayObj.slots
      Object.keys(st.schedule).forEach(iso => {
        const dayObj = st.schedule[iso];
        if (!dayObj || dayObj.holiday || !dayObj.byInterne) return;
        const amCounts = {};
        const pmCounts = {};
        Object.keys(dayObj.byInterne).forEach(iid => {
          const sl = dayObj.byInterne[iid];
          if (sl.am && !["1/2 journée libre", "RG", "VACANCES", "FÉRIÉ", "FORMATION / ACCUEIL"].includes(sl.am)) {
            amCounts[sl.am] = (amCounts[sl.am] || 0) + 1;
          }
          if (sl.pm && !["1/2 journée libre", "RG", "VACANCES", "FÉRIÉ", "FORMATION / ACCUEIL"].includes(sl.pm)) {
            pmCounts[sl.pm] = (pmCounts[sl.pm] || 0) + 1;
          }
        });
        dayObj.am = [];
        dayObj.pm = [];
        Object.keys(dayObj.byInterne).forEach(iid => {
          const intObj = st.internes.find(x => x.id === iid);
          const slot = dayObj.byInterne[iid];
          const isSocle = Boolean(slot.isSocle || (intObj && intObj.isSocle));
          dayObj.am.push({
            poste: slot.am,
            interneId: iid,
            interne: intObj ? intObj.shortName : iid,
            isSocle,
            binome: isSocle && (amCounts[slot.am] > 1),
            note: slot.noteAm || "",
            absStatus: slot.absStatus || null
          });
          dayObj.pm.push({
            poste: slot.pm,
            interneId: iid,
            interne: intObj ? intObj.shortName : iid,
            isSocle,
            binome: isSocle && (pmCounts[slot.pm] > 1),
            note: slot.notePm || "",
            absStatus: slot.absStatus || null
          });
        });
        (dayObj.closedAm || []).forEach(cl => {
          dayObj.am.push({
            poste: cl.poste,
            interneId: null,
            interne: cl.reason || cl.status || "FERMÉ",
            closed: true,
            reason: cl.reason || cl.status || "FERMÉ"
          });
        });
        (dayObj.closedPm || []).forEach(cl => {
          dayObj.pm.push({
            poste: cl.poste,
            interneId: null,
            interne: cl.reason || cl.status || "FERMÉ",
            closed: true,
            reason: cl.reason || cl.status || "FERMÉ"
          });
        });
        dayObj.slots = dayObj.byInterne;
      });
    }

    function computeStatsByInterne(overrideSlot) {
      const stats = {};
      STATE.internes.forEach(i => {
        stats[i.id] = {
          activeHalfDays: 0,
          freeHalfDays: 0,
          freeAmHalfDays: 0,
          freePmHalfDays: 0,
          vacHalfDays: 0,
          rgHalfDays: 0,
          gardesCount: 0,
          gardesWeekendCount: 0,
          casMardi: 0,
          biblioVendredi: 0,
          coursInternes: 0,
          byModality: { TDM_SAU: 0, TDM_SAU_AM: 0, TDM_SAU_PM: 0, SCAN_ACHARD: 0, TDM_OLLIER: 0, TDM: 0, IRM_AM: 0, IRM_PM: 0, IRM: 0, ECHO: 0, RI_GESTES: 0, RI_GESTES_AM: 0, RI_GESTES_PM: 0, CONSULTATION: 0, CONSULTATION_TUE: 0, CONSULTATION_FRI: 0, LECTURE: 0, LECTURE_CS: 0 }
        };
      });

      Object.keys(STATE.interneGardes || {}).forEach(gIso => {
        const g = STATE.interneGardes[gIso];
        if (g && g.interneId && stats[g.interneId]) {
          stats[g.interneId].gardesCount++;
          const [yy, mm, dd] = gIso.split("-").map(Number);
          const wd = new Date(yy, mm - 1, dd).getDay();
          if (wd === 0 || wd === 6) {
            stats[g.interneId].gardesWeekendCount++;
          }
        }
      });

      Object.keys(STATE.schedule).forEach(iso => {
        const d = STATE.schedule[iso];
        if (!d || d.holiday || !d.byInterne) return;
        const [yyS, mmS, ddS] = iso.split("-").map(Number);
        const jsDayS = new Date(yyS, mmS - 1, ddS).getDay();
        Object.keys(d.byInterne).forEach(iid => {
          if (!stats[iid]) return;
          const isOver = Boolean(overrideSlot && overrideSlot.iso === iso && overrideSlot.iid === iid);
          const slots = isOver
            ? [["am", overrideSlot.am], ["pm", overrideSlot.pm]]
            : [["am", d.byInterne[iid].am], ["pm", d.byInterne[iid].pm]];
          slots.forEach(([hKey, p]) => {
            const up = String(p || "").toUpperCase();
            if (up.includes("LIBRE")) {
              stats[iid].freeHalfDays++;
              if (hKey === "am") stats[iid].freeAmHalfDays++;
              else stats[iid].freePmHalfDays++;
            } else if (up === "VACANCES") {
              stats[iid].vacHalfDays++;
            } else if (up === "RG") {
              stats[iid].rgHalfDays++;
            } else if (up !== "FÉRIÉ" && !up.includes("FORMATION")) {
              stats[iid].activeHalfDays++;
              if (up.includes("IRM")) {
                stats[iid].byModality.IRM++;
                if (hKey === "pm") stats[iid].byModality.IRM_PM++;
                else stats[iid].byModality.IRM_AM++;
              }
              else if (up.includes("ECHO")) stats[iid].byModality.ECHO++;
              else if (up.includes("ACHARD")) stats[iid].byModality.SCAN_ACHARD++;
              else if (up.includes("OLLIER DIAG") || up.includes("OLLIER 3") || up === "TDM OLLIER" || up === "SCAN OLLIER") {
                stats[iid].byModality.TDM_OLLIER++;
                stats[iid].byModality.TDM++;
              }
              else if (up.includes("SAU") || up.includes("OLLIER 4")) {
                stats[iid].byModality.TDM_SAU++;
                if (hKey === "am") stats[iid].byModality.TDM_SAU_AM++;
                else stats[iid].byModality.TDM_SAU_PM++;
                stats[iid].byModality.TDM++;
              }
              else if (up.includes("GESTES") || up.includes("ALLURA")) {
                stats[iid].byModality.RI_GESTES++;
                if (hKey === "am") stats[iid].byModality.RI_GESTES_AM++;
                else stats[iid].byModality.RI_GESTES_PM++;
              }
              else if (up.includes("CONSULT") || up === "CS") {
                stats[iid].byModality.CONSULTATION++;
                if (jsDayS === 2) stats[iid].byModality.CONSULTATION_TUE++;
                else if (jsDayS === 5) stats[iid].byModality.CONSULTATION_FRI++;
                stats[iid].byModality.LECTURE_CS++;
              }
              else if (up.includes("LECTURE")) {
                stats[iid].byModality.LECTURE++;
                stats[iid].byModality.LECTURE_CS++;
              }
              else stats[iid].byModality.TDM++;
            }
          });
        });
      });

      (STATE.presentations || []).forEach(pr => {
        if (pr.interneId && stats[pr.interneId]) {
          if (pr.type === "cas_mardi") stats[pr.interneId].casMardi++;
          if (pr.type === "biblio_vendredi") stats[pr.interneId].biblioVendredi++;
          if (pr.type === "cours_internes") stats[pr.interneId].coursInternes++;
        }
      });

      return stats;
    }

    function computeWeekStatsByInterne(monIso, overrideSlot) {
      const targetMon = monIso || getMondayOfWeek(currentDateIso);
      const dayLabels = ["Lun", "Mar", "Mer", "Jeu", "Ven"];
      const weekStats = {};
      STATE.internes.forEach(i => {
        weekStats[i.id] = {
          weekVac: 0,
          weekOff: 0,
          weekOffAm: 0,
          weekOffPm: 0,
          weekOffSlots: [],
          weekSau: 0,
          weekSauAm: 0,
          weekSauPm: 0,
          weekSauSlots: [],
          weekAchard: 0,
          weekAchardSlots: [],
          weekOllier: 0,
          weekOllierSlots: [],
          weekIrmAm: 0,
          weekIrmAmSlots: [],
          weekIrmPm: 0,
          weekIrmPmSlots: [],
          weekEcho: 0,
          weekEchoSlots: [],
          weekGestes: 0,
          weekGestesAm: 0,
          weekGestesPm: 0,
          weekGestesSlots: [],
          weekCs: 0,
          weekCsSlots: [],
          weekLecture: 0,
          weekLectureSlots: [],
          weekGardes: 0,
          weekGardesWeekend: 0,
          weekGardesDays: [],
          weekCasMardi: 0,
          weekBiblioVendredi: 0,
          weekCoursInternes: 0,
          sauTarget: i.isSocle ? 3 : 2,
          weekCongesHalf: 0,
          weekRgHalf: 0
        };
      });

      const weekDayNames7 = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"];
      for (let off7 = 0; off7 < 7; off7++) {
        const gIso = addDaysIso(targetMon, off7);
        const g = STATE.interneGardes ? STATE.interneGardes[gIso] : null;
        if (g && g.interneId && weekStats[g.interneId]) {
          weekStats[g.interneId].weekGardes++;
          if (off7 >= 5) weekStats[g.interneId].weekGardesWeekend++;
          weekStats[g.interneId].weekGardesDays.push(weekDayNames7[off7]);
        }
      }

      const friIso = addDaysIso(targetMon, 4);
      (STATE.presentations || []).forEach(pr => {
        if (pr && pr.interneId && weekStats[pr.interneId] && pr.date >= targetMon && pr.date <= friIso) {
          if (pr.type === "cas_mardi") weekStats[pr.interneId].weekCasMardi++;
          if (pr.type === "biblio_vendredi") weekStats[pr.interneId].weekBiblioVendredi++;
          if (pr.type === "cours_internes") weekStats[pr.interneId].weekCoursInternes++;
        }
      });

      for (let off = 0; off < 5; off++) {
        const dIso = addDaysIso(targetMon, off);
        const dObj = STATE.schedule[dIso];
        if (!dObj || dObj.holiday || !dObj.byInterne) continue;
        STATE.internes.forEach(i => {
          const iid = i.id;
          const isOver = Boolean(overrideSlot && overrideSlot.iso === dIso && overrideSlot.iid === iid);
          const rawSlot = dObj.byInterne[iid];
          if (!rawSlot && !isOver) return;
          const am = isOver ? overrideSlot.am : rawSlot.am;
          const pm = isOver ? overrideSlot.pm : rawSlot.pm;
          [["am", am, "Mat"], ["pm", pm, "PM"]].forEach(([hKey, pVal, hShort]) => {
            const up = String(pVal || "").toUpperCase();
            const slotLbl = `${dayLabels[off]} ${hShort}`;
            if (up.includes("LIBRE")) {
              weekStats[iid].weekOff++;
              if (hKey === "am") weekStats[iid].weekOffAm++;
              else weekStats[iid].weekOffPm++;
              weekStats[iid].weekOffSlots.push(slotLbl);
            } else if (up === "VACANCES") {
              weekStats[iid].weekCongesHalf++;
            } else if (up === "RG") {
              weekStats[iid].weekRgHalf++;
            } else if (up !== "FÉRIÉ" && !up.includes("FORMATION")) {
              weekStats[iid].weekVac++;
              if (up.includes("SAU") || up.includes("OLLIER 4")) {
                weekStats[iid].weekSau++;
                if (hKey === "am") weekStats[iid].weekSauAm++;
                else weekStats[iid].weekSauPm++;
                weekStats[iid].weekSauSlots.push(slotLbl);
              }
              else if (up.includes("ACHARD")) {
                weekStats[iid].weekAchard++;
                weekStats[iid].weekAchardSlots.push(slotLbl);
              }
              else if (up.includes("OLLIER DIAG") || up.includes("OLLIER 3") || up === "TDM OLLIER" || up === "SCAN OLLIER") {
                weekStats[iid].weekOllier++;
                weekStats[iid].weekOllierSlots.push(slotLbl);
              }
              else if (up.includes("IRM")) {
                if (hKey === "pm") {
                  weekStats[iid].weekIrmPm++;
                  weekStats[iid].weekIrmPmSlots.push(slotLbl);
                } else {
                  weekStats[iid].weekIrmAm++;
                  weekStats[iid].weekIrmAmSlots.push(slotLbl);
                }
              }
              else if (up.includes("ECHO")) {
                weekStats[iid].weekEcho++;
                weekStats[iid].weekEchoSlots.push(slotLbl);
              }
              else if (up.includes("GESTES") || up.includes("ALLURA")) {
                weekStats[iid].weekGestes++;
                if (hKey === "am") weekStats[iid].weekGestesAm++;
                else weekStats[iid].weekGestesPm++;
                weekStats[iid].weekGestesSlots.push(slotLbl);
              }
              else if (up.includes("CONSULT") || up === "CS") {
                weekStats[iid].weekCs++;
                weekStats[iid].weekCsSlots.push(slotLbl);
              }
              else if (up.includes("LECTURE")) {
                weekStats[iid].weekLecture++;
                weekStats[iid].weekLectureSlots.push(slotLbl);
              }
            }
          });
        });
      }

      return weekStats;
    }

    function toggleChefOffVacSummary() {
      showChefOffVacSummary = !showChefOffVacSummary;
      renderChefModeUI();
    }

    function renderChefOffVacSummaryHtml(monIso) {
      const targetMon = monIso || getMondayOfWeek(currentDateIso);
      const weekStats = computeWeekStatsByInterne(targetMon);

      let cardsHtml = "";
      STATE.internes.forEach(i => {
        const w = weekStats[i.id] || { weekVac: 0, weekOff: 0, weekOffSlots: [], weekSau: 0, weekSauAm: 0, weekSauPm: 0, weekIrmPm: 0, weekGestes: 0, weekGestesAm: 0, weekGestesPm: 0, sauTarget: i.isSocle ? 3 : 2, weekCongesHalf: 0, weekRgHalf: 0 };
        const absHalf = w.weekCongesHalf + w.weekRgHalf;
        const isFullWeekAbs = absHalf >= 8;

        let offPillClass = "off-ok";
        let cardQuotaClass = "";
        if (w.weekOff > 2) {
          offPillClass = "off-danger";
          cardQuotaClass = "danger-quota";
        } else if (w.weekOff < 2 && absHalf < 6) {
          offPillClass = "off-warn";
          cardQuotaClass = "warn-quota";
        }
        const sauPillClass = w.weekSau > w.sauTarget ? "off-warn" : "off-ok";
        const irmPmPillClass = w.weekIrmPm > 1 ? "off-warn" : "off-ok";

        const slotParts = [];
        if (w.weekOffSlots.length > 0) slotParts.push(`Off : ${w.weekOffSlots.join(" • ")}`);
        if (w.weekCongesHalf > 0) slotParts.push(`${w.weekCongesHalf / 2}j Congé`);
        if (w.weekRgHalf > 0) slotParts.push(`${w.weekRgHalf / 2}j RG`);
        const offSlotsLabel = slotParts.length > 0
          ? slotParts.join(" • ")
          : (isFullWeekAbs ? "En congés / RG" : "⚠️ 0 demi-off");

        cardsHtml += `
          <div class="chef-offvac-card ${cardQuotaClass}" onclick="openVacationEditModal('${currentDateIso}', '${i.id}')" title="Modifier les postes de ${i.fullName}">
            <div class="chef-offvac-top">
              <div class="chef-offvac-name">
                <span style="width:8px;height:8px;border-radius:50%;background:${i.color};display:inline-block;flex-shrink:0;"></span>
                <span>${i.shortName}</span>
              </div>
              <span class="offvac-pill vac-count">${w.weekVac} vac.</span>
            </div>
            <div class="chef-offvac-badges">
              <span class="offvac-pill ${offPillClass}">${w.weekOff}/2 Off</span>
              <span class="offvac-pill ${sauPillClass}" title="Quota Scanner SAU : ${w.sauTarget} / semaine (${w.weekSauAm || 0} Matin / ${w.weekSauPm || 0} PM)">${w.weekSau}/${w.sauTarget} SAU <span style="font-weight:700;opacity:0.85;">(${w.weekSauAm || 0}M/${w.weekSauPm || 0}PM)</span></span>
              <span class="offvac-pill ${irmPmPillClass}" title="Quota IRM d'après-midi : max 1 / semaine (sauf exception)">${w.weekIrmPm}/1 IRM PM</span>
              ${w.weekGestes ? `<span class="offvac-pill" style="background:#FFE4E6;color:#BE123C;border:1px solid #FDA4AF;" title="Poste C (Gestes)">${w.weekGestes} Poste C</span>` : ""}
            </div>
            <div class="chef-offvac-slots" title="${offSlotsLabel}">${offSlotsLabel}</div>
          </div>
        `;
      });

      return `
        <div class="chef-offvac-section">
          <div class="chef-offvac-grid">${cardsHtml}</div>
        </div>
      `;
    }

    function formatDateFr(iso, withYear = false) {
      if (!iso) return "";
      const [y, m, d] = iso.split("-").map(Number);
      const dt = new Date(y, m - 1, d);
      const days = ["Dim", "Lun", "Mar", "Mer", "Jeu", "Ven", "Sam"];
      const months = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];
      return `${days[dt.getDay()]} ${d} ${months[m - 1]}${withYear ? " " + y : ""}`;
    }

    function formatShortDayHeader(iso) {
      if (!iso) return "";
      const [y, m, d] = iso.split("-").map(Number);
      const dt = new Date(y, m - 1, d);
      const days = ["Dim", "Lun", "Mar", "Mer", "Jeu", "Ven", "Sam"];
      const dd = String(d).padStart(2, "0");
      const mm = String(m).padStart(2, "0");
      return `${days[dt.getDay()]} ${dd}/${mm}`;
    }

    function getMondayOfWeek(iso) {
      const [y, m, d] = iso.split("-").map(Number);
      const dt = new Date(y, m - 1, d, 12, 0, 0);
      const day = dt.getDay();
      const diff = (day === 0 ? -6 : 1 - day);
      dt.setDate(dt.getDate() + diff);
      const yy = dt.getFullYear();
      const mm = String(dt.getMonth() + 1).padStart(2, "0");
      const dd = String(dt.getDate()).padStart(2, "0");
      return `${yy}-${mm}-${dd}`;
    }

    function addDaysIso(iso, delta) {
      const [y, m, d] = iso.split("-").map(Number);
      const dt = new Date(y, m - 1, d);
      dt.setDate(dt.getDate() + delta);
      const yy = dt.getFullYear();
      const mm = String(dt.getMonth() + 1).padStart(2, "0");
      const dd = String(dt.getDate()).padStart(2, "0");
      return `${yy}-${mm}-${dd}`;
    }

    function isChefId(id) {
      return String(id || "").startsWith("chef_");
    }

    function getChefById(cid) {
      const list = STATE.chefs || [];
      return list.find(c => c.id === cid) || list[0] || {
        id: "chef_tl", code: "TL", prenom: "Thomas", nom: "LEFÈVRE",
        fullName: "Dr Thomas LEFÈVRE", shortName: "Dr T. Lefèvre",
        initials: "TL", color: "#0284C7", role: "Chef de Clinique"
      };
    }

    function doesDocMatchChef(docStr, chef) {
      if (!docStr || !chef) return false;
      const up = String(docStr).toUpperCase();
      const code = String(chef.code || "").toUpperCase();
      const nom = String(chef.nom || "").toUpperCase();
      const re = new RegExp("(^|[^A-Z])" + code + "([^A-Z]|$)");
      if (re.test(up)) return true;
      if (nom && up.includes(nom)) return true;
      if (code === "MIHOUBI" && (up.includes("MD") || up.includes("MIHOUBI"))) return true;
      return false;
    }

    function getChefSlotsForDate(iso, chef) {
      const ch = (STATE.chefsPlanning && STATE.chefsPlanning[iso]) ? STATE.chefsPlanning[iso] : { am: [], pm: [] };
      const am = (ch.am || []).filter(x => doesDocMatchChef(x.doc, chef)).map(x => x.poste);
      const pm = (ch.pm || []).filter(x => doesDocMatchChef(x.doc, chef)).map(x => x.poste);
      const g = (STATE.chefsGardes && STATE.chefsGardes[iso]) ? STATE.chefsGardes[iso] : null;
      let isGarde = false;
      if (g && Array.isArray(g.noms)) {
        const matches = chef.gardeMatch || [chef.nom];
        isGarde = g.noms.some(n => matches.some(m => String(n).toUpperCase().includes(String(m).toUpperCase())));
      }
      return { am, pm, isGarde, gardeNature: g ? g.nature : "" };
    }

    function computeChefStats(chef) {
      let totalHalfDays = 0;
      let gardesCount = 0;
      let coursMardiCount = 0;
      Object.keys(STATE.chefsPlanning || {}).forEach(iso => {
        const sl = getChefSlotsForDate(iso, chef);
        if (sl.am.length > 0) totalHalfDays++;
        if (sl.pm.length > 0) totalHalfDays++;
      });
      Object.keys(STATE.chefsGardes || {}).forEach(iso => {
        const g = STATE.chefsGardes[iso];
        if (g && Array.isArray(g.noms)) {
          const matches = chef.gardeMatch || [chef.nom];
          if (g.noms.some(n => matches.some(m => String(n).toUpperCase().includes(String(m).toUpperCase())))) {
            gardesCount++;
          }
        }
      });
      (STATE.presentations || []).forEach(p => {
        if (p.chefIntervenant && String(p.chefIntervenant).toUpperCase().includes(String(chef.nom).toUpperCase())) {
          coursMardiCount++;
        }
      });
      return { totalHalfDays, gardesCount, coursMardiCount };
    }

    /* =========================================================================
     * DÉTECTION DES JOURS QUI BLOQUENT & VALIDATION DES VACANCES (ESPACE CHEF)
     * ========================================================================= */
    function groupAbsenceRequests(absList) {
      const sorted = (absList || []).slice().sort((a, b) => {
        if (a.interneId !== b.interneId) return a.interneId.localeCompare(b.interneId);
        return a.date.localeCompare(b.date);
      });
      const groups = [];
      sorted.forEach(a => {
        if (!a || !a.date || !a.interneId) return;
        const st = a.status || "pending";
        const last = groups.length ? groups[groups.length - 1] : null;
        if (
          last &&
          last.interneId === a.interneId &&
          last.type === a.type &&
          last.status === st &&
          addDaysIso(last.endDate, 1) === a.date
        ) {
          last.endDate = a.date;
          last.dates.push(a.date);
          last.ids.push(a.id);
          const [yy, mm, dd] = a.date.split("-").map(Number);
          const jsDay = new Date(yy, mm - 1, dd).getDay();
          if (jsDay >= 1 && jsDay <= 5) last.weekdaysCount++;
        } else {
          const [yy, mm, dd] = a.date.split("-").map(Number);
          const jsDay = new Date(yy, mm - 1, dd).getDay();
          groups.push({
            groupId: `grp-${a.interneId}-${a.date}`,
            interneId: a.interneId,
            interneName: a.interneName || getInterneById(a.interneId).fullName,
            type: a.type || "CA 1",
            status: st,
            comment: a.comment || "",
            startDate: a.date,
            endDate: a.date,
            dates: [a.date],
            ids: [a.id],
            weekdaysCount: (jsDay >= 1 && jsDay <= 5) ? 1 : 0
          });
        }
      });
      return groups.sort((a, b) => a.startDate.localeCompare(b.startDate));
    }

    function computeBlockingDays(st) {
      const stateRef = st || STATE;
      const sched = stateRef.schedule || {};
      const decisions = stateRef.chefDecisions || {};
      const seniorIds = ["gabriel", "marwane", "milan", "nathanael", "oussama"];
      const allInterneIds = ["gabriel", "noe", "marwane", "milan", "nathanael", "oussama"];
      const donorPriority = ["TDM OLLIER DIAG", "SCAN ACHARD", "ECHO", "IRM 1,5T", "IRM", "IRM 3T", "ALLURA", "GESTES (C)", "CONSULTATION", "LECTURE", "1/2 journée libre"];

      const issues = [];
      const byDate = {};

      function addIssue(issue) {
        if (decisions[issue.id] && decisions[issue.id].resolved) return;
        issues.push(issue);
        if (!byDate[issue.date]) byDate[issue.date] = [];
        byDate[issue.date].push(issue);
      }

      // Pré-calcul des groupes d'absences pour repérer les mardis/vendredis isolés
      const activeAbs = (stateRef.absences || []).filter(a => a && a.status !== "rejected");
      const groups = groupAbsenceRequests(activeAbs);
      const isolatedGroupByDateAndInt = {};
      groups.forEach(g => {
        if (g.weekdaysCount > 0 && g.weekdaysCount <= 2 && g.type !== "Repos de garde") {
          g.dates.forEach(dIso => {
            const [yy, mm, dd] = dIso.split("-").map(Number);
            const jsDay = new Date(yy, mm - 1, dd).getDay();
            if (jsDay === 2 || jsDay === 5) {
              isolatedGroupByDateAndInt[dIso + "__" + g.interneId] = g;
            }
          });
        }
      });

      Object.keys(sched).sort().forEach(iso => {
        const dayObj = sched[iso];
        if (!dayObj || dayObj.holiday || !dayObj.byInterne) return;
        const [yy, mm, dd] = iso.split("-").map(Number);
        const jsDay = new Date(yy, mm - 1, dd).getDay();
        const isFirstMonday = (iso === "2026-11-02");

        // 1. Vérifier couverture obligatoire TDM SAU (Urgences) par au moins un interne hors socle (sauf le Mardi matin assuré en solo par Noé avec Dr Macil HAMADOUCHE)
        if (!isFirstMonday) {
          ["am", "pm"].forEach(periodKey => {
            const pLabel = periodKey === "am" ? "Matin (08h00–13h00)" : "Après-midi (13h00–18h30)";
            const noeSoloTueAm = (jsDay === 2 && periodKey === "am" && dayObj.byInterne.noe && dayObj.byInterne.noe.am === "TDM SAU");
            const hasSau = noeSoloTueAm || seniorIds.some(iid => dayObj.byInterne[iid] && dayObj.byInterne[iid][periodKey] === "TDM SAU");
            if (!hasSau) {
              const absentInternes = seniorIds
                .filter(iid => dayObj.byInterne[iid] && (dayObj.byInterne[iid][periodKey] === "VACANCES" || dayObj.byInterne[iid][periodKey] === "RG"))
                .map(iid => getInterneById(iid).shortName);

              // Candidats disponibles ce jour/période pour reprendre TDM SAU
              const candidates = [];
              donorPriority.forEach(candPoste => {
                seniorIds.forEach(iid => {
                  const sl = dayObj.byInterne[iid];
                  if (!sl || sl[periodKey] !== candPoste) return;
                  if (jsDay === 2 && !isNoDrapeRelectureTuesday(iso, jsDay) && periodKey === "pm" && candPoste === "LECTURE") return;
                  candidates.push({
                    interneId: iid,
                    shortName: getInterneById(iid).shortName,
                    currentPoste: candPoste
                  });
                });
              });

              addIssue({
                id: `block-sau-${iso}-${periodKey}`,
                date: iso,
                periodKey,
                poste: "TDM SAU",
                severity: "critical",
                category: "tdm_sau",
                title: `TDM SAU (${periodKey === "am" ? "Matin" : "PM"}) non couvert`,
                detail: `Aucun interne posté sur TDM SAU — Urgences obligatoires (${pLabel}).${absentInternes.length ? ` Absent(s) : ${absentInternes.join(", ")}.` : ""}`,
                candidates: candidates.slice(0, 4)
              });
            }
          });
        }

        // 2. Vérifier couverture obligatoire Mardi PM : Relecture avec Pr Drapé (LECTURE) — sauf en décembre après la 1re semaine
        if (jsDay === 2 && !isNoDrapeRelectureTuesday(iso, jsDay)) {
          const hasTueLecture = Object.keys(dayObj.byInterne).some(iid => dayObj.byInterne[iid] && (dayObj.byInterne[iid].pm === "LECTURE" || dayObj.byInterne[iid].pm === "LECTURE/CS"));
          if (!hasTueLecture) {
            const candidates = [];
            donorPriority.forEach(candPoste => {
              seniorIds.forEach(iid => {
                const sl = dayObj.byInterne[iid];
                if (sl && sl.pm === candPoste) {
                  candidates.push({
                    interneId: iid,
                    shortName: getInterneById(iid).shortName,
                    currentPoste: candPoste
                  });
                }
              });
            });
            addIssue({
              id: `block-drape-${iso}-pm`,
              date: iso,
              periodKey: "pm",
              poste: "LECTURE",
              severity: "critical",
              category: "relecture_drape",
              title: `Relecture Pr Drapé (Mardi PM) non couverte`,
              detail: `Aucun interne affecté en LECTURE le mardi après-midi pour la relecture systématique avec Pr Drapé.`,
              candidates: candidates.slice(0, 3)
            });
          }
        }

        // 3. Vérifier si > 2 internes absents simultanément ce jour
        const absentIds = Object.keys(dayObj.byInterne).filter(iid => {
          const sl = dayObj.byInterne[iid];
          return sl && (sl.am === "VACANCES" || sl.pm === "VACANCES" || sl.am === "RG" || sl.pm === "RG");
        });
        if (absentIds.length > 2) {
          const names = absentIds.map(iid => getInterneById(iid).shortName).join(", ");
          addIssue({
            id: `block-quota-abs-${iso}`,
            date: iso,
            periodKey: "full",
            poste: "VACANCES",
            severity: "critical",
            category: "over_quota_abs",
            title: `${absentIds.length} internes absents simultanément (max 2 autorisés)`,
            detail: `Absents le ${formatDateFr(iso)} : ${names}. Règle du service : 2 internes absents maximum en même temps.`,
            absentIds,
            candidates: []
          });
        }

        // 4. Vérifier si un interne prévu pour présenter un Cas / Biblio / Cours 12h30 est absent ce jour-là
        const dayPres = (stateRef.presentations || []).filter(p => p.date === iso);
        dayPres.forEach(pr => {
          if (pr.interneId && absentIds.includes(pr.interneId)) {
            const targetMs = new Date(iso + "T12:00:00").getTime();
            function minPresGapDays(candId) {
              let best = 999;
              (stateRef.presentations || []).forEach(otherP => {
                if (!otherP || otherP.id === pr.id || otherP.interneId !== candId) return;
                if (otherP.type !== "cas_mardi" && otherP.type !== "biblio_vendredi") return;
                const diff = Math.round(Math.abs(new Date(otherP.date + "T12:00:00").getTime() - targetMs) / 86400000);
                if (diff < best) best = diff;
              });
              return best;
            }
            const presentCands = allInterneIds
              .filter(iid => !absentIds.includes(iid))
              .sort((a, b) => minPresGapDays(b) - minPresGapDays(a))
              .map(iid => ({
                interneId: iid,
                shortName: getInterneById(iid).shortName
              }));
            addIssue({
              id: `block-pres-${iso}-${pr.id}`,
              date: iso,
              periodKey: "am",
              poste: "COURS",
              severity: "warning",
              category: "pres_absent",
              presId: pr.id,
              title: `Intervenant absent pour ${pr.typeLabel || "Séance 12h30"} (${pr.interneName})`,
              detail: `${pr.interneName} est en congé/RG le ${formatDateFr(iso)} alors qu'il/elle est programmé(e) pour ${pr.typeLabel || "la séance de 12h30"}.`,
              candidates: presentCands.slice(0, 3)
            });
          }
        });

        // 5. Vérifier congé isolé posé un Mardi ou Vendredi (règle : éviter Mardi/Vendredi hors semaine complète)
        Object.keys(dayObj.byInterne).forEach(iid => {
          const grp = isolatedGroupByDateAndInt[iso + "__" + iid];
          if (grp) {
            const iName = getInterneById(iid).shortName;
            addIssue({
              id: `block-isoday-${iso}-${iid}`,
              date: iso,
              periodKey: "full",
              poste: "VACANCES",
              severity: "warning",
              category: "isolated_tue_fri",
              interneId: iid,
              groupId: grp.groupId,
              title: `Congé isolé un ${jsDay === 2 ? "Mardi" : "Vendredi"} (${iName})`,
              detail: `${iName} a posé un congé court (${grp.weekdaysCount} j.) incluant un ${jsDay === 2 ? "mardi" : "vendredi"}. Arbitrage chef requis.`,
              candidates: []
            });
          }
        });
      });

      return { issues, byDate };
    }

    /* =========================================================================
     * MODE CHEF DE PLANNING (CODE: cocochin) & DRAG-AND-DROP DES INTERNES
     * ========================================================================= */
    function requireChefUnlockThen(actionFn) {
      if (isChefPlanningMode) {
        actionFn();
        return;
      }
      pendingChefActionCallback = actionFn;
      const inp = document.getElementById("chefCodeInput");
      const err = document.getElementById("chefCodeError");
      if (inp) inp.value = "";
      if (err) err.style.display = "none";
      document.getElementById("modalChefAuth").classList.add("open");
      setTimeout(() => { if (inp) inp.focus(); }, 60);
    }

    function openChefSpacePanel() {
      if (isChefPlanningMode) {
        if (currentTab !== "planning") switchTab("planning");
        const banner = document.getElementById("chefPlanningBanner");
        if (banner) banner.scrollIntoView({ behavior: "smooth", block: "nearest" });
      } else {
        toggleChefPlanningMode();
      }
    }

    function toggleChefPlanningMode() {
      if (isChefPlanningMode) {
        isChefPlanningMode = false;
        selectedForMove = null;
        activeDragPayload = null;
        pendingChefActionCallback = null;
        removePersistentVal(CHEF_MODE_STORAGE_KEY);
        renderAll();
        showToast("🔒 Espace Chef verrouillé");
      } else {
        pendingChefActionCallback = null;
        const inp = document.getElementById("chefCodeInput");
        const err = document.getElementById("chefCodeError");
        if (inp) inp.value = "";
        if (err) err.style.display = "none";
        document.getElementById("modalChefAuth").classList.add("open");
        setTimeout(() => { if (inp) inp.focus(); }, 60);
      }
    }

    function submitChefAuth() {
      const inp = document.getElementById("chefCodeInput");
      const err = document.getElementById("chefCodeError");
      const val = String((inp && inp.value) || "").trim().toLowerCase();
      if (val === CHEF_SECRET_CODE) {
        isChefPlanningMode = true;
        myProfileId = "chef";
        selectedForMove = null;
        writePersistentVal(CHEF_MODE_STORAGE_KEY, "1");
        writePersistentVal(USER_PROFILE_KEY, "chef");
        closeModal("modalChefAuth");
        if (typeof pendingChefActionCallback === "function") {
          const cb = pendingChefActionCallback;
          pendingChefActionCallback = null;
          cb();
          return;
        }
        currentTab = "planning";
        selectedInterneId = "all";
        writePersistentVal(SELECTED_INTERNE_KEY, selectedInterneId);
        if (planningScope !== "combined") {
          planningScope = "internes";
        }
        if (planningMode === "month") {
          planningMode = "week";
        }
        document.querySelectorAll(".tab-btn").forEach(b => {
          b.classList.toggle("active", b.getAttribute("data-tab") === "planning");
        });
        renderAll();
        showToast("🔓 Espace Chef activé");
      } else {
        if (err) err.style.display = "block";
        if (inp) inp.select();
      }
    }

    function approveAbsenceGroup(groupId) {
      requireChefUnlockThen(() => {
        const groups = groupAbsenceRequests(STATE.absences || []);
        const g = groups.find(x => x.groupId === groupId);
        if (!g) return;
        const nowIso = markChefValidationStamp();
        const idSet = new Set(g.ids);
        (STATE.absences || []).forEach(a => {
          if (idSet.has(a.id)) {
            a.status = "approved";
            a.validatedBy = "Chef";
            a.validatedAt = nowIso;
          }
        });
        saveStateLocal();
        renderAll();
        showToast(`✓ Congés validés pour ${g.interneName} (${g.dates.length} j.)`);
        pushStateToCloud({
          isChefValidation: true,
          syncAbsenceSheet: true,
          addedDates: g.dates,
          interneName: g.interneName,
          absType: g.type
        });
      });
    }

    function rejectAbsenceGroup(groupId) {
      requireChefUnlockThen(() => {
        const groups = groupAbsenceRequests(STATE.absences || []);
        const g = groups.find(x => x.groupId === groupId);
        if (!g) return;
        const nowIso = markChefValidationStamp();
        const idSet = new Set(g.ids);
        (STATE.absences || []).forEach(a => {
          if (idSet.has(a.id)) {
            a.status = "rejected";
            a.validatedBy = "Chef";
            a.validatedAt = nowIso;
          }
        });
        saveStateLocal();
        renderAll();
        showToast(`✕ Congés refusés pour ${g.interneName} — planning restauré`);
        pushStateToCloud({
          isChefValidation: true,
          syncAbsenceSheet: true,
          removedDates: g.dates,
          interneName: g.interneName
        });
      });
    }

    function setSingleAbsenceStatus(absId, newStatus) {
      requireChefUnlockThen(() => {
        const target = (STATE.absences || []).find(a => a.id === absId);
        if (!target) return;
        const nowIso = markChefValidationStamp();
        target.status = newStatus;
        target.validatedBy = "Chef";
        target.validatedAt = nowIso;
        saveStateLocal();
        renderAll();
        showToast(newStatus === "approved" ? "✓ Journée de congé validée par le chef" : "✕ Journée de congé refusée (poste restauré)");
        pushStateToCloud({
          isChefValidation: true,
          syncAbsenceSheet: true,
          addedDates: newStatus === "approved" ? [target.date] : [],
          removedDates: newStatus === "rejected" ? [target.date] : [],
          interneName: target.interneName,
          absType: target.type
        });
      });
    }

    function getPendingVacationModifs(st) {
      const stateRef = st || STATE;
      const custom = stateRef.customVacations || {};
      const list = [];
      Object.keys(custom).sort().forEach(cKey => {
        const entry = custom[cKey];
        if (!entry || entry.status !== "pending") return;
        const [dIso, iid] = cKey.split("__");
        if (!dIso || !iid) return;
        const iObj = getInterneById(iid);
        list.push({
          key: cKey,
          date: dIso,
          interneId: iid,
          interneName: iObj.shortName,
          fullName: iObj.fullName,
          color: iObj.color,
          am: entry.am,
          pm: entry.pm,
          prevAm: entry.prevAm || "",
          prevPm: entry.prevPm || "",
          note: entry.note || ""
        });
      });
      return list;
    }

    function approveVacationModif(cKey) {
      requireChefUnlockThen(() => {
        if (STATE.customVacations && STATE.customVacations[cKey]) {
          const nowIso = markChefValidationStamp();
          STATE.customVacations[cKey].status = "approved";
          STATE.customVacations[cKey].validatedBy = "Chef";
          STATE.customVacations[cKey].validatedAt = nowIso;
          if (Array.isArray(STATE.deletedCustomKeys)) {
            STATE.deletedCustomKeys = STATE.deletedCustomKeys.filter(k => k !== cKey);
          }
          saveStateLocal();
          renderAll();
          showToast("✓ Modification de poste validée");
          pushStateToCloud({ isChefValidation: true });
        }
      });
    }

    function rejectVacationModif(cKey) {
      requireChefUnlockThen(() => {
        if (STATE.customVacations && STATE.customVacations[cKey]) {
          const rejIso = markChefValidationStamp();
          delete STATE.customVacations[cKey];
          tombstoneCustomKey(cKey, rejIso);
          saveStateLocal();
          renderAll();
          showToast("✕ Modification annulée — poste initial rétabli");
          pushStateToCloud({ isChefValidation: true });
        }
      });
    }

    function approveAllPendingAbsences() {
      requireChefUnlockThen(() => {
        const nowIso = markChefValidationStamp();
        let count = 0;
        let absApprovedCount = 0;
        (STATE.absences || []).forEach(a => {
          if ((a.status || "pending") === "pending") {
            a.status = "approved";
            a.validatedBy = "Chef";
            a.validatedAt = nowIso;
            count++;
            absApprovedCount++;
          }
        });
        Object.keys(STATE.customVacations || {}).forEach(cKey => {
          const entry = STATE.customVacations[cKey];
          if (entry && entry.status === "pending") {
            entry.status = "approved";
            entry.validatedBy = "Chef";
            entry.validatedAt = nowIso;
            count++;
          }
        });
        saveStateLocal();
        renderAll();
        showToast(`✓ ${count} modification(s) validée(s)`);
        pushStateToCloud({ isChefValidation: true, syncAbsenceSheet: absApprovedCount > 0 });
      });
    }

    function applyChefBlockingDecision(issueId, dIso, periodKey, candidateInterneId, targetPoste, presId) {
      requireChefUnlockThen(() => {
        pushChefHistorySnapshot();
        const nowIso = markChefValidationStamp();
        if (presId) {
          const pr = (STATE.presentations || []).find(p => p.id === presId);
          const iObj = getInterneById(candidateInterneId);
          if (pr && iObj) {
            pr.interneId = iObj.id;
            pr.interneName = iObj.shortName;
            pr.userEditedPres = true;
          }
          if (!STATE.chefDecisions) STATE.chefDecisions = {};
          STATE.chefDecisions[issueId] = {
            resolved: true,
            note: `Séance reprise par ${iObj ? iObj.shortName : candidateInterneId}`,
            decidedAt: nowIso
          };
          saveStateLocal();
          renderAll();
          showToast(`✓ ${iObj.shortName} reprend la séance du ${formatDateFr(dIso)}`);
          pushStateToCloud({ isChefValidation: true, syncStaffSheet: true });
          return;
        }
        const iObj = getInterneById(candidateInterneId);
        applyInterneSlotChange(dIso, periodKey, candidateInterneId, targetPoste, `Remplacement ${targetPoste}`);
        if (!STATE.chefDecisions) STATE.chefDecisions = {};
        STATE.chefDecisions[issueId] = {
          resolved: true,
          note: `${iObj.shortName} affecté sur ${targetPoste}`,
          decidedAt: nowIso
        };
        currentDateIso = dIso;
        saveStateLocal();
        renderAll();
        showToast(`✓ ${iObj.shortName} affecté sur ${targetPoste} (${formatDateFr(dIso)} ${periodKey === "am" ? "Matin" : "PM"})`);
        pushStateToCloud({ isChefValidation: true });
      });
    }

    function acknowledgeBlockingIssue(issueId, noteText) {
      requireChefUnlockThen(() => {
        const nowIso = markChefValidationStamp();
        if (!STATE.chefDecisions) STATE.chefDecisions = {};
        STATE.chefDecisions[issueId] = {
          resolved: true,
          note: noteText || "Validé en l'état par le chef",
          decidedAt: nowIso
        };
        saveStateLocal();
        renderAll();
        showToast("✓ Conflit marqué comme géré");
        pushStateToCloud({ isChefValidation: true });
      });
    }

    function resetAllChefDecisions() {
      requireChefUnlockThen(() => {
        markChefValidationStamp();
        STATE.chefDecisions = {};
        saveStateLocal();
        renderAll();
        showToast("Alertes réinitialisées");
        pushStateToCloud({ isChefValidation: true, replaceChefDecisions: true });
      });
    }

    function openBlockingDayInPlanning(dIso) {
      currentDateIso = dIso;
      currentTab = "planning";
      if (planningScope === "chefs" || planningScope === "perso") {
        planningScope = "internes";
      }
      selectedInterneId = "all";
      localStorage.setItem(SELECTED_INTERNE_KEY, selectedInterneId);
      planningMode = "week";
      document.querySelectorAll(".tab-btn").forEach(b => {
        b.classList.toggle("active", b.getAttribute("data-tab") === "planning");
      });
      renderAll();
    }

    function renderChefModeUI() {
      const btn = document.getElementById("chefModeBtn");
      const btnTxt = document.getElementById("chefModeBtnText");
      const banner = document.getElementById("chefPlanningBanner");
      const tabBtnPlanning = document.getElementById("tabBtnPlanning");
      const tabBtnVacances = document.getElementById("tabBtnVacances");

      const monIso = getMondayOfWeek(currentDateIso);
      const friIso = addDaysIso(monIso, 4);
      const weekDaysSet = new Set([0, 1, 2, 3, 4].map(off => addDaysIso(monIso, off)));

      const blocking = computeBlockingDays(STATE);
      const weekIssues = blocking.issues.filter(iss => weekDaysSet.has(iss.date) && iss.severity === "critical");
      const allGroups = groupAbsenceRequests((STATE.absences || []).filter(a => a && a.status !== "rejected"));
      const pendingGroups = allGroups.filter(g => g.status === "pending");
      const pendingModifs = getPendingVacationModifs(STATE);
      const pendingCount = pendingGroups.length + pendingModifs.length;
      const totalNotifs = weekIssues.length + pendingCount;

      if (btn && btnTxt) {
        const badgeHtml = (isChefPlanningMode && totalNotifs > 0)
          ? `<span class="notif-badge ${weekIssues.length === 0 ? 'warn' : ''}">${totalNotifs}</span>`
          : "";
        if (isChefPlanningMode) {
          btn.classList.add("unlocked");
          btnTxt.innerHTML = `🔓 Mode Chef ${badgeHtml}`;
        } else {
          btn.classList.remove("unlocked");
          btnTxt.innerHTML = `🔒 Espace Chef`;
        }
      }

      if (tabBtnPlanning) tabBtnPlanning.innerHTML = `Planning`;
      if (tabBtnVacances) {
        tabBtnVacances.innerHTML = (isChefPlanningMode && pendingGroups.length > 0)
          ? `Congés <span class="notif-badge warn">${pendingGroups.length}</span>`
          : `Congés`;
      }

      if (!banner) return;

      if (!isChefPlanningMode) {
        banner.style.display = "none";
        banner.innerHTML = "";
        return;
      }

      const weekLock = getWeekLockInfo(monIso);

      // Lignes d'actions rapides : uniquement les demandes en attente + créneaux critiques non couverts de la semaine
      const rows = [];

      pendingGroups.forEach(g => {
        const iObj = getInterneById(g.interneId);
        const periodLabel = g.startDate === g.endDate
          ? formatDateFr(g.startDate)
          : `${formatDateFr(g.startDate)} → ${formatDateFr(g.endDate)} (${g.dates.length} j.)`;
        rows.push(`
          <div class="chef-simple-row">
            <div class="chef-simple-row-left">
              <span class="chef-row-tag warn">Congé</span>
              <strong>${iObj.shortName}</strong>
              <span class="poste-pill poste-vac">${g.type}</span>
              <span>${periodLabel}</span>
              ${g.comment ? `<span style="color:#64748B;">• ${g.comment}</span>` : ""}
            </div>
            <div class="chef-decision-btns">
              <button class="btn-approve" onclick="approveAbsenceGroup('${g.groupId}')">✓ Valider</button>
              <button class="btn-reject" onclick="rejectAbsenceGroup('${g.groupId}')">✕ Refuser</button>
              <button class="btn btn-sm" style="padding:3px 8px; font-size:11px;" onclick="openBlockingDayInPlanning('${g.startDate}')">Voir</button>
            </div>
          </div>
        `);
      });

      pendingModifs.forEach(m => {
        const changes = [];
        if (m.prevAm && m.prevAm !== m.am) changes.push(`Matin : ${m.prevAm} → <strong>${m.am}</strong>`);
        else if (m.am) changes.push(`Matin : <strong>${m.am}</strong>`);
        if (m.prevPm && m.prevPm !== m.pm) changes.push(`PM : ${m.prevPm} → <strong>${m.pm}</strong>`);
        else if (m.pm) changes.push(`PM : <strong>${m.pm}</strong>`);
        rows.push(`
          <div class="chef-simple-row">
            <div class="chef-simple-row-left">
              <span class="chef-row-tag info">Poste</span>
              <strong>${m.interneName}</strong>
              <span>• ${formatDateFr(m.date)} : ${changes.join(" • ")}</span>
            </div>
            <div class="chef-decision-btns">
              <button class="btn-approve" onclick="approveVacationModif('${m.key}')">✓ Valider</button>
              <button class="btn-reject" onclick="rejectVacationModif('${m.key}')">✕ Rétablir</button>
              <button class="btn btn-sm" style="padding:3px 8px; font-size:11px;" onclick="openBlockingDayInPlanning('${m.date}')">Voir</button>
            </div>
          </div>
        `);
      });

      weekIssues.forEach(iss => {
        const candBtns = (iss.candidates || []).slice(0, 3).map(c => {
          const pEsc = String(iss.poste || "").replace(/'/g, "\\'");
          const prArg = iss.presId ? `'${iss.presId}'` : `null`;
          return `<button class="btn-decide" onclick="applyChefBlockingDecision('${iss.id}', '${iss.date}', '${iss.periodKey}', '${c.interneId}', '${pEsc}', ${prArg})">⚡ ${c.shortName}</button>`;
        }).join("");
        rows.push(`
          <div class="chef-simple-row">
            <div class="chef-simple-row-left">
              <span class="chef-row-tag danger">À couvrir</span>
              <strong>${formatDateFr(iss.date)}</strong>
              <span>• ${iss.title}</span>
            </div>
            <div class="chef-decision-btns">
              ${candBtns}
              <button class="btn btn-sm" style="padding:3px 8px; font-size:11px;" onclick="acknowledgeBlockingIssue('${iss.id}', 'Maintenu')">Ignorer</button>
            </div>
          </div>
        `);
      });

      const weekBtnHtml = weekLock
        ? `<span class="status-pill-approved">📌 Semaine fixée</span>
           <button class="btn-export-pdf" onclick="exportWeekPlanningPdf('${monIso}')" title="Exporter le planning validé de la semaine en PDF">📄 Exporter PDF</button>
           <button class="btn-unfix-week" onclick="unfixWeekPlanning('${monIso}')">Débloquer</button>`
        : `<button class="btn-fix-week" onclick="validateAndFixWeekPlanning('${monIso}')">📌 Fixer la semaine (${formatShortDayHeader(monIso)}–${formatShortDayHeader(friIso)})</button>
           <button class="btn-export-pdf" onclick="validateAndFixWeekPlanning('${monIso}', true)" title="Valider et fixer la semaine puis exporter le PDF">📄 Valider & Exporter PDF</button>`;

      const subHintHtml = selectedForMove
        ? `<span class="poste-pill poste-tdm">Sélectionné : ${getInterneById(selectedForMove.interneId).shortName} (${formatShortDayHeader(selectedForMove.dIso)} ${selectedForMove.periodKey === 'am' ? 'Matin' : 'PM'})</span>
           <span style="font-size:11.5px; color:#92400E; font-weight:600;">Cliquez sur un interne pour échanger ou une case pour déplacer</span>
           <button class="btn btn-sm" style="padding:3px 8px; font-size:11px;" onclick="openVacationEditModal('${selectedForMove.dIso}', '${selectedForMove.interneId}')">✎ Liste des postes</button>
           <button class="btn btn-sm" style="padding:3px 8px; font-size:11px;" onclick="cancelSelectedForMove()">Annuler</button>`
        : `<span style="font-size:11.5px; color:#64748B; font-weight:600;">Cliquez sur 2 internes pour les échanger, sur une case vide pour déplacer, ou sur un prénom ci-dessous pour modifier sa journée</span>`;

      banner.style.display = "block";
      banner.innerHTML = `
        <div class="chef-simple-panel unlocked">
          <div class="chef-simple-header">
            <div class="chef-simple-title">
              <span>🔓 Organisation du Planning</span>
              ${subHintHtml}
            </div>
            <div class="chef-simple-actions">
              ${weekBtnHtml}
              ${pendingCount > 1 ? `<button class="btn-approve" onclick="approveAllPendingAbsences()">✓ Tout valider (${pendingCount})</button>` : ""}
              ${chefHistoryStack.length > 0 ? `<button class="btn btn-sm" onclick="undoLastChefMove()">↩ Annuler</button>` : ""}
              <button class="btn btn-sm" onclick="resetCurrentWeekVacations()" title="Réinitialiser la semaine par défaut">Réinit. sem.</button>
              <button class="btn btn-sm" onclick="toggleChefPlanningMode()">Quitter</button>
            </div>
          </div>
          ${rows.length > 0 ? `<div class="chef-simple-list">${rows.join("")}</div>` : ""}
          ${renderChefOffVacSummaryHtml(monIso)}
        </div>
      `;
    }

    function isWeekLocked(monIso) {
      const m = monIso || getMondayOfWeek(currentDateIso);
      return Boolean(STATE.lockedWeeks && STATE.lockedWeeks[m] && STATE.lockedWeeks[m].locked);
    }

    function getWeekLockInfo(monIso) {
      const m = monIso || getMondayOfWeek(currentDateIso);
      return (STATE.lockedWeeks && STATE.lockedWeeks[m] && STATE.lockedWeeks[m].locked)
        ? STATE.lockedWeeks[m]
        : null;
    }

    /* Alerte « Vacations sans interne » au moment de fixer la semaine (non bloquante : le chef peut valider quand même) */
    const CHEF_TO_INTERNE_POSTE = {
      "IRM 3T": "IRM 3T",
      "IRM 1,5T": "IRM 1,5T",
      "IRM": "IRM",
      "ECHO": "ECHO",
      "GESTES (C)": "GESTES (C)",
      "TDM OLLIER 4 (SAU)": "TDM SAU",
      "TDM ACHARD 1": "SCAN ACHARD",
      "TDM OLLIER 3": "TDM OLLIER DIAG"
    };

    function getUncoveredVacations(days) {
      const out = [];
      days.forEach(dIso => {
        const dObj = STATE.schedule && STATE.schedule[dIso];
        if (!dObj || dObj.holiday || !dObj.byInterne) return;
        const ch = (STATE.chefsPlanning || {})[dIso];
        if (!ch) return;
        ["am", "pm"].forEach(h => {
          const taken = new Set(Object.values(dObj.byInterne).map(s => s && s[h]).filter(Boolean));
          const seen = new Set();
          (ch[h] || []).forEach(x => {
            const ip = CHEF_TO_INTERNE_POSTE[x.poste];
            const doc = String(x.doc || "").trim();
            if (!ip || !doc || /FERM|MAINTENANCE/i.test(doc)) return;
            if (taken.has(ip) || seen.has(ip)) return;
            seen.add(ip);
            out.push({ date: dIso, half: h, poste: ip, doc, isIrm: /^IRM/.test(ip) });
          });
        });
      });
      return out;
    }

    function uncEsc(s) {
      return String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
    }

    function openUncoveredVacationsModal(targetMon, uncovered, alsoExportPdf) {
      let box = document.getElementById("modalUncovered");
      if (!box) {
        box = document.createElement("div");
        box.className = "modal-backdrop";
        box.id = "modalUncovered";
        document.body.appendChild(box);
      }
      const friIso = addDaysIso(targetMon, 4);
      const sorted = uncovered.slice().sort((a, b) => (a.date + a.half).localeCompare(b.date + b.half));
      const irm = sorted.filter(u => u.isIrm);
      const others = sorted.filter(u => !u.isIrm);
      const when = u => `${uncEsc(formatDateFr(u.date))} · ${u.half === "am" ? "matin" : "après-midi"}`;
      const groups = `
        ${irm.length ? `
          <div class="unc-day">🔴 IRM sans interne</div>
          ${irm.map(u => `
            <div class="unc-row irm">
              <span class="unc-poste">${uncEsc(u.poste)}</span>
              <span class="unc-when">${when(u)}</span>
              <span class="unc-doc">chef seul : ${uncEsc(u.doc)}</span>
            </div>`).join("")}` : ""}
        ${others.length ? `
          <div class="unc-day" style="margin-top:6px;">Autres vacations sans interne</div>
          <div class="unc-compact">
            ${others.map(u => `<div><strong>${uncEsc(u.poste)}</strong> — ${when(u)} <span class="unc-doc">(${uncEsc(u.doc)})</span></div>`).join("")}
          </div>` : ""}`;
      const n = uncovered.length;
      box.innerHTML = `
        <div class="modal-box unc-box">
          <div class="unc-title">⚠️ ${irm.length ? `${irm.length} IRM sans interne` : `${n} vacation${n > 1 ? "s" : ""} sans interne`}</div>
          <div class="unc-sub">Semaine du ${uncEsc(formatDateFr(targetMon))} au ${uncEsc(formatDateFr(friIso))} : ${n > 1 ? "ces vacations ont" : "cette vacation a"} un chef au planning mais <strong>aucun interne affecté</strong>. Vérifie avant de fixer la semaine.</div>
          <div class="unc-list">${groups}</div>
          <div class="unc-actions">
            <button class="btn" onclick="closeModal('modalUncovered')">Corriger le planning</button>
            <button class="btn btn-primary unc-force" onclick="closeModal('modalUncovered'); validateAndFixWeekPlanning('${targetMon}', ${alsoExportPdf ? "true" : "false"}, true)">Valider quand même</button>
          </div>
        </div>`;
      box.classList.add("open");
    }

    function validateAndFixWeekPlanning(monIso, alsoExportPdf = false, coverageAccepted = false) {
      requireChefUnlockThen(() => {
        const targetMon = monIso || getMondayOfWeek(currentDateIso);
        const days = [0, 1, 2, 3, 4].map(off => addDaysIso(targetMon, off));
        recomputeScheduleInPlace(STATE);
        const uncovered = getUncoveredVacations(days);
        if (uncovered.length && !coverageAccepted) {
          openUncoveredVacationsModal(targetMon, uncovered, alsoExportPdf);
          return;
        }
        pushChefHistorySnapshot();
        const nowIso = markChefValidationStamp();

        recomputeScheduleInPlace(STATE);
        if (!STATE.customVacations) STATE.customVacations = {};

        days.forEach(dIso => {
          const dObj = STATE.schedule[dIso];
          if (!dObj || dObj.holiday || !dObj.byInterne) return;
          STATE.internes.forEach(i => {
            const curSlot = dObj.byInterne[i.id];
            if (!curSlot) return;
            const cKey = dIso + "__" + i.id;
            STATE.customVacations[cKey] = {
              am: curSlot.am,
              pm: curSlot.pm,
              note: curSlot.note || "",
              status: "approved",
              validatedBy: "Chef",
              validatedAt: nowIso
            };
            if (Array.isArray(STATE.deletedCustomKeys)) {
              STATE.deletedCustomKeys = STATE.deletedCustomKeys.filter(k => k !== cKey);
            }
          });
        });

        let approvedAbs = 0;
        (STATE.absences || []).forEach(a => {
          if (a && days.includes(a.date) && a.status === "pending") {
            a.status = "approved";
            a.validatedBy = "Chef";
            a.validatedAt = nowIso;
            approvedAbs++;
          }
        });

        const blocking = computeBlockingDays(STATE);
        if (!STATE.chefDecisions) STATE.chefDecisions = {};
        blocking.issues.forEach(iss => {
          if (days.includes(iss.date)) {
            STATE.chefDecisions[iss.id] = {
              resolved: true,
              resolvedAt: nowIso,
              decidedAt: nowIso,
              status: "validated_week",
              note: "Planning de la semaine validé et fixé par le Chef"
            };
          }
        });

        if (!STATE.lockedWeeks) STATE.lockedWeeks = {};
        STATE.lockedWeeks[targetMon] = {
          locked: true,
          validatedAt: nowIso,
          validatedBy: isChefId(selectedInterneId) ? getChefById(selectedInterneId).fullName : "Chef de clinique"
        };
        if (uncovered.length) {
          STATE.lockedWeeks[targetMon].uncoveredAccepted = uncovered.map(u => `${u.date} ${u.half.toUpperCase()} ${u.poste} (${u.doc})`);
        }

        selectedForMove = null;
        saveStateLocal();
        renderAll();
        const friIso = addDaysIso(targetMon, 4);
        if (alsoExportPdf) {
          exportWeekPlanningPdf(targetMon);
          showToast(`📌 Semaine du ${formatDateFr(targetMon)} au ${formatDateFr(friIso)} fixée & PDF exporté`);
        } else {
          showToast(`📌 Semaine du ${formatDateFr(targetMon)} au ${formatDateFr(friIso)} fixée — PDF disponible`);
        }
        pushStateToCloud({ isChefValidation: true, syncAbsenceSheet: approvedAbs > 0 });
      });
    }

    function exportWeekPlanningPdf(monIso) {
      const targetMon = monIso || getMondayOfWeek(currentDateIso);
      const friIso = addDaysIso(targetMon, 4);
      const days = [0, 1, 2, 3, 4].map(off => addDaysIso(targetMon, off));
      recomputeScheduleInPlace(STATE);

      // Format A4 Paysage (297 x 210 mm = 841.89 x 595.28 pt) avec marges d'impression sûres
      const PAGE_W = 841.89;
      const PAGE_H = 595.28;
      const MARGIN_X = 20;
      const MARGIN_Y = 18;
      const CONTENT_W = PAGE_W - MARGIN_X * 2;
      const ops = [];

      function hexToRgb01(hex) {
        const clean = String(hex || "#000000").replace("#", "").trim();
        const full = clean.length === 3
          ? clean.split("").map(c => c + c).join("")
          : clean.padEnd(6, "0").slice(0, 6);
        const r = (parseInt(full.slice(0, 2), 16) || 0) / 255;
        const g = (parseInt(full.slice(2, 4), 16) || 0) / 255;
        const b = (parseInt(full.slice(4, 6), 16) || 0) / 255;
        return `${r.toFixed(3)} ${g.toFixed(3)} ${b.toFixed(3)}`;
      }

      const WINANSI_SPECIAL = {
        0x20AC: 0x80, 0x201A: 0x82, 0x0192: 0x83, 0x201E: 0x84, 0x2026: 0x85,
        0x2020: 0x86, 0x2021: 0x87, 0x02C6: 0x88, 0x2030: 0x89, 0x0160: 0x8A,
        0x2039: 0x8B, 0x0152: 0x8C, 0x017D: 0x8E, 0x2018: 0x91, 0x2019: 0x92,
        0x201C: 0x93, 0x201D: 0x94, 0x2022: 0x95, 0x2013: 0x96, 0x2014: 0x97,
        0x02DC: 0x98, 0x2122: 0x99, 0x0161: 0x9A, 0x203A: 0x9B, 0x0153: 0x9C,
        0x017E: 0x9E, 0x0178: 0x9F
      };

      function sanitizeForPdf(raw) {
        const chars = Array.from(String(raw || ""));
        let res = "";
        for (let i = 0; i < chars.length; i++) {
          const cp = chars[i].codePointAt(0);
          if (cp === 0x2713 || cp === 0x2714) { res += "v"; continue; }
          if (cp === 0x2192) { res += "->"; continue; }
          if ((cp >= 0x2600 && cp <= 0x27BF) || cp >= 0x1F000 || cp === 0xFE0F) continue;
          if (cp === 9 || cp === 10 || cp === 13) { res += " "; continue; }
          res += chars[i];
        }
        return res.replace(/ +/g, " ").trim();
      }

      const BS = String.fromCharCode(92);
      const NL = String.fromCharCode(10);

      function pdfEscapeWinAnsi(str) {
        const s = sanitizeForPdf(str);
        let out = "";
        for (let i = 0; i < s.length; i++) {
          const code = s.charCodeAt(i);
          let byte = 0x20;
          if (code >= 0x20 && code <= 0x7E) {
            byte = code;
          } else if (code >= 0xA0 && code <= 0xFF) {
            byte = code;
          } else if (WINANSI_SPECIAL[code] !== undefined) {
            byte = WINANSI_SPECIAL[code];
          } else {
            continue;
          }
          if (byte === 0x28) out += BS + "(";
          else if (byte === 0x29) out += BS + ")";
          else if (byte === 0x5C) out += BS + BS;
          else if (byte < 0x20 || byte > 0x7E) {
            out += BS + byte.toString(8).padStart(3, "0");
          } else {
            out += String.fromCharCode(byte);
          }
        }
        return out;
      }

      function measureText(str, fontSize, isBold) {
        const s = sanitizeForPdf(str);
        let w = 0;
        const factor = isBold ? 1.07 : 1.02;
        for (let i = 0; i < s.length; i++) {
          const ch = s[i];
          if ("ilI.,:;!|'’` ".includes(ch)) w += 0.29;
          else if ("ftrj()[]/-•".includes(ch)) w += 0.36;
          else if ("mwMWŒ@%&—".includes(ch)) w += 0.84;
          else if ("CDGHNOQRUÜÔÙ".includes(ch)) w += 0.73;
          else if ((ch >= "A" && ch <= "Z") || "ÀÂÄÇÉÈÊËÎÏÖÛŸ".includes(ch)) w += 0.68;
          else if ("œ–+=".includes(ch)) w += 0.62;
          else w += 0.56;
        }
        return w * fontSize * factor;
      }

      function wrapTextToLines(str, fontSize, isBold, maxW) {
        const s = sanitizeForPdf(str);
        if (!s) return [];
        if (!maxW || measureText(s, fontSize, isBold) <= maxW) return [s];
        const words = s.split(" ");
        const lines = [];
        let cur = "";
        for (let i = 0; i < words.length; i++) {
          const word = words[i];
          const cand = cur ? `${cur} ${word}` : word;
          if (!cur || measureText(cand, fontSize, isBold) <= maxW) {
            cur = cand;
          } else {
            lines.push(cur);
            if (measureText(word, fontSize, isBold) <= maxW) {
              cur = word;
            } else {
              // Découpage propre d'un mot très long sans jamais tronquer avec "..."
              let chunk = "";
              for (let c = 0; c < word.length; c++) {
                const nextChunk = chunk + word[c];
                if (chunk && measureText(nextChunk, fontSize, isBold) > maxW) {
                  lines.push(chunk);
                  chunk = word[c];
                } else {
                  chunk = nextChunk;
                }
              }
              cur = chunk;
            }
          }
        }
        if (cur) lines.push(cur);
        return lines;
      }

      function drawRect(x, yTop, w, h, fillHex, strokeHex, lineW = 0.6) {
        const yPdf = PAGE_H - yTop - h;
        ops.push("q");
        if (fillHex) ops.push(`${hexToRgb01(fillHex)} rg`);
        if (strokeHex) ops.push(`${hexToRgb01(strokeHex)} RG ${lineW.toFixed(2)} w`);
        const cmd = (fillHex && strokeHex) ? "B" : (fillHex ? "f" : "S");
        ops.push(`${x.toFixed(2)} ${yPdf.toFixed(2)} ${w.toFixed(2)} ${h.toFixed(2)} re ${cmd}`);
        ops.push("Q");
      }

      function drawRoundedRect(x, yTop, w, h, r, fillHex, strokeHex, lineW = 0.6) {
        const rad = Math.min(r, w / 2, h / 2);
        const y = PAGE_H - yTop - h;
        const k = 0.55228475 * rad;
        ops.push("q");
        if (fillHex) ops.push(`${hexToRgb01(fillHex)} rg`);
        if (strokeHex) ops.push(`${hexToRgb01(strokeHex)} RG ${lineW.toFixed(2)} w`);
        ops.push(`${(x + rad).toFixed(2)} ${y.toFixed(2)} m`);
        ops.push(`${(x + w - rad).toFixed(2)} ${y.toFixed(2)} l`);
        ops.push(`${(x + w - rad + k).toFixed(2)} ${y.toFixed(2)} ${(x + w).toFixed(2)} ${(y + rad - k).toFixed(2)} ${(x + w).toFixed(2)} ${(y + rad).toFixed(2)} c`);
        ops.push(`${(x + w).toFixed(2)} ${(y + h - rad).toFixed(2)} l`);
        ops.push(`${(x + w).toFixed(2)} ${(y + h - rad + k).toFixed(2)} ${(x + w - rad + k).toFixed(2)} ${(y + h).toFixed(2)} ${(x + w - rad).toFixed(2)} ${(y + h).toFixed(2)} c`);
        ops.push(`${(x + rad).toFixed(2)} ${(y + h).toFixed(2)} l`);
        ops.push(`${(x + rad - k).toFixed(2)} ${(y + h).toFixed(2)} ${x.toFixed(2)} ${(y + h - rad + k).toFixed(2)} ${x.toFixed(2)} ${(y + h - rad).toFixed(2)} c`);
        ops.push(`${x.toFixed(2)} ${(y + rad).toFixed(2)} l`);
        ops.push(`${x.toFixed(2)} ${(y + rad - k).toFixed(2)} ${(x + rad - k).toFixed(2)} ${y.toFixed(2)} ${(x + rad).toFixed(2)} ${y.toFixed(2)} c`);
        const cmd = (fillHex && strokeHex) ? "B" : (fillHex ? "f" : "S");
        ops.push(cmd);
        ops.push("Q");
      }

      function drawCircle(cx, cyTop, r, fillHex) {
        const cy = PAGE_H - cyTop;
        const k = 0.55228475 * r;
        ops.push("q");
        ops.push(`${hexToRgb01(fillHex)} rg`);
        ops.push(`${(cx + r).toFixed(2)} ${cy.toFixed(2)} m`);
        ops.push(`${(cx + r).toFixed(2)} ${(cy + k).toFixed(2)} ${(cx + k).toFixed(2)} ${(cy + r).toFixed(2)} ${cx.toFixed(2)} ${(cy + r).toFixed(2)} c`);
        ops.push(`${(cx - k).toFixed(2)} ${(cy + r).toFixed(2)} ${(cx - r).toFixed(2)} ${(cy + k).toFixed(2)} ${(cx - r).toFixed(2)} ${cy.toFixed(2)} c`);
        ops.push(`${(cx - r).toFixed(2)} ${(cy - k).toFixed(2)} ${(cx - k).toFixed(2)} ${(cy - r).toFixed(2)} ${cx.toFixed(2)} ${(cy - r).toFixed(2)} c`);
        ops.push(`${(cx + k).toFixed(2)} ${(cy - r).toFixed(2)} ${(cx + r).toFixed(2)} ${(cy - k).toFixed(2)} ${(cx + r).toFixed(2)} ${cy.toFixed(2)} c`);
        ops.push("f Q");
      }

      function drawLine(x1, y1Top, x2, y2Top, strokeHex, lineW = 0.5) {
        const y1 = PAGE_H - y1Top;
        const y2 = PAGE_H - y2Top;
        ops.push(`q ${hexToRgb01(strokeHex)} RG ${lineW.toFixed(2)} w ${x1.toFixed(2)} ${y1.toFixed(2)} m ${x2.toFixed(2)} ${y2.toFixed(2)} l S Q`);
      }

      function drawText(str, x, yBaselineTop, fontSize, colorHex = "#0F172A", isBold = false) {
        const finalStr = sanitizeForPdf(str);
        if (!finalStr) return;
        const yPdf = PAGE_H - yBaselineTop;
        const fontRef = isBold ? "/F2" : "/F1";
        ops.push(`BT ${fontRef} ${fontSize.toFixed(2)} Tf ${hexToRgb01(colorHex)} rg ${x.toFixed(2)} ${yPdf.toFixed(2)} Td (${pdfEscapeWinAnsi(finalStr)}) Tj ET`);
      }

      function getPostePalette(poste) {
        const cls = getPosteClass(poste);
        const palettes = {
          "poste-tdm": { bg: "#FEF3C7", fg: "#B45309", bd: "#FCD34D" },
          "poste-tdm-sau": { bg: "#FEF3C7", fg: "#B45309", bd: "#FCD34D" },
          "poste-achard": { bg: "#FFEDD5", fg: "#C2410C", bd: "#FDBA74" },
          "poste-tdm-ollier": { bg: "#E0F2FE", fg: "#0369A1", bd: "#7DD3FC" },
          "poste-irm": { bg: "#F3E8FF", fg: "#6D28D9", bd: "#D8B4FE" },
          "poste-echo": { bg: "#CCFBF1", fg: "#0F766E", bd: "#5EEAD4" },
          "poste-gestes": { bg: "#FFE4E6", fg: "#BE123C", bd: "#FDA4AF" },
          "poste-cs": { bg: "#DBEAFE", fg: "#1D4ED8", bd: "#93C5FD" },
          "poste-lecture": { bg: "#E0E7FF", fg: "#4338CA", bd: "#A5B4FC" },
          "poste-off": { bg: "#F1F5F9", fg: "#475569", bd: "#CBD5E1" },
          "poste-vac": { bg: "#DCFCE7", fg: "#15803D", bd: "#86EFAC" },
          "poste-rg": { bg: "#FEE2E2", fg: "#B91C1C", bd: "#FCA5A5" },
          "poste-closed": { bg: "#FEF2F2", fg: "#B91C1C", bd: "#EF4444" }
        };
        return palettes[cls] || palettes["poste-tdm"];
      }

      function getPdfPosteLabel(poste, periodKey) {
        let shortName = poste === "1/2 journée libre" ? "Demi-off" : poste;
        if (shortName === "FORMATION / ACCUEIL") shortName = "ACCUEIL / FORM.";
        if (shortName === "TDM OLLIER DIAG" || shortName === "TDM OLLIER" || shortName === "TDM OLLIER 3") shortName = "SCAN OLLIER";
        if (shortName === "TDM OLLIER 4 (SAU)") shortName = "TDM SAU";
        if (shortName === "TDM ACHARD 1") shortName = "SCAN ACHARD";
        if (shortName === "LECTURE/CS") shortName = "LECTURE";
        if (shortName === "IRM" && periodKey === "pm") shortName = "IRM PM";
        return shortName;
      }

      function getPdfPosteHoraire(poste, periodKey) {
        const p = String(poste || "").toUpperCase();
        if (p.includes("FORMATION") || p.includes("ACCUEIL")) return "08h15-12h00";
        if (p.includes("IRM")) return periodKey === "am" ? "07h45" : "13h00";
        if (p.includes("ECHO") || p.includes("ÉCHO") || p.includes("GESTES")) return periodKey === "am" ? "09h00" : "14h00";
        if (p.includes("SAU") || p.includes("OLLIER 4")) return periodKey === "am" ? "08h00-18h30" : "fin 18h30";
        if (p.includes("CONSULT")) return periodKey === "pm" ? "14h00-15h00" : "";
        if (p.includes("LECTURE")) return periodKey === "pm" ? "14h00-16h00" : "";
        return "";
      }

      // 1. Fond général blanc + En-tête
      drawRect(0, 0, PAGE_W, PAGE_H, "#FFFFFF", null);

      const HEADER_H = 38;
      drawRoundedRect(MARGIN_X, MARGIN_Y, CONTENT_W, HEADER_H, 6, "#F8FAFC", "#CBD5E1", 0.8);
      drawRoundedRect(MARGIN_X, MARGIN_Y, 4, HEADER_H, 2, "#0284C7", null);

      const [my, mm, md] = targetMon.split("-").map(Number);
      const [fy, fm, fd] = friIso.split("-").map(Number);
      const weekRangeStr = `Lundi ${String(md).padStart(2, "0")}/${String(mm).padStart(2, "0")}/${my} au Vendredi ${String(fd).padStart(2, "0")}/${String(fm).padStart(2, "0")}/${fy}`;

      drawText("RADIOLOGIE B — HÔPITAL COCHIN", MARGIN_X + 12, MARGIN_Y + 13, 11.5, "#0F172A", true);
      drawText(`Planning Hebdomadaire des Internes • Semaine du ${weekRangeStr}`, MARGIN_X + 12, MARGIN_Y + 24.5, 8.8, "#0284C7", true);
      drawText("Horaires : Matin (IRM 07h45 • TDM SAU 08h00–18h30 • US & Gestes 09h00) • Après-midi (IRM 13h00 • US & Gestes 14h00 • CS 14h–15h • Lecture 14h–16h)", MARGIN_X + 12, MARGIN_Y + 34, 7.0, "#475569", false);

      const weekLock = getWeekLockInfo(targetMon);
      if (weekLock) {
        const badgeTitle = "PLANNING VALIDÉ & FIXÉ PAR LE CHEF";
        let stampLabel = weekLock.validatedBy || "Chef de clinique";
        if (weekLock.validatedAt) {
          const dt = new Date(weekLock.validatedAt);
          if (!isNaN(dt.getTime())) {
            const dStr = `${String(dt.getDate()).padStart(2, "0")}/${String(dt.getMonth() + 1).padStart(2, "0")}/${dt.getFullYear()} à ${String(dt.getHours()).padStart(2, "0")}h${String(dt.getMinutes()).padStart(2, "0")}`;
            stampLabel += ` • ${dStr}`;
          }
        }
        const badgeW = Math.max(210, Math.ceil(Math.max(measureText(badgeTitle, 7.6, true), measureText(stampLabel, 6.8, false)) + 18));
        const badgeX = MARGIN_X + CONTENT_W - badgeW - 8;
        drawRoundedRect(badgeX, MARGIN_Y + 5, badgeW, 28, 5, "#DCFCE7", "#86EFAC", 0.8);
        drawText(badgeTitle, badgeX + 8, MARGIN_Y + 16, 7.6, "#166534", true);
        drawText(stampLabel, badgeX + 8, MARGIN_Y + 27, 6.8, "#15803D", false);
      } else {
        const badgeTitle = "PLANNING HEBDOMADAIRE (NON FIXÉ)";
        const now = new Date();
        const nowStr = `Exporté le ${String(now.getDate()).padStart(2, "0")}/${String(now.getMonth() + 1).padStart(2, "0")}/${now.getFullYear()} à ${String(now.getHours()).padStart(2, "0")}h${String(now.getMinutes()).padStart(2, "0")}`;
        const badgeW = Math.max(205, Math.ceil(Math.max(measureText(badgeTitle, 7.6, true), measureText(nowStr, 6.8, false)) + 18));
        const badgeX = MARGIN_X + CONTENT_W - badgeW - 8;
        drawRoundedRect(badgeX, MARGIN_Y + 5, badgeW, 28, 5, "#FEF3C7", "#FCD34D", 0.8);
        drawText(badgeTitle, badgeX + 8, MARGIN_Y + 16, 7.6, "#92400E", true);
        drawText(nowStr, badgeX + 8, MARGIN_Y + 27, 6.8, "#B45309", false);
      }

      // 2. Construction des lignes de la table (pleine hauteur A4 Paysage, sans barre de bas de page)
      const postesAm = ["FORMATION / ACCUEIL", "ECHO", "GESTES (C)", "TDM SAU", "SCAN ACHARD", "TDM OLLIER DIAG", "IRM 3T", "IRM 1,5T", "CONSULTATION", "LECTURE", "1/2 journée libre", "RG", "VACANCES"];
      const postesPm = ["GESTES (C)", "TDM SAU", "SCAN ACHARD", "TDM OLLIER DIAG", "IRM", "ECHO", "ALLURA", "CONSULTATION", "LECTURE", "1/2 journée libre", "RG", "VACANCES"];

      function filterActivePostes(list, periodKey) {
        return list.filter(posteName => {
          const hasAny = days.some(dIso => {
            const dObj = STATE.schedule[dIso];
            return dObj && Array.isArray(dObj[periodKey]) && dObj[periodKey].some(x => x.poste === posteName);
          });
          if (!hasAny && posteName === "FORMATION / ACCUEIL") return false;
          if (periodKey === "am" && (posteName === "CONSULTATION" || posteName === "LECTURE") && !hasAny) return false;
          if (!hasAny && (posteName === "RG" || posteName === "VACANCES")) return false;
          return true;
        });
      }

      const activeAm = filterActivePostes(postesAm, "am");
      const activePm = filterActivePostes(postesPm, "pm");

      const tableRows = [];
      tableRows.push({ kind: "divider", title: "MATIN" });
      activeAm.forEach(p => tableRows.push({ kind: "poste", periodKey: "am", posteName: p }));
      tableRows.push({ kind: "divider", title: "COURS & RÉUNIONS (12h30)" });
      tableRows.push({ kind: "staff" });
      tableRows.push({ kind: "divider", title: "APRÈS-MIDI" });
      activePm.forEach(p => tableRows.push({ kind: "poste", periodKey: "pm", posteName: p }));
      tableRows.push({ kind: "divider", title: "GARDE SENIOR (LUNDI – VENDREDI)" });
      tableRows.push({ kind: "garde_senior" });

      // Dimensions de la table sur toute la hauteur utile de la page A4 Paysage
      const TABLE_TOP = MARGIN_Y + HEADER_H + 5;
      const TABLE_BOTTOM = PAGE_H - MARGIN_Y;
      const TABLE_TOTAL_H = TABLE_BOTTOM - TABLE_TOP;
      const COL_POSTE_W = 116;
      const COL_DAY_W = (CONTENT_W - COL_POSTE_W) / 5;
      const TH_H = 25;

      // Pré-calcul du contenu exact (lignes de badges et retours à la ligne) pour qu'aucun texte ne soit coupé
      tableRows.forEach(r => {
        if (r.kind === "divider") {
          r.weight = 0.56;
          return;
        }
        r.cellsByDay = {};
        if (r.kind === "staff") {
          let maxRequiredUnits = 1.2;
          days.forEach(dIso => {
            const pres = (STATE.presentations || []).filter(p => p.date === dIso && !(p.type === "cours_internes" && p.pasDeCours));
            const meets = (STATE.meetings || []).filter(m => m.date === dIso);
            const items = [];
            pres.forEach(p => {
              if (p.type === "cours_internes") {
                const shortChef = (p.chefIntervenant || "").replace(/^(Dr|Pr)\s+/i, "");
                items.push({ text: `Cours : ${shortChef ? shortChef + " - " : ""}${p.coursChef || p.sujet || ""}`, bg: "#DBEAFE", fg: "#1D4ED8" });
              } else {
                const lbl = p.type === "cas_mardi" ? "Cas" : "Biblio";
                items.push({ text: `${lbl} : ${p.interneName}`, bg: "#F3E8FF", fg: "#6D28D9" });
              }
            });
            meets.forEach(m => {
              items.push({ text: `${m.horaire} : ${m.title}`, bg: "#DCFCE7", fg: "#15803D" });
            });
            let totalLines = 0;
            items.forEach(it => {
              it.lines = wrapTextToLines(it.text, 6.2, true, COL_DAY_W - 14);
              totalLines += Math.max(1, it.lines.length);
            });
            r.cellsByDay[dIso] = { items, totalLines };
            const neededUnits = totalLines <= 1 ? 1.15 : (1.0 + (totalLines - 1) * 0.62 + (items.length - 1) * 0.15);
            maxRequiredUnits = Math.max(maxRequiredUnits, neededUnits);
          });
          r.weight = maxRequiredUnits;
          return;
        }

        if (r.kind === "poste") {
          let maxLinesInRow = 1;
          days.forEach(dIso => {
            const dObj = STATE.schedule[dIso];
            const isMand = isMandatoryVacationSlot(dIso, r.periodKey, r.posteName);
            const chefNoIntDocs = getChefWithoutInterneDocsForPoste(dIso, r.periodKey, r.posteName);
            const matches = (dObj && dObj[r.periodKey]) ? dObj[r.periodKey].filter(x => x.poste === r.posteName) : [];
            const [yy, mm, dd] = dIso.split("-").map(Number);
            const jsDay = new Date(yy, mm - 1, dd).getDay();

            if (dObj && dObj.holiday) {
              r.cellsByDay[dIso] = { holiday: true, badgeLines: [] };
              return;
            }
            if (matches.length === 0 && chefNoIntDocs.length > 0) {
              const chefLines = wrapTextToLines(`Chef : ${chefNoIntDocs.join(", ")}`, 6.4, true, COL_DAY_W - 10);
              r.cellsByDay[dIso] = { isMand, chefLines, badgeLines: [] };
              maxLinesInRow = Math.max(maxLinesInRow, chefLines.length);
              return;
            }
            if (matches.length === 0) {
              r.cellsByDay[dIso] = { isMand, empty: true, badgeLines: [] };
              return;
            }

            const badges = matches.map(m => {
              if (m.closed) {
                const clTxt = m.reason === "MAINTENANCE" ? "Maint." : "Fermé";
                const bw = Math.min(COL_DAY_W - 8, Math.ceil(measureText(clTxt, 6.5, true)) + 10);
                return { closed: true, clTxt, bw };
              }
              const iObj = getInterneById(m.interneId);
              let extraTag = "";
              if (r.posteName === "LECTURE" && r.periodKey === "pm" && jsDay === 2 && !isNoDrapeRelectureTuesday(dIso, jsDay)) extraTag = "Pr Drapé";
              else if (r.posteName === "CONSULTATION" && r.periodKey === "pm" && (jsDay === 2 || jsDay === 5)) extraTag = "Consult.";
              else if (m.note && m.note.includes("Macil")) extraTag = m.binome ? "Binôme +MH" : "+MH";
              else if (m.binome) extraTag = "Binôme";
              else if (iObj.isSocle) extraTag = "Socle";
              else if (iObj.isDJ || iObj.id === "oussama") extraTag = "DJ";

              const nameStr = iObj.shortName;
              const nameW = Math.ceil(measureText(nameStr, 6.8, true));
              const tagW = extraTag ? Math.ceil(measureText(extraTag, 5.5, true)) + 6 : 0;
              const bw = Math.min(COL_DAY_W - 7, 12 + nameW + (tagW ? tagW + 3.5 : 0));
              return { closed: false, iObj, nameStr, nameW, extraTag, tagW, bw };
            });

            const badgeLines = [];
            let curLine = [];
            let curLineW = 0;
            const maxLineW = COL_DAY_W - 7;
            badges.forEach(b => {
              const neededW = curLine.length === 0 ? b.bw : curLineW + 2.5 + b.bw;
              if (curLine.length > 0 && neededW > maxLineW) {
                badgeLines.push(curLine);
                curLine = [b];
                curLineW = b.bw;
              } else {
                curLine.push(b);
                curLineW = neededW;
              }
            });
            if (curLine.length > 0) badgeLines.push(curLine);

            r.cellsByDay[dIso] = { isMand, badgeLines };
            maxLinesInRow = Math.max(maxLinesInRow, badgeLines.length);
          });
          r.weight = maxLinesInRow === 1 ? 1.0 : (maxLinesInRow === 2 ? 1.68 : (maxLinesInRow === 3 ? 2.35 : 0.78 * maxLinesInRow));
          return;
        }

        if (r.kind === "garde_senior") {
          let maxLinesInRow = 1;
          days.forEach(dIso => {
            const g = STATE.chefsGardes ? STATE.chefsGardes[dIso] : null;
            if (g && Array.isArray(g.noms) && g.noms.length > 0) {
              const lines = wrapTextToLines(`Dr ${g.noms.join(", ")}`, 6.8, true, COL_DAY_W - 12);
              r.cellsByDay[dIso] = { lines };
              maxLinesInRow = Math.max(maxLinesInRow, lines.length);
            } else {
              r.cellsByDay[dIso] = { lines: [] };
            }
          });
          r.weight = maxLinesInRow >= 2 ? 1.45 : 1.05;
          return;
        }

        r.weight = 1.0;
      });

      const totalWeight = tableRows.reduce((acc, r) => acc + r.weight, 0);
      const availRowsH = TABLE_TOTAL_H - TH_H;

      // En-tête des colonnes
      drawRect(MARGIN_X, TABLE_TOP, CONTENT_W, TH_H, "#F1F5F9", "#CBD5E1", 0.7);
      drawText("POSTE", MARGIN_X + 8, TABLE_TOP + 15.5, 8.2, "#334155", true);

      const dFullNames = ["LUNDI", "MARDI", "MERCREDI", "JEUDI", "VENDREDI"];
      days.forEach((dIso, idx) => {
        const cx = MARGIN_X + COL_POSTE_W + idx * COL_DAY_W;
        drawLine(cx, TABLE_TOP, cx, TABLE_TOP + TH_H, "#CBD5E1", 0.6);
        const [yy, mm, dd] = dIso.split("-").map(Number);
        const dayTitle = `${dFullNames[idx]} ${String(dd).padStart(2, "0")}/${String(mm).padStart(2, "0")}`;
        drawText(dayTitle, cx + 6, TABLE_TOP + 11, 8.4, "#0F172A", true);

        const gInt = getInterneGardeInfo(dIso);
        const gIntTxt = (gInt && gInt.isRadioB && gInt.interneId)
          ? `Garde : ${getInterneById(gInt.interneId).shortName}`
          : (gInt && (gInt.rawLabel || gInt.interneName || gInt.rawName) ? `Garde : ${gInt.rawLabel || gInt.interneName || gInt.rawName}` : "");
        if (gIntTxt) {
          drawText(gIntTxt, cx + 6, TABLE_TOP + 20.5, 6.7, "#64748B", false);
        }
      });

      // Rendu des lignes
      let curY = TABLE_TOP + TH_H;
      tableRows.forEach(r => {
        const rowH = (r.weight / totalWeight) * availRowsH;

        if (r.kind === "divider") {
          drawRect(MARGIN_X, curY, CONTENT_W, rowH, "#E2E8F0", "#CBD5E1", 0.5);
          drawText(r.title, MARGIN_X + 8, curY + rowH * 0.73, 7.0, "#1E293B", true);
          curY += rowH;
          return;
        }

        drawRect(MARGIN_X, curY, CONTENT_W, rowH, "#FFFFFF", "#E2E8F0", 0.45);

        // Colonne 0 : Nom du poste + Horaire dessous (sans aucune troncature)
        if (r.kind === "poste") {
          const pal = getPostePalette(r.posteName);
          const lbl = getPdfPosteLabel(r.posteName, r.periodKey);
          const horaire = getPdfPosteHoraire(r.posteName, r.periodKey);
          if (horaire && rowH >= 15.5) {
            const lblFontSize = 6.7;
            const pillW = Math.min(COL_POSTE_W - 8, Math.ceil(measureText(lbl, lblFontSize, true)) + 11);
            const pillH = Math.min(10.2, rowH - 6.8);
            const pillY = curY + Math.max(1.4, (rowH - pillH - 5.8) / 2);
            drawRoundedRect(MARGIN_X + 5, pillY, pillW, pillH, 2.8, pal.bg, pal.bd, 0.5);
            drawText(lbl, MARGIN_X + 10, pillY + pillH * 0.74, lblFontSize, pal.fg, true);
            drawText(horaire, MARGIN_X + 6.5, pillY + pillH + 5.4, 5.6, "#64748B", false);
          } else {
            const lblFontSize = 6.9;
            const pillW = Math.min(COL_POSTE_W - 8, Math.ceil(measureText(lbl, lblFontSize, true)) + 11);
            const pillH = Math.min(12.0, rowH - 2.4);
            const pillY = curY + (rowH - pillH) / 2;
            drawRoundedRect(MARGIN_X + 5, pillY, pillW, pillH, 3, pal.bg, pal.bd, 0.5);
            drawText(lbl, MARGIN_X + 10, pillY + pillH * 0.74, lblFontSize, pal.fg, true);
          }
        } else if (r.kind === "staff") {
          const pal = getPostePalette("IRM");
          const lbl = "COURS 12h30";
          const pillW = Math.min(COL_POSTE_W - 8, Math.ceil(measureText(lbl, 6.8, true)) + 11);
          const pillH = Math.min(12.0, rowH - 3);
          const pillY = curY + (rowH - pillH) / 2;
          drawRoundedRect(MARGIN_X + 5, pillY, pillW, pillH, 3, pal.bg, pal.bd, 0.5);
          drawText(lbl, MARGIN_X + 10, pillY + pillH * 0.74, 6.8, pal.fg, true);
        } else if (r.kind === "garde_senior") {
          const pal = getPostePalette("RG");
          const lbl = "GARDE SENIOR";
          const pillW = Math.min(COL_POSTE_W - 8, Math.ceil(measureText(lbl, 6.7, true)) + 11);
          const pillH = Math.min(12.0, rowH - 3);
          const pillY = curY + (rowH - pillH) / 2;
          drawRoundedRect(MARGIN_X + 5, pillY, pillW, pillH, 3, pal.bg, pal.bd, 0.5);
          drawText(lbl, MARGIN_X + 10, pillY + pillH * 0.74, 6.7, pal.fg, true);
        }

        // Colonnes 1..5 : Jours
        days.forEach((dIso, idx) => {
          const cx = MARGIN_X + COL_POSTE_W + idx * COL_DAY_W;
          const cellData = (r.cellsByDay && r.cellsByDay[dIso]) ? r.cellsByDay[dIso] : {};

          if (r.kind === "poste") {
            if (cellData.holiday) {
              drawLine(cx, curY, cx, curY + rowH, "#E2E8F0", 0.5);
              drawText("Férié", cx + 6, curY + rowH * 0.65, 6.9, "#B91C1C", true);
              return;
            }

            if (cellData.chefLines && cellData.chefLines.length > 0) {
              drawRect(cx, curY, COL_DAY_W, rowH, "#FEF3C7", "#E2E8F0", 0.45);
              const lines = cellData.chefLines;
              const lineH = 7.4;
              const blockH = lines.length * lineH;
              const startBaseY = curY + (rowH - blockH) / 2 + 5.8;
              lines.forEach((ln, lIdx) => {
                drawText(ln, cx + 5, startBaseY + lIdx * lineH, 6.4, "#92400E", true);
              });
              return;
            }

            if (cellData.isMand) {
              drawRect(cx, curY, COL_DAY_W, rowH, "#FFF8F8", "#E2E8F0", 0.45);
              drawRect(cx, curY, 2.2, rowH, "#FCA5A5", null);
            } else {
              drawLine(cx, curY, cx, curY + rowH, "#E2E8F0", 0.5);
            }

            if (cellData.empty || !cellData.badgeLines || cellData.badgeLines.length === 0) {
              drawText("—", cx + 6, curY + rowH * 0.65, 6.8, "#CBD5E1", false);
              return;
            }

            const badgeLines = cellData.badgeLines;
            const numLines = badgeLines.length;
            const lineGap = numLines > 1 ? 1.5 : 0;
            const badgeH = Math.min(12.0, Math.max(8.5, (rowH - 2.6 - (numLines - 1) * lineGap) / numLines));
            const totalBlockH = numLines * badgeH + (numLines - 1) * lineGap;
            const startY = curY + (rowH - totalBlockH) / 2;

            badgeLines.forEach((lineBadges, lineIdx) => {
              const actualY = startY + lineIdx * (badgeH + lineGap);
              let bx = cx + 4;
              lineBadges.forEach(b => {
                if (b.closed) {
                  drawRoundedRect(bx, actualY, b.bw, badgeH, 2.5, "#FEF2F2", "#EF4444", 0.5);
                  drawText(b.clTxt, bx + 4.5, actualY + badgeH * 0.73, 6.5, "#B91C1C", true);
                  bx += b.bw + 2.5;
                  return;
                }
                const iObj = b.iObj;
                drawRoundedRect(bx, actualY, b.bw, badgeH, 3, "#FFFFFF", "#CBD5E1", 0.5);
                drawCircle(bx + 5.2, actualY + badgeH / 2, 2.2, iObj.color || "#0284C7");
                drawText(b.nameStr, bx + 9.4, actualY + badgeH * 0.73, 6.8, "#0F172A", true);

                if (b.extraTag && b.bw >= 11 + b.nameW + b.tagW) {
                  const tagX = bx + 10.2 + b.nameW;
                  const tagBg = b.extraTag === "Socle" ? "#EDE9FE" : (b.extraTag === "DJ" ? "#DCFCE7" : "#E0F2FE");
                  const tagFg = b.extraTag === "Socle" ? "#6D28D9" : (b.extraTag === "DJ" ? "#15803D" : "#0369A1");
                  drawRoundedRect(tagX, actualY + 1.5, b.tagW, badgeH - 3.0, 2, tagBg, null);
                  drawText(b.extraTag, tagX + 2.6, actualY + badgeH * 0.71, 5.5, tagFg, true);
                }
                bx += b.bw + 2.5;
              });
            });
          } else if (r.kind === "staff") {
            drawLine(cx, curY, cx, curY + rowH, "#E2E8F0", 0.5);
            const items = cellData.items || [];
            if (items.length === 0) {
              drawText("—", cx + 6, curY + rowH * 0.65, 6.8, "#CBD5E1", false);
            } else {
              const totalLines = cellData.totalLines || items.length;
              const itemGap = items.length > 1 ? 1.4 : 0;
              const availH = rowH - 2.4 - (items.length - 1) * itemGap;
              let iy = curY + 1.2;
              items.forEach(it => {
                const lines = (it.lines && it.lines.length) ? it.lines : [it.text];
                const boxH = (lines.length / totalLines) * availH;
                drawRoundedRect(cx + 3, iy, COL_DAY_W - 6, boxH, 2.2, it.bg, null);
                const lineH = Math.min(7.2, (boxH - 1.2) / lines.length);
                const blockH = lines.length * lineH;
                const firstBaseY = iy + (boxH - blockH) / 2 + lineH * 0.78;
                lines.forEach((ln, lIdx) => {
                  drawText(ln, cx + 6, firstBaseY + lIdx * lineH, 6.2, it.fg, true);
                });
                iy += boxH + itemGap;
              });
            }
          } else if (r.kind === "garde_senior") {
            drawLine(cx, curY, cx, curY + rowH, "#E2E8F0", 0.5);
            const lines = cellData.lines || [];
            if (lines.length > 0) {
              const lineH = 7.6;
              const blockH = lines.length * lineH;
              const startBaseY = curY + (rowH - blockH) / 2 + 5.8;
              lines.forEach((ln, lIdx) => {
                drawText(ln, cx + 6, startBaseY + lIdx * lineH, 6.8, "#B91C1C", true);
              });
            } else {
              drawText("—", cx + 6, curY + rowH * 0.65, 6.8, "#CBD5E1", false);
            }
          }
        });

        curY += rowH;
      });

      // Contour extérieur de la table
      drawRect(MARGIN_X, TABLE_TOP, CONTENT_W, TABLE_TOTAL_H, null, "#94A3B8", 0.8);

      // 3. Assemblage du fichier PDF 1.4
      const contentStream = ops.join(NL);
      const objects = [
        `1 0 obj${NL}<< /Type /Catalog /Pages 2 0 R >>${NL}endobj${NL}`,
        `2 0 obj${NL}<< /Type /Pages /Kids [3 0 R] /Count 1 >>${NL}endobj${NL}`,
        `3 0 obj${NL}<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${PAGE_W.toFixed(2)} ${PAGE_H.toFixed(2)}] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>${NL}endobj${NL}`,
        `4 0 obj${NL}<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>${NL}endobj${NL}`,
        `5 0 obj${NL}<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>${NL}endobj${NL}`,
        `6 0 obj${NL}<< /Length ${contentStream.length} >>${NL}stream${NL}${contentStream}${NL}endstream${NL}endobj${NL}`
      ];

      let pdf = "%PDF-1.4" + NL;
      const offsets = [0];
      objects.forEach(obj => {
        offsets.push(pdf.length);
        pdf += obj;
      });
      const xrefOffset = pdf.length;
      pdf += `xref${NL}0 ${objects.length + 1}${NL}`;
      pdf += "0000000000 65535 f " + NL;
      for (let i = 1; i <= objects.length; i++) {
        pdf += String(offsets[i]).padStart(10, "0") + " 00000 n " + NL;
      }
      pdf += `trailer${NL}<< /Size ${objects.length + 1} /Root 1 0 R >>${NL}startxref${NL}${xrefOffset}${NL}%%EOF`;

      const blob = new Blob([pdf], { type: "application/pdf" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `Planning_RadioB_Semaine_${targetMon}_au_${friIso}.pdf`;
      document.body.appendChild(a);
      a.click();
      setTimeout(() => {
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
      }, 400);
      showToast(`📄 PDF de la semaine (${formatShortDayHeader(targetMon)}–${formatShortDayHeader(friIso)}) téléchargé`);
    }

    function unfixWeekPlanning(monIso) {
      requireChefUnlockThen(() => {
        const targetMon = monIso || getMondayOfWeek(currentDateIso);
        const nowIso = markChefValidationStamp();
        if (!STATE.lockedWeeks) STATE.lockedWeeks = {};
        STATE.lockedWeeks[targetMon] = {
          locked: false,
          unlockedAt: nowIso
        };
        saveStateLocal();
        renderAll();
        showToast(`🔓 Semaine du ${formatDateFr(targetMon)} débloquée`);
        pushStateToCloud({ isChefValidation: true });
      });
    }

    function cancelSelectedForMove() {
      selectedForMove = null;
      renderAll();
    }

    function pushChefHistorySnapshot() {
      chefHistoryStack.push(JSON.parse(JSON.stringify(STATE.customVacations || {})));
      if (chefHistoryStack.length > 30) chefHistoryStack.shift();
    }

    function undoLastChefMove() {
      if (!chefHistoryStack.length) return;
      const undoIso = markChefValidationStamp();
      const prevCustom = chefHistoryStack.pop() || {};
      const curCustom = STATE.customVacations || {};
      Object.keys(curCustom).forEach(k => {
        if (!prevCustom[k]) tombstoneCustomKey(k, undoIso);
      });
      // Ré-horodater les versions restaurées pour qu'elles priment sur la version annulée lors de la fusion cloud
      Object.keys(prevCustom).forEach(k => {
        if (JSON.stringify(prevCustom[k]) !== JSON.stringify(curCustom[k])) {
          prevCustom[k] = Object.assign({}, prevCustom[k], { updatedAt: undoIso });
          if (prevCustom[k].validatedAt) prevCustom[k].validatedAt = undoIso;
          if (Array.isArray(STATE.deletedCustomKeys)) STATE.deletedCustomKeys = STATE.deletedCustomKeys.filter(x => x !== k);
        }
      });
      STATE.customVacations = prevCustom;
      selectedForMove = null;
      saveStateLocal();
      renderAll();
      showToast("Modification annulée");
      pushStateToCloud({ isChefValidation: true, replaceCustomVacations: true });
    }

    function resetCurrentWeekVacations() {
      const monIso = getMondayOfWeek(currentDateIso);
      const days = [0, 1, 2, 3, 4].map(off => addDaysIso(monIso, off));
      if (!STATE.customVacations) return;
      pushChefHistorySnapshot();
      const nowIso = markChefValidationStamp();
      if (!Array.isArray(STATE.deletedCustomKeys)) STATE.deletedCustomKeys = [];
      days.forEach(dIso => {
        STATE.internes.forEach(i => {
          const cKey = dIso + "__" + i.id;
          delete STATE.customVacations[cKey];
          tombstoneCustomKey(cKey, nowIso);
        });
      });
      if (STATE.lockedWeeks && STATE.lockedWeeks[monIso]) {
        STATE.lockedWeeks[monIso] = { locked: false, unlockedAt: nowIso };
      }
      selectedForMove = null;
      saveStateLocal();
      renderAll();
      showToast("Semaine réinitialisée par défaut");
      pushStateToCloud({ isChefValidation: true, replaceCustomVacations: true });
    }

    function applyInterneSlotChange(dIso, periodKey, interneId, newPoste, customNote) {
      const dObj = STATE.schedule[dIso];
      if (!dObj || !dObj.byInterne || !dObj.byInterne[interneId]) return;
      const curSlot = dObj.byInterne[interneId];
      if (!STATE.customVacations) STATE.customVacations = {};
      const nowIso = markChefValidationStamp();
      const cKey = dIso + "__" + interneId;
      const existing = STATE.customVacations[cKey] || {
        am: curSlot.am,
        pm: curSlot.pm,
        note: curSlot.note || "",
        status: "approved"
      };
      existing[periodKey] = newPoste;
      existing.status = "approved";
      existing.validatedBy = "Chef";
      existing.validatedAt = nowIso;
      if (customNote !== undefined) existing.note = customNote;
      STATE.customVacations[cKey] = existing;
      if (Array.isArray(STATE.deletedCustomKeys)) {
        STATE.deletedCustomKeys = STATE.deletedCustomKeys.filter(k => k !== cKey);
      }
    }

    function executeChefMoveOrSwap(source, target) {
      // source: { dIso, periodKey, interneId, fromPoste }
      // target: { dIso, periodKey, toPoste, targetInterneId (optional) }
      if (!source || !target) return;

      const srcInterne = getInterneById(source.interneId);
      const nonActList = ["1/2 journée libre", "RG", "VACANCES", "FÉRIÉ", "FORMATION / ACCUEIL"];
      const countInterneWeekOffs = (iid, anyDayIso) => {
        const mon = getMondayOfWeek(anyDayIso);
        let cnt = 0;
        for (let off = 0; off < 5; off++) {
          const d = addDaysIso(mon, off);
          const dayObj = STATE.schedule[d];
          if (!dayObj || dayObj.holiday || !dayObj.byInterne || !dayObj.byInterne[iid]) continue;
          if (dayObj.byInterne[iid].am === "1/2 journée libre") cnt++;
          if (dayObj.byInterne[iid].pm === "1/2 journée libre") cnt++;
        }
        return cnt;
      };
      const countInterneWeekIrmPm = (iid, anyDayIso) => {
        const mon = getMondayOfWeek(anyDayIso);
        let cnt = 0;
        for (let off = 0; off < 5; off++) {
          const d = addDaysIso(mon, off);
          const dayObj = STATE.schedule[d];
          if (!dayObj || dayObj.holiday || !dayObj.byInterne || !dayObj.byInterne[iid]) continue;
          if (dayObj.byInterne[iid].pm === "IRM") cnt++;
        }
        return cnt;
      };

      // Si on dépose directement sur un autre interne (ou si on échange deux internes, même jour ou autre jour)
      if (target.targetInterneId && (target.targetInterneId !== source.interneId || target.dIso !== source.dIso || target.periodKey !== source.periodKey)) {
        const tgtInterne = getInterneById(target.targetInterneId);
        const srcDayObj = STATE.schedule[source.dIso];
        const tgtDayObj = STATE.schedule[target.dIso];
        const srcPoste = srcDayObj && srcDayObj.byInterne && srcDayObj.byInterne[source.interneId]
          ? srcDayObj.byInterne[source.interneId][source.periodKey]
          : source.fromPoste;
        const tgtPoste = tgtDayObj && tgtDayObj.byInterne && tgtDayObj.byInterne[target.targetInterneId]
          ? tgtDayObj.byInterne[target.targetInterneId][target.periodKey]
          : target.toPoste;

        const swapWarnings = [];
        const [yyS, mmS, ddS] = source.dIso.split("-").map(Number);
        const jsDayS = new Date(yyS, mmS - 1, ddS).getDay();
        const [yyT, mmT, ddT] = target.dIso.split("-").map(Number);
        const jsDayT = new Date(yyT, mmT - 1, ddT).getDay();
        if ((source.periodKey === "pm" && (jsDayS === 2 || jsDayS === 5) && tgtPoste === "1/2 journée libre") ||
            (target.periodKey === "pm" && (jsDayT === 2 || jsDayT === 5) && srcPoste === "1/2 journée libre")) {
          swapWarnings.push("• Pas de demi-off le mardi après-midi ni le vendredi après-midi.");
        }

        if (source.interneId !== target.targetInterneId) {
          if (tgtPoste === "1/2 journée libre" && srcPoste !== "1/2 journée libre" && countInterneWeekOffs(source.interneId, source.dIso) >= 2) {
            swapWarnings.push(`• ${srcInterne.shortName} a déjà 2 demi-offs cette semaine (maximum 2 demi-offs / semaine).`);
          }
          if (srcPoste === "1/2 journée libre" && tgtPoste !== "1/2 journée libre" && countInterneWeekOffs(target.targetInterneId, target.dIso) >= 2) {
            swapWarnings.push(`• ${tgtInterne.shortName} a déjà 2 demi-offs cette semaine (maximum 2 demi-offs / semaine).`);
          }
          if (source.periodKey === "pm" && tgtPoste === "IRM" && srcPoste !== "IRM" && countInterneWeekIrmPm(source.interneId, source.dIso) >= 1) {
            swapWarnings.push(`• ${srcInterne.shortName} a déjà une IRM d'après-midi cette semaine (max 1 IRM PM / semaine).`);
          }
          if (target.periodKey === "pm" && srcPoste === "IRM" && tgtPoste !== "IRM" && countInterneWeekIrmPm(target.targetInterneId, target.dIso) >= 1) {
            swapWarnings.push(`• ${tgtInterne.shortName} a déjà une IRM d'après-midi cette semaine (max 1 IRM PM / semaine).`);
          }
        }

        // Vérifier qu'aucun des deux internes ne se retrouve avec le même poste toute la journée (Matin == Après-midi)
        if (!(source.interneId === target.targetInterneId && source.dIso === target.dIso)) {
          const srcOtherPeriod = source.periodKey === "am" ? "pm" : "am";
          const tgtOtherPeriod = target.periodKey === "am" ? "pm" : "am";
          const srcOtherPoste = srcDayObj && srcDayObj.byInterne && srcDayObj.byInterne[source.interneId]
            ? srcDayObj.byInterne[source.interneId][srcOtherPeriod]
            : "";
          const tgtOtherPoste = tgtDayObj && tgtDayObj.byInterne && tgtDayObj.byInterne[target.targetInterneId]
            ? tgtDayObj.byInterne[target.targetInterneId][tgtOtherPeriod]
            : "";
          if (!nonActList.includes(tgtPoste) && tgtPoste === srcOtherPoste) {
            swapWarnings.push(`• ${srcInterne.shortName} ferait le même poste toute la journée (${tgtPoste} matin et après-midi).`);
          }
          if (!nonActList.includes(srcPoste) && srcPoste === tgtOtherPoste) {
            swapWarnings.push(`• ${tgtInterne.shortName} ferait le même poste toute la journée (${srcPoste} matin et après-midi).`);
          }
        }

        if (swapWarnings.length > 0) {
          const okSwap = confirm(`⚠️ Attention — Modification hors des règles du service :\\n\\n${swapWarnings.join("\\n")}\\n\\nVoulez-vous appliquer cette modification quand même ?`);
          if (!okSwap) {
            selectedForMove = null;
            renderAll();
            return;
          }
        }

        pushChefHistorySnapshot();
        applyInterneSlotChange(source.dIso, source.periodKey, source.interneId, tgtPoste);
        applyInterneSlotChange(target.dIso, target.periodKey, target.targetInterneId, srcPoste);
        selectedForMove = null;
        saveStateLocal();
        renderAll();
        showToast(`🔄 Échange : ${srcInterne.shortName} (${tgtPoste}) ↔ ${tgtInterne.shortName} (${srcPoste})`);
        pushStateToCloud({ isChefValidation: true });
        return;
      }

      if (source.dIso !== target.dIso || source.periodKey !== target.periodKey) {
        showToast("Pour changer de poste vers une case vide, déposez sur le même jour/demi-journée (ou sur un interne pour échanger).");
        return;
      }

      // Déplacement vers une ligne de poste
      if (!target.toPoste || target.toPoste === source.fromPoste) {
        selectedForMove = null;
        renderAll();
        return;
      }

      const moveWarnings = [];
      const [yyM, mmM, ddM] = source.dIso.split("-").map(Number);
      const jsDayM = new Date(yyM, mmM - 1, ddM).getDay();
      if (source.periodKey === "pm" && (jsDayM === 2 || jsDayM === 5) && target.toPoste === "1/2 journée libre") {
        moveWarnings.push("• Pas de demi-off le mardi après-midi ni le vendredi après-midi.");
      }

      const daySlotsMove = (STATE.schedule[source.dIso] && STATE.schedule[source.dIso].byInterne) || {};
      const curSlotPosteMove = daySlotsMove[source.interneId] ? daySlotsMove[source.interneId][source.periodKey] : source.fromPoste;
      if (target.toPoste === "1/2 journée libre" && curSlotPosteMove !== "1/2 journée libre" && countInterneWeekOffs(source.interneId, source.dIso) >= 2) {
        moveWarnings.push(`• ${srcInterne.shortName} a déjà 2 demi-offs cette semaine (maximum 2 demi-offs / semaine).`);
      }
      if (source.periodKey === "pm" && target.toPoste === "IRM" && curSlotPosteMove !== "IRM" && countInterneWeekIrmPm(source.interneId, source.dIso) >= 1) {
        moveWarnings.push(`• ${srcInterne.shortName} a déjà une IRM d'après-midi cette semaine (max 1 IRM PM / semaine).`);
      }
      const otherPeriodMove = source.periodKey === "am" ? "pm" : "am";
      const myOtherPoste = daySlotsMove[source.interneId] ? daySlotsMove[source.interneId][otherPeriodMove] : "";
      if (!nonActList.includes(target.toPoste) && target.toPoste === myOtherPoste) {
        moveWarnings.push(`• ${srcInterne.shortName} ferait le même poste toute la journée (${target.toPoste} matin et après-midi).`);
      }

      if (moveWarnings.length > 0) {
        const okMove = confirm(`⚠️ Attention — Modification hors des règles du service :\\n\\n${moveWarnings.join("\\n")}\\n\\nVoulez-vous appliquer cette modification quand même ?`);
        if (!okMove) {
          selectedForMove = null;
          renderAll();
          return;
        }
      }

      pushChefHistorySnapshot();
      const seniorListMove = ["gabriel", "marwane", "milan", "nathanael", "oussama"];
      if (source.fromPoste === "TDM SAU" && target.toPoste !== "TDM SAU" && seniorListMove.includes(source.interneId)) {
        const otherSauSeniors = seniorListMove.filter(sId => sId !== source.interneId && daySlotsMove[sId] && daySlotsMove[sId][source.periodKey] === "TDM SAU");
        if (otherSauSeniors.length === 0) {
          const swapSenior = seniorListMove.find(sId => sId !== source.interneId && daySlotsMove[sId] && daySlotsMove[sId][source.periodKey] === target.toPoste);
          if (swapSenior) {
            applyInterneSlotChange(source.dIso, source.periodKey, swapSenior, "TDM SAU");
          }
        }
      }
      applyInterneSlotChange(source.dIso, source.periodKey, source.interneId, target.toPoste);
      selectedForMove = null;
      saveStateLocal();
      renderAll();
      showToast(`✅ ${srcInterne.shortName} déplacé sur ${target.toPoste} (${source.periodKey === 'am' ? 'Matin' : 'PM'})`);
      pushStateToCloud({ isChefValidation: true });
    }

    function onInterneDragStart(ev, dIso, periodKey, interneId, fromPoste) {
      if (!isChefPlanningMode) return;
      activeDragPayload = { dIso, periodKey, interneId, fromPoste };
      if (ev.dataTransfer) {
        ev.dataTransfer.effectAllowed = "move";
        ev.dataTransfer.setData("text/plain", JSON.stringify(activeDragPayload));
      }
      setTimeout(() => {
        if (ev.target && ev.target.classList) ev.target.classList.add("dragging");
      }, 0);
    }

    function onInterneDragEnd(ev) {
      if (ev.target && ev.target.classList) ev.target.classList.remove("dragging");
      document.querySelectorAll(".drag-over").forEach(el => el.classList.remove("drag-over"));
    }

    function onCellDragOver(ev, dIso, periodKey) {
      if (!isChefPlanningMode || !activeDragPayload) return;
      ev.preventDefault();
      if (ev.dataTransfer) ev.dataTransfer.dropEffect = "move";
      const td = ev.currentTarget;
      if (td && !td.classList.contains("drag-over")) {
        td.classList.add("drag-over");
      }
    }

    function onCellDragLeave(ev) {
      const td = ev.currentTarget;
      if (td) td.classList.remove("drag-over");
    }

    function onCellDrop(ev, dIso, periodKey, toPoste) {
      if (!isChefPlanningMode) return;
      ev.preventDefault();
      ev.stopPropagation();
      const td = ev.currentTarget;
      if (td) td.classList.remove("drag-over");

      let payload = activeDragPayload;
      if (!payload && ev.dataTransfer) {
        try { payload = JSON.parse(ev.dataTransfer.getData("text/plain")); } catch (e) {}
      }
      activeDragPayload = null;
      if (!payload) return;

      executeChefMoveOrSwap(payload, { dIso, periodKey, toPoste });
    }

    function onBadgeDrop(ev, dIso, periodKey, targetInterneId, toPoste) {
      if (!isChefPlanningMode) return;
      ev.preventDefault();
      ev.stopPropagation();
      document.querySelectorAll(".drag-over").forEach(el => el.classList.remove("drag-over"));

      let payload = activeDragPayload;
      if (!payload && ev.dataTransfer) {
        try { payload = JSON.parse(ev.dataTransfer.getData("text/plain")); } catch (e) {}
      }
      activeDragPayload = null;
      if (!payload) return;

      executeChefMoveOrSwap(payload, { dIso, periodKey, toPoste, targetInterneId });
    }

    function onInterneBadgeClick(ev, dIso, periodKey, interneId, posteName) {
      ev.stopPropagation();
      if (!isChefPlanningMode) {
        return;
      }
      // En mode Chef de Planning : clic 1 sélectionne l'interne, clic 2 sur un autre interne les échange
      if (!selectedForMove) {
        selectedForMove = { dIso, periodKey, interneId, fromPoste: posteName };
        renderAll();
        return;
      }
      if (selectedForMove.interneId === interneId && selectedForMove.dIso === dIso && selectedForMove.periodKey === periodKey) {
        selectedForMove = null;
        renderAll();
        return;
      }
      executeChefMoveOrSwap(selectedForMove, {
        dIso,
        periodKey,
        toPoste: posteName,
        targetInterneId: interneId
      });
    }

    function onChefCellClick(ev, dIso, periodKey, toPoste) {
      if (!isChefPlanningMode || !selectedForMove) return;
      ev.stopPropagation();
      executeChefMoveOrSwap(selectedForMove, { dIso, periodKey, toPoste });
    }

    function renderInterneSelector() {
      const bar = document.getElementById("interneSelectorBar");
      if (bar) {
        bar.style.display = "none";
        bar.innerHTML = "";
      }
    }

    function isChefUserProfile() {
      return Boolean(isChefPlanningMode || myProfileId === "chef");
    }

    function getMyInterneId() {
      if (myProfileId && myProfileId !== "chef" && STATE.internes.some(i => i.id === myProfileId)) {
        return myProfileId;
      }
      if (!isChefId(selectedInterneId) && selectedInterneId !== "all" && selectedInterneId !== "all_chefs" && STATE.internes.some(i => i.id === selectedInterneId)) {
        return selectedInterneId;
      }
      return "gabriel";
    }

    function openUserProfileModal() {
      const bodyEl = document.getElementById("modalUserProfileBody");
      const closeBtn = document.getElementById("modalUserProfileCloseBtn");
      if (closeBtn) {
        closeBtn.style.display = myProfileId ? "inline-flex" : "none";
      }
      if (bodyEl) {
        const internesBtns = (STATE.internes || []).map(i => {
          const isAct = (myProfileId === i.id && !isChefPlanningMode);
          const roleTag = i.isSocle
            ? `<span class="tag-sm" style="margin-left:4px;">Socle</span>`
            : ((i.isDJ || i.id === "oussama") ? `<span class="tag-dj" style="margin-left:4px;">DJ</span>` : "");
          return `
            <button type="button" class="profile-choice-btn ${isAct ? 'active' : ''}" onclick="chooseUserProfile('${i.id}')">
              <span class="interne-pick-avatar" style="background:${i.color}; width:28px; height:28px; font-size:11.5px;">${i.initials}</span>
              <span style="min-width:0; flex:1;">
                <span style="display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${i.shortName}${roleTag}</span>
              </span>
              ${isAct ? `<span style="color:#0284C7; font-weight:900;">✓</span>` : ""}
            </button>
          `;
        }).join("");

        const isChefAct = (myProfileId === "chef" || isChefPlanningMode);
        bodyEl.innerHTML = `
          <div style="font-size:12px; font-weight:800; color:var(--text-muted); text-transform:uppercase; letter-spacing:0.04em;">
            Internes du semestre
          </div>
          <div class="profile-modal-grid">
            ${internesBtns}
          </div>
          <div style="font-size:12px; font-weight:800; color:var(--text-muted); text-transform:uppercase; letter-spacing:0.04em; margin-top:8px; margin-bottom:6px;">
            Équipe Senior / Chef
          </div>
          <button type="button" class="profile-chef-btn ${isChefAct ? 'active' : ''}" onclick="chooseUserProfile('chef')">
            <span style="display:flex; align-items:center; gap:10px;">
              <span style="font-size:20px;">👨‍⚕️</span>
              <span>
                <span style="display:block; font-size:14px; font-weight:800;">Chef / Senior (Voir tous)</span>
                <span style="display:block; font-size:11.5px; font-weight:600; opacity:0.85;">Affiche automatiquement tous les internes et tous les boutons</span>
              </span>
            </span>
            <span>${isChefAct ? "✓" : "→"}</span>
          </button>
        `;
      }
      const modal = document.getElementById("modalUserProfile");
      if (modal) modal.classList.add("open");
    }

    function chooseUserProfile(profileId) {
      if (profileId === "chef") {
        myProfileId = "chef";
        writePersistentVal(USER_PROFILE_KEY, "chef");
        selectedInterneId = "all";
        planningScope = "internes";
        planningMode = "week";
        writePersistentVal(SELECTED_INTERNE_KEY, "all");
        closeModal("modalUserProfile");
        renderAll();
        showToast("👨‍⚕️ Profil Chef enregistré — Affichage de tous les internes");
        return;
      }
      const iObj = getInterneById(profileId);
      if (!iObj) return;
      myProfileId = iObj.id;
      writePersistentVal(USER_PROFILE_KEY, iObj.id);
      if (isChefPlanningMode) {
        isChefPlanningMode = false;
        selectedForMove = null;
        activeDragPayload = null;
        pendingChefActionCallback = null;
        removePersistentVal(CHEF_MODE_STORAGE_KEY);
      }
      selectedInterneId = iObj.id;
      planningScope = "perso";
      writePersistentVal(SELECTED_INTERNE_KEY, iObj.id);
      closeModal("modalUserProfile");
      renderAll();
      showToast(`✓ Connecté en tant que ${iObj.shortName}`);
    }

    function switchRoleSpace(space) {
      if (space === "chefs") {
        if (!isChefId(selectedInterneId) && selectedInterneId !== "all_chefs") {
          selectedInterneId = "chef_tl";
        }
        planningScope = (selectedInterneId === "all_chefs") ? "chefs" : "perso";
      } else {
        if (isChefId(selectedInterneId) || selectedInterneId === "all_chefs") {
          selectedInterneId = isChefUserProfile() ? "all" : getMyInterneId();
        }
        planningScope = (selectedInterneId === "all") ? "internes" : "perso";
      }
      writePersistentVal(SELECTED_INTERNE_KEY, selectedInterneId);
      renderAll();
    }

    function selectInterne(iid) {
      selectedInterneId = iid;
      if (iid === "all_chefs") {
        planningScope = "chefs";
        planningMode = "week";
      } else if (isChefId(iid)) {
        planningScope = "perso";
      } else if (iid === "all") {
        planningScope = "internes";
        planningMode = "week";
      } else {
        planningScope = "perso";
      }
      if (currentTab !== "planning") {
        currentTab = "planning";
        document.querySelectorAll(".tab-btn").forEach(b => {
          b.classList.toggle("active", b.getAttribute("data-tab") === "planning");
        });
      }
      writePersistentVal(SELECTED_INTERNE_KEY, iid);
      renderAll();
    }

    // Bandeau de sélection rapide du planning interne
    function renderPersonalBanner() {
      const el = document.getElementById("personalBanner");
      if (!el) return;
      el.style.display = "flex";

      // Le Chef (profil Chef ou Mode Chef déverrouillé) a tous les boutons
      if (isChefUserProfile()) {
        const buttonsHtml = STATE.internes.map(i => {
          const isAct = (selectedInterneId === i.id && planningScope === "perso");
          return `
            <button class="interne-pick-btn ${isAct ? 'active' : ''}" onclick="selectInterne('${isAct ? 'all' : i.id}')">
              <span class="interne-pick-avatar" style="background:${i.color}">${i.initials}</span>
              <span class="interne-pick-name">${i.shortName}</span>
            </button>
          `;
        }).join("");

        const isAllActive = (selectedInterneId === "all" && planningScope === "internes");
        el.innerHTML = `
          <div class="interne-picker-wrap">
            <div class="interne-picker-header">
              <div class="interne-picker-title">👨‍⚕️ Mode Chef — Tous les plannings :</div>
              <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
                <button class="interne-picker-all-btn ${isAllActive ? 'active' : ''}" onclick="selectInterne('all')">
                  👥 Tous
                </button>
                <button class="btn btn-sm" style="padding:5px 9px; font-size:11.5px;" onclick="openUserProfileModal()" title="Changer de profil mémorisé sur ce téléphone">
                  🔄 Changer de profil
                </button>
              </div>
            </div>
            <div class="interne-picker-grid">
              ${buttonsHtml}
            </div>
          </div>
        `;
        return;
      }

      // Pour un interne connecté : uniquement les 2 boutons "Moi" et "Tous"
      const meId = getMyInterneId();
      const me = getInterneById(meId);
      const isMoiActive = (selectedInterneId === me.id && planningScope === "perso");
      const isAllActive = (selectedInterneId === "all" && planningScope === "internes");

      el.innerHTML = `
        <div class="interne-picker-wrap">
          <div class="interne-picker-header">
            <div class="interne-picker-title">
              <span class="interne-pick-avatar" style="background:${me.color}; width:22px; height:22px; font-size:10px;">${me.initials}</span>
              <span>Connecté : <strong>${me.shortName}</strong></span>
            </div>
            <button class="btn btn-sm" style="padding:4px 9px; font-size:11.5px;" onclick="openUserProfileModal()" title="Changer le nom mémorisé sur ce téléphone">
              🔄 Changer de nom
            </button>
          </div>
          <div class="interne-moi-tous-grid">
            <button class="interne-pick-btn ${isMoiActive ? 'active' : ''}" onclick="selectInterne('${me.id}')">
              <span class="interne-pick-avatar" style="background:${me.color}">${me.initials}</span>
              <span class="interne-pick-name">Moi (${me.shortName})</span>
            </button>
            <button class="interne-pick-btn ${isAllActive ? 'active' : ''}" onclick="selectInterne('all')">
              <span class="interne-pick-avatar" style="background:#0284C7;">👥</span>
              <span class="interne-pick-name">Tous</span>
            </button>
          </div>
        </div>
      `;
      return;
    }

    function _unusedLegacyPersonalBanner() {
      const statsAll = computeStatsByInterne();

      const me = getInterneById(selectedInterneId);
      const isDJ = Boolean(me.isDJ || me.id === "oussama");
      const st = statsAll[me.id];
      const daySched = (STATE.schedule[currentDateIso] && STATE.schedule[currentDateIso].byInterne)
        ? STATE.schedule[currentDateIso].byInterne[me.id]
        : null;

      const todayAm = daySched ? daySched.am : "—";
      const todayPm = daySched ? daySched.pm : "—";
      const gIntToday = getInterneGardeInfo(currentDateIso);
      const isMeGardeToday = Boolean(gIntToday && gIntToday.interneId === me.id);

      el.innerHTML = `
        <div class="summary-left">
          <div class="avatar-sm" style="background:${me.color}">${me.initials}</div>
          <div>
            <div class="summary-title">
              ${me.fullName}
              ${me.isSocle ? `<span class="tag-sm">Socle</span>` : ""}
              ${isDJ ? `<span class="tag-dj">DJ</span>` : ""}
              ${isMeGardeToday ? `<span class="poste-pill poste-rg" style="font-size:10px; padding:1px 6px;">🌙 Garde</span>` : ""}
            </div>
            <div class="summary-sub">
              <span>${formatDateFr(currentDateIso)} :</span>
              <span class="poste-pill ${getPosteClass(todayAm)}">${getPosteCleanLabel(todayAm, "am")}</span>
              <span class="poste-pill ${getPosteClass(todayPm)}">${getPosteCleanLabel(todayPm, "pm")}</span>
            </div>
          </div>
        </div>
        <div class="summary-stats">
          <span><strong>${st.activeHalfDays}</strong> postes</span>
          <span><strong>${st.gardesCount || 0}</strong> gardes</span>
          <span><strong>${Math.round(st.vacHalfDays / 2)}j</strong> congés</span>
        </div>
      `;
    }

    function switchTab(tab) {
      currentTab = tab;
      document.querySelectorAll(".tab-btn").forEach(b => {
        b.classList.toggle("active", b.getAttribute("data-tab") === tab);
      });
      renderPersonalBanner();
      renderTabContent();
    }

    // Barre de progression du semestre (compacte, basée sur la date réelle du jour)
    function renderSemesterProgress() {
      const el = document.getElementById("semesterProgress");
      if (!el) return;
      const sem = (STATE && STATE.semester) || {};
      const toUTC = (iso) => { const [y, m, d] = iso.split("-").map(Number); return Date.UTC(y, m - 1, d); };
      const DAY = 86400000;
      const now = new Date();
      const todayUTC = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
      const start = toUTC(sem.startDate || "2026-11-02"), end = toUTC(sem.endDate || "2027-04-30");
      const totalDays = Math.round((end - start) / DAY) + 1;
      const elapsed = Math.min(totalDays, Math.max(0, Math.round((todayUTC - start) / DAY) + 1));
      const pct = todayUTC < start ? 0 : Math.min(100, (elapsed / totalDays) * 100);
      const totalWeeks = Math.ceil(totalDays / 7);
      const week = Math.min(totalWeeks, Math.max(1, Math.ceil(elapsed / 7)));
      const fmt = (utc) => new Date(utc).toLocaleDateString("fr-FR", { day: "numeric", month: "short", timeZone: "UTC" }).replace(".", "");
      const steps = [
        { p: 0, label: "Début" }, { p: 25, label: "25 %" }, { p: 50, label: "Mi-semestre" },
        { p: 75, label: "75 %" }, { p: 100, label: "Fin" }
      ].map(st => ({ ...st, utc: start + Math.round(((totalDays - 1) * st.p) / 100) * DAY }));
      const nextIdx = steps.findIndex(st => pct < st.p);
      const stepsHtml = steps.map((st, i) => {
        const cls = (pct >= st.p && todayUTC >= start) ? "reached" : (i === nextIdx ? "next" : "");
        return `<span class="sem-step ${cls}" style="left:${st.p}%" title="${st.label} — ${fmt(st.utc)}"></span>`;
      }).join("");
      const nextTxt = nextIdx > -1
        ? `${steps[nextIdx].label} dans ${Math.max(0, Math.round((steps[nextIdx].utc - todayUTC) / DAY))} j`
        : "Semestre terminé 🎉";
      el.innerHTML = `
        <span class="sem-progress-label">⏳ <strong>S${week}</strong>/${totalWeeks}</span>
        <div class="sem-track-wrap" title="${sem.title || "Semestre"} — jour ${elapsed}/${totalDays}, fin le ${fmt(end)}">
          <div class="sem-track" role="progressbar" aria-label="Progression du semestre" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(pct)}">
            <div class="sem-fill" style="width:${pct}%"></div>
          </div>
          ${stepsHtml}
          <span class="sem-step now" style="left:${pct}%"></span>
        </div>
        <span class="sem-progress-pct">${Math.round(pct)} %</span>
        <span class="sem-progress-next">· ${nextTxt}</span>`;
    }

    function renderAll() {
      renderChefModeUI();
      renderSemesterProgress();
      renderInterneSelector();
      renderPersonalBanner();
      renderTabContent();
    }

    function renderTabContent() {
      const container = document.getElementById("tabContent");
      if (currentTab === "planning") {
        container.innerHTML = renderPlanningTab();
      } else if (currentTab === "vacances") {
        container.innerHTML = renderVacancesTab();
      } else if (currentTab === "presentations") {
        container.innerHTML = renderPresentationsTab();
      } else if (currentTab === "reunions") {
        container.innerHTML = renderReunionsTab();
      }
    }

    /* =========================================================================
     * BOUTON UNIQUE "+ AJOUTER" & ACTIONS INTERNE (CONGÉ / INSCRIPTION CAS-BIBLIO)
     * ========================================================================= */
    function openQuickAddModal() {
      const mBtn = document.getElementById("quickAddMeetingBtn");
      if (mBtn) mBtn.style.display = isChefPlanningMode ? "flex" : "none";
      document.getElementById("modalQuickAdd").classList.add("open");
    }

    function openNextPresentationModal() {
      openInternePresSignupModal();
    }

    function openInternePresSignupModal(defaultInterneId, defaultType) {
      const targetInterneId = defaultInterneId || getMyInterneId();
      const pType = (defaultType === "cas_mardi" || defaultType === "biblio_vendredi")
        ? defaultType
        : ((presFilter === "biblio_vendredi") ? "biblio_vendredi" : "cas_mardi");
      const candidates = (STATE.presentations || [])
        .filter(p => p.type === pType)
        .slice()
        .sort((a, b) => a.date.localeCompare(b.date));
      if (!candidates.length) return;
      const upcoming = candidates.find(p => p.date >= currentDateIso && p.interneId !== targetInterneId)
        || candidates.find(p => p.date >= currentDateIso)
        || candidates[0];
      openPresentationModal(upcoming.id, targetInterneId);
    }

    function renderInternePersoActionsCard(me) {
      if (!me || isChefId(me.id)) return "";
      const myCas = (STATE.presentations || [])
        .filter(p => p.type === "cas_mardi" && p.interneId === me.id)
        .slice()
        .sort((a, b) => a.date.localeCompare(b.date));
      const myBiblio = (STATE.presentations || [])
        .filter(p => p.type === "biblio_vendredi" && p.interneId === me.id)
        .slice()
        .sort((a, b) => a.date.localeCompare(b.date));
      const myConges = (STATE.absences || [])
        .filter(a => a && a.interneId === me.id && a.status !== "rejected" && !String(a.type || "").toLowerCase().includes("garde"))
        .slice()
        .sort((a, b) => a.date.localeCompare(b.date));

      const casChips = myCas.map(p =>
        `<span class="poste-pill poste-irm" style="cursor:pointer;" title="Cliquer pour modifier le sujet ou échanger cette date" onclick="openPresentationModal('${p.id}', '${me.id}')">${formatDateFr(p.date)}${p.sujet ? ' • ' + p.sujet : ''}</span>`
      ).join(" ");
      const biblioChips = myBiblio.map(p =>
        `<span class="poste-pill poste-echo" style="cursor:pointer;" title="Cliquer pour modifier le sujet ou échanger cette date" onclick="openPresentationModal('${p.id}', '${me.id}')">${formatDateFr(p.date)}${p.sujet ? ' • ' + p.sujet : ''}</span>`
      ).join(" ");

      const congesGroups = groupAbsenceRequests(myConges);
      const congesChips = congesGroups.length
        ? congesGroups.map(g => {
            const label = g.startDate === g.endDate
              ? `${formatDateFr(g.startDate)} (${g.type})`
              : `${formatDateFr(g.startDate)} → ${formatDateFr(g.endDate)} (${g.dates.length}j ${g.type})`;
            const stBadge = g.status === "approved" ? "✓ Validé" : "⏳ En attente";
            const cls = g.status === "approved" ? "status-pill-approved" : "status-pill-pending";
            return `<span class="${cls}" style="font-size:11px; padding:3px 8px;">${label} • ${stBadge}</span>`;
          }).join(" ")
        : `<span style="font-size:12px; color:var(--text-muted);">Aucun congé demandé pour le moment.</span>`;

      return `
        <div class="card" style="padding:14px 12px;">
          <div class="card-header" style="margin-bottom:10px;">
            <div>
              <div class="card-title">Espace personnel — ${me.shortName}</div>
              <div style="font-size:11.5px; color:var(--text-muted);">Demander un congé ou s'inscrire à une date de Cas / Biblio (échange automatique avec une de vos dates attribuées)</div>
            </div>
            <div style="display:flex; gap:6px; flex-wrap:wrap;">
              <button class="btn btn-sm btn-primary" onclick="openAbsenceModal('${me.id}')">+ Demander un congé</button>
              <button class="btn btn-sm" style="border-color:var(--primary); color:var(--primary); font-weight:700;" onclick="openInternePresSignupModal('${me.id}', 'cas_mardi')">🔄 S'inscrire Cas (Mardi)</button>
              <button class="btn btn-sm" style="border-color:var(--primary); color:var(--primary); font-weight:700;" onclick="openInternePresSignupModal('${me.id}', 'biblio_vendredi')">🔄 S'inscrire Biblio (Vendredi)</button>
            </div>
          </div>
          <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(240px, 1fr)); gap:10px;">
            <div style="padding:10px; border-radius:8px; border:1px solid var(--border); background:var(--surface-hover);">
              <div style="font-size:11.5px; font-weight:800; color:var(--text-muted); margin-bottom:6px; display:flex; justify-content:space-between; align-items:center;">
                <span>MES CAS DU MARDI (${myCas.length})</span>
                <button class="btn btn-sm" style="padding:2px 7px; font-size:10.5px;" onclick="openInternePresSignupModal('${me.id}', 'cas_mardi')">Échanger une date</button>
              </div>
              <div style="display:flex; flex-wrap:wrap; gap:5px;">${casChips || '<span style="font-size:12px; color:var(--text-muted);">Aucune date</span>'}</div>
            </div>
            <div style="padding:10px; border-radius:8px; border:1px solid var(--border); background:var(--surface-hover);">
              <div style="font-size:11.5px; font-weight:800; color:var(--text-muted); margin-bottom:6px; display:flex; justify-content:space-between; align-items:center;">
                <span>MES BIBLIOS DU VENDREDI (${myBiblio.length})</span>
                <button class="btn btn-sm" style="padding:2px 7px; font-size:10.5px;" onclick="openInternePresSignupModal('${me.id}', 'biblio_vendredi')">Échanger une date</button>
              </div>
              <div style="display:flex; flex-wrap:wrap; gap:5px;">${biblioChips || '<span style="font-size:12px; color:var(--text-muted);">Aucune date</span>'}</div>
            </div>
            <div style="padding:10px; border-radius:8px; border:1px solid var(--border); background:var(--surface-hover);">
              <div style="font-size:11.5px; font-weight:800; color:var(--text-muted); margin-bottom:6px; display:flex; justify-content:space-between; align-items:center;">
                <span>MES CONGÉS DEMANDÉS (${myConges.length} j.)</span>
                <button class="btn btn-sm" style="padding:2px 7px; font-size:10.5px;" onclick="openAbsenceModal('${me.id}')">+ Demander</button>
              </div>
              <div style="display:flex; flex-wrap:wrap; gap:5px;">${congesChips}</div>
            </div>
          </div>
        </div>
      `;
    }

    function openQuickVacationPicker() {
      const iid = getMyInterneId();
      openVacationEditModal(currentDateIso, iid);
    }

    /* =========================================================================
     * ONGLET 1 : PLANNING
     * ========================================================================= */
    function renderWeekendGardesCompactBar(monIso) {
      const satIso = addDaysIso(monIso, 5);
      const sunIso = addDaysIso(monIso, 6);
      const [sy, sm, sd] = satIso.split("-").map(Number);
      const [uy, um, ud] = sunIso.split("-").map(Number);
      const gSat = (STATE.chefsGardes && STATE.chefsGardes[satIso] && STATE.chefsGardes[satIso].noms)
        ? `Dr ${STATE.chefsGardes[satIso].noms.join(", ")}`
        : "—";
      const gSun = (STATE.chefsGardes && STATE.chefsGardes[sunIso] && STATE.chefsGardes[sunIso].noms)
        ? `Dr ${STATE.chefsGardes[sunIso].noms.join(", ")}`
        : "—";
      const gIntSat = getInterneGardeInfo(satIso);
      const gIntSun = getInterneGardeInfo(sunIso);
      const intSatLabel = gIntSat
        ? (gIntSat.isRadioB && gIntSat.interneId
          ? `🌙 Int: <strong>${getInterneById(gIntSat.interneId).shortName}</strong>`
          : `🌙 Int: ${getInterneGardeName(satIso) || "Radio A"}`)
        : "";
      const intSunLabel = gIntSun
        ? (gIntSun.isRadioB && gIntSun.interneId
          ? `🌙 Int: <strong>${getInterneById(gIntSun.interneId).shortName}</strong> (RG lun.)`
          : `🌙 Int: ${getInterneGardeName(sunIso) || "Radio A"}`)
        : "";
      return `
        <div class="weekend-gardes-compact">
          <div class="weekend-garde-mini ${currentDateIso === satIso ? 'active' : ''}" onclick="setCurrentDate('${satIso}')">
            <span class="wg-day">Sam. ${String(sd).padStart(2, "0")}/${String(sm).padStart(2, "0")} <span style="font-weight:600; color:#991B1B;">(Garde)</span></span>
            <span class="wg-doc">🚨 ${gSat}${intSatLabel ? ` <span style="color:#475569; font-weight:600; margin-left:6px;">• ${intSatLabel}</span>` : ""}</span>
          </div>
          <div class="weekend-garde-mini ${currentDateIso === sunIso ? 'active' : ''}" onclick="setCurrentDate('${sunIso}')">
            <span class="wg-day">Dim. ${String(ud).padStart(2, "0")}/${String(um).padStart(2, "0")} <span style="font-weight:600; color:#991B1B;">(Garde)</span></span>
            <span class="wg-doc">🚨 ${gSun}${intSunLabel ? ` <span style="color:#475569; font-weight:600; margin-left:6px;">• ${intSunLabel}</span>` : ""}</span>
          </div>
        </div>
      `;
    }

    function renderWeekDayPillHtml(dIso, offset, opts) {
      const dNames = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"];
      const [yy, mm, dd] = dIso.split("-").map(Number);
      const isAct = (dIso === currentDateIso) ? "active" : "";
      const inChefSpace = (selectedInterneId === "all_chefs" || isChefId(selectedInterneId) || isChefPlanningMode);
      const blocking = inChefSpace ? computeBlockingDays(STATE) : { byDate: {} };
      const dayIssues = inChefSpace ? (blocking.byDate[dIso] || []).filter(x => x.severity === "critical") : [];
      const isBlock = dayIssues.length > 0 ? "blocking-day" : "";
      const gInt = getInterneGardeInfo(dIso);
      const gIntLabel = (gInt && gInt.isRadioB && gInt.interneId)
        ? `🌙 ${getInterneById(gInt.interneId).shortName}`
        : (gInt && (gInt.rawLabel || gInt.interneName || gInt.rawName) ? `🌙 ${(gInt.rawLabel || gInt.interneName || gInt.rawName).split(" ")[0]}` : "");
      const gardeSubLabel = gIntLabel;
      const absentsToday = getAbsentsByDate()[dIso] || [];
      const crowded = absentsToday.length >= 2;
      const crowdedTitle = crowded ? `${absentsToday.length} internes absents : ${absentsToday.map(a => getInterneById(a.interneId).shortName + ' (' + absTypeShort(a.type) + ')').join(', ')}` : "";
      const stopJs = (opts && opts.stopProp) ? "event.stopPropagation(); " : "";
      const extraStyle = (opts && opts.extraStyle) ? `style="${opts.extraStyle}"` : "";
      const customSubHtml = (opts && opts.customSubHtml !== undefined)
        ? opts.customSubHtml
        : (dayIssues.length
          ? `<div class="dp-sub" style="color:${isAct ? '#0369A1' : '#DC2626'}; font-weight:800;">À couvrir (${dayIssues.length})</div>`
          : (gardeSubLabel ? `<div class="dp-sub">${gardeSubLabel}</div>` : ``));
      const crowdedHtml = crowded ? `<div class="dp-sub" style="color:#DC2626; font-weight:800;">⚠️ ${absentsToday.length} absents</div>` : "";
      const pillStyle = crowded
        ? `style="${(opts && opts.extraStyle) ? opts.extraStyle + '; ' : ''}box-shadow: inset 0 0 0 2px #DC2626;"`
        : extraStyle;
      return `
        <div class="day-pill ${isAct} ${isBlock}" ${pillStyle} onclick="${stopJs}setCurrentDate('${dIso}')" title="${[crowdedTitle, dayIssues.length ? dayIssues.map(x => x.title).join(' • ') : gardeSubLabel].filter(Boolean).join(' • ')}">
          <div class="dp-top">
            <span class="dp-dow">${dNames[offset]}${dayIssues.length ? ' •' : ''}</span>
            <span class="dp-date">${String(dd).padStart(2, "0")}/${String(mm).padStart(2, "0")}</span>
          </div>
          ${customSubHtml}
          ${crowdedHtml}
        </div>
      `;
    }

    function renderWeekDayHeaderCell(dIso, offset) {
      return `<th class="th-day-col">${renderWeekDayPillHtml(dIso, offset)}</th>`;
    }

    function renderPlanningTab() {
      const monIso = getMondayOfWeek(currentDateIso);
      const friIso = addDaysIso(monIso, 4);
      const inChefSpace = Boolean(isChefPlanningMode);
      const isPersoSpace = !isChefPlanningMode && (planningScope === "perso" || (selectedInterneId !== "all" && selectedInterneId !== "all_chefs"));

      let headerLabel = "";
      if (planningMode === "week" || isChefPlanningMode) {
        headerLabel = `${formatDateFr(monIso)} – ${formatDateFr(friIso)}`;
      } else {
        const [y, m] = currentDateIso.split("-").map(Number);
        const mNames = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"];
        headerLabel = `${mNames[m - 1]} ${y}`;
      }

      const horairesStripHtml = (isChefPlanningMode || isPersoSpace) ? "" : `
        <div style="display:flex; flex-wrap:wrap; align-items:center; gap:5px; margin-bottom:8px; font-size:11px;">
          <span class="poste-pill poste-mandatory-slot" title="Vacations obligatoires prioritaires (TDM SAU permanent + Écho lun. AM, IRM lun. PM, Poste C & IRM 3T/1,5T mar. AM, Relecture mar. PM, IRM 3T/1,5T/Scan Ollier (+ Écho dès déc.) mer. AM, Poste C/IRM/Achard/Écho mer. PM, Écho & Poste C jeu. AM, IRM jeu. PM, IRM 3T ven. AM)"><span class="mandatory-dot"></span> Vacation obligatoire</span>
          <span class="poste-pill" style="background:#FEF3C7; color:#92400E; border:1px solid #F59E0B;" title="Case en jaune : vacation ouverte avec un Chef / Senior présent mais aucun interne prévu">🟨 Chef sans interne prévu</span>
        </div>
      `;

      const weekLock = getWeekLockInfo(monIso);
      let weekValidationStripHtml = "";
      if (planningMode !== "month" && weekLock && !inChefSpace && !isPersoSpace) {
        weekValidationStripHtml = `
          <div class="week-status-strip locked">
            <div>
              <strong>📌 Planning de la semaine (${formatDateFr(monIso)} – ${formatDateFr(friIso)}) validé & fixé</strong>
            </div>
            <div style="display:flex; gap:8px; align-items:center;">
              <button class="btn-export-pdf" onclick="exportWeekPlanningPdf('${monIso}')">📄 Exporter PDF</button>
              <span class="status-pill-approved">✓ Semaine fixée</span>
            </div>
          </div>
        `;
      }

      let bodyHtml = "";
      if (planningScope === "chefs" && !isChefPlanningMode) {
        bodyHtml = renderChefsPlanningView(monIso);
      } else if (planningScope === "combined") {
        bodyHtml = renderCombinedChefsInternesView(monIso);
      } else if (planningScope === "perso" && isChefId(selectedInterneId) && !isChefPlanningMode) {
        bodyHtml = renderSingleChefPersoView(monIso, getChefById(selectedInterneId));
      } else if (planningMode === "week" || isChefPlanningMode) {
        bodyHtml = renderWeekPlanningView(monIso);
      } else {
        bodyHtml = renderMonthPlanningView(currentDateIso);
      }

      const toolbarScopeHtml = isChefPlanningMode
        ? `<div class="segmented">
             <button class="seg-btn ${planningScope !== 'combined' && planningScope !== 'perso' ? 'active' : ''}" onclick="setPlanningScope('internes')">Internes seuls</button>
             <button class="seg-btn ${planningScope === 'combined' ? 'active' : ''}" onclick="setPlanningScope('combined')">Avec les Chefs</button>
           </div>`
        : `<div class="segmented">
             <button class="seg-btn ${planningScope === 'internes' ? 'active' : ''}" onclick="setPlanningScope('internes')">Internes</button>
             <button class="seg-btn ${planningScope === 'chefs' ? 'active' : ''}" onclick="setPlanningScope('chefs')">Chefs</button>
             <button class="seg-btn ${planningScope === 'combined' ? 'active' : ''}" onclick="setPlanningScope('combined')">Croisé</button>
             <button class="seg-btn ${planningScope === 'perso' ? 'active' : ''}" onclick="setPlanningScope('perso')">Mon planning</button>
           </div>`;

      const toolbarModeHtml = isChefPlanningMode
        ? ""
        : `<div class="segmented">
             <button class="seg-btn ${planningMode === 'week' ? 'active' : ''}" onclick="setPlanningMode('week')">Semaine</button>
             <button class="seg-btn ${planningMode === 'month' ? 'active' : ''}" onclick="setPlanningMode('month')">Mois</button>
           </div>`;

      return `
        <div class="planning-toolbar">
          ${toolbarScopeHtml}

          <div class="date-nav">
            <button class="btn btn-sm" onclick="shiftPlanningDate(-1)">◀ Préc.</button>
            <div class="date-label">${headerLabel}</div>
            <button class="btn btn-sm" onclick="shiftPlanningDate(1)">Suiv. ▶</button>
          </div>

          ${toolbarModeHtml}
        </div>

        ${weekValidationStripHtml}
        ${horairesStripHtml}
        ${bodyHtml}
        ${renderBalanceSummaryCard()}
      `;
    }

    function setPlanningScope(sc) {
      planningScope = sc;
      if (sc === "perso") {
        if (selectedInterneId === "all") selectedInterneId = getMyInterneId();
        if (selectedInterneId === "all_chefs") selectedInterneId = "chef_tl";
      } else if (sc === "internes") {
        selectedInterneId = "all";
        planningMode = "week";
      } else if (sc === "combined") {
        selectedInterneId = "all";
        planningMode = "week";
      } else if (sc === "chefs") {
        selectedInterneId = "all_chefs";
        planningMode = "week";
      }
      writePersistentVal(SELECTED_INTERNE_KEY, selectedInterneId);
      renderAll();
    }

    function setPlanningMode(md) {
      planningMode = (md === "month" && !isChefPlanningMode) ? "month" : "week";
      renderTabContent();
    }

    function setCurrentDate(iso) {
      currentDateIso = iso;
      renderAll();
    }

    function shiftPlanningDate(dir) {
      if (planningMode === "week" || isChefPlanningMode) {
        currentDateIso = addDaysIso(currentDateIso, dir * 7);
      } else {
        const [y, m] = currentDateIso.split("-").map(Number);
        const dt = new Date(y, m - 1 + dir, 2, 12, 0, 0);
        const yy = dt.getFullYear();
        const mm = String(dt.getMonth() + 1).padStart(2, "0");
        const dd = String(dt.getDate()).padStart(2, "0");
        currentDateIso = `${yy}-${mm}-${dd}`;
      }
      renderAll();
    }

    function renderSingleChefPersoView(monIso, chef) {
      if (planningMode === "month") {
        const ym = currentDateIso.slice(0, 7);
        const allDates = Object.keys(STATE.chefsPlanning || {}).filter(k => k.startsWith(ym)).sort();
        let cells = "";
        allDates.forEach(dIso => {
          const sl = getChefSlotsForDate(dIso, chef);
          cells += `
            <div class="month-cell ${dIso === currentDateIso ? 'today' : ''}" onclick="setCurrentDate('${dIso}'); setPlanningMode('week');">
              <div style="display:flex; justify-content:space-between; font-weight:800; font-size:12px;">
                <span>${formatDateFr(dIso)}</span>
                ${sl.isGarde ? renderChefGardePill(dIso, true) : ''}
              </div>
              ${sl.am.length ? sl.am.map(p => `<span class="poste-pill ${getPosteClass(p)}" style="font-size:11px; padding:3px 6px;">${getPosteCleanLabel(p, "am")}</span>`).join(" ") : `<span class="poste-pill poste-off" style="font-size:11px; padding:3px 6px;">Libre</span>`}
              ${sl.pm.length ? sl.pm.map(p => `<span class="poste-pill ${getPosteClass(p)}" style="font-size:11px; padding:3px 6px;">${getPosteCleanLabel(p, "pm")}</span>`).join(" ") : `<span class="poste-pill poste-off" style="font-size:11px; padding:3px 6px;">Libre</span>`}
            </div>
          `;
        });
        return `
          <div class="card">
            <div class="card-header">
              <div class="card-title">${chef.fullName}</div>
            </div>
            <div class="month-grid">${cells}</div>
          </div>
        `;
      }

      const dFullNames = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi"];
      const days = [0, 1, 2, 3, 4].map(off => addDaysIso(monIso, off));
      let cardsHtml = `
        <div class="card" style="padding:14px 12px; overflow:hidden;">
          <div class="card-header" style="padding:0 2px; margin-bottom:12px;">
            <div class="card-title" style="display:flex; align-items:center; gap:8px;">
              <span style="width:10px; height:10px; border-radius:50%; background:${chef.color}; display:inline-block;"></span>
              ${chef.fullName}
            </div>
            <button class="btn btn-sm" onclick="selectInterne('all_chefs')">Tous les chefs</button>
          </div>
          <div class="perso-week-grid">
      `;
      days.forEach((dIso, offset) => {
        const sl = getChefSlotsForDate(dIso, chef);
        const [yy, mm, dd] = dIso.split("-").map(Number);
        const isActDay = (dIso === currentDateIso);
        cardsHtml += `
          <div class="perso-day-card ${isActDay ? 'active-day' : ''} ${sl.isGarde ? 'garde-day' : ''}" onclick="setCurrentDate('${dIso}')">
            <div class="perso-day-header">
              <div class="perso-day-title">
                <span class="perso-day-dow">${dFullNames[offset]}</span>
                <span class="perso-day-date">${String(dd).padStart(2, "0")}/${String(mm).padStart(2, "0")}</span>
              </div>
              ${sl.isGarde ? renderChefGardePill(dIso) : ``}
            </div>
            <div class="perso-day-slots">
              <div class="perso-slot-block">
                <span class="perso-slot-label">Matin</span>
                ${sl.am.length ? sl.am.map(p => `<span class="poste-pill ${getPosteClass(p)} perso-vac-pill">${getPosteCleanLabel(p, "am")}</span>`).join("") : `<span class="poste-pill poste-off perso-vac-pill">Libre</span>`}
              </div>
              <div class="perso-slot-block">
                <span class="perso-slot-label">Après-midi</span>
                ${sl.pm.length ? sl.pm.map(p => `<span class="poste-pill ${getPosteClass(p)} perso-vac-pill">${getPosteCleanLabel(p, "pm")}</span>`).join("") : `<span class="poste-pill poste-off perso-vac-pill">Libre</span>`}
              </div>
            </div>
          </div>
        `;
      });
      const weBadges = [[5, "Samedi"], [6, "Dimanche"]].map(([off, lbl]) => {
        const wIso = addDaysIso(monIso, off);
        if (!getChefSlotsForDate(wIso, chef).isGarde) return "";
        const nom = getInterneGardeName(wIso);
        return `<span class="perso-garde-pill">🌙 Garde ${lbl} ${formatDateFr(wIso)}${nom ? ' · avec ' + nom : ''}</span>`;
      }).filter(Boolean);
      const weHtml = weBadges.length ? `<div style="margin-top:10px; display:flex; gap:8px; flex-wrap:wrap;">${weBadges.join("")}</div>` : "";
      cardsHtml += `</div>${weHtml}</div>`;
      return cardsHtml;
    }

    function renderCombinedChefsInternesView(monIso) {
      const days = [0, 1, 2, 3, 4].map(off => addDaysIso(monIso, off));
      const sectors = [
        { label: "FORMATION / ACCUEIL", chefMatch: [], intMatch: ["FORMATION / ACCUEIL"], defaultPosteAm: "FORMATION / ACCUEIL", defaultPostePm: "FORMATION / ACCUEIL", onlyIfPresent: true },
        { label: "ECHO", chefMatch: ["ECHO"], intMatch: ["ECHO"], defaultPosteAm: "ECHO", defaultPostePm: "ECHO" },
        { label: "GESTES (C)", chefMatch: ["GESTES"], intMatch: ["GESTES (C)"], defaultPosteAm: "GESTES (C)", defaultPostePm: "GESTES (C)" },
        { label: "TDM SAU", chefMatch: ["SAU", "OLLIER 4"], intMatch: ["TDM SAU"], defaultPosteAm: "TDM SAU", defaultPostePm: "TDM SAU" },
        { label: "SCAN ACHARD", chefMatch: ["ACHARD"], intMatch: ["SCAN ACHARD"], defaultPosteAm: "SCAN ACHARD", defaultPostePm: "SCAN ACHARD" },
        { label: "TDM OLLIER", chefMatch: ["OLLIER 3"], intMatch: ["TDM OLLIER DIAG"], defaultPosteAm: "TDM OLLIER DIAG", defaultPostePm: "TDM OLLIER DIAG" },
        { label: "ALLURA", chefMatch: ["ALLURA"], intMatch: ["ALLURA"], defaultPosteAm: "ALLURA", defaultPostePm: "ALLURA" },
        { label: "IRM", chefMatch: ["IRM"], intMatch: ["IRM 3T", "IRM 1,5T", "IRM"], defaultPosteAm: "IRM 3T", defaultPostePm: "IRM" },
        { label: "CONSULTATION", chefMatch: ["CONSULT", "UCSA"], intMatch: ["CONSULTATION"], defaultPosteAm: "CONSULTATION", defaultPostePm: "CONSULTATION" },
        { label: "LECTURE", chefMatch: [], intMatch: ["LECTURE"], defaultPosteAm: "LECTURE", defaultPostePm: "LECTURE", onlyIfPresent: true },
        { label: "DEMI-OFF", chefMatch: ["LIBRE"], intMatch: ["1/2 journée libre"], defaultPosteAm: "1/2 journée libre", defaultPostePm: "1/2 journée libre" },
        { label: "REPOS DE GARDE (RG)", chefMatch: [], intMatch: ["RG"], defaultPosteAm: "RG", defaultPostePm: "RG", onlyIfPresent: true }
      ];

      function buildCombinedPeriodRows(periodKey) {
        let rows = "";
        sectors.forEach(sec => {
          if (sec.onlyIfPresent) {
            const hasAny = days.some(dIso => {
              const intDay = (STATE.schedule && STATE.schedule[dIso]) ? (STATE.schedule[dIso][periodKey] || []) : [];
              return intDay.some(x => sec.intMatch.includes(x.poste));
            });
            if (!hasAny) return;
          }
          const targetPoste = periodKey === "am" ? sec.defaultPosteAm : sec.defaultPostePm;
          const escPoste = targetPoste.replace(/'/g, "\\'");
          rows += `<tr><td>${renderPosteCellLabel(sec.label, periodKey)}</td>`;
          days.forEach(dIso => {
            const chDay = (STATE.chefsPlanning && STATE.chefsPlanning[dIso]) ? (STATE.chefsPlanning[dIso][periodKey] || []) : [];
            const intDay = (STATE.schedule && STATE.schedule[dIso]) ? (STATE.schedule[dIso][periodKey] || []) : [];

            const matchedChefs = chDay.filter(x => sec.chefMatch.some(m => String(x.poste || "").toUpperCase().includes(m)));
            const matchedInts = intDay.filter(x => {
              if (!sec.intMatch.includes(x.poste)) return false;
              if (!x.closed && selectedInterneId !== "all" && !isChefId(selectedInterneId) && selectedInterneId !== "all_chefs" && x.interneId !== selectedInterneId) {
                return false;
              }
              return true;
            });

            let cellHtml = "";
            if (matchedChefs.length > 0) {
              cellHtml += `<div style="margin-bottom:2px;">` + matchedChefs.map(c => {
                const isClosedDoc = (c.doc === "FERMÉ" || c.doc === "MAINTENANCE" || c.closed);
                if (isClosedDoc) {
                  return `<span class="poste-pill poste-closed" style="margin:1px; font-size:9px;">Fermé</span>`;
                }
                return `<span style="display:inline-block; font-size:9.5px; font-weight:700; color:#0369A1; background:#E0F2FE; border-radius:4px; padding:1px 4px; margin:1px;">${c.doc}</span>`;
              }).join("") + `</div>`;
            }
            if (matchedInts.length > 0) {
              cellHtml += `<div>` + matchedInts.map(m => {
                if (m.closed) {
                  return `<span class="poste-pill poste-closed" style="margin:1px; font-size:9px;">${m.reason || 'Fermé'}</span>`;
                }
                const iObj = getInterneById(m.interneId);
                const isSelectedMove = isChefPlanningMode && selectedForMove && selectedForMove.interneId === m.interneId && selectedForMove.dIso === dIso && selectedForMove.periodKey === periodKey;
                const dragClass = isChefPlanningMode ? `draggable-interne ${isSelectedMove ? 'selected-for-move' : ''}` : "";
                const mPosteEsc = String(m.poste || targetPoste).replace(/'/g, "\\'");
                const dragAttrs = isChefPlanningMode
                  ? `draggable="true" ondragstart="onInterneDragStart(event, '${dIso}', '${periodKey}', '${m.interneId}', '${mPosteEsc}')" ondragend="onInterneDragEnd(event)" ondragover="onCellDragOver(event, '${dIso}', '${periodKey}')" ondrop="onBadgeDrop(event, '${dIso}', '${periodKey}', '${m.interneId}', '${mPosteEsc}')"`
                  : "";
                return `<span class="interne-badge ${dragClass}" ${dragAttrs} onclick="onInterneBadgeClick(event, '${dIso}', '${periodKey}', '${m.interneId}', '${mPosteEsc}')" style="margin:1px;">
                  ${isChefPlanningMode ? `<span class="drag-grip">⋮⋮</span>` : ""}
                  <span style="width:6px;height:6px;border-radius:50%;background:${iObj.color};display:inline-block;"></span>
                  ${iObj.shortName}
                </span>`;
              }).join("") + `</div>`;
            }
            const isMandatorySec = sec.intMatch.some(p => isMandatoryVacationSlot(dIso, periodKey, p));
            const openChefDocsSec = [];
            sec.intMatch.forEach(p => {
              getChefWithoutInterneDocsForPoste(dIso, periodKey, p).forEach(doc => {
                if (!openChefDocsSec.includes(doc)) openChefDocsSec.push(doc);
              });
            });
            const isChefNoInterneSec = openChefDocsSec.length > 0;
            const canDrop = isChefPlanningMode;
            const isTapTarget = canDrop && selectedForMove && selectedForMove.dIso === dIso && selectedForMove.periodKey === periodKey;
            const tdClass = [
              canDrop ? "drop-zone-cell" : "",
              isTapTarget ? "tap-target-ready" : "",
              isChefNoInterneSec ? "cell-chef-without-interne" : (isMandatorySec ? "cell-mandatory-vacation" : "")
            ].filter(Boolean).join(" ");
            const tdAttrs = canDrop
              ? `ondragover="onCellDragOver(event, '${dIso}', '${periodKey}')" ondragleave="onCellDragLeave(event)" ondrop="onCellDrop(event, '${dIso}', '${periodKey}', '${escPoste}')" onclick="onChefCellClick(event, '${dIso}', '${periodKey}', '${escPoste}')"`
              : "";
            const secTitleAttr = isChefNoInterneSec
              ? `title="Chef présent (${openChefDocsSec.join(", ")}) sans interne prévu"`
              : (isMandatorySec ? 'title="Vacation obligatoire prioritaire"' : '');
            rows += `<td class="${tdClass}" ${tdAttrs} ${secTitleAttr}>${cellHtml || '<span style="color:#CBD5E1">—</span>'}</td>`;
          });
          rows += `</tr>`;
        });
        return rows;
      }

      let gardeRowHtml = `<tr><td><span class="poste-pill poste-rg">GARDE SENIOR</span></td>`;
      days.forEach(dIso => {
        const g = STATE.chefsGardes ? STATE.chefsGardes[dIso] : null;
        const intNom = getInterneGardeName(dIso);
        gardeRowHtml += `<td>${g && g.noms ? `<span class="garde-name" style="font-weight:700; color:#B91C1C;" title="Dr ${g.noms.join(", ")}"><span class="garde-dr">Dr </span>${g.noms.join(", ")}</span>` : '—'}${intNom ? `<div style="font-size:11px; font-weight:600; color:#475569; margin-top:2px;">🌙 Int : ${intNom}</div>` : ''}</td>`;
      });
      gardeRowHtml += `</tr>`;

      return `
        <div class="card" style="padding:0; overflow:hidden;">
          <div class="week-table-wrap" style="border:none; border-radius:0;">
            <table class="planning-table week-5col">
              <thead>
                <tr>
                  <th class="col-poste">POSTE</th>
                  ${days.map((d, idx) => renderWeekDayHeaderCell(d, idx)).join("")}
                </tr>
              </thead>
              <tbody>
                <tr class="period-divider"><td colspan="6">MATIN</td></tr>
                ${buildCombinedPeriodRows("am")}
                <tr class="period-divider"><td colspan="6">APRÈS-MIDI</td></tr>
                ${buildCombinedPeriodRows("pm")}
                <tr class="period-divider"><td colspan="6">GARDE SENIOR (LUN–VEN)</td></tr>
                ${gardeRowHtml}
              </tbody>
            </table>
          </div>
          ${renderWeekendGardesCompactBar(monIso)}
        </div>
      `;
    }

    function renderWeekPlanningView(monIso) {
      const days = [0, 1, 2, 3, 4].map(off => addDaysIso(monIso, off));
      const postesAm = ["FORMATION / ACCUEIL", "ECHO", "GESTES (C)", "TDM SAU", "SCAN ACHARD", "TDM OLLIER DIAG", "IRM 3T", "IRM 1,5T", "CONSULTATION", "LECTURE", "1/2 journée libre", "RG", "VACANCES"];
      const postesPm = ["GESTES (C)", "TDM SAU", "SCAN ACHARD", "TDM OLLIER DIAG", "IRM", "ECHO", "ALLURA", "CONSULTATION", "LECTURE", "1/2 journée libre", "RG", "VACANCES"];
      const inChefSpace = (selectedInterneId === "all_chefs" || isChefId(selectedInterneId) || isChefPlanningMode);
      const blocking = inChefSpace ? computeBlockingDays(STATE) : { byDate: {}, list: [] };

      const isSingleInterneSelected = !isChefId(selectedInterneId) && selectedInterneId !== "all" && selectedInterneId !== "all_chefs";
      if (planningScope === "perso" || (isSingleInterneSelected && !isChefPlanningMode)) {
        const me = getInterneById(selectedInterneId === "all" ? getMyInterneId() : selectedInterneId);
        const dFullNames = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi"];
        let cardsHtml = `
          <div class="card" style="padding:14px 12px; overflow:hidden;">
            <div class="card-header" style="padding:0 2px; margin-bottom:12px;">
              <div class="card-title" style="display:flex; align-items:center; gap:8px;">
                <span style="width:10px; height:10px; border-radius:50%; background:${me.color}; display:inline-block;"></span>
                ${me.fullName}
              </div>
              <div style="display:flex; gap:6px; flex-wrap:wrap; align-items:center;">
                <button class="btn btn-sm btn-primary" onclick="openAbsenceModal('${me.id}')">+ Demander un congé</button>
                <button class="btn btn-sm" style="border-color:var(--primary); color:var(--primary); font-weight:700;" onclick="openInternePresSignupModal('${me.id}')">🔄 S'inscrire Cas / Biblio</button>
                <button class="btn btn-sm" onclick="selectInterne('all')">Tous les internes</button>
              </div>
            </div>
            <div class="perso-week-grid">
        `;
        days.forEach((dIso, offset) => {
          const dObj = STATE.schedule[dIso] || {};
          const slot = (dObj.byInterne && dObj.byInterne[me.id]) ? dObj.byInterne[me.id] : { am: "—", pm: "—", note: "" };
          const [yy, mm, dd] = dIso.split("-").map(Number);
          const gInt = getInterneGardeInfo(dIso);
          const isMeOnGarde = Boolean(gInt && gInt.interneId === me.id);
          const isActDay = (dIso === currentDateIso);
          cardsHtml += `
            <div class="perso-day-card ${isActDay ? 'active-day' : ''} ${isMeOnGarde ? 'garde-day' : ''}">
              <div class="perso-day-header">
                <div class="perso-day-title">
                  <span class="perso-day-dow">${dFullNames[offset]}</span>
                  <span class="perso-day-date">${String(dd).padStart(2, "0")}/${String(mm).padStart(2, "0")}</span>
                </div>
                ${isMeOnGarde ? `<span class="perso-garde-pill">🌙 Garde</span>` : ``}
              </div>
              <div class="perso-day-slots">
                ${dObj.holiday ? `
                  <div class="perso-slot-block" style="grid-column: 1 / -1;">
                    <span class="poste-pill poste-rg perso-vac-pill">Férié</span>
                  </div>
                ` : `
                  <div class="perso-slot-block">
                    <span class="perso-slot-label">Matin</span>
                    <span class="poste-pill ${getPosteClass(slot.am)} perso-vac-pill">${renderPosteWithChefInitials(dIso, "am", slot.am)}</span>
                  </div>
                  <div class="perso-slot-block">
                    <span class="perso-slot-label">Après-midi</span>
                    <span class="poste-pill ${getPosteClass(slot.pm)} perso-vac-pill">${renderPosteWithChefInitials(dIso, "pm", slot.pm)}</span>
                  </div>
                `}
              </div>
            </div>
          `;
        });
        const satIso = addDaysIso(monIso, 5);
        const sunIso = addDaysIso(monIso, 6);
        const gSat = getInterneGardeInfo(satIso);
        const gSun = getInterneGardeInfo(sunIso);
        const isSatMe = Boolean(gSat && gSat.interneId === me.id);
        const isSunMe = Boolean(gSun && gSun.interneId === me.id);
        let weGardeHtml = "";
        if (isSatMe || isSunMe) {
          const badges = [];
          if (isSatMe) badges.push(`<span class="perso-garde-pill">🌙 Garde Samedi ${formatDateFr(satIso)}</span>`);
          if (isSunMe) badges.push(`<span class="perso-garde-pill">🌙 Garde Dimanche ${formatDateFr(sunIso)}</span>`);
          weGardeHtml = `<div style="margin-top:10px; display:flex; gap:8px; flex-wrap:wrap;">${badges.join("")}</div>`;
        }
        cardsHtml += `</div>${weGardeHtml}</div>${renderInternePersoActionsCard(me)}`;
        return cardsHtml;
      }

      function renderPeriodRows(postesList, periodKey) {
        let rowsHtml = "";
        postesList.forEach(posteName => {
          const hasAny = days.some(dIso => {
            const dObj = STATE.schedule[dIso];
            if (!dObj || !dObj[periodKey]) return false;
            return dObj[periodKey].some(x => x.poste === posteName);
          });
          if (!hasAny && posteName === "FORMATION / ACCUEIL") return;
          if (periodKey === "am" && (posteName === "CONSULTATION" || posteName === "LECTURE") && !hasAny && !isChefPlanningMode) return;
          if (!isChefPlanningMode && !hasAny && (posteName === "RG" || posteName === "VACANCES")) return;

          const escPoste = posteName.replace(/'/g, "\\'");
          const canClickPosteTarget = isChefPlanningMode && selectedForMove && selectedForMove.periodKey === periodKey;
          const posteTdAttr = canClickPosteTarget
            ? `class="tap-target-ready" style="cursor:pointer;" title="Déplacer vers ${posteName}" onclick="onChefCellClick(event, '${selectedForMove.dIso}', '${periodKey}', '${escPoste}')"`
            : "";
          rowsHtml += `<tr><td ${posteTdAttr}>${renderPosteCellLabel(posteName, periodKey)}</td>`;
          days.forEach(dIso => {
            const dObj = STATE.schedule[dIso];
            if (!dObj) {
              rowsHtml += `<td>—</td>`;
              return;
            }
            if (dObj.holiday) {
              rowsHtml += `<td><span class="poste-pill poste-rg">Férié</span></td>`;
              return;
            }
            const matches = (dObj[periodKey] || []).filter(x => x.poste === posteName);
            const isMandatoryCell = isMandatoryVacationSlot(dIso, periodKey, posteName);
            const chefNoInterneDocs = getChefWithoutInterneDocsForPoste(dIso, periodKey, posteName);
            const isChefNoInterne = chefNoInterneDocs.length > 0;
            const cellIssue = inChefSpace ? (blocking.byDate[dIso] || []).find(iss => iss.periodKey === periodKey && iss.poste === posteName) : null;
            const canDrop = isChefPlanningMode;
            const isTapTarget = canDrop && selectedForMove && selectedForMove.dIso === dIso && selectedForMove.periodKey === periodKey;
            const tdClass = [
              canDrop ? "drop-zone-cell" : "",
              isTapTarget ? "tap-target-ready" : "",
              cellIssue ? "cell-blocking-alert" : (isChefNoInterne ? "cell-chef-without-interne" : (isMandatoryCell ? "cell-mandatory-vacation" : ""))
            ].filter(Boolean).join(" ");
            const tdAttrs = canDrop
              ? `ondragover="onCellDragOver(event, '${dIso}', '${periodKey}')" ondragleave="onCellDragLeave(event)" ondrop="onCellDrop(event, '${dIso}', '${periodKey}', '${escPoste}')" onclick="onChefCellClick(event, '${dIso}', '${periodKey}', '${escPoste}')"`
              : "";
            const mandatoryTitleAttr = isChefNoInterne
              ? `title="Chef présent (${chefNoInterneDocs.join(", ")}) sans interne prévu (${posteName})"`
              : (isMandatoryCell ? `title="Vacation obligatoire prioritaire (${posteName})"` : "");

            const issueBannerHtml = cellIssue
              ? `<div style="margin-top:2px;"><span class="poste-pill poste-rg" style="font-size:9px; background:#DC2626; color:#FFF;">À couvrir</span></div>`
              : "";

            if (matches.length === 0) {
              const emptyLabelHtml = cellIssue
                ? issueBannerHtml
                : (isChefNoInterne
                  ? `<span style="font-size:9.5px; font-weight:700; color:#92400E;" title="Chef présent : ${chefNoInterneDocs.join(', ')}">Chef : ${chefNoInterneDocs.join(", ")}</span>`
                  : '—');
              rowsHtml += `<td class="${tdClass}" ${tdAttrs} ${mandatoryTitleAttr} style="color:#CBD5E1">${emptyLabelHtml}</td>`;
            } else {
              const [yy, mm, dd] = dIso.split("-").map(Number);
              const jsDay = new Date(yy, mm - 1, dd).getDay();
              const badges = matches.map(m => {
                if (m.closed) {
                  return `<span class="poste-pill poste-closed">${m.reason === "MAINTENANCE" ? "Maint." : "Fermé"}</span>`;
                }
                const iObj = getInterneById(m.interneId);
                const isMe = ((!isChefUserProfile() && myProfileId && m.interneId === myProfileId) || (selectedInterneId !== "all" && m.interneId === selectedInterneId)) ? "highlight-me" : "";
                const isSelectedMove = isChefPlanningMode && selectedForMove && selectedForMove.interneId === m.interneId && selectedForMove.dIso === dIso && selectedForMove.periodKey === periodKey;
                const dragClass = isChefPlanningMode ? `draggable-interne ${isSelectedMove ? 'selected-for-move' : ''}` : "";
                const socleHtml = (!isChefPlanningMode && iObj.isSocle) ? `<span class="tag-sm">Socle</span>` : "";
                const djHtml = (!isChefPlanningMode && (iObj.isDJ || iObj.id === "oussama")) ? `<span class="tag-dj">DJ</span>` : "";
                let binomeHtml = "";
                if (!isChefPlanningMode) {
                  if (posteName === "LECTURE" && periodKey === "pm" && jsDay === 2 && !isNoDrapeRelectureTuesday(dIso, jsDay)) {
                    binomeHtml = `<span class="tag-binome">Relecture Pr Drapé</span>`;
                  } else if (posteName === "CONSULTATION" && periodKey === "pm" && (jsDay === 2 || jsDay === 5)) {
                    binomeHtml = `<span class="tag-binome">Consult.</span>`;
                  } else if (m.note && m.note.includes("Macil")) {
                    binomeHtml = `<span class="tag-binome">${m.binome ? 'Binôme • +Macil' : 'Solo • +Macil'}</span>`;
                  } else if (m.binome) {
                    binomeHtml = `<span class="tag-binome">Binôme</span>`;
                  }
                }
                let vacStatusHtml = "";
                if (inChefSpace && (posteName === "VACANCES" || posteName === "RG")) {
                  if (m.absStatus === "pending") {
                    vacStatusHtml = `<span class="status-pill-pending" style="font-size:8.5px; padding:1px 4px;">À valider</span>`;
                  }
                }
                const dragAttrs = isChefPlanningMode
                  ? `draggable="true" ondragstart="onInterneDragStart(event, '${dIso}', '${periodKey}', '${m.interneId}', '${escPoste}')" ondragend="onInterneDragEnd(event)" ondragover="onCellDragOver(event, '${dIso}', '${periodKey}')" ondrop="onBadgeDrop(event, '${dIso}', '${periodKey}', '${m.interneId}', '${escPoste}')"`
                  : "";
                return `<span class="interne-badge ${isMe} ${dragClass}" ${dragAttrs} onclick="onInterneBadgeClick(event, '${dIso}', '${periodKey}', '${m.interneId}', '${escPoste}')">
                  ${isChefPlanningMode ? `<span class="drag-grip">⋮⋮</span>` : ""}
                  <span style="width:6px;height:6px;border-radius:50%;background:${iObj.color};display:inline-block;"></span>
                  ${iObj.shortName}
                  ${socleHtml}
                  ${djHtml}
                  ${binomeHtml}
                  ${vacStatusHtml}
                </span>`;
              }).join(" ");
              rowsHtml += `<td class="${tdClass}" ${tdAttrs} ${mandatoryTitleAttr}>${badges}${issueBannerHtml}</td>`;
            }
          });
          rowsHtml += `</tr>`;
        });
        return rowsHtml;
      }

      let staffRowHtml = `<tr><td><span class="poste-pill poste-irm">COURS</span></td>`;
      days.forEach(dIso => {
        const pres = STATE.presentations.filter(p => p.date === dIso);
        const meets = STATE.meetings.filter(m => m.date === dIso);
        let cell = "";
        pres.forEach(p => {
          if (p.type === "cours_internes") {
            if (p.pasDeCours) return;
            const shortChef = (p.chefIntervenant || "").replace(/^(Dr|Pr)\s+/i, "");
            const cBg = isDarkMode ? "rgba(37, 99, 235, 0.25)" : "#DBEAFE";
            const cFg = isDarkMode ? "#93C5FD" : "#1D4ED8";
            const coursClickAttr = isChefPlanningMode ? `style="font-size:9.5px; margin-bottom:2px; padding:2px 4px; border-radius:4px; background:${cBg}; cursor:pointer; line-height:1.15;" onclick="openPresentationModal('${p.id}')"` : `style="font-size:9.5px; margin-bottom:2px; padding:2px 4px; border-radius:4px; background:${cBg}; line-height:1.15;"`;
            cell += `<div ${coursClickAttr}>
              <strong style="color:${cFg}">Cours :</strong> ${shortChef ? shortChef + " — " : ""}${p.coursChef || p.sujet || ""}
            </div>`;
            return;
          }
          const presBlock = inChefSpace ? (blocking.byDate[dIso] || []).find(iss => iss.category === "pres_absent" && iss.presId === p.id) : null;
          const bg = presBlock ? (isDarkMode ? "rgba(220, 38, 38, 0.25)" : "#FEE2E2") : (isDarkMode ? "rgba(124, 58, 237, 0.25)" : "#F3E8FF");
          const fg = presBlock ? (isDarkMode ? "#FCA5A5" : "#991B1B") : (isDarkMode ? "#DDD6FE" : "#6D28D9");
          const lbl = p.type === "cas_mardi" ? "Cas" : "Biblio";
          cell += `<div style="font-size:9.5px; margin-bottom:2px; padding:2px 4px; border-radius:4px; background:${bg}; cursor:pointer; line-height:1.15; ${presBlock ? 'border:1px solid #EF4444;' : ''}" title="Cliquer pour s'inscrire / échanger cette date" onclick="openPresentationModal('${p.id}')">
            <strong style="color:${fg}">${lbl} :</strong> ${p.interneName} ${presBlock ? '<span style="color:#EF4444; font-weight:800;">(Absent)</span>' : ''}
          </div>`;
        });
        meets.forEach(m => {
          const mBg = isDarkMode ? "rgba(22, 163, 74, 0.22)" : "#DCFCE7";
          const mFg = isDarkMode ? "#86EFAC" : "#15803D";
          cell += `<div style="font-size:9.5px; margin-bottom:2px; padding:2px 4px; border-radius:4px; background:${mBg}; line-height:1.15;">
            <strong style="color:${mFg}">${m.horaire} :</strong> ${m.title}
          </div>`;
        });
        staffRowHtml += `<td>${cell || '<span style="color:var(--text-muted)">—</span>'}</td>`;
      });
      staffRowHtml += `</tr>`;

      let gardeRowHtml = `<tr><td><span class="poste-pill poste-rg">GARDE SENIOR</span></td>`;
      days.forEach(dIso => {
        const g = STATE.chefsGardes ? STATE.chefsGardes[dIso] : null;
        const intNom = getInterneGardeName(dIso);
        gardeRowHtml += `<td>${g && g.noms ? `<span class="garde-name" style="font-weight:700; color:#B91C1C;" title="Dr ${g.noms.join(", ")}"><span class="garde-dr">Dr </span>${g.noms.join(", ")}</span>` : '—'}${intNom ? `<div style="font-size:11px; font-weight:600; color:#475569; margin-top:2px;">🌙 Int : ${intNom}</div>` : ''}</td>`;
      });
      gardeRowHtml += `</tr>`;

      return `
        <div class="card" style="padding:0; overflow:hidden;">
          <div class="week-table-wrap" style="border:none; border-radius:0;">
            <table class="planning-table week-5col">
              <thead>
                <tr>
                  <th class="col-poste">POSTE</th>
                  ${days.map((d, idx) => renderWeekDayHeaderCell(d, idx)).join("")}
                </tr>
              </thead>
              <tbody>
                <tr class="period-divider"><td colspan="6">MATIN</td></tr>
                ${renderPeriodRows(postesAm, "am")}
                <tr class="period-divider"><td colspan="6">COURS & RÉUNIONS (12h30)</td></tr>
                ${staffRowHtml}
                <tr class="period-divider"><td colspan="6">APRÈS-MIDI</td></tr>
                ${renderPeriodRows(postesPm, "pm")}
                <tr class="period-divider"><td colspan="6">GARDE SENIOR (LUN–VEN)</td></tr>
                ${gardeRowHtml}
              </tbody>
            </table>
          </div>
          ${renderWeekendGardesCompactBar(monIso)}
        </div>
      `;
    }

    function renderMonthPlanningView(iso) {
      if (isChefId(selectedInterneId)) {
        return renderSingleChefPersoView(getMondayOfWeek(iso), getChefById(selectedInterneId));
      }
      const ym = iso.slice(0, 7);
      const daysInMonth = Object.keys(STATE.schedule).filter(k => k.startsWith(ym)).sort();
      const targetId = (selectedInterneId === "all" || selectedInterneId === "all_chefs") ? getMyInterneId() : selectedInterneId;
      const targetInterne = getInterneById(targetId);

      let cells = "";
      daysInMonth.forEach(dIso => {
        const dObj = STATE.schedule[dIso];
        const slot = (dObj.byInterne && dObj.byInterne[targetId]) ? dObj.byInterne[targetId] : null;
        const gInt = getInterneGardeInfo(dIso);
        const isMeOnGarde = Boolean(gInt && gInt.interneId === targetId);
        const gardeCellStyle = isMeOnGarde
          ? (isDarkMode ? "background:rgba(127, 29, 29, 0.18); border-color:rgba(248, 113, 113, 0.45);" : "background:#FFFDFD; border-color:#FCA5A5;")
          : "";
        cells += `
          <div class="month-cell ${dIso === currentDateIso ? 'today' : ''}" style="${gardeCellStyle}" onclick="setCurrentDate('${dIso}'); setPlanningMode('week');">
            <div style="display:flex; justify-content:space-between; align-items:center; font-weight:800; font-size:12px;">
              <span>${formatDateFr(dIso)}</span>
              ${isMeOnGarde ? `<span class="perso-garde-pill" style="font-size:9px; padding:1px 5px;">🌙 Garde</span>` : ""}
            </div>
            ${dObj.holiday ? `<span class="poste-pill poste-rg" style="justify-content:center;">Férié</span>` : (slot ? `
              <span class="poste-pill ${getPosteClass(slot.am)}" style="font-size:11px; padding:4px 6px; justify-content:center; gap:5px;">${renderPosteWithChefInitials(dIso, "am", slot.am)}</span>
              <span class="poste-pill ${getPosteClass(slot.pm)}" style="font-size:11px; padding:4px 6px; justify-content:center; gap:5px;">${renderPosteWithChefInitials(dIso, "pm", slot.pm)}</span>
            ` : `—`)}
          </div>
        `;
      });

      return `
        <div class="card">
          <div class="card-header">
            <div class="card-title" style="display:flex; align-items:center; gap:8px;">
              <span style="width:10px; height:10px; border-radius:50%; background:${targetInterne.color}; display:inline-block;"></span>
              ${targetInterne.fullName}
            </div>
            <div style="display:flex; gap:6px; flex-wrap:wrap; align-items:center;">
              <button class="btn btn-sm btn-primary" onclick="openAbsenceModal('${targetInterne.id}')">+ Demander un congé</button>
              <button class="btn btn-sm" style="border-color:var(--primary); color:var(--primary); font-weight:700;" onclick="openInternePresSignupModal('${targetInterne.id}')">🔄 S'inscrire Cas / Biblio</button>
              <button class="btn btn-sm" onclick="selectInterne('all')">Tous les internes</button>
            </div>
          </div>
          <div class="month-grid">${cells}</div>
        </div>
        ${renderInternePersoActionsCard(targetInterne)}
      `;
    }

    function renderChefsPlanningView(monIso) {
      const days = [0, 1, 2, 3, 4].map(off => addDaysIso(monIso, off));
      const chefPostesAm = ["ECHO", "GESTES (C)", "TDM OLLIER 4 (SAU)", "TDM OLLIER 3", "TDM ACHARD 1", "IRM 3T", "IRM 1,5T", "CONSULTATION", "UCSA", "STAFF", "1/2 journée libre"];
      const chefPostesPm = ["GESTES (C)", "TDM OLLIER 4 (SAU)", "TDM OLLIER 3", "TDM ACHARD 1", "IRM", "ECHO", "ALLURA", "CONSULTATION", "UCSA", "STAFF", "1/2 journée libre"];

      const activeChef = isChefId(selectedInterneId) ? getChefById(selectedInterneId) : null;

      function renderChefRows(postesList, periodKey) {
        let rows = "";
        postesList.forEach(pName => {
          const hasAny = days.some(dIso => {
            const ch = STATE.chefsPlanning ? STATE.chefsPlanning[dIso] : null;
            return ch && ch[periodKey] && ch[periodKey].some(x => x.poste === pName);
          });
          if (!hasAny) return;
          rows += `<tr><td>${renderPosteCellLabel(pName, periodKey)}</td>`;
          days.forEach(dIso => {
            const ch = STATE.chefsPlanning ? STATE.chefsPlanning[dIso] : null;
            const matches = (ch && ch[periodKey]) ? ch[periodKey].filter(x => x.poste === pName) : [];
            if (!matches.length) {
              rows += `<td style="color:#CBD5E1">—</td>`;
            } else {
              const [yyC, mmC, ddC] = dIso.split("-").map(Number);
              const jsDayC = new Date(yyC, mmC - 1, ddC).getDay();
              const mappedIntPoste = CHEF_TO_INTERNE_POSTE_MAP[pName] || (pName === "CONSULTATION" && periodKey === "pm" && (jsDayC === 2 || jsDayC === 5) ? "CONSULTATION" : null);
              const noIntDocs = mappedIntPoste ? getChefWithoutInterneDocsForPoste(dIso, periodKey, mappedIntPoste) : [];
              const isNoIntCell = noIntDocs.length > 0;
              const badges = matches.map(m => {
                if (m.doc === "FERMÉ" || m.doc === "MAINTENANCE" || m.closed) {
                  return `<span class="poste-pill poste-closed">${m.doc === "MAINTENANCE" ? "Maint." : "Fermé"}</span>`;
                }
                const isHighlighted = activeChef && doesDocMatchChef(m.doc, activeChef);
                return `<span class="interne-badge ${isHighlighted ? 'highlight-me' : ''}" onclick="selectChefByDocString('${m.doc.replace(/'/g, "\\'")}')">
                  <strong>${m.doc}</strong>
                </span>`;
              }).join(" ");
              rows += `<td class="${isNoIntCell ? 'cell-chef-without-interne' : ''}" ${isNoIntCell ? `title="Chef présent (${noIntDocs.join(", ")}) sans interne prévu"` : ''}>${badges}</td>`;
            }
          });
          rows += `</tr>`;
        });
        return rows;
      }

      let gardeRowHtml = `<tr><td><span class="poste-pill poste-rg">GARDE</span></td>`;
      days.forEach(dIso => {
        const g = STATE.chefsGardes ? STATE.chefsGardes[dIso] : null;
        const intNom = getInterneGardeName(dIso);
        gardeRowHtml += `<td>${g && g.noms ? `<span class="garde-name" style="font-weight:700; color:#B91C1C;" title="Dr ${g.noms.join(", ")}"><span class="garde-dr">Dr </span>${g.noms.join(", ")}</span>` : '—'}${intNom ? `<div style="font-size:11px; font-weight:600; color:#475569; margin-top:2px;">🌙 Int : ${intNom}</div>` : ''}</td>`;
      });
      gardeRowHtml += `</tr>`;

      return `
        <div class="card" style="padding:0; overflow:hidden;">
          <div class="week-table-wrap" style="border:none; border-radius:0;">
            <table class="planning-table week-5col">
              <thead>
                <tr>
                  <th class="col-poste">POSTE</th>
                  ${days.map((d, idx) => renderWeekDayHeaderCell(d, idx)).join("")}
                </tr>
              </thead>
              <tbody>
                <tr class="period-divider"><td colspan="6">MATIN</td></tr>
                ${renderChefRows(chefPostesAm, "am")}
                <tr class="period-divider"><td colspan="6">APRÈS-MIDI</td></tr>
                ${renderChefRows(chefPostesPm, "pm")}
                <tr class="period-divider"><td colspan="6">GARDE SENIOR (LUN–VEN)</td></tr>
                ${gardeRowHtml}
              </tbody>
            </table>
          </div>
          ${renderWeekendGardesCompactBar(monIso)}
        </div>
      `;
    }

    function selectChefByDocString(docStr) {
      const found = (STATE.chefs || []).find(c => doesDocMatchChef(docStr, c));
      if (found) selectInterne(found.id);
    }

    function toggleStatsTable() {
      showStatsTable = !showStatsTable;
      renderAll();
    }

    function setStatsTableTab(tabName) {
      statsTableTab = (tabName === "total") ? "total" : "semaine";
      renderAll();
    }

    function renderBalanceSummaryCard() {
      const isSingleInterneSelected = !isChefId(selectedInterneId) && selectedInterneId !== "all" && selectedInterneId !== "all_chefs";
      if (!showStatsTable) {
        return `
          <div style="text-align:center; margin-top:8px;">
            <button class="btn btn-sm" onclick="toggleStatsTable()">${isSingleInterneSelected ? `📊 Afficher le décompte des postes (${getInterneById(selectedInterneId).shortName})` : '📊 Afficher le décompte des postes par interne'}</button>
          </div>
        `;
      }

      const monIso = getMondayOfWeek(currentDateIso);
      const friIso = addDaysIso(monIso, 4);
      const isWeekTab = (statsTableTab !== "total");
      const weekStatsAll = computeWeekStatsByInterne(monIso);
      const statsAll = computeStatsByInterne();
      let rows = "";

      const renderSlotChips = (slots, customClass = "") => {
        if (!slots || !slots.length) return "";
        const chips = slots.map(sl => {
          const cls = customClass || (sl.includes("Mat") ? "slot-am" : (sl.includes("PM") ? "slot-pm" : ""));
          return `<span class="decompte-slot-chip ${cls}">${sl}</span>`;
        }).join("");
        return `<div class="decompte-slots-wrap">${chips}</div>`;
      };

      const renderModalityWeekCell = (count, pillClass, slots, amCount = null, pmCount = null, isGroupEnd = false) => {
        const tdCls = isGroupEnd ? ` class="grp-end"` : "";
        if (!count) {
          return `<td${tdCls}><span class="decompte-zero">—</span></td>`;
        }
        const subBreakdown = (amCount !== null && pmCount !== null)
          ? `<div class="decompte-sub">${amCount}M · ${pmCount}PM</div>`
          : "";
        return `
          <td${tdCls}>
            <div class="decompte-cell-stack">
              <span class="decompte-mod-pill ${pillClass}">${count}</span>
              ${subBreakdown}
              ${renderSlotChips(slots)}
            </div>
          </td>
        `;
      };

      const totals = {
        vac: 0, off: 0, offAm: 0, offPm: 0,
        sau: 0, sauAm: 0, sauPm: 0,
        achard: 0, ollier: 0, irmAm: 0, irmPm: 0,
        echo: 0, gestes: 0, gestesAm: 0, gestesPm: 0,
        cs: 0, lecture: 0,
        gardes: 0, gardesWe: 0, rgDays: 0, congesDays: 0,
        cas: 0, biblio: 0, cours: 0, countInternes: 0
      };

      STATE.internes.forEach(i => {
        if (isSingleInterneSelected && !isChefPlanningMode && i.id !== selectedInterneId) return;
        totals.countInternes++;
        const s = statsAll[i.id];
        const w = weekStatsAll[i.id] || {
          weekVac: 0, weekOff: 0, weekOffAm: 0, weekOffPm: 0, weekOffSlots: [],
          weekSau: 0, weekSauAm: 0, weekSauPm: 0, weekSauSlots: [],
          weekAchard: 0, weekAchardSlots: [],
          weekOllier: 0, weekOllierSlots: [],
          weekIrmAm: 0, weekIrmAmSlots: [],
          weekIrmPm: 0, weekIrmPmSlots: [],
          weekEcho: 0, weekEchoSlots: [],
          weekGestes: 0, weekGestesAm: 0, weekGestesPm: 0, weekGestesSlots: [],
          weekCs: 0, weekCsSlots: [],
          weekLecture: 0, weekLectureSlots: [],
          weekGardes: 0, weekGardesWeekend: 0, weekGardesDays: [],
          weekCasMardi: 0, weekBiblioVendredi: 0, weekCoursInternes: 0,
          sauTarget: (i.isSocle || i.id === "noe") ? 3 : 2,
          weekCongesHalf: 0, weekRgHalf: 0
        };
        const isDJ = Boolean(i.isDJ || i.id === "oussama");
        const nameCell = `
          <td class="col-interne-sticky" style="font-weight:800;">
            <div style="display:flex; align-items:center; gap:6px; white-space:nowrap;">
              <span style="width:8px;height:8px;border-radius:50%;background:${i.color};display:inline-block;flex-shrink:0;"></span>
              <span style="color:var(--text); font-size:12.5px;">${i.shortName}</span>
              ${i.isSocle ? `<span class="tag-sm">Socle</span>` : ""}
              ${isDJ ? `<span class="tag-dj">DJ</span>` : ""}
            </div>
          </td>
        `;

        if (isWeekTab) {
          const absHalf = (w.weekCongesHalf || 0) + (w.weekRgHalf || 0);
          const offClass = w.weekOff > 2 ? "off-danger" : ((w.weekOff < 2 && absHalf < 6) ? "off-warn" : "off-ok");
          const sauTarget = w.sauTarget || ((i.isSocle || i.id === "noe") ? 3 : 2);
          const sauClass = w.weekSau > sauTarget ? "off-warn" : (w.weekSau === sauTarget ? "off-ok" : "vac-count");
          const irmPmClass = (w.weekIrmPm || 0) > 1 ? "off-warn" : "off-ok";

          totals.vac += (w.weekVac || 0);
          totals.off += (w.weekOff || 0);
          totals.offAm += (w.weekOffAm || 0);
          totals.offPm += (w.weekOffPm || 0);
          totals.sau += (w.weekSau || 0);
          totals.sauAm += (w.weekSauAm || 0);
          totals.sauPm += (w.weekSauPm || 0);
          totals.achard += (w.weekAchard || 0);
          totals.ollier += (w.weekOllier || 0);
          totals.irmAm += (w.weekIrmAm || 0);
          totals.irmPm += (w.weekIrmPm || 0);
          totals.echo += (w.weekEcho || 0);
          totals.gestes += (w.weekGestes || 0);
          totals.gestesAm += (w.weekGestesAm || 0);
          totals.gestesPm += (w.weekGestesPm || 0);
          totals.cs += (w.weekCs || 0);
          totals.lecture += (w.weekLecture || 0);
          totals.gardes += (w.weekGardes || 0);
          totals.rgDays += (w.weekRgHalf || 0) / 2;
          totals.congesDays += (w.weekCongesHalf || 0) / 2;
          totals.cas += (w.weekCasMardi || 0);
          totals.biblio += (w.weekBiblioVendredi || 0);
          totals.cours += (w.weekCoursInternes || 0);

          const irmPmCellHtml = (w.weekIrmPm || 0) > 0
            ? `<td class="grp-end">
                 <div class="decompte-cell-stack">
                   <span class="offvac-pill ${irmPmClass}">${w.weekIrmPm}/1 IRM PM</span>
                   ${renderSlotChips(w.weekIrmPmSlots)}
                 </div>
               </td>`
            : `<td class="grp-end"><span class="decompte-quota-zero" title="Quota max 1 IRM PM / semaine">0/1</span></td>`;

          const gardesCellHtml = (w.weekGardes || 0) > 0
            ? `<td>
                 <div class="decompte-cell-stack">
                   <span class="decompte-mod-pill poste-rg">${w.weekGardes}</span>
                   ${renderSlotChips(w.weekGardesDays, "slot-garde")}
                 </div>
               </td>`
            : `<td><span class="decompte-zero">—</span></td>`;

          const absBadges = [];
          if (w.weekRgHalf) absBadges.push(`<span class="decompte-mod-pill poste-rg">${w.weekRgHalf / 2}j RG</span>`);
          if (w.weekCongesHalf) absBadges.push(`<span class="decompte-mod-pill poste-vac">${w.weekCongesHalf / 2}j Congé</span>`);
          const absCellHtml = absBadges.length
            ? `<td><div class="decompte-cell-stack">${absBadges.join("")}</div></td>`
            : `<td><span class="decompte-zero">—</span></td>`;

          const staffBadges = [];
          if (w.weekCasMardi) staffBadges.push(`<span class="decompte-slot-chip poste-irm">Cas Mar.</span>`);
          if (w.weekBiblioVendredi) staffBadges.push(`<span class="decompte-slot-chip poste-tdm">Biblio Ven.</span>`);
          if (w.weekCoursInternes) staffBadges.push(`<span class="decompte-slot-chip poste-cs">Cours (${w.weekCoursInternes})</span>`);
          const staffCellHtml = staffBadges.length
            ? `<td><div class="decompte-cell-stack">${staffBadges.join("")}</div></td>`
            : `<td><span class="decompte-zero">—</span></td>`;

          rows += `
            <tr>
              ${nameCell}
              <td>
                <div class="decompte-cell-stack">
                  <span class="offvac-pill vac-count">${w.weekVac} vac.</span>
                </div>
              </td>
              <td class="grp-end">
                <div class="decompte-cell-stack">
                  <span class="offvac-pill ${offClass}">${w.weekOff}/2 Off</span>
                  ${w.weekOff ? `<div class="decompte-sub">${w.weekOffAm || 0}M · ${w.weekOffPm || 0}PM</div>` : ""}
                  ${renderSlotChips(w.weekOffSlots)}
                </div>
              </td>
              <td>
                <div class="decompte-cell-stack">
                  <span class="offvac-pill ${sauClass}">${w.weekSau}/${sauTarget} SAU</span>
                  ${w.weekSau ? `<div class="decompte-sub">${w.weekSauAm || 0}M · ${w.weekSauPm || 0}PM</div>` : ""}
                  ${renderSlotChips(w.weekSauSlots)}
                </div>
              </td>
              ${renderModalityWeekCell(w.weekAchard || 0, "poste-achard", w.weekAchardSlots)}
              ${renderModalityWeekCell(w.weekOllier || 0, "poste-tdm-ollier", w.weekOllierSlots, null, null, true)}
              ${renderModalityWeekCell(w.weekIrmAm || 0, "poste-irm", w.weekIrmAmSlots)}
              ${irmPmCellHtml}
              ${renderModalityWeekCell(w.weekEcho || 0, "poste-echo", w.weekEchoSlots)}
              ${renderModalityWeekCell(w.weekGestes || 0, "poste-gestes", w.weekGestesSlots, w.weekGestesAm || 0, w.weekGestesPm || 0)}
              ${renderModalityWeekCell(w.weekCs || 0, "poste-cs", w.weekCsSlots)}
              ${renderModalityWeekCell(w.weekLecture || 0, "poste-lecture", w.weekLectureSlots, null, null, true)}
              ${gardesCellHtml}
              ${absCellHtml}
              ${staffCellHtml}
            </tr>
          `;
        } else {
          const rgDaysSem = Math.round((s.rgHalfDays || 0) / 2);
          const vacDaysSem = Math.round((s.vacHalfDays || 0) / 2);

          totals.vac += (s.activeHalfDays || 0);
          totals.off += (s.freeHalfDays || 0);
          totals.offAm += (s.freeAmHalfDays || 0);
          totals.offPm += (s.freePmHalfDays || 0);
          totals.sau += (s.byModality.TDM_SAU || 0);
          totals.sauAm += (s.byModality.TDM_SAU_AM || 0);
          totals.sauPm += (s.byModality.TDM_SAU_PM || 0);
          totals.achard += (s.byModality.SCAN_ACHARD || 0);
          totals.ollier += (s.byModality.TDM_OLLIER || 0);
          totals.irmAm += (s.byModality.IRM_AM || 0);
          totals.irmPm += (s.byModality.IRM_PM || 0);
          totals.echo += (s.byModality.ECHO || 0);
          totals.gestes += (s.byModality.RI_GESTES || 0);
          totals.gestesAm += (s.byModality.RI_GESTES_AM || 0);
          totals.gestesPm += (s.byModality.RI_GESTES_PM || 0);
          totals.cs += (s.byModality.CONSULTATION || 0);
          totals.lecture += (s.byModality.LECTURE || 0);
          totals.gardes += (s.gardesCount || 0);
          totals.gardesWe += (s.gardesWeekendCount || 0);
          totals.rgDays += rgDaysSem;
          totals.congesDays += vacDaysSem;
          totals.cas += (s.casMardi || 0);
          totals.biblio += (s.biblioVendredi || 0);
          totals.cours += (s.coursInternes || 0);

          rows += `
            <tr>
              ${nameCell}
              <td><span class="offvac-pill vac-count">${s.activeHalfDays} vac.</span></td>
              <td class="grp-end">
                <div class="decompte-cell-stack">
                  <span class="decompte-mod-pill poste-off">${s.freeHalfDays}</span>
                  <div class="decompte-sub">${s.freeAmHalfDays || 0}M · ${s.freePmHalfDays || 0}PM</div>
                </div>
              </td>
              <td>
                <div class="decompte-cell-stack">
                  <span class="decompte-mod-pill poste-tdm-sau">${s.byModality.TDM_SAU || 0}</span>
                  <div class="decompte-sub">${s.byModality.TDM_SAU_AM || 0}M · ${s.byModality.TDM_SAU_PM || 0}PM</div>
                </div>
              </td>
              <td><span class="decompte-mod-pill poste-achard">${s.byModality.SCAN_ACHARD || 0}</span></td>
              <td class="grp-end"><span class="decompte-mod-pill poste-tdm-ollier">${s.byModality.TDM_OLLIER || 0}</span></td>
              <td><span class="decompte-mod-pill poste-irm">${s.byModality.IRM_AM || 0}</span></td>
              <td class="grp-end"><span class="decompte-mod-pill poste-irm">${s.byModality.IRM_PM || 0}</span></td>
              <td><span class="decompte-mod-pill poste-echo">${s.byModality.ECHO || 0}</span></td>
              <td>
                <div class="decompte-cell-stack">
                  <span class="decompte-mod-pill poste-gestes">${s.byModality.RI_GESTES || 0}</span>
                  <div class="decompte-sub">${s.byModality.RI_GESTES_AM || 0}M · ${s.byModality.RI_GESTES_PM || 0}PM</div>
                </div>
              </td>
              <td>
                <div class="decompte-cell-stack">
                  <span class="decompte-mod-pill poste-cs">${s.byModality.CONSULTATION || 0}</span>
                  <div class="decompte-sub">${s.byModality.CONSULTATION_TUE || 0}Mar · ${s.byModality.CONSULTATION_FRI || 0}Ven</div>
                </div>
              </td>
              <td class="grp-end"><span class="decompte-mod-pill poste-lecture">${s.byModality.LECTURE || 0}</span></td>
              <td>
                <div class="decompte-cell-stack">
                  <span class="decompte-mod-pill poste-rg">${s.gardesCount || 0}</span>
                  ${s.gardesWeekendCount ? `<div class="decompte-sub">${s.gardesWeekendCount} WE/Fér.</div>` : ""}
                </div>
              </td>
              <td>
                <div class="decompte-cell-stack">
                  <span class="decompte-sub" style="color:${isDarkMode ? '#FCA5A5' : '#B91C1C'};">${rgDaysSem}j RG</span>
                  <span class="decompte-sub" style="color:${isDarkMode ? '#86EFAC' : '#15803D'};">${vacDaysSem}j Congés</span>
                </div>
              </td>
              <td>
                <div class="decompte-cell-stack">
                  <span style="font-weight:800; color:var(--text);">${s.casMardi} Cas · ${s.biblioVendredi} Biblio</span>
                  ${s.coursInternes ? `<div class="decompte-sub">${s.coursInternes} Cours</div>` : ""}
                </div>
              </td>
            </tr>
          `;
        }
      });

      const tableHeadersHtml = `
        <tr class="decompte-group-row">
          <th rowspan="2" class="col-interne-sticky">Interne</th>
          <th colspan="2" class="grp-synthese grp-end">${isWeekTab ? "Synthèse Semaine" : "Synthèse Semestre"}</th>
          <th colspan="3" class="grp-tdm grp-end">Scanners (TDM)</th>
          <th colspan="2" class="grp-irm grp-end">IRM (3T / 1,5T)</th>
          <th colspan="4" class="grp-clinique grp-end">Écho, Poste C & Clinique</th>
          <th colspan="3" class="grp-gardes">Gardes, Absences & Staff</th>
        </tr>
        <tr class="decompte-col-row">
          <th>${isWeekTab ? "Vacations" : "Total Vac."}</th>
          <th class="grp-end">${isWeekTab ? "Demi-Offs" : "Total Offs"}</th>
          <th>TDM SAU</th>
          <th>Scan Achard</th>
          <th class="grp-end">Scan Ollier</th>
          <th>IRM Matin</th>
          <th class="grp-end">IRM PM</th>
          <th>Écho</th>
          <th>Poste C (Gestes)</th>
          <th>Consult. (CS)</th>
          <th class="grp-end">Lecture</th>
          <th>Gardes</th>
          <th>RG / Congés</th>
          <th>Cas / Biblio</th>
        </tr>
      `;

      const tableFooterHtml = totals.countInternes > 1
        ? `
          <tfoot>
            <tr class="decompte-total-row">
              <td class="col-interne-sticky">Total Équipe (${totals.countInternes})</td>
              <td>${totals.vac} vac.</td>
              <td class="grp-end">${totals.off} Off <span class="decompte-sub">(${totals.offAm}M/${totals.offPm}PM)</span></td>
              <td>${totals.sau} <span class="decompte-sub">(${totals.sauAm}M/${totals.sauPm}PM)</span></td>
              <td>${totals.achard}</td>
              <td class="grp-end">${totals.ollier}</td>
              <td>${totals.irmAm}</td>
              <td class="grp-end">${totals.irmPm}</td>
              <td>${totals.echo}</td>
              <td>${totals.gestes} <span class="decompte-sub">(${totals.gestesAm}M/${totals.gestesPm}PM)</span></td>
              <td>${totals.cs}</td>
              <td class="grp-end">${totals.lecture}</td>
              <td>${totals.gardes}${totals.gardesWe ? ` <span class="decompte-sub">(${totals.gardesWe} WE)</span>` : ""}</td>
              <td>${totals.rgDays || totals.congesDays ? `${totals.rgDays}j RG · ${totals.congesDays}j Cong.` : "—"}</td>
              <td>${totals.cas + totals.biblio + totals.cours ? `${totals.cas} Cas · ${totals.biblio} Bib.` : "—"}</td>
            </tr>
          </tfoot>
        `
        : "";

      const quotasStripHtml = isWeekTab
        ? `
          <div class="decompte-quotas-strip">
            <strong>Repères hebdomadaires :</strong>
            <span class="decompte-rule-chip">🟢 2 Demi-Offs / sem. (1 Matin + 1 PM)</span>
            <span class="decompte-rule-chip">🟡 TDM SAU : 2 / sem. (3 pour Noé Socle)</span>
            <span class="decompte-rule-chip">🟣 IRM PM : max 1 / sem.</span>
            <span class="decompte-rule-chip">🔴 Poste C (Gestes) : équilibré Matin / PM</span>
            <span class="decompte-rule-chip">⚖️ Matin ≠ Après-midi</span>
          </div>
        `
        : "";

      return `
        <div class="card decompte-card">
          <div class="card-header" style="display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap; margin-bottom:10px;">
            <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
              <div class="card-title" style="font-size:15px;">
                ${isWeekTab
                  ? `📊 Décompte détaillé de la semaine (${formatShortDayHeader(monIso)} – ${formatShortDayHeader(friIso)})`
                  : `📊 Décompte cumulé du semestre — Vacations, Scanners, IRM, Poste C, Offs & Gardes`}
              </div>
              <div class="segmented">
                <button class="seg-btn ${isWeekTab ? 'active' : ''}" onclick="setStatsTableTab('semaine')">Semaine</button>
                <button class="seg-btn ${!isWeekTab ? 'active' : ''}" onclick="setStatsTableTab('total')">Total (Semestre)</button>
              </div>
            </div>
            <button class="btn btn-sm" onclick="toggleStatsTable()">Masquer</button>
          </div>
          ${quotasStripHtml}
          <div class="week-table-wrap">
            <table class="decompte-table">
              <thead>${tableHeadersHtml}</thead>
              <tbody>${rows}</tbody>
              ${tableFooterHtml}
            </table>
          </div>
        </div>
      `;
    }

    /* =========================================================================
     * ONGLET 2 : CONGÉS (ORGANISÉ PAR INTERNE, SANS REPOS DE GARDE)
     * ========================================================================= */
    /* Jours ouvrés avec ≥ 2 internes absents (congés, formations, repos de garde, autres — hors refusés). */
    function getAbsentsByDate() {
      const deleted = new Set(STATE.deletedAbsenceIds || []);
      const map = {};
      (STATE.absences || []).forEach(a => {
        if (!a || !a.date || !a.interneId || a.status === "rejected" || deleted.has(a.id)) return;
        const [yy, mm, dd] = a.date.split("-").map(Number);
        const dow = new Date(yy, mm - 1, dd).getDay();
        if (dow === 0 || dow === 6) return;
        if (!map[a.date]) map[a.date] = {};
        if (!map[a.date][a.interneId]) map[a.date][a.interneId] = a;
      });
      const out = {};
      Object.keys(map).forEach(d => { out[d] = Object.values(map[d]); });
      return out;
    }

    function absTypeShort(t) {
      const s = String(t || "").toLowerCase();
      if (s.includes("garde") || s === "rg") return "RG";
      if (s.startsWith("ca")) return "CA";
      if (s === "cf" || s.includes("formation")) return "CF";
      return "Abs.";
    }

    function renderCrowdedDaysCard() {
      const byDate = getAbsentsByDate();
      const now = new Date();
      const todayIso = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
      const days = Object.keys(byDate).filter(d => byDate[d].length >= 2).sort();
      const upcoming = days.filter(d => d >= todayIso);
      const pastCount = days.length - upcoming.length;
      const rows = upcoming.map(d => {
        const list = byDate[d];
        const names = list.map(a => `${getInterneById(a.interneId).shortName} <span style="opacity:.7">(${absTypeShort(a.type)}${a.status === "approved" ? "" : " ⏳"})</span>`).join(", ");
        const lvl = list.length >= 3 ? "crit" : "warn";
        return `<div class="crowd-row crowd-${lvl}" onclick="setCurrentDate('${d}')" title="Ouvrir ce jour dans le planning">
            <span class="crowd-date">${formatDateFr(d, true)}</span>
            <span class="crowd-badge">${list.length} abs.</span>
            <span class="crowd-names">${names}</span>
          </div>`;
      }).join("");
      return `
        <div class="card" style="margin-bottom:12px; border-left:4px solid #DC2626;">
          <div class="card-header" style="margin-bottom:${upcoming.length ? '10px' : '0'};">
            <div>
              <div class="card-title">⚠️ Jours avec 2 internes ou plus absents</div>
              <div style="font-size:12px; color:var(--text-muted);">${upcoming.length} jour${upcoming.length > 1 ? 's' : ''} à venir${pastCount ? ` • ${pastCount} passé${pastCount > 1 ? 's' : ''}` : ''} • congés, formations, repos de garde (hors week-ends et refusés)</div>
            </div>
          </div>
          ${upcoming.length ? `<div class="crowd-list">${rows}</div>` : `<div style="font-size:12.5px; color:var(--text-muted); padding:4px 0;">Aucun jour à venir avec 2 internes absents ou plus.</div>`}
        </div>`;
    }

    function renderVacancesTab() {
      const absences = (STATE.absences || []).slice().sort((a, b) => a.date.localeCompare(b.date));
      const inChefSpace = (selectedInterneId === "all_chefs" || isChefId(selectedInterneId) || isChefPlanningMode);

      const isRgType = (a) => {
        const t = String((a && a.type) || "").toLowerCase();
        return t.includes("garde") || t === "rg";
      };

      const allConges = absences.filter(a => a && !isRgType(a));
      const countByDate = {};
      allConges.forEach(a => {
        if (a.status === "rejected") return;
        countByDate[a.date] = (countByDate[a.date] || 0) + 1;
      });

      const internesToShow = (selectedInterneId === "all" || inChefSpace)
        ? STATE.internes
        : STATE.internes.filter(i => i.id === selectedInterneId);

      const totalVisibleConges = allConges.filter(a =>
        a.status !== "rejected" &&
        ((selectedInterneId === "all" || inChefSpace) || a.interneId === selectedInterneId)
      ).length;

      const colSpanCount = inChefSpace ? 6 : 4;
      const absentsByDate = getAbsentsByDate();

      const interneCardsHtml = internesToShow.map(iObj => {
        const iConges = allConges.filter(a => a.interneId === iObj.id);
        const activeDays = iConges.filter(a => a.status !== "rejected").length;
        const pendingDays = iConges.filter(a => (a.status || "pending") === "pending").length;
        const approvedDays = iConges.filter(a => a.status === "approved").length;

        const groups = groupAbsenceRequests(iConges);
        const periodsSummary = groups
          .filter(g => g.status !== "rejected")
          .map(g => {
            const pLbl = g.startDate === g.endDate
              ? formatDateFr(g.startDate)
              : `${formatDateFr(g.startDate)} → ${formatDateFr(g.endDate)} (${g.dates.length} j.)`;
            return `<span class="poste-pill poste-vac" style="font-size:11px;">${g.type} : ${pLbl}</span>`;
          })
          .join(" ");

        let rowsHtml = "";
        if (iConges.length === 0) {
          rowsHtml = `<tr><td colspan="${colSpanCount}" style="text-align:center; padding:14px; color:var(--text-muted);">Aucun congé demandé pour ${iObj.shortName}.</td></tr>`;
        } else {
          iConges.forEach(a => {
            const simCount = countByDate[a.date] || 1;
            const isOverLimit = simCount > 2;
            const st = a.status || "pending";
            const statusHtml = st === "approved"
              ? `<span class="status-pill-approved">✓ Validé</span>`
              : (st === "rejected"
                ? `<span class="status-pill-rejected">✕ Refusé</span>`
                : `<span class="status-pill-pending">À valider</span>`);

            rowsHtml += `
              <tr style="${st === 'rejected' ? 'opacity:0.55; text-decoration:line-through;' : ((absentsByDate[a.date] || []).length >= 2 ? 'background:#FFEDD5;' : '')}">
                <td style="font-weight:700; white-space:nowrap;">${formatDateFr(a.date, true)}${(absentsByDate[a.date] || []).length >= 2 && st !== 'rejected' ? ` <span title="${(absentsByDate[a.date] || []).map(x => getInterneById(x.interneId).shortName).join(', ')}" style="color:#DC2626; font-size:11px;">⚠️ ${(absentsByDate[a.date] || []).length} absents</span>` : ''}</td>
                <td><span class="poste-pill poste-vac">${a.type}</span></td>
                <td style="color:var(--text-muted);">${a.comment || "—"}</td>
                <td>
                  ${isOverLimit
                    ? `<span class="poste-pill poste-rg">${simCount} absents (max 2)</span>`
                    : `<span class="poste-pill poste-vac">Quota OK (${simCount}/2)</span>`}
                </td>
                ${inChefSpace ? `<td>${statusHtml}</td>` : ""}
                ${inChefSpace ? `<td style="width:1%; white-space:nowrap;">
                  <div style="display:flex; gap:4px; flex-wrap:wrap;">
                    ${st !== "approved" ? `<button class="btn-approve" onclick="setSingleAbsenceStatus('${a.id}', 'approved')">✓ Valider</button>` : ""}
                    ${st !== "rejected" ? `<button class="btn-reject" onclick="setSingleAbsenceStatus('${a.id}', 'rejected')">✕ Refuser</button>` : ""}
                    <button class="btn btn-sm" onclick="deleteAbsence('${a.id}')" style="color:#64748B;">Suppr.</button>
                  </div>
                </td>` : ""}
              </tr>
            `;
          });
        }

        const roleBadge = iObj.isDJ
          ? `<span class="tag-dj">DJ</span>`
          : (iObj.isSocle ? `<span class="tag-sm">Socle</span>` : "");

        return `
          <div class="card" style="margin-bottom:12px;">
            <div class="card-header" style="margin-bottom:${iConges.length > 0 ? '10px' : '6px'};">
              <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
                <div class="avatar-sm" style="background:${iObj.color};">${iObj.initials}</div>
                <div>
                  <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
                    <span class="card-title" style="font-size:14.5px;">${iObj.fullName}</span>
                    ${roleBadge}
                    <span class="offvac-pill conges-count">${activeDays} j. demandé${activeDays > 1 ? 's' : ''}</span>
                    ${approvedDays > 0 ? `<span class="status-pill-approved">${approvedDays} validé${approvedDays > 1 ? 's' : ''}</span>` : ""}
                    ${pendingDays > 0 ? `<span class="status-pill-pending">${pendingDays} en attente</span>` : ""}
                  </div>
                  ${periodsSummary ? `<div style="margin-top:4px; display:flex; gap:4px; flex-wrap:wrap;">${periodsSummary}</div>` : `<div style="font-size:11.5px; color:var(--text-muted);">${iObj.role}</div>`}
                </div>
              </div>
              <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap;">
                ${inChefSpace && groups.some(g => g.status === "pending")
                  ? groups.filter(g => g.status === "pending").map(g =>
                      `<button class="btn-approve" onclick="approveAbsenceGroup('${g.groupId}')">✓ Valider ${g.dates.length}j</button>`
                    ).join("")
                  : ""}
                ${(isChefUserProfile() || iObj.id === getMyInterneId())
                  ? `<button class="btn btn-sm btn-primary" onclick="openAbsenceModal('${iObj.id}')">+ Demander un congé</button>`
                  : ""}
              </div>
            </div>

            <div class="week-table-wrap">
              <table class="planning-table">
                <thead>
                  <tr>
                    <th style="width:150px;">Date</th>
                    <th style="width:120px;">Type</th>
                    <th>Note</th>
                    <th style="width:150px;">Quota</th>
                    ${inChefSpace ? `<th style="width:110px;">Statut</th>` : ""}
                    ${inChefSpace ? `<th style="width:140px;">Action</th>` : ""}
                  </tr>
                </thead>
                <tbody>${rowsHtml}</tbody>
              </table>
            </div>
          </div>
        `;
      }).join("");

      return `
        <div class="card" style="margin-bottom:12px;">
          <div class="card-header" style="margin-bottom:0;">
            <div>
              <div class="card-title">Congés des Internes — Organisé par interne</div>
              <div style="font-size:12px; color:var(--text-muted);">Max 2 internes en congés simultanément • ${totalVisibleConges} jour${totalVisibleConges > 1 ? 's' : ''} de congés demandé${totalVisibleConges > 1 ? 's' : ''} (hors repos de garde)</div>
            </div>
            <div style="display:flex; gap:6px; flex-wrap:wrap; align-items:center;">
              <button class="btn btn-sm btn-primary" onclick="openAbsenceModal()">+ Demander un congé</button>
            </div>
          </div>
        </div>
        ${renderCrowdedDaysCard()}
        ${interneCardsHtml}
      `;
    }

    function previewAbsenceRuleWarning() {
      const warnEl = document.getElementById("absRuleWarning");
      if (!warnEl) return;
      const iid = document.getElementById("absInterneSelect") ? document.getElementById("absInterneSelect").value : getMyInterneId();
      const type = document.getElementById("absTypeSelect") ? document.getElementById("absTypeSelect").value : "CA 1";
      const startIso = document.getElementById("absStartDate") ? document.getElementById("absStartDate").value : "";
      const endIso = (document.getElementById("absEndDate") && document.getElementById("absEndDate").value) || startIso;
      if (!startIso || endIso < startIso) {
        warnEl.style.display = "none";
        return;
      }

      const warnings = [];
      let cur = startIso;
      let weekdays = 0;
      const tueFriDates = [];
      const lockedWeeksSeen = new Set();
      while (cur <= endIso) {
        const [yy, mm, dd] = cur.split("-").map(Number);
        const jsDay = new Date(yy, mm - 1, dd).getDay();
        if (jsDay >= 1 && jsDay <= 5) {
          weekdays++;
          const monIso = getMondayOfWeek(cur);
          if (isWeekLocked(monIso) && !lockedWeeksSeen.has(monIso)) {
            lockedWeeksSeen.add(monIso);
            warnings.push(`📌 <strong>Semaine du ${formatDateFr(monIso)} déjà validée par le Chef</strong> : la demande sera enregistrée en attente sans modifier le planning validé.`);
          }
          if (jsDay === 2 || jsDay === 5) tueFriDates.push(formatDateFr(cur));
          const otherAbs = (STATE.absences || []).filter(a => a.date === cur && a.interneId !== iid && a.status !== "rejected" && !String(a.type || "").toLowerCase().includes("garde"));
          if (otherAbs.length >= 2) {
            warnings.push(`🚨 <strong>${formatDateFr(cur)}</strong> : déjà ${otherAbs.length} internes en congés (${otherAbs.map(x => getInterneById(x.interneId).shortName).join(", ")}) — dépasse la limite de 2.`);
          }
          const baseSched = INITIAL_DATA.baseSchedule || INITIAL_DATA.schedule;
          const dOrig = (STATE.schedule && STATE.schedule[cur]) || baseSched[cur];
          if (dOrig && dOrig.byInterne && dOrig.byInterne[iid]) {
            const sl = dOrig.byInterne[iid];
            if (sl.am === "TDM SAU" || sl.pm === "TDM SAU") {
              warnings.push(`⚠️ <strong>${formatDateFr(cur)}</strong> : vous êtes prévu(e) sur <strong>TDM SAU</strong> (Urgences).`);
            }
          }
        }
        cur = addDaysIso(cur, 1);
      }
      if (weekdays > 0 && weekdays <= 2 && tueFriDates.length > 0 && type !== "Repos de garde") {
        warnings.push(`⚠️ Congé isolé un Mardi/Vendredi (${tueFriDates.join(", ")}).`);
      }

      if (warnings.length > 0) {
        warnEl.style.display = "block";
        warnEl.innerHTML = warnings.join("<br>");
      } else {
        warnEl.style.display = "none";
      }
    }

    function openAbsenceModal(defaultInterneId) {
      const sel = document.getElementById("absInterneSelect");
      const target = defaultInterneId || getMyInterneId();
      sel.innerHTML = STATE.internes.map(i => `<option value="${i.id}" ${i.id === target ? 'selected' : ''}>${i.fullName}</option>`).join("");
      document.getElementById("absStartDate").value = currentDateIso;
      document.getElementById("absEndDate").value = currentDateIso;
      document.getElementById("absComment").value = "";
      previewAbsenceRuleWarning();
      document.getElementById("modalAbsence").classList.add("open");
    }

    function saveAbsenceForm() {
      const iid = document.getElementById("absInterneSelect").value;
      const iObj = getInterneById(iid);
      const type = document.getElementById("absTypeSelect").value;
      const startIso = document.getElementById("absStartDate").value;
      const endIso = document.getElementById("absEndDate").value || startIso;
      const comment = document.getElementById("absComment").value.trim();

      if (!startIso || endIso < startIso) {
        alert("Vérifiez les dates.");
        return;
      }

      const nowIso = new Date().toISOString();
      let cur = startIso;
      const addedDates = [];
      let lockedDatesCount = 0;
      while (cur <= endIso) {
        const id = `abs-${iid}-${cur}`;
        const curWeekLocked = isWeekLocked(getMondayOfWeek(cur));
        if (curWeekLocked) lockedDatesCount++;
        const dayStatus = (isChefPlanningMode && !curWeekLocked) ? "approved" : "pending";
        STATE.absences = (STATE.absences || []).filter(x => x.id !== id);
        if (Array.isArray(STATE.deletedAbsenceIds)) {
          STATE.deletedAbsenceIds = STATE.deletedAbsenceIds.filter(x => x !== id);
        }
        const absEntry = {
          id,
          date: cur,
          interneId: iid,
          interneName: iObj.fullName,
          type,
          status: dayStatus,
          comment,
          createdAt: nowIso
        };
        if (dayStatus === "approved") {
          absEntry.validatedBy = "Chef";
          absEntry.validatedAt = nowIso;
        }
        STATE.absences.push(absEntry);
        addedDates.push(cur);
        cur = addDaysIso(cur, 1);
      }

      saveStateLocal();
      closeModal("modalAbsence");
      renderAll();
      if (lockedDatesCount > 0) {
        showToast(`Demande de congé enregistrée (${addedDates.length} j.) — planning de la semaine validée inchangé`);
      } else {
        showToast(`Demande de congé enregistrée (${addedDates.length} j.)`);
      }
      pushStateToCloud({ syncAbsenceSheet: true, addedDates, interneName: iObj.fullName, absType: type });
    }

    function deleteAbsence(absId) {
      if (!isChefPlanningMode) {
        requireChefUnlockThen(() => deleteAbsence(absId));
        return;
      }
      const target = (STATE.absences || []).find(x => x.id === absId);
      STATE.absences = (STATE.absences || []).filter(x => x.id !== absId);
      if (!Array.isArray(STATE.deletedAbsenceIds)) STATE.deletedAbsenceIds = [];
      if (absId && !STATE.deletedAbsenceIds.includes(absId)) {
        STATE.deletedAbsenceIds.push(absId);
      }
      saveStateLocal();
      renderAll();
      showToast("Congé supprimé");
      pushStateToCloud({
        syncAbsenceSheet: true,
        deletedAbsence: target,
        removedDates: target ? [target.date] : [],
        interneName: target ? target.interneName : ""
      });
    }

    /* =========================================================================
     * ONGLET 3 : 3 PAGES SÉPARÉES (CAS DES INTERNES / BIBLIO / COURS DES INTERNES)
     * ========================================================================= */
    function getPresTypeMeta(p) {
      if (p.type === "cas_mardi") {
        return { modalLabel: "Cas des internes", typeLabel: "Cas des internes" };
      }
      if (p.type === "cours_internes") {
        return { modalLabel: "Cours des internes (Chef)", typeLabel: "Cours des internes" };
      }
      return { modalLabel: "Biblio", typeLabel: "Biblio" };
    }

    function renderPresentationsTab() {
      if (presFilter !== "cas_mardi" && presFilter !== "biblio_vendredi" && presFilter !== "cours_internes") {
        presFilter = "cas_mardi";
      }
      const list = (STATE.presentations || [])
        .filter(p => p.type === presFilter)
        .slice()
        .sort((a, b) => a.date.localeCompare(b.date));

      const pageTabsHtml = `
        <div class="main-tabs" style="grid-template-columns:repeat(3, 1fr); margin-bottom:10px;">
          <button class="tab-btn ${presFilter === 'cas_mardi' ? 'active' : ''}" onclick="setPresFilter('cas_mardi')">Cas des internes</button>
          <button class="tab-btn ${presFilter === 'biblio_vendredi' ? 'active' : ''}" onclick="setPresFilter('biblio_vendredi')">Biblio</button>
          <button class="tab-btn ${presFilter === 'cours_internes' ? 'active' : ''}" onclick="setPresFilter('cours_internes')">Cours des internes</button>
        </div>
      `;

      if (presFilter === "cours_internes") {
        let rowsHtml = "";
        list.forEach(p => {
          const isPasDeCours = Boolean(p.pasDeCours || p.coursChef === "Pas de cours" || p.sujet === "Pas de cours");
          const chefTxt = isPasDeCours ? "—" : (p.chefIntervenant || "—");
          const coursTxt = isPasDeCours
            ? `<span style="color:var(--text-muted);">Pas de cours</span>`
            : `<strong>${p.coursChef || p.sujet || "—"}</strong>`;

          rowsHtml += `
            <tr style="${isPasDeCours ? 'opacity:0.6;' : ''}">
              <td style="font-weight:700; white-space:nowrap;">${formatDateFr(p.date)}</td>
              <td style="font-weight:600; color:var(--primary); white-space:nowrap;">${chefTxt}</td>
              <td>${coursTxt}</td>
              ${isChefPlanningMode ? `<td style="width:1%; white-space:nowrap;">
                <button class="btn btn-sm" onclick="openPresentationModal('${p.id}')">Modifier</button>
              </td>` : ""}
            </tr>
          `;
        });

        return `
          ${pageTabsHtml}
          <div class="card">
            <div class="card-header">
              <div class="card-title">Cours des internes (faits par les chefs)</div>
            </div>
            <div class="week-table-wrap">
              <table class="planning-table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Chef</th>
                    <th>Cours</th>
                    ${isChefPlanningMode ? `<th></th>` : ""}
                  </tr>
                </thead>
                <tbody>${rowsHtml}</tbody>
              </table>
            </div>
          </div>
        `;
      }

      const pageTitle = presFilter === "cas_mardi" ? "Cas des internes (Mardi)" : "Biblio (Vendredi)";
      const defaultSignupInterneId = (!isChefId(selectedInterneId) && selectedInterneId !== "all" && selectedInterneId !== "all_chefs")
        ? selectedInterneId
        : (myProfileId && myProfileId !== "chef" ? myProfileId : "");
      let rowsHtml = "";
      list.forEach(p => {
        const iObj = getInterneById(p.interneId);
        const isMe = (!isChefUserProfile() && myProfileId && p.interneId === myProfileId) || (selectedInterneId !== "all" && !isChefId(selectedInterneId) && p.interneId === selectedInterneId);
        const meBg = isMe ? (isDarkMode ? "background:rgba(56, 189, 248, 0.14);" : "background:#EFF6FF;") : "";
        const btnLabel = isMe ? "Échanger / Sujet" : "S'inscrire (Échange)";

        rowsHtml += `
          <tr style="${meBg}">
            <td style="font-weight:700; white-space:nowrap;">${formatDateFr(p.date)}</td>
            <td style="white-space:nowrap;">
              <span class="interne-badge ${isMe ? 'highlight-me' : ''}" onclick="openPresentationModal('${p.id}', '${defaultSignupInterneId}')">
                <span style="width:7px;height:7px;border-radius:50%;background:${iObj.color};display:inline-block;"></span>
                ${p.interneName || iObj.shortName}
              </span>
            </td>
            <td onclick="openPresentationModal('${p.id}', '${defaultSignupInterneId}')" style="cursor:pointer;">
              ${p.sujet
                ? `<strong>${p.sujet}</strong>`
                : `<span style="color:var(--text-muted);">—</span>`}
            </td>
            <td style="width:1%; white-space:nowrap;">
              <button class="btn btn-sm" onclick="openPresentationModal('${p.id}', '${defaultSignupInterneId}')">${btnLabel}</button>
            </td>
          </tr>
        `;
      });

      return `
        ${pageTabsHtml}
        <div class="card">
          <div class="card-header">
            <div>
              <div class="card-title">${pageTitle}</div>
              <div style="font-size:11.5px; color:var(--text-muted);">Toutes les dates étant déjà attribuées, s'inscrire à une date effectue automatiquement un échange avec l'une de vos dates.</div>
            </div>
            <button class="btn btn-sm btn-primary" onclick="openInternePresSignupModal('${defaultSignupInterneId}', '${presFilter}')">🔄 S'inscrire à une date (Échange)</button>
          </div>
          <div class="week-table-wrap">
            <table class="planning-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Interne</th>
                  <th>Sujet</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>${rowsHtml}</tbody>
            </table>
          </div>
        </div>
      `;
    }

    function setPresFilter(f) {
      presFilter = f;
      renderAll();
    }

    let presModalPreferredInterneId = "";

    function openPresentationModal(presId, preferredInterneId) {
      const allList = (STATE.presentations || []).slice().sort((a, b) => a.date.localeCompare(b.date));
      const p = allList.find(x => x.id === presId) || allList[0];
      if (!p) return;

      if (p.type === "cours_internes" && !isChefPlanningMode) {
        requireChefUnlockThen(() => openPresentationModal(presId, preferredInterneId));
        return;
      }

      if (preferredInterneId && !isChefId(preferredInterneId) && preferredInterneId !== "all" && preferredInterneId !== "all_chefs") {
        presModalPreferredInterneId = preferredInterneId;
      } else if (!isChefId(selectedInterneId) && selectedInterneId !== "all" && selectedInterneId !== "all_chefs") {
        presModalPreferredInterneId = selectedInterneId;
      } else if (myProfileId && myProfileId !== "chef") {
        presModalPreferredInterneId = myProfileId;
      } else {
        presModalPreferredInterneId = "";
      }

      populatePresentationModalFields(p, true);
      document.getElementById("modalPresentation").classList.add("open");
    }

    function switchPresModalType(newType) {
      const allList = (STATE.presentations || [])
        .filter(x => x.type === newType)
        .slice()
        .sort((a, b) => a.date.localeCompare(b.date));
      if (!allList.length) return;
      const selInterne = document.getElementById("presInterneSelect") ? document.getElementById("presInterneSelect").value : presModalPreferredInterneId;
      if (selInterne) presModalPreferredInterneId = selInterne;
      const upcoming = allList.find(x => x.date >= currentDateIso && (!selInterne || x.interneId !== selInterne))
        || allList.find(x => x.date >= currentDateIso)
        || allList[0];
      populatePresentationModalFields(upcoming, false);
    }

    function onPresDateChange(presId) {
      const p = (STATE.presentations || []).find(x => x.id === presId);
      if (!p) return;
      const selInterne = document.getElementById("presInterneSelect") ? document.getElementById("presInterneSelect").value : "";
      if (selInterne) presModalPreferredInterneId = selInterne;
      populatePresentationModalFields(p, false);
    }

    function onPresInterneChange() {
      const pid = document.getElementById("presIdInput").value;
      const p = (STATE.presentations || []).find(x => x.id === pid);
      if (!p) return;
      const selInterne = document.getElementById("presInterneSelect").value;
      presModalPreferredInterneId = selInterne;
      refreshPresSwapSelector(p, selInterne);
    }

    function populatePresentationModalFields(p, isInitialOpen) {
      const meta = getPresTypeMeta(p);
      document.getElementById("presIdInput").value = p.id;

      const isCours = (p.type === "cours_internes");
      const typeSwitchGroup = document.getElementById("presTypeSwitchGroup");
      const intGroup = document.getElementById("presInterneGroup");
      const swapGroup = document.getElementById("presSwapGroup");
      const chefGroup = document.getElementById("presChefGroup");
      const sujetLabel = document.getElementById("presSujetLabel");
      const dateLabel = document.getElementById("presDateLabel");
      const saveBtn = document.getElementById("presSaveBtn");

      if (typeSwitchGroup) typeSwitchGroup.style.display = isCours ? "none" : "block";
      if (intGroup) intGroup.style.display = isCours ? "none" : "block";
      if (chefGroup) chefGroup.style.display = isCours ? "block" : "none";
      if (sujetLabel) sujetLabel.textContent = isCours ? "Cours" : "Sujet (optionnel)";
      if (dateLabel) dateLabel.textContent = isCours ? "Date du cours" : "Date souhaitée";

      const btnCas = document.getElementById("presTypeBtnCas");
      const btnBib = document.getElementById("presTypeBtnBiblio");
      if (btnCas) btnCas.classList.toggle("active", p.type === "cas_mardi");
      if (btnBib) btnBib.classList.toggle("active", p.type === "biblio_vendredi");

      const allSameType = (STATE.presentations || [])
        .filter(x => x.type === p.type)
        .slice()
        .sort((a, b) => a.date.localeCompare(b.date));
      const dateSel = document.getElementById("presDateSelect");
      if (dateSel) {
        dateSel.innerHTML = allSameType.map(item => {
          const who = item.type === "cours_internes"
            ? (item.chefIntervenant || "—")
            : `attribué à ${item.interneName || getInterneById(item.interneId).shortName}`;
          const lbl = `${formatDateFr(item.date)} — ${who}`;
          return `<option value="${item.id}" ${item.id === p.id ? 'selected' : ''}>${lbl}</option>`;
        }).join("");
      }

      if (isCours) {
        document.getElementById("presModalTitle").textContent = `${meta.modalLabel} — ${formatDateFr(p.date)}`;
        if (swapGroup) swapGroup.style.display = "none";
        if (saveBtn) saveBtn.textContent = "Enregistrer";
        document.getElementById("presChefInput").value = p.chefIntervenant || "";
        document.getElementById("presSujetInput").value = p.coursChef || p.sujet || "";
        return;
      }

      const activeInterneId = presModalPreferredInterneId || p.interneId || "gabriel";
      const sel = document.getElementById("presInterneSelect");
      if (sel) {
        sel.innerHTML = STATE.internes.map(i => `<option value="${i.id}" ${i.id === activeInterneId ? 'selected' : ''}>${i.fullName}</option>`).join("");
      }
      if (isInitialOpen || activeInterneId === p.interneId) {
        document.getElementById("presSujetInput").value = (activeInterneId === p.interneId) ? (p.sujet || "") : "";
      }
      refreshPresSwapSelector(p, activeInterneId);
    }

    function refreshPresSwapSelector(targetP, registeringInterneId) {
      const swapGroup = document.getElementById("presSwapGroup");
      const swapLabel = document.getElementById("presSwapLabel");
      const swapSel = document.getElementById("presSwapSelect");
      const saveBtn = document.getElementById("presSaveBtn");
      const meta = getPresTypeMeta(targetP);
      const regInterne = getInterneById(registeringInterneId);
      const currentHolder = getInterneById(targetP.interneId);

      document.getElementById("presModalTitle").textContent = `S'inscrire — ${meta.typeLabel} (${formatDateFr(targetP.date)})`;
      if (!swapGroup || !swapSel) return;

      const sameTypeAll = (STATE.presentations || [])
        .filter(x => x.type === targetP.type)
        .slice()
        .sort((a, b) => a.date.localeCompare(b.date));

      if (targetP.interneId === registeringInterneId) {
        // L'interne est déjà inscrit sur cette date : il peut soit modifier le sujet, soit échanger cette date avec un co-interne
        swapGroup.style.display = "block";
        if (swapLabel) swapLabel.textContent = `Vous êtes déjà inscrit(e) le ${formatDateFr(targetP.date)} — échanger avec une autre date ?`;
        const otherSlots = sameTypeAll.filter(x => x.id !== targetP.id && x.interneId !== registeringInterneId);
        swapSel.innerHTML = `<option value="">Conserver cette date (modifier uniquement le sujet)</option>` +
          otherSlots.map(item => {
            const holder = getInterneById(item.interneId);
            return `<option value="${item.id}">${formatDateFr(item.date)} — prendre la date de ${holder.shortName} (lui donner le ${formatDateFr(targetP.date)})</option>`;
          }).join("");
      } else {
        // La date souhaitée appartient à un autre interne -> échange obligatoire avec une des dates de registeringInterneId
        swapGroup.style.display = "block";
        if (swapLabel) {
          swapLabel.textContent = `Votre date de ${meta.typeLabel} à donner à ${currentHolder.shortName} en échange :`;
        }
        const myDates = sameTypeAll.filter(x => x.interneId === registeringInterneId && x.id !== targetP.id);
        // Privilégier par défaut une date future (ou la plus proche)
        const preferredMyDate = myDates.find(x => x.date >= currentDateIso) || myDates[0];
        if (myDates.length > 0) {
          swapSel.innerHTML = myDates.map(item => {
            const isSel = preferredMyDate && item.id === preferredMyDate.id;
            return `<option value="${item.id}" ${isSel ? 'selected' : ''}>${formatDateFr(item.date)} (actuellement à ${regInterne.shortName})</option>`;
          }).join("");
        } else {
          swapSel.innerHTML = `<option value="">Aucune date à échanger (attribution directe)</option>`;
        }
      }
      updatePresSwapPreview();
    }

    function updatePresSwapPreview() {
      const pid = document.getElementById("presIdInput").value;
      const targetP = (STATE.presentations || []).find(x => x.id === pid);
      const previewBox = document.getElementById("presSwapPreviewBox");
      const swapSel = document.getElementById("presSwapSelect");
      const saveBtn = document.getElementById("presSaveBtn");
      if (!targetP || !previewBox || !swapSel) return;

      const regId = document.getElementById("presInterneSelect").value;
      const regObj = getInterneById(regId);
      const swapId = swapSel.value;
      const swapP = swapId ? (STATE.presentations || []).find(x => x.id === swapId) : null;

      if (targetP.interneId === regId) {
        if (swapP) {
          const otherObj = getInterneById(swapP.interneId);
          previewBox.innerHTML = `🔄 <strong>Échange automatique :</strong> <strong>${regObj.shortName}</strong> s'inscrit le <strong>${formatDateFr(swapP.date)}</strong> et <strong>${otherObj.shortName}</strong> récupère le <strong>${formatDateFr(targetP.date)}</strong>.`;
          if (saveBtn) saveBtn.textContent = "Confirmer l'échange";
        } else {
          previewBox.innerHTML = `✏️ <strong>${regObj.shortName}</strong> est déjà inscrit(e) sur cette date (${formatDateFr(targetP.date)}). Vous pouvez renseigner ou modifier le sujet.`;
          if (saveBtn) saveBtn.textContent = "Enregistrer le sujet";
        }
      } else {
        const holderObj = getInterneById(targetP.interneId);
        if (swapP) {
          previewBox.innerHTML = `🔄 <strong>Échange automatique :</strong> <strong>${regObj.shortName}</strong> prend le <strong>${formatDateFr(targetP.date)}</strong> (à la place de ${holderObj.shortName}) et <strong>${holderObj.shortName}</strong> prend le <strong>${formatDateFr(swapP.date)}</strong> en échange.`;
          if (saveBtn) saveBtn.textContent = "Valider l'inscription & l'échange";
        } else {
          previewBox.innerHTML = `<strong>${regObj.shortName}</strong> sera inscrit(e) sur le créneau du <strong>${formatDateFr(targetP.date)}</strong>.`;
          if (saveBtn) saveBtn.textContent = "Valider l'inscription";
        }
      }
    }

    function savePresentationForm() {
      const pid = document.getElementById("presIdInput").value;
      const p = (STATE.presentations || []).find(x => x.id === pid);
      if (!p) return;

      const sujet = document.getElementById("presSujetInput").value.trim();
      const nowIso = new Date().toISOString();

      if (p.type === "cours_internes") {
        if (!isChefPlanningMode) {
          requireChefUnlockThen(() => savePresentationForm());
          return;
        }
        const chefRaw = document.getElementById("presChefInput").value.trim();
        p.chefIntervenant = chefRaw;
        p.coursChef = sujet;
        p.sujet = sujet;
        p.pasDeCours = (sujet.toLowerCase() === "pas de cours");
        p.userEditedCours = true;
        p.updatedAt = nowIso;
        saveStateLocal();
        closeModal("modalPresentation");
        renderAll();
        showToast("Cours enregistré");
        pushStateToCloud({ syncStaffSheet: true });
        return;
      }

      const iid = document.getElementById("presInterneSelect").value;
      const iObj = getInterneById(iid);
      const swapSel = document.getElementById("presSwapSelect");
      const swapId = swapSel ? swapSel.value : "";
      const swapP = swapId ? (STATE.presentations || []).find(x => x.id === swapId) : null;

      let toastMsg = "Inscription enregistrée";

      if (p.interneId === iid) {
        if (swapP && swapP.id !== p.id) {
          // L'interne échange sa date actuelle p avec une autre date swapP (appartenant à otherObj)
          const otherObj = getInterneById(swapP.interneId);
          const oldPSubject = p.sujet || "";
          p.interneId = otherObj.id;
          p.interneName = otherObj.shortName;
          p.sujet = swapP.sujet || "";
          p.userEditedPres = true;
          p.isUserSwap = true;
          p.updatedAt = nowIso;

          swapP.interneId = iObj.id;
          swapP.interneName = iObj.shortName;
          swapP.sujet = sujet || oldPSubject;
          swapP.userEditedPres = true;
          swapP.isUserSwap = true;
          swapP.updatedAt = nowIso;
          toastMsg = `Échange effectué : ${iObj.shortName} (${formatDateFr(swapP.date)}) ↔ ${otherObj.shortName} (${formatDateFr(p.date)})`;
        } else {
          p.sujet = sujet;
          p.userEditedPres = true;
          p.updatedAt = nowIso;
          toastMsg = "Sujet enregistré";
        }
      } else {
        const previousHolder = getInterneById(p.interneId);
        if (swapP && swapP.id !== p.id) {
          // Échange automatique : previousHolder récupère swapP, et iObj s'inscrit sur p
          swapP.interneId = previousHolder.id;
          swapP.interneName = previousHolder.shortName;
          swapP.sujet = p.sujet || "";
          swapP.userEditedPres = true;
          swapP.isUserSwap = true;
          swapP.updatedAt = nowIso;

          p.interneId = iObj.id;
          p.interneName = iObj.shortName;
          p.sujet = sujet;
          p.userEditedPres = true;
          p.isUserSwap = true;
          p.updatedAt = nowIso;
          toastMsg = `Échange effectué : ${iObj.shortName} (${formatDateFr(p.date)}) ↔ ${previousHolder.shortName} (${formatDateFr(swapP.date)})`;
        } else {
          p.interneId = iObj.id;
          p.interneName = iObj.shortName;
          p.sujet = sujet;
          p.userEditedPres = true;
          p.isUserSwap = true;
          p.updatedAt = nowIso;
          toastMsg = `Inscription enregistrée (${iObj.shortName} — ${formatDateFr(p.date)})`;
        }
      }

      saveStateLocal();
      closeModal("modalPresentation");
      renderAll();
      showToast(toastMsg);
      pushStateToCloud({ syncStaffSheet: true });
    }

    /* =========================================================================
     * ONGLET 4 : RÉUNIONS (BONE CLUB & CRA / STAFFS MÉDICO-HEBDOMADAIRES)
     * ========================================================================= */
    function setReunionsFilter(f) {
      reunionsFilter = f;
      renderTabContent();
    }

    function renderReunionsTab() {
      const meets = (STATE.meetings || []).slice().sort((a, b) => a.date.localeCompare(b.date));
      const recurring = STATE.recurringStaffs || [];

      const pageTabsHtml = `
        <div class="main-tabs" style="grid-template-columns:repeat(2, 1fr); margin-bottom:10px;">
          <button class="tab-btn ${reunionsFilter === 'bone_cra' ? 'active' : ''}" onclick="setReunionsFilter('bone_cra')">Bone Club & CRA</button>
          <button class="tab-btn ${reunionsFilter === 'staffs_hebdo' ? 'active' : ''}" onclick="setReunionsFilter('staffs_hebdo')">Staffs médico-hebdomadaires</button>
        </div>
      `;

      if (reunionsFilter === "staffs_hebdo") {
        let staffRowsHtml = "";
        recurring.forEach(r => {
          (r.items || []).forEach((it, idx) => {
            const isAm = String(it.horaire || "").toLowerCase().includes("matin");
            staffRowsHtml += `
              <tr>
                <td style="font-weight:800; color:var(--primary); white-space:nowrap;">${idx === 0 ? r.day : ""}</td>
                <td style="white-space:nowrap;">
                  <span class="poste-pill ${isAm ? 'poste-irm' : 'poste-echo'}">${it.horaire}</span>
                </td>
                <td><strong>${it.title}</strong></td>
                <td style="font-weight:600; color:var(--text-muted); white-space:nowrap;">${it.referent || "—"}</td>
              </tr>
            `;
          });
        });

        return `
          ${pageTabsHtml}
          <div class="card">
            <div class="card-header">
              <div class="card-title">Staffs médico-hebdomadaires — Radiologie B</div>
            </div>
            <div class="week-table-wrap">
              <table class="planning-table">
                <thead>
                  <tr>
                    <th style="width:110px;">Jour</th>
                    <th style="width:120px;">Créneau</th>
                    <th>Staff médico-hebdomadaire</th>
                    <th style="width:200px;">Référent Radio B</th>
                  </tr>
                </thead>
                <tbody>${staffRowsHtml}</tbody>
              </table>
            </div>
          </div>
        `;
      }

      const boneClubList = meets.filter(m =>
        m.category === "Bone Club" || String(m.title || "").toLowerCase().includes("bone club")
      );
      const craList = meets.filter(m =>
        m.category === "CRA" ||
        String(m.title || "").toLowerCase().includes("cra") ||
        String(m.title || "").toLowerCase().includes("anapath") ||
        String(m.title || "").toLowerCase().includes("anatomo")
      );
      const otherList = meets.filter(m => !boneClubList.includes(m) && !craList.includes(m));

      const boneRowsHtml = boneClubList.map(m => `
        <tr>
          <td style="font-weight:700; white-space:nowrap;">${formatDateFr(m.date, true)}</td>
          <td style="white-space:nowrap;"><span class="poste-pill poste-irm">${m.horaire}</span></td>
          <td><strong>${m.title}</strong></td>
          <td style="color:var(--text-muted); font-size:12px;">${m.sender || "Pr J-L. Drapé & Pr A. Feydy"}</td>
          <td style="color:var(--text-muted); font-size:12px; white-space:nowrap;">${m.location || "Amphithéâtre Luton"}</td>
        </tr>
      `).join("");

      const craRowsHtml = craList.map(m => `
        <tr>
          <td style="font-weight:700; white-space:nowrap;">${formatDateFr(m.date, true)}</td>
          <td style="white-space:nowrap;"><span class="poste-pill poste-gestes">${m.horaire}</span></td>
          <td><strong>${m.title}</strong></td>
          <td style="color:var(--text-muted); font-size:12px;">${m.sender || "Radio B & Anapath"}</td>
          <td style="color:var(--text-muted); font-size:12px; white-space:nowrap;">${m.location || "Salle Staff Albarran -1"}</td>
        </tr>
      `).join("");

      const otherCardHtml = otherList.length ? `
        <div class="card">
          <div class="card-header">
            <div class="card-title">Autres réunions</div>
          </div>
          <div class="week-table-wrap">
            <table class="planning-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Horaire</th>
                  <th>Réunion</th>
                  <th>Intervenants</th>
                  <th>Lieu</th>
                </tr>
              </thead>
              <tbody>
                ${otherList.map(m => `
                  <tr>
                    <td style="font-weight:700; white-space:nowrap;">${formatDateFr(m.date, true)}</td>
                    <td style="white-space:nowrap;"><span class="poste-pill poste-echo">${m.horaire}</span></td>
                    <td><strong>${m.title}</strong></td>
                    <td style="color:var(--text-muted); font-size:12px;">${m.sender || "—"}</td>
                    <td style="color:var(--text-muted); font-size:12px;">${m.location || "—"}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      ` : "";

      return `
        ${pageTabsHtml}
        <div class="card">
          <div class="card-header">
            <div>
              <div class="card-title">Bone Club Cochin</div>
              <div style="font-size:11.5px; color:var(--text-muted);">Mercredi 18h00 – 20h00 • Amphithéâtre Luton (RDC UFR Médecine Site Cochin)</div>
            </div>
            ${isChefPlanningMode ? `<button class="btn btn-sm btn-primary" onclick="openMeetingModal('Bone Club')">+ Réunion</button>` : ""}
          </div>
          <div class="week-table-wrap">
            <table class="planning-table">
              <thead>
                <tr>
                  <th style="width:130px;">Date</th>
                  <th style="width:125px;">Horaire</th>
                  <th>Session</th>
                  <th>Modération</th>
                  <th style="width:180px;">Lieu</th>
                </tr>
              </thead>
              <tbody>${boneRowsHtml}</tbody>
            </table>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <div>
              <div class="card-title">CRA — Confrontations Radio-Anatomo-Pathologiques</div>
              <div style="font-size:11.5px; color:var(--text-muted);">Vendredi 14h00 / 14h15 – 16h00 • Salle de Staff Radio B (Pavillon Albarran -1)</div>
            </div>
            ${isChefPlanningMode ? `<button class="btn btn-sm" onclick="openMeetingModal('CRA')">+ CRA</button>` : ""}
          </div>
          <div class="week-table-wrap">
            <table class="planning-table">
              <thead>
                <tr>
                  <th style="width:130px;">Date</th>
                  <th style="width:125px;">Horaire</th>
                  <th>Session</th>
                  <th>Intervenants</th>
                  <th style="width:180px;">Lieu</th>
                </tr>
              </thead>
              <tbody>${craRowsHtml}</tbody>
            </table>
          </div>
        </div>
        ${otherCardHtml}
      `;
    }

    function onMeetCategoryChange(cat) {
      if (cat === "Bone Club") {
        document.getElementById("meetHoraire").value = "18h00 – 20h00";
        document.getElementById("meetSender").value = "Pr J-L. Drapé & Pr A. Feydy";
        document.getElementById("meetLocation").value = "Amphithéâtre Luton (Cochin)";
      } else if (cat === "CRA") {
        document.getElementById("meetHoraire").value = "14h15 – 16h00";
        document.getElementById("meetSender").value = "Radio B & Anapath";
        document.getElementById("meetLocation").value = "Salle de Staff Radio B (Albarran -1)";
      } else {
        document.getElementById("meetHoraire").value = "17h00 – 18h00";
        document.getElementById("meetSender").value = "Service de Radiologie B";
        document.getElementById("meetLocation").value = "Salle de Staff Radio B (Albarran -1)";
      }
    }

    function openMeetingModal(defaultCat) {
      if (!isChefPlanningMode) {
        requireChefUnlockThen(() => openMeetingModal(defaultCat));
        return;
      }
      const cat = defaultCat || "Bone Club";
      const catEl = document.getElementById("meetCategory");
      if (catEl) catEl.value = cat;
      document.getElementById("meetDate").value = currentDateIso;
      document.getElementById("meetTitle").value = "";
      document.getElementById("meetDesc").value = "";
      onMeetCategoryChange(cat);
      document.getElementById("modalMeeting").classList.add("open");
    }

    function saveMeetingForm() {
      const category = document.getElementById("meetCategory") ? document.getElementById("meetCategory").value : "Bone Club";
      const date = document.getElementById("meetDate").value;
      const horaire = document.getElementById("meetHoraire").value.trim() || "18h00 – 20h00";
      const title = document.getElementById("meetTitle").value.trim();
      const sender = document.getElementById("meetSender").value.trim() || "Service de Radiologie B";
      const location = document.getElementById("meetLocation").value.trim() || "Salle de Staff Radio B";
      const description = document.getElementById("meetDesc").value.trim();

      if (!date || !title) {
        alert("Indiquez la date et le titre.");
        return;
      }

      STATE.meetings.push({
        id: "reunion-" + Date.now(),
        date,
        horaire,
        title,
        category,
        sender,
        location,
        description,
        mandatory: true
      });

      saveStateLocal();
      closeModal("modalMeeting");
      renderAll();
      showToast("Réunion ajoutée");
      pushStateToCloud({});
    }

    /* =========================================================================
     * MODIFICATION D'UNE VACATION D'INTERNE
     * ========================================================================= */
    function openVacationEditModal(iso, iid) {
      const targetIso = STATE.schedule[iso] ? iso : "2026-11-02";
      const targetIid = getInterneById(iid).id;

      if (!isChefPlanningMode) {
        showToast("🔒 Seul le Chef peut modifier le planning. Déverrouillez l'Espace Chef.");
        requireChefUnlockThen(() => openVacationEditModal(targetIso, targetIid));
        return;
      }

      document.getElementById("vacEditDate").value = targetIso;
      const intSelect = document.getElementById("vacEditInterneId");
      intSelect.innerHTML = STATE.internes.map(i => `<option value="${i.id}" ${i.id === targetIid ? 'selected' : ''}>${i.fullName}</option>`).join("");

      refreshVacationModalFields();
      document.getElementById("modalVacationEdit").classList.add("open");
    }

    function refreshVacationModalFields() {
      const iso = document.getElementById("vacEditDate").value;
      const iid = document.getElementById("vacEditInterneId").value;
      const iObj = getInterneById(iid);
      const dObj = STATE.schedule[iso];
      const slot = (dObj && dObj.byInterne && dObj.byInterne[iid]) ? dObj.byInterne[iid] : { am: "TDM SAU", pm: "TDM SAU", note: "" };

      document.getElementById("vacEditHeader").value = `${iObj.fullName} — ${formatDateFr(iso, true)}`;
      const options = STATE.postesMeta.map(p => p.code);
      document.getElementById("vacEditAm").innerHTML = options.map(c => `<option value="${c}" ${c === slot.am ? 'selected' : ''}>${c}</option>`).join("");
      document.getElementById("vacEditPm").innerHTML = options.map(c => `<option value="${c}" ${c === slot.pm ? 'selected' : ''}>${c}</option>`).join("");
      document.getElementById("vacEditNote").value = slot.note || "";
      refreshVacationModalSummary();
    }

    function refreshVacationModalSummary() {
      const box = document.getElementById("vacEditLiveSummary");
      if (!box) return;
      const iso = document.getElementById("vacEditDate").value;
      const iid = document.getElementById("vacEditInterneId").value;
      const am = document.getElementById("vacEditAm").value;
      const pm = document.getElementById("vacEditPm").value;
      if (!iso || !iid) {
        box.style.display = "none";
        return;
      }
      const iObj = getInterneById(iid);
      const monIso = getMondayOfWeek(iso);
      const friIso = addDaysIso(monIso, 4);
      const overrideSlot = { iso, iid, am, pm };
      const weekStats = computeWeekStatsByInterne(monIso, overrideSlot);
      const semStats = computeStatsByInterne(overrideSlot);
      const w = weekStats[iid] || { weekVac: 0, weekOff: 0, weekOffSlots: [], weekCongesHalf: 0, weekRgHalf: 0, weekSau: 0, sauTarget: (iObj.isSocle || iid === "noe") ? 3 : 2 };
      const s = semStats[iid] || { activeHalfDays: 0, freeHalfDays: 0, vacHalfDays: 0, rgHalfDays: 0, byModality: {} };

      const [yy, mm, dd] = iso.split("-").map(Number);
      const jsDay = new Date(yy, mm - 1, dd).getDay();
      const nonActList = ["1/2 journée libre", "RG", "VACANCES", "FÉRIÉ", "FORMATION / ACCUEIL"];
      const samePosteAllDay = Boolean(am && pm && !nonActList.includes(am) && !nonActList.includes(pm) && am === pm);
      const forbiddenPmOff = (jsDay === 2 || jsDay === 5) && pm === "1/2 journée libre";
      const overOffQuota = w.weekOff > 2;
      const offPillClass = overOffQuota ? "off-danger" : (w.weekOff < 2 ? "off-warn" : "off-ok");
      const sauTarget = w.sauTarget || ((iObj.isSocle || iid === "noe") ? 3 : 2);
      const sauPillClass = w.weekSau > sauTarget ? "off-warn" : (w.weekSau === sauTarget ? "off-ok" : "vac-count");
      const irmPmPillClass = (w.weekIrmPm || 0) > 1 ? "off-warn" : ((w.weekIrmPm || 0) === 1 ? "off-ok" : "vac-count");

      const otherChips = STATE.internes.map(other => {
        const ow = weekStats[other.id] || { weekVac: 0, weekOff: 0, weekSau: 0, weekIrmPm: 0, sauTarget: (other.isSocle || other.id === "noe") ? 3 : 2 };
        const os = semStats[other.id] || { activeHalfDays: 0, freeHalfDays: 0 };
        const isCur = other.id === iid;
        const oSauTarget = ow.sauTarget || ((other.isSocle || other.id === "noe") ? 3 : 2);
        const chipBg = isCur ? (isDarkMode ? "rgba(2, 132, 199, 0.28)" : "#E0F2FE") : (isDarkMode ? "#0F172A" : "#FFFFFF");
        const chipBorder = isCur ? (isDarkMode ? "#38BDF8" : "#0284C7") : "var(--border)";
        return `<span onclick="document.getElementById('vacEditInterneId').value='${other.id}'; refreshVacationModalFields();" style="display:inline-flex; align-items:center; gap:3px; padding:2px 6px; border-radius:6px; font-size:10.5px; cursor:pointer; border:1px solid ${chipBorder}; background:${chipBg}; color:var(--text); font-weight:${isCur ? '800' : '600'};" title="Semestre : ${os.activeHalfDays} vac • ${os.freeHalfDays} off">
          <span style="width:6px;height:6px;border-radius:50%;background:${other.color};display:inline-block;"></span>
          ${other.shortName}: <strong>${ow.weekOff}/2 off</strong> • <strong>${ow.weekSau}/${oSauTarget} SAU</strong> • <strong>${ow.weekIrmPm || 0}/1 IRM PM</strong> • ${ow.weekVac}v
        </span>`;
      }).join(" ");

      const errColor = isDarkMode ? "#FCA5A5" : "#B91C1C";
      const warnColor = isDarkMode ? "#FDE68A" : "#B45309";

      box.style.display = "block";
      box.innerHTML = `
        <div style="display:flex; align-items:center; justify-content:space-between; gap:6px; flex-wrap:wrap; margin-bottom:4px;">
          <strong style="color:var(--text); font-size:12px;">📊 Bilan ${iObj.shortName} (${formatShortDayHeader(monIso)}–${formatShortDayHeader(friIso)})</strong>
          <div style="display:flex; align-items:center; gap:4px; flex-wrap:wrap;">
            <span class="offvac-pill ${offPillClass}">${w.weekOff}/2 Off</span>
            <span class="offvac-pill ${sauPillClass}">${w.weekSau}/${sauTarget} SAU (${w.weekSauAm || 0}M/${w.weekSauPm || 0}PM)</span>
            <span class="offvac-pill ${irmPmPillClass}">${w.weekIrmPm || 0}/1 IRM PM</span>
            <span class="offvac-pill vac-count">${w.weekVac} Vac. sem.</span>
            ${w.weekCongesHalf > 0 ? `<span class="offvac-pill conges-count">${w.weekCongesHalf / 2}j Cong.</span>` : ""}
            ${w.weekRgHalf > 0 ? `<span class="offvac-pill off-danger">${w.weekRgHalf / 2}j RG</span>` : ""}
          </div>
        </div>
        <div style="font-size:11px; color:var(--text); margin-bottom:3px;">
          <strong>Créneaux Off cette semaine :</strong> ${w.weekOffSlots.length ? w.weekOffSlots.join(" • ") : "Aucun demi-off"}
        </div>
        <div style="font-size:11px; color:var(--text-muted); margin-bottom:6px;">
          <strong>Cumul Semestre :</strong> <strong>${s.activeHalfDays}</strong> vac. (SAU: <strong>${(s.byModality && s.byModality.TDM_SAU) || 0}</strong> <span style="font-size:10px;">(${(s.byModality && s.byModality.TDM_SAU_AM) || 0}M/${(s.byModality && s.byModality.TDM_SAU_PM) || 0}PM)</span> • Poste C: <strong>${(s.byModality && s.byModality.RI_GESTES) || 0}</strong> <span style="font-size:10px;">(${(s.byModality && s.byModality.RI_GESTES_AM) || 0}M/${(s.byModality && s.byModality.RI_GESTES_PM) || 0}PM)</span> • Achard: <strong>${(s.byModality && s.byModality.SCAN_ACHARD) || 0}</strong> • Ollier: <strong>${(s.byModality && s.byModality.TDM_OLLIER) || 0}</strong> • IRM Mat: <strong>${(s.byModality && s.byModality.IRM_AM) || 0}</strong> • IRM PM: <strong>${(s.byModality && s.byModality.IRM_PM) || 0}</strong>) • <strong>${s.freeHalfDays}</strong> demi-offs
        </div>
        ${samePosteAllDay ? `<div style="font-size:11px; color:${errColor}; font-weight:800; margin-bottom:5px;">⛔ Règle du service : un interne ne peut pas faire le même poste toute la journée (${am} matin et après-midi).</div>` : ""}
        ${forbiddenPmOff ? `<div style="font-size:11px; color:${errColor}; font-weight:800; margin-bottom:5px;">⛔ Règle du service : pas de demi-off le mardi après-midi ni le vendredi après-midi.</div>` : ""}
        ${overOffQuota ? `<div style="font-size:11px; color:${errColor}; font-weight:800; margin-bottom:5px;">⚠️ Attention : ${w.weekOff} demi-offs sur cette semaine (max 2 autorisés).</div>` : ""}
        ${(w.weekIrmPm || 0) > 1 ? `<div style="font-size:11px; color:${warnColor}; font-weight:800; margin-bottom:5px;">⚠️ Quota IRM d'après-midi dépassé : ${w.weekIrmPm}/1 IRM PM cette semaine (acceptable uniquement à titre exceptionnel).</div>` : ""}
        ${w.weekSau > sauTarget ? `<div style="font-size:11px; color:${warnColor}; font-weight:800; margin-bottom:5px;">⚠️ Quota SAU dépassé : ${w.weekSau}/${sauTarget} TDM SAU cette semaine (acceptable uniquement à titre exceptionnel).</div>` : ""}
        <div style="border-top:1px dashed var(--border); padding-top:5px; margin-top:4px;">
          <div style="font-size:10px; font-weight:700; color:var(--text-muted); margin-bottom:3px;">COMPARATIF DES 6 INTERNES (SEMAINE & SEMESTRE) :</div>
          <div style="display:flex; flex-wrap:wrap; gap:4px;">${otherChips}</div>
        </div>
      `;
    }

    function saveSingleVacation() {
      const iso = document.getElementById("vacEditDate").value;
      const iid = document.getElementById("vacEditInterneId").value;
      const am = document.getElementById("vacEditAm").value;
      const pm = document.getElementById("vacEditPm").value;
      const note = document.getElementById("vacEditNote").value.trim();

      if (!isChefPlanningMode) {
        alert("Seul le Chef peut modifier le planning. Déverrouillez l'Espace Chef pour modifier un poste.");
        return;
      }

      const monIso = getMondayOfWeek(iso);

      // Vérification des règles : même poste toute la journée, demi-off mardi/vendredi PM, >2 demi-offs/semaine, >1 IRM PM/semaine
      const nonActSave = ["1/2 journée libre", "RG", "VACANCES", "FÉRIÉ", "FORMATION / ACCUEIL"];
      const sameDayViolation = Boolean(am && pm && !nonActSave.includes(am) && !nonActSave.includes(pm) && am === pm);

      const [yyV, mmV, ddV] = iso.split("-").map(Number);
      const jsDayV = new Date(yyV, mmV - 1, ddV).getDay();
      const tueFriPmOffViolation = (jsDayV === 2 || jsDayV === 5) && pm === "1/2 journée libre";

      let weekDemiOffs = 0;
      let weekIrmPmCnt = 0;
      for (let d = 0; d < 5; d++) {
        const curIso = addDaysIso(monIso, d);
        if (curIso === iso) {
          if (am === "1/2 journée libre") weekDemiOffs++;
          if (pm === "1/2 journée libre") weekDemiOffs++;
          if (pm === "IRM") weekIrmPmCnt++;
        } else {
          const dayObj = STATE.schedule[curIso];
          if (dayObj && !dayObj.holiday && dayObj.byInterne && dayObj.byInterne[iid]) {
            if (dayObj.byInterne[iid].am === "1/2 journée libre") weekDemiOffs++;
            if (dayObj.byInterne[iid].pm === "1/2 journée libre") weekDemiOffs++;
            if (dayObj.byInterne[iid].pm === "IRM") weekIrmPmCnt++;
          }
        }
      }

      const chefWarnings = [];
      if (sameDayViolation) {
        chefWarnings.push(`• Même poste toute la journée (${am} matin et après-midi).`);
      }
      if (tueFriPmOffViolation) {
        chefWarnings.push("• Pas de demi-off le mardi après-midi ni le vendredi après-midi.");
      }
      if (weekDemiOffs > 2 && (am === "1/2 journée libre" || pm === "1/2 journée libre")) {
        chefWarnings.push(`• ${weekDemiOffs} demi-offs sur cette semaine (maximum 2 demi-offs / semaine).`);
      }
      if (weekIrmPmCnt > 1 && pm === "IRM") {
        chefWarnings.push(`• ${weekIrmPmCnt} IRM d'après-midi sur cette semaine (max 1 IRM PM / semaine).`);
      }
      if (chefWarnings.length > 0) {
        const okChef = confirm(`⚠️ Attention — Modification hors des règles du service :\\n\\n${chefWarnings.join("\\n")}\\n\\nVoulez-vous appliquer cette modification quand même ?`);
        if (!okChef) return;
      }

      pushChefHistorySnapshot();

      if (!STATE.customVacations) STATE.customVacations = {};
      const seniorListVac = ["gabriel", "marwane", "milan", "nathanael", "oussama"];
      const daySlotsVac = (STATE.schedule[iso] && STATE.schedule[iso].byInterne) || {};
      const prevSlot = daySlotsVac[iid] || {};
      const prevAm = prevSlot.am || "";
      const prevPm = prevSlot.pm || "";
      if (seniorListVac.includes(iid) && daySlotsVac[iid]) {
        [["am", am], ["pm", pm]].forEach(([pKey, newVal]) => {
          if (daySlotsVac[iid][pKey] === "TDM SAU" && newVal !== "TDM SAU") {
            const otherSau = seniorListVac.filter(sId => sId !== iid && daySlotsVac[sId] && daySlotsVac[sId][pKey] === "TDM SAU");
            if (otherSau.length === 0) {
              const swapCand = seniorListVac.find(sId => sId !== iid && daySlotsVac[sId] && daySlotsVac[sId][pKey] === newVal);
              if (swapCand) {
                applyInterneSlotChange(iso, pKey, swapCand, "TDM SAU");
              }
            }
          }
        });
      }
      const nowIso = markChefValidationStamp();
      const cKey = iso + "__" + iid;
      STATE.customVacations[cKey] = {
        am,
        pm,
        note,
        prevAm,
        prevPm,
        status: "approved",
        validatedBy: "Chef",
        validatedAt: nowIso,
        updatedAt: nowIso
      };
      if (Array.isArray(STATE.deletedCustomKeys)) {
        STATE.deletedCustomKeys = STATE.deletedCustomKeys.filter(k => k !== cKey);
      }

      saveStateLocal();
      closeModal("modalVacationEdit");
      renderAll();
      showToast("✓ Poste validé par le Chef");
      pushStateToCloud({ isChefValidation: true });
    }

    function resetSingleVacation() {
      const iso = document.getElementById("vacEditDate").value;
      const iid = document.getElementById("vacEditInterneId").value;
      if (!isChefPlanningMode) {
        alert("Seul le Chef peut modifier le planning. Déverrouillez l'Espace Chef pour le réinitialiser.");
        return;
      }
      const cKey = iso + "__" + iid;
      const resetIso = markChefValidationStamp();
      if (STATE.customVacations) delete STATE.customVacations[cKey];
      tombstoneCustomKey(cKey, resetIso);
      saveStateLocal();
      closeModal("modalVacationEdit");
      renderAll();
      showToast("Poste réinitialisé");
      pushStateToCloud({ isChefValidation: true });
    }

    function closeModal(id) {
      document.getElementById(id).classList.remove("open");
    }

    /* =========================================================================
     * SYNCHRONISATION CLOUD & GOOGLE SHEET (PRIORITÉ IMPÉRATIVE ESPACE CHEF)
     * ========================================================================= */
    let cloudPushPromise = Promise.resolve();
    let isCloudPushInFlight = false;
    const PENDING_PUSH_KEY = "cochin_internes_pending_push_v1";

    // File d'attente PERSISTANTE (localStorage) des envois non confirmés par le cloud :
    // une validation du Chef n'est jamais perdue (réseau hôpital instable, onglet fermé, etc.).
    function readPendingPushes() {
      try {
        const v = JSON.parse(localStorage.getItem(PENDING_PUSH_KEY) || "[]");
        return Array.isArray(v) ? v : [];
      } catch (e) { return []; }
    }
    function writePendingPushes(list) {
      try {
        if (list && list.length) localStorage.setItem(PENDING_PUSH_KEY, JSON.stringify(list.slice(-40)));
        else localStorage.removeItem(PENDING_PUSH_KEY);
      } catch (e) {}
    }
    function hasPendingPushes() {
      return readPendingPushes().length > 0;
    }
    function pushHasSheetOps(e) {
      return Boolean(e && (e.syncAbsenceSheet || e.syncStaffSheet || Array.isArray(e.addedDates) || Array.isArray(e.removedDates)));
    }

    function tombstoneCustomKey(cKey, nowIso) {
      if (!Array.isArray(STATE.deletedCustomKeys)) STATE.deletedCustomKeys = [];
      if (!STATE.deletedCustomKeys.includes(cKey)) STATE.deletedCustomKeys.push(cKey);
      if (!STATE.deletedCustomAt || typeof STATE.deletedCustomAt !== "object") STATE.deletedCustomAt = {};
      STATE.deletedCustomAt[cKey] = nowIso || new Date().toISOString();
    }

    function updateSyncBadge(text) {
      const statusEl = document.getElementById("syncStatusText");
      if (statusEl) statusEl.textContent = text;
    }

    function pushStateToCloud(opts = {}) {
      const entry = Object.assign({}, opts, {
        isChefValidation: Boolean(opts.isChefValidation || isChefPlanningMode),
        _pid: Date.now() + "_" + Math.random().toString(36).slice(2, 8)
      });
      const list = readPendingPushes();
      list.push(entry);
      writePendingPushes(list);
      return enqueuePush(entry);
    }

    function enqueuePush(entry) {
      cloudPushPromise = cloudPushPromise
        .catch(() => {})
        .then(() => _executePushStateToCloud(entry));
      return cloudPushPromise;
    }

    // Rejoue les envois en attente (au démarrage, au retour du réseau, avant chaque synchronisation)
    async function flushPendingPushes() {
      let guard = 0;
      while (hasPendingPushes() && guard < 40) {
        guard++;
        const first = readPendingPushes()[0];
        const ok = await enqueuePush(first);
        if (!ok) return false;
      }
      return !hasPendingPushes();
    }

    async function _executePushStateToCloud(entry = {}) {
      const stillPending = readPendingPushes();
      if (entry._pid && !stillPending.some(e => e._pid === entry._pid)) {
        // Déjà couvert par un envoi complet plus récent
        return true;
      }
      updateSyncBadge("Sync...");
      isCloudPushInFlight = true;

      // Un envoi transmet l'état COMPLET : il couvre toutes les modifications en attente sans opération Google Sheet
      const coveredPids = stillPending
        .filter(e => e._pid === entry._pid || !pushHasSheetOps(e))
        .map(e => e._pid);
      const isChefVal = Boolean(entry.isChefValidation || isChefPlanningMode ||
        stillPending.some(e => coveredPids.includes(e._pid) && e.isChefValidation));

      const nowIso = new Date().toISOString();
      if (isChefVal && !STATE.chefValidatedAt) {
        STATE.chefValidatedAt = nowIso;
      }

      const compact = {
        updatedAt: nowIso,
        chefValidatedAt: STATE.chefValidatedAt || null,
        chefRevision: Number(STATE.chefRevision) || 0,
        deletedAbsenceIds: STATE.deletedAbsenceIds || [],
        deletedCustomKeys: STATE.deletedCustomKeys || [],
        deletedCustomAt: STATE.deletedCustomAt || {},
        absences: STATE.absences || [],
        interneGardes: STATE.interneGardes || {},
        customVacations: STATE.customVacations || {},
        chefDecisions: STATE.chefDecisions || {},
        lockedWeeks: STATE.lockedWeeks || {},
        presentations: STATE.presentations || [],
        meetings: STATE.meetings || []
      };

      const syncPayload = Object.assign({}, entry, { isChefValidation: isChefVal });
      delete syncPayload._pid;

      // Envoi via l'action dédiée « internes_push » (fusion faite côté serveur Apps Script)

      const bodyStr = JSON.stringify({ action: "internes_push", incoming: compact, syncOpts: syncPayload });
      let pushedOk = false;
      for (let attempt = 0; attempt < 3 && !pushedOk; attempt++) {
        try {
          // ⚠️ Pas de keepalive au-delà de ~60 Ko : les navigateurs rejettent sinon la requête (limite 64 Ko)
          const resp = await fetch(WEBHOOK_URL, {
            method: "POST",
            keepalive: bodyStr.length < 60000,
            headers: { "Content-Type": "text/plain;charset=utf-8" },
            body: bodyStr
          });
          if (resp.ok) {
            const resJson = await resp.json().catch(() => null);
            if (resJson && resJson.status === "ok" && resJson.evalResult && resJson.evalResult.status === "saved") {
              pushedOk = true;
              break;
            }
          }
        } catch (err) {}
        if (attempt < 2) await new Promise(r => setTimeout(r, 1200 * (attempt + 1)));
      }
      isCloudPushInFlight = false;
      if (pushedOk) {
        writePendingPushes(readPendingPushes().filter(e => !coveredPids.includes(e._pid)));
        updateSyncBadge("Synchronisé ✓");
      } else {
        updateSyncBadge("⚠️ Non envoyé");
        if (isChefVal) {
          showToast("⚠️ Modification enregistrée sur cet appareil, pas encore sur le cloud — renvoi automatique");
        }
      }
      return pushedOk;
    }

    let isSyncRunning = false;
    async function syncWithCloud(manual = false) {
      if (isSyncRunning) return;
      isSyncRunning = true;
      try {
        await _syncWithCloudInner(manual);
      } finally {
        isSyncRunning = false;
      }
    }

    async function _syncWithCloudInner(manual = false) {
      if (isCloudPushInFlight) {
        try { await cloudPushPromise; } catch (e) {}
      }
      // Sécurité Espace Chef : tant que des modifications locales n'ont pas été confirmées par le cloud,
      // on les renvoie d'abord et on n'applique JAMAIS l'état distant par-dessus (pas de perte de validation).
      if (hasPendingPushes()) {
        const flushed = await flushPendingPushes();
        if (!flushed) {
          updateSyncBadge("⚠️ Non envoyé");
          if (manual) showToast("⚠️ Cloud injoignable : vos modifications restent enregistrées sur cet appareil");
          return;
        }
      }
      const seqBeforeFetch = localMutationSeq;
      const statusEl = document.getElementById("syncStatusText");
      if (statusEl) statusEl.textContent = "Sync...";
      try {
        const resp = await fetch(WEBHOOK_URL, {
          method: "POST",
          headers: { "Content-Type": "text/plain;charset=utf-8" },
          body: JSON.stringify({ action: "internes_read" })
        });
        const res = await resp.json();
        // Si l'utilisateur (ou le Chef) a effectué une modification locale pendant la requête, ne pas l'écraser
        if (localMutationSeq !== seqBeforeFetch || isCloudPushInFlight) {
          if (statusEl) statusEl.textContent = "Synchronisé";
          return;
        }
        if (res && res.evalResult) {
          const remote = res.evalResult.cloudState;
          if (remote) {
            // 1. Synchroniser deletedAbsenceIds & deletedCustomKeys
            const delAbsSet = new Set([
              ...(STATE.deletedAbsenceIds || []),
              ...(Array.isArray(remote.deletedAbsenceIds) ? remote.deletedAbsenceIds : [])
            ]);
            STATE.deletedAbsenceIds = Array.from(delAbsSet);

            const delCustomSet = new Set([
              ...(STATE.deletedCustomKeys || []),
              ...(Array.isArray(remote.deletedCustomKeys) ? remote.deletedCustomKeys : [])
            ]);
            if (remote.customVacations && typeof remote.customVacations === "object") {
              Object.keys(remote.customVacations).forEach(k => {
                if (remote.customVacations[k]) delCustomSet.delete(k);
              });
            }
            STATE.deletedCustomKeys = Array.from(delCustomSet);
            STATE.deletedCustomAt = Object.assign({}, STATE.deletedCustomAt || {}, remote.deletedCustomAt || {});

            // 2. Synchroniser les absences en donnant priorité absolue aux décisions du Chef ("approved" / "rejected")
            if (Array.isArray(remote.absences)) {
              STATE.absences = mergeAbsencesList(STATE.absences || [], remote.absences, STATE.deletedAbsenceIds);
            }

            // 3. Synchroniser customVacations (les validations et suppressions du Chef dans le cloud sont impératives)
            if (remote.customVacations && typeof remote.customVacations === "object") {
              const nextCustom = Object.assign({}, remote.customVacations);
              Object.keys(STATE.customVacations || {}).forEach(cKey => {
                if (delCustomSet.has(cKey)) return;
                const localEntry = STATE.customVacations[cKey];
                const remEntry = nextCustom[cKey];
                if (!remEntry) {
                  // Conserver uniquement une demande locale très récente non encore présente sur le cloud
                  if (localEntry && localEntry.status === "pending" && (!remote.chefValidatedAt || (localEntry.updatedAt && localEntry.updatedAt > remote.chefValidatedAt))) {
                    nextCustom[cKey] = localEntry;
                  }
                } else if (localEntry && localEntry.status === "approved" && remEntry.status !== "approved") {
                  nextCustom[cKey] = localEntry;
                } else if (localEntry && remEntry && localEntry.validatedAt && remEntry.validatedAt && localEntry.validatedAt > remEntry.validatedAt) {
                  nextCustom[cKey] = localEntry;
                }
              });
              delCustomSet.forEach(cKey => { delete nextCustom[cKey]; });
              STATE.customVacations = nextCustom;
            }

            // 4. Synchroniser chefDecisions et lockedWeeks depuis le cloud
            if (remote.chefDecisions && typeof remote.chefDecisions === "object") {
              STATE.chefDecisions = Object.assign({}, remote.chefDecisions);
            }
            if (remote.lockedWeeks && typeof remote.lockedWeeks === "object") {
              const mergedLocks = Object.assign({}, STATE.lockedWeeks || {}, remote.lockedWeeks);
              STATE.lockedWeeks = mergedLocks;
            }
            if (remote.interneGardes && typeof remote.interneGardes === "object") {
              STATE.interneGardes = Object.assign({}, STATE.interneGardes || {}, remote.interneGardes);
            }
            if (remote.chefValidatedAt) {
              STATE.chefValidatedAt = remote.chefValidatedAt;
            }
            if (Number(remote.chefRevision) > (Number(STATE.chefRevision) || 0)) {
              STATE.chefRevision = Number(remote.chefRevision);
            }

            if (Array.isArray(remote.presentations) && remote.presentations.length > 0) {
              STATE.presentations = mergePresentationsList(INITIAL_DATA.presentations, remote.presentations);
            }
            if (Array.isArray(remote.meetings) && remote.meetings.length > 0) {
              STATE.meetings = mergeMeetingsList(INITIAL_DATA.meetings, remote.meetings);
            }
          }
          const sheetAbs = res.evalResult.sheetAbs || [];
          const delSetSheet = new Set(STATE.deletedAbsenceIds || []);
          sheetAbs.forEach(sa => {
            const parts = sa.dateStr.split("/");
            if (parts.length === 3) {
              const yr = parts[2].length === 2 ? "20" + parts[2] : parts[2];
              const iso = `${yr}-${parts[1].padStart(2, "0")}-${parts[0].padStart(2, "0")}`;
              const low = sa.name.toLowerCase();
              const matched = STATE.internes.find(i => low.includes(i.prenom.toLowerCase()) || low.includes(i.nom.toLowerCase()));
              if (matched) {
                const id = `abs-${matched.id}-${iso}`;
                if (delSetSheet.has(id)) return;
                if (!STATE.absences.some(x => x.id === id || (x.date === iso && x.interneId === matched.id))) {
                  STATE.absences.push({
                    id,
                    date: iso,
                    interneId: matched.id,
                    interneName: matched.fullName,
                    type: sa.type,
                    status: "pending",
                    comment: "Google Sheet"
                  });
                }
              }
            }
          });
          recomputeScheduleInPlace(STATE);
          try {
            localStorage.setItem(LOCAL_STORAGE_KEY, JSON.stringify({
              updatedAt: new Date().toISOString(),
              chefValidatedAt: STATE.chefValidatedAt || null,
              chefRevision: Number(STATE.chefRevision) || 0,
              deletedAbsenceIds: STATE.deletedAbsenceIds || [],
              deletedCustomKeys: STATE.deletedCustomKeys || [],
              deletedCustomAt: STATE.deletedCustomAt || {},
              absences: STATE.absences,
              interneGardes: STATE.interneGardes || {},
              customVacations: STATE.customVacations || {},
              chefDecisions: STATE.chefDecisions || {},
              lockedWeeks: STATE.lockedWeeks || {},
              presentations: STATE.presentations,
              meetings: STATE.meetings
            }));
          } catch (e) {}
          renderAll();
        }
        if (statusEl) statusEl.textContent = "Synchronisé";
        if (manual) showToast("Synchronisé");
      } catch (e) {
        if (statusEl) statusEl.textContent = "Hors-ligne";
      }
    }

    // Synchronisation automatique multi-onglets et multi-appareils
    window.addEventListener("storage", (ev) => {
      if (ev.key === THEME_STORAGE_KEY) {
        applyThemeMode(ev.newValue === "dark");
        renderAll();
        return;
      }
      if (ev.key === USER_PROFILE_KEY) {
        myProfileId = getValidProfileId(ev.newValue);
        if (myProfileId === "chef") {
          selectedInterneId = "all";
          planningScope = "internes";
        } else if (myProfileId) {
          selectedInterneId = myProfileId;
          planningScope = "perso";
        }
        renderAll();
        return;
      }
      if (ev.key === LOCAL_STORAGE_KEY && ev.newValue) {
        STATE = loadInitialState();
        renderAll();
      }
    });

    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "visible") {
        syncWithCloud(false);
      }
    });

    window.addEventListener("focus", () => {
      syncWithCloud(false);
    });

    window.addEventListener("online", () => {
      syncWithCloud(false);
    });

    // Avertir avant de fermer l'onglet si un envoi est en cours ou en attente
    window.addEventListener("beforeunload", (ev) => {
      if (isCloudPushInFlight) {
        ev.preventDefault();
        ev.returnValue = "";
      }
    });

    window.addEventListener("DOMContentLoaded", () => {
      applyThemeMode(isDarkMode);
      renderAll();
      if (!myProfileId) {
        openUserProfileModal();
      }
      syncWithCloud(false);
      setInterval(() => {
        if (document.visibilityState === "visible" && !isCloudPushInFlight) {
          syncWithCloud(false);
        }
      }, 25000);
      if (hasPendingPushes()) updateSyncBadge("⚠️ Non envoyé");

      // Défilement fluide à la molette / trackpad Mac sur les barres de filtres horizontales et tableaux larges
      window.addEventListener("wheel", (e) => {
        if (e.ctrlKey || e.metaKey) return;
        const dy = e.deltaY || 0;
        const dx = e.deltaX || 0;
        if (!dy && !dx) return;
        const horiz = e.target && e.target.closest
          ? e.target.closest(".person-chips, .week-table-wrap, .decompte-table-wrap")
          : null;
        if (horiz && horiz.scrollWidth > horiz.clientWidth && Math.abs(dy) > Math.abs(dx)) {
          // Si c'est une barre de puces (person-chips), la molette verticale fait défiler horizontalement
          if (horiz.classList.contains("person-chips")) {
            horiz.scrollLeft += dy;
            e.preventDefault();
            return;
          }
        }
      }, { passive: false });
    });
  </script>
</body>
</html>
"""


def generate_pwa_files(dataset: dict):
    html_out = (
        HTML_TEMPLATE
        .replace("__INITIAL_DATA_JSON__", js_json(dataset))
        .replace("__WEBHOOK_URL_JSON__", js_json(WEBHOOK_URL))
        .replace("__INTERNES_SHEET_ID_JSON__", js_json(INTERNES_SHEET_ID))
        .replace("__CLOUD_PROP_KEY_JSON__", js_json(CLOUD_PROP_KEY))
    )

    assert_zero_patient_data(html_out)

    INDEX_FILE.write_text(html_out, encoding="utf-8")

    manifest = {
        "name": "Radio B Cochin — Planning Internes & Chefs",
        "short_name": "Radio B Cochin",
        "description": "Planning des internes et chefs de Radiologie B à Cochin.",
        "start_url": "./index.html",
        "display": "standalone",
        "background_color": "#F8FAFC",
        "theme_color": "#F8FAFC",
        "icons": [
            {
                "src": "icon.svg?v=9",
                "sizes": "48x48 72x72 96x96 128x128 192x192 256x256 512x512 any",
                "type": "image/svg+xml",
                "purpose": "any maskable",
            }
        ],
    }
    MANIFEST_FILE.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    sw_version = dataset.get("updatedAt", "v5")
    sw_code = f"""const CACHE_NAME = 'cochin-internes-{sw_version}';
self.addEventListener('install', e => {{
  self.skipWaiting();
}});
self.addEventListener('activate', e => {{
  e.waitUntil(
    caches.keys().then(keys => Promise.all(keys.map(k => caches.delete(k))))
      .then(() => self.clients.claim())
      .then(() => self.registration.unregister())
  );
}});
self.addEventListener('fetch', e => {{
  if (e.request.method !== 'GET') return;
  e.respondWith(fetch(e.request, {{ cache: 'no-store' }}).catch(() => caches.match(e.request)));
}});
"""
    SW_FILE.write_text(sw_code, encoding="utf-8")

    svg_icon = """<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0EA5E9"/>
      <stop offset="48%" stop-color="#0284C7"/>
      <stop offset="100%" stop-color="#1E3A8A"/>
    </linearGradient>
    <radialGradient id="topGlow" cx="25%" cy="18%" r="75%">
      <stop offset="0%" stop-color="#7DD3FC" stop-opacity="0.45"/>
      <stop offset="55%" stop-color="#0284C7" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ringAccent" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#2DD4BF"/>
      <stop offset="50%" stop-color="#38BDF8"/>
      <stop offset="100%" stop-color="#A78BFA"/>
    </linearGradient>
  </defs>
  <rect width="256" height="256" rx="56" fill="url(#bgGrad)"/>
  <rect width="256" height="256" rx="56" fill="url(#topGlow)"/>
  <rect x="7" y="7" width="242" height="242" rx="50" fill="none" stroke="#FFFFFF" stroke-opacity="0.22" stroke-width="4"/>
  <!-- Anneau de gantry Scanner / IRM -->
  <circle cx="128" cy="128" r="104" fill="none" stroke="#FFFFFF" stroke-opacity="0.16" stroke-width="11"/>
  <circle cx="128" cy="128" r="104" fill="none" stroke="url(#ringAccent)" stroke-width="11" stroke-linecap="round" stroke-dasharray="205 75 165 95" transform="rotate(-40 128 128)"/>
  <!-- Tunnel central sombre avec repères laser -->
  <circle cx="128" cy="128" r="94" fill="#070B14" fill-opacity="0.78" stroke="#7DD3FC" stroke-opacity="0.45" stroke-width="3"/>
  <!-- Texte COCHIN OS très grand et lisible -->
  <text x="128" y="106" text-anchor="middle" fill="#FFFFFF" font-family="-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Segoe UI', sans-serif" font-weight="900" font-size="45" letter-spacing="-0.5">COCHIN</text>
  <text x="128" y="182" text-anchor="middle" fill="#38BDF8" font-family="-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Segoe UI', sans-serif" font-weight="900" font-size="92" letter-spacing="-2">OS</text>
  <!-- Repères Planning (TDM / IRM / Écho) -->
  <rect x="86" y="198" width="22" height="8" rx="4" fill="#FBBF24"/>
  <rect x="117" y="198" width="22" height="8" rx="4" fill="#A78BFA"/>
  <rect x="148" y="198" width="22" height="8" rx="4" fill="#2DD4BF"/>
</svg>
"""
    ICON_FILE.write_text(svg_icon, encoding="utf-8")

    launcher_code = """#!/bin/zsh
cd "$(dirname "$0")"
open "https://mrthomaslef.github.io/agenda-internes/"
"""
    LAUNCHER_FILE.write_text(launcher_code, encoding="utf-8")
    LAUNCHER_FILE.chmod(LAUNCHER_FILE.stat().st_mode | stat.S_IEXEC)


if __name__ == "__main__":
    dataset = build_full_dataset()
    DATA_FILE.write_text(json.dumps(dataset, indent=2, ensure_ascii=False), encoding="utf-8")
    generate_pwa_files(dataset)
    print(f"Generated {INDEX_FILE} ({INDEX_FILE.stat().st_size} bytes) successfully with ZERO patient data!")
    try:
        res = sync_initial_state_to_cloud(dataset)
        print("Synced initial state to cloud:", res)
    except Exception as exc:
        print("Cloud sync warning:", exc)
    try:
        prod_res = push_to_prod_github()
        print("Pushed to GitHub Pages prod (https://mrthomaslef.github.io/agenda-internes/):", prod_res)
    except Exception as exc:
        print("GitHub Pages prod push warning:", exc)
