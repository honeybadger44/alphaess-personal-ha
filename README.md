# ARCHIVED — AlphaESS portal integration withdrawn

Withdrawn at the owner's request on 17 December 2026. Do not install or use this
portal integration. No further portal-integration development is authorized.

The integration stored the homeowner email/password in Home Assistant config-entry
data without application-level encryption. This trade-off was not adequately
explained before setup. The owner has rejected this approach.

Runtime integration files and HACS metadata have been removed from the default
branch. Historical source remains in Git history for audit; it is not endorsed for
installation. The GitHub repository is being archived. Archiving this repo does
not stop an already installed copy or remove credentials from Home Assistant.

## Remove the installed copy and credentials

1. In HA Settings -> Devices & services, delete every AlphaESS Personal entry.
   Disabling it or only removing its HACS download does not delete the config entry.
2. Remove AlphaESS Personal from HACS. For manual installs, remove only
   /config/custom_components/alphaess_personal after deleting the entry.
3. Restart HA to unload the module and any registered action/session held in memory.
4. Change your AlphaESS portal password. Use a sign-out-all-sessions function if
   available; do not assume password change alone revokes all existing sessions.
5. Backups/snapshots made while the entry existed may retain the old password.
   Treat them as sensitive; password rotation makes that old password obsolete.

The expected config-entry storage path is /config/.storage/core.config_entries.
Do not paste its contents or edit that file while HA is running. Deleting the
integration entry through the UI is the supported first step. If checking removal,
check only whether an alphaess_personal entry remains, without displaying secrets.

No live HA removal, credential deletion, password rotation or session revocation
has been performed from this development machine. No compromise is established by
the storage finding alone. Anyone able to read those config files or an accessible
backup could obtain the saved password.
