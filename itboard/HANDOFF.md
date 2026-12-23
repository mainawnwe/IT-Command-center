# Handoff: IT Department Board (give this file and the whole project to any AI or developer)
## Goal
Web app (Django REST + React/Vite, liquid glass style) for the IT department of a financial company
with branches and a main office. User writes Burmese or English; runs it on Ubuntu in VS Code.
It must record every IT asset from purchase to disposal and be searchable and exportable.
## Code
backend/core/models.py (models), api.py (generic CRUD, SPECS per category, search, export, files),
frontend/src/main.jsx (generic forms/tables, Infra SVG diagram), glass.css.
Inventory (Item) and network devices (Device) are separate.
## Done
Categories with own specs and image, network devices, infra diagram, any-type file upload,
Excel/Word/TXT/CSV export, PDF via browser print, stock out/transfer, repairs with receipt
confirmation, error log, users, software, databases, vendors, history, ping command.
## Not done
1. Partial stock out by quantity. 2. Roles/permissions, login rate limit, HTTPS, production server, backups.
3. Automatic ping schedule. 4. Drag-and-drop diagram layout. 5. User-defined categories/spec fields.
6. Full audit history (old values). 7. Burmese interface labels. 8. Browser testing.
## Rules
Keep existing data: add migrations, never recreate the database. No passwords stored in records.

## Update 4 (from the ChatGPT blueprint; its Copilot prompt is deliberately not followed)
Added: Command Center cards and alerts, grouped menu, helpdesk tickets, stock by quantity,
asset history, roles (IT Manager, Storekeeper, Technician; other staff read only).
Next: purchase requests and approvals, QR labels, maker-checker, audit old/new values, MFA,
branch-level access, PostgreSQL, deployment, backups, monitoring integration, reports.

## Update 5 (v5)
Added: light/dark liquid glass on data center background, new infra map and dashboard, reports,
purchase approval, asset QR, before/after audit, TOTP MFA, branch limits, PostgreSQL/Docker deploy, backup.
Not verified: browser look, Docker build, PostgreSQL run, backup restore.
Left: multi-level approvals, SNMP/bandwidth monitoring, notifications, Burmese UI, independent security review.

## Update 6 (v6)
Added: clear glass style, NetMap.jsx (drag to arrange, sites grid, zoom, remove/restore), Port model and panel,
`manage.py monitor --loop 60` (ping + SNMP v2c port status via snmpwalk, env SNMP_COMMUNITY).
Not verified: browser look, SNMP against real hardware. Left: SNMPv3, MAC table discovery, bandwidth graphs, alerts.
