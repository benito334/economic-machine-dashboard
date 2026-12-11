"""Deployment mode flag.

``PUBLIC_MODE`` (env var) hardens the dashboard for an untrusted public/cloud
audience by hiding every control that writes SHARED server-side state — so many
concurrent viewers can't step on each other or take the app down. Per-browser
settings (theme, selected country, look-back windows, regime thresholds) are
localStorage and stay fully available; only shared-write surfaces are gated:

  * Settings → Data updates (the daily-import scheduler + "Update now")
  * Weight Audit / Weight History (importance editor writes YAML + the DB)
  * Workbench "save/delete view" (shared saved_views.json)

Set ``PUBLIC_MODE=1`` in the deployment environment. Off by default (the local
single-operator experience is unchanged). When on, configure the daily import
via env vars instead (see indicators/schedule_config.py: AUTO_IMPORT_*).
"""
from __future__ import annotations

import os

PUBLIC_MODE: bool = os.environ.get("PUBLIC_MODE", "").strip().lower() in (
    "1", "true", "yes", "on")

# Routes hidden from the public/cloud view — blocked even by direct URL.
#
# This set is now exactly the shared-STATE WRITERS. That is the whole criterion:
# a page belongs here when a visitor using it would change something every other
# visitor sees (the importance editor writes `{cc}_composites.yaml` and the
# `weight_change_log` table). Read-only pages do not, however unfinished.
#
# Valuations/Bubble Gauge and AI Capex Cycle were in this set until 2026-12-10
# and are now public, on the owner's instruction. Neither was ever gated for a
# licensing reason — `docs/ai_bubble_monitor_plan.md` §10.2 records that none of
# the AI-capex sources carries a licensing constraint, and the page was held
# back only until its caveat copy was settled, which §10.2 itself says to flip
# once done. Valuations was held back by preference, not constraint.
OPERATOR_ONLY_ROUTES = frozenset({"/weight-audit", "/weight-history"})
