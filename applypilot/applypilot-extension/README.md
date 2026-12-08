# ApplyPilot browser extension

Fills job application forms in Chrome (or Edge) from your ApplyPilot details. **It never presses Submit.**

## Install (developer mode)
1. Open `chrome://extensions` and switch on **Developer mode**.
2. Click **Load unpacked** and choose this `applypilot-extension` folder.
3. Pin the ApplyPilot icon, click it, and sign in (server address `http://localhost:8000`).

## Use
1. Tailor a resume in the web app for the job.
2. Open the job's application form, click the extension, pick that application, press **Fill this page**.
3. It fills name, email, phone, LinkedIn, GitHub, notice period and attaches the tailored PDF.
   Fields it is not allowed to guess (expected salary, "why this role", work authorization) are outlined
   yellow for you. A draft answer can be copied from the popup.
4. Check everything and press Submit yourself.

It only fills empty fields, only on the page you clicked it on, and only fields it can match by label.
Unusual forms may need manual help. It cannot get past sign-in walls or captchas, and it should not.
