# Install version 0.3.0 — read-only login and telemetry

Version 0.3.0. Requires Home Assistant 2025.12 or newer and your normal AlphaESS
homeowner portal email/password. This is different from a developer AppID/AppSecret
or inverter registration key. This version adds the explicit fixed charge test described in [CHARGE-TEST.md](CHARGE-TEST.md). No schedules are edited.
Login/session renewal uses POST; discovery and battery status use GET.

## 1. Upload this repo to GitHub for HACS

HACS needs a **public GitHub repository**. It cannot install from this local folder,
a private repo or a ZIP uploaded to HA. Personal use does not require supporting
other people. If you want the code private, use the manual-install method below.

The prepared metadata targets `honeybadger44/alphaess-personal-ha`. This destination
has not been created/published by this build. If using another account/repo name,
edit `documentation`, `issue_tracker` and `codeowners` in
`custom_components/alphaess_personal/manifest.json` before uploading.

### Easiest: GitHub website

1. Create a GitHub repository named `alphaess-personal-ha`, under your account,
   visibility **Public**. Leave GitHub's README, licence and .gitignore options off.
2. Extract `dist/alphaess-personal-ha-0.3.0-source.zip` on your PC.
3. In the empty GitHub repo, choose **uploading an existing file** (or **Add file →
   Upload files**). Drag in the extracted contents, including complete
   `custom_components` and `brand` folders, `hacs.json`, `README.md` and `LICENSE`.
   Upload the **extracted files/folders**, not the ZIP. Commit the upload.
4. Verify these paths are at the repo root:

   ```text
   custom_components/alphaess_personal/manifest.json
   custom_components/alphaess_personal/__init__.py
   custom_components/alphaess_personal/config_flow.py
   custom_components/alphaess_personal/client.py
   custom_components/alphaess_personal/coordinator.py
   custom_components/alphaess_personal/sensor.py
   custom_components/alphaess_personal/telemetry.py
   custom_components/alphaess_personal/diagnostics.py
   custom_components/alphaess_personal/const.py
   custom_components/alphaess_personal/strings.json
   custom_components/alphaess_personal/translations/en.json
   custom_components/alphaess_personal/brand/icon.png
   brand/icon.png
   hacs.json
   README.md
   LICENSE
   ```

There must be no extra enclosing project folder above `custom_components`.
The source ZIP excludes `.git`, `.venv`, private notes and credentials.
Releases/tags are optional; HACS can use the repo's default branch.

### Alternative: Git push

After creating the empty repo above, use PowerShell:

```powershell
Set-Location 'C:\dev\local-alphaess-control\alphaess-personal-ha'
git remote add origin https://github.com/honeybadger44/alphaess-personal-ha.git
git push -u origin HEAD:main
```

If origin already exists, check `git remote -v` instead of adding it again.
Authenticate to your own GitHub account when prompted. Make `main` the GitHub
default branch if necessary. Upload **this nested repo only**, not the parent
research project, which contains private site configuration and captures.

## 2. Install through HACS

1. Open HACS in HA → three-dot menu → **Custom repositories**.
2. Add `https://github.com/honeybadger44/alphaess-personal-ha` (or your chosen URL),
   category **Integration**.
3. Find **AlphaESS Personal** and choose **Download**.
4. Restart Home Assistant, then refresh your browser.
5. Open **Settings → Devices & services → Add integration** → **AlphaESS Personal**.

If absent, verify `/config/custom_components/alphaess_personal/manifest.json`
exists directly at that path, then restart. HACS downloads the code; account setup
happens separately in Devices & services. Never run pip commands in your live HA.

## 3. Login and assign master/follower

1. Enter your normal homeowner portal email/password.
2. Select the site containing both ESS units. Options show site name, ID and unit
   count. This integration checks that both serials belong to the selected site.
3. Choose **Master inverter serial** from the discovered list.
4. Choose a different serial as **Follower inverter serial**. Check against the
   AlphaESS app's Devices view or physical labels. These are **inverter serials**,
   not dongle serials or MAC addresses.
5. Submit. Site telemetry is checked before finishing.

HA then shows three devices:

- **AlphaESS Battery System**: combined site readings.
- **AlphaESS Master (assigned)**: selected inverter identity/serial.
- **AlphaESS Follower (assigned)**: selected inverter identity/serial.

Role assignment labels HA devices; it does not change the inverters' physical
roles. This milestone has no invented per-unit SOC/power endpoints. Readings belong
to the **entire portal site**, including any extra ESS in it. Selecting two roles
does not filter that backend total; never add the follower to it again.

If one unit is missing, check the selected account/site in the portal. This
integration does not bind accounts/devices. To correct roles in v0.3.0, remove
only this **AlphaESS Personal** entry and add it again with correct selections.
That removes HA's entry/devices; it does not unbind or reconfigure batteries.

## 4. Live readings and updating

Version 0.3.0 shows solar, battery, grid and home power in W, battery SOC, derived
battery state and grid connection. Portal status, Last measurement and Last portal
response are diagnostics. Battery power is positive when discharging, negative
when charging and zero when idle. Grid sign remains the portal convention.
Solar zero is preserved, not corrected or replaced by a guessed value.

Last measurement comes from power.observedAt. Last portal response is retrieval
time. Live readings become unavailable if the measurement time is missing,
invalid, more than 60 seconds ahead, or older than max(180 seconds, three poll
intervals). Timestamp diagnostics remain visible after a successful response so
you can see when cloud data is stale. Missing/invalid values never become zero.

Mode, installed capacity and backup reserve are absent from real-status; they
are deferred until a verified source is available.

To update: HACS -> AlphaESS Personal -> Redownload, then restart HA. Keep the
existing entry and master/follower assignments. New sensors appear under AlphaESS
Battery System. Grid/home entries disabled by the integration are enabled on
upgrade; anything you explicitly disabled yourself remains disabled. Enable those
manually in the device's entity list if desired.

Default polling remains 60 seconds, configurable to 30-900 seconds in the entry's
Configure/Options dialog. These are cloud observations, not a continuous local
stream. Compare the portal Whole Home view at the same time. Version 0.3.0 additionally exposes only the fixed, manually invoked charge test.

## Manual installation — no public GitHub repo needed

1. Extract `dist/alphaess-personal-ha-0.3.0-manual-install.zip` on your PC.
2. Using your normal HA file access (for example Samba or Studio Code Server), copy
   `custom_components/alphaess_personal` into `/config/custom_components/alphaess_personal`.
3. Verify manifest.json is directly inside that folder, not one level deeper.
4. Restart HA, refresh the browser and follow step 3 through **Add integration**.

Do not upload the ZIP into HACS; it expects a GitHub URL. HA core provides the
aiohttp and cryptography dependencies; no additional hardware or YAML is needed.

## Troubleshooting/removal

- Authentication rejected: verify homeowner portal credentials, not developer keys.
- Cannot read portal: can be network, rate limiting or unsupported schema. It does
  not establish a device settings problem. Wait before retrying.
- Unsupported telemetry: download this integration's diagnostics from the entry
  menu. They contain field names/types and status flags, not raw account responses,
  credentials, tokens or site/serial values. Share them for debugging.
- Unit labels but no sensors: combined readings live under **AlphaESS Battery System**.
- Unexpected power: compare Whole Home at the same time. Unresolved physical
  metering cannot be corrected by guessing software totals.

Keep the old integration while comparing. The domains differ, so they can coexist.
Use a separate card initially; avoid duplicate energy sources in HA's Energy dashboard.
Removing the AlphaESS Personal entry stops polling without battery/cloud changes.
Then remove the HACS download or manual folder if desired.

## Verification boundary

Tests use fake portal traffic and real HA Python classes. The build has not logged
into your account or loaded this into your HA instance. First installation is the
account-specific commissioning check; private portal APIs may differ or change.

Sources: [HACS layout](https://hacs.xyz/docs/publish/integration/) and
[private repository limitation](https://hacs.xyz/docs/faq/private_repositories/).
