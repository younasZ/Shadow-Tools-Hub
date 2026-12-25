# Put it online (PythonAnywhere, free plan)
Free plan: 512 MB disk, and the site expires after 1 month unless you log in and renew it.

1. Create an account at pythonanywhere.com. Your address will be USERNAME.pythonanywhere.com.
2. Files tab: upload shadow-tools-hub.zip to your home folder.
3. Consoles tab, open Bash:

       unzip shadow-tools-hub.zip -d hub
       python3.13 -m venv venv
       venv/bin/pip install -r hub/requirements.txt
       venv/bin/python hub/app.py set-password

4. Web tab: Add a new web app, Manual configuration, Python 3.13.
5. Set Virtualenv to /home/USERNAME/venv
6. Open the WSGI configuration file, delete everything, paste (change USERNAME):

       import os, sys
       sys.path.insert(0, "/home/USERNAME/hub")
       os.environ["HTTPS"] = "1"
       from app import app as application

7. Turn on Force HTTPS, then press Reload.
8. Owner panel: https://USERNAME.pythonanywhere.com/admin

Upload limit is 90 MB per file (set MAX_MB in the WSGI file to change it, within your host's limits).
To update: upload the new zip, run `unzip -o shadow-tools-hub.zip -d hub`, then press Reload. Your data folder is kept.
Forgot your password? Run `venv/bin/python hub/app.py set-password`.
