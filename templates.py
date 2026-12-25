T = {}
T["base.html"] = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Shadow Tools Hub</title>
<link href="https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@600;700&family=IBM+Plex+Sans:wght@400;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/static/style.css"></head><body>
<header><a class="brand" href="/">Shadow Tools Hub</a><nav><a href="/#tools">Tools</a><a href="/#coming">Coming soon</a><a href="https://wa.me/{{wa}}" rel="noopener" target="_blank">Contact</a></nav></header>
<main>{% for m in get_flashed_messages() %}<p class="flash">{{m}}</p>{% endfor %}{% block body %}{% endblock %}</main>
<footer>Contact on WhatsApp: <a href="https://wa.me/{{wa}}">+92 333 8334093</a></footer>
<div id="dock"><section id="chat" hidden><h3>Ask about our tools</h3><div id="log" aria-live="polite"><p>Ask me what is available, what is coming, or how to install a tool.</p></div>
<form id="ask"><input id="q" maxlength="300" placeholder="Type your question" aria-label="Your question" required><button>Send</button></form></section>
<a class="btn wa" href="https://wa.me/{{wa}}" rel="noopener" target="_blank">WhatsApp</a><button id="toggle">Ask the bot</button></div>
<script src="/static/bot.js"></script></body></html>"""
T["home.html"] = """{% extends "base.html" %}{% block body %}
<section class="hero"><h1>Your tools. Your control. One download hub.</h1><p>Discover and download software and digital tools from Shadow Tools Hub.</p>
<form><input name="q" value="{{q}}" placeholder="Search tools" aria-label="Search tools"><select name="cat" aria-label="Category"><option value="">All categories</option>{% for c in cats %}<option {{'selected' if c==cat}}>{{c}}</option>{% endfor %}</select><button>Search</button></form></section>
{% macro row(t) %}<article><div><h3><a href="/tool/{{t.id}}">{{t.name}}</a></h3><p>{{t.short}}</p><small>{{t.category}} {% if t.version %}, version {{t.version}}{% endif %}{% if t.size %}, {{t.size|filesizeformat}}{% endif %}</small></div>
{% if t.status=='published' %}<a class="btn" href="/download/{{t.id}}">Download</a>{% else %}<span class="soon">Coming soon</span>{% endif %}</article>{% endmacro %}
<h2 id="tools">Available tools</h2>{% for t in tools %}{{row(t)}}{% else %}<p>No tools found.</p>{% endfor %}
<h2 id="coming">Coming soon</h2>{% for t in coming %}{{row(t)}}{% else %}<p>Nothing announced yet.</p>{% endfor %}{% endblock %}"""
T["tool.html"] = """{% extends "base.html" %}{% block body %}<h1>{{t.name}}</h1><p>{{t.short}}</p>
{% if t.status=='published' %}<a class="btn" href="/download/{{t.id}}">Download {{t.size|filesizeformat}}</a><p class="hash">SHA-256: {{t.sha256}}</p>{% else %}<p class="soon">Coming soon</p>{% endif %}
{% for label,key in [('Description','description'),('Version','version'),('System requirements','requirements'),('Installation','install'),('Changelog','changelog'),('License','license')] %}{% if t[key] %}<h2>{{label}}</h2><p class="pre">{{t[key]}}</p>{% endif %}{% endfor %}{% endblock %}"""
T["login.html"] = """{% extends "base.html" %}{% block body %}<h1>Owner sign in</h1><form method="post" class="stack"><input type="hidden" name="csrf" value="{{csrf()}}"><label>Password<input type="password" name="password" required></label><button>Sign in</button></form>{% endblock %}"""
T["admin.html"] = """{% extends "base.html" %}{% block body %}<div class="bar"><h1>Control center</h1><a class="btn" href="/admin/tool">Upload tool</a></div>
<div class="stats">{% for label,n in [('Total tools',tools|length),('Published',tools|selectattr('status','equalto','published')|list|length),('Coming soon',tools|selectattr('status','equalto','coming')|list|length),('Downloads',tools|sum(attribute='downloads'))] %}<div><b>{{n}}</b>{{label}}</div>{% endfor %}</div>
<p class="links"><a href="/admin/password">Change password</a><a href="/admin/backup">Download database backup</a></p>
<h2>Your tools</h2>{% set top = tools|map(attribute='downloads')|max if tools else 0 %}
{% for t in tools %}<article><div><h3>{{t.name}}</h3><small><span class="tag {{t.status}}">{{t.status}}</span> {{t.filename or 'No file'}} {% if t.size %}({{t.size|filesizeformat}}){% endif %}</small><br>
<meter min="0" max="{{top or 1}}" value="{{t.downloads}}"></meter> <small>{{t.downloads}} downloads</small></div>
<div class="acts"><a class="btn" href="/admin/tool/{{t.id}}">Edit</a>{% if t.status!='draft' %}<a href="/tool/{{t.id}}">View</a>{% endif %}
<form method="post" action="/admin/delete/{{t.id}}"><input type="hidden" name="csrf" value="{{csrf()}}"><label><input type="checkbox" name="confirm" value="yes" required>Confirm</label> <button class="danger">Delete</button></form></div></article>{% else %}<p>No tools yet. Press Upload tool to add your first one.</p>{% endfor %}
<h2>Recent activity</h2>{% for l in logs %}<p><small>{{l.at}} {{l.action}}</small></p>{% endfor %}
<form method="post" action="/admin/logout"><input type="hidden" name="csrf" value="{{csrf()}}"><button>Sign out</button></form>{% endblock %}"""
T["password.html"] = """{% extends "base.html" %}{% block body %}<h1>Change password</h1><form method="post" class="stack"><input type="hidden" name="csrf" value="{{csrf()}}">
<label>Current password<input type="password" name="current" required></label><label>New password (12+ characters)<input type="password" name="new" minlength="12" required></label><label>Repeat new password<input type="password" name="confirm" minlength="12" required></label><button>Save password</button></form><p><a href="/admin">Back to dashboard</a></p>{% endblock %}"""
T["edit.html"] = """{% extends "base.html" %}{% block body %}<h1>{{'Edit tool' if t else 'Add tool'}}</h1>
<form method="post" enctype="multipart/form-data" class="stack"><input type="hidden" name="csrf" value="{{csrf()}}">
{% for k,l in [('name','Name'),('category','Category'),('short','Short description'),('version','Version'),('license','License')] %}<label>{{l}}<input name="{{k}}" value="{{t[k] if t else ''}}"></label>{% endfor %}
{% for k,l in [('description','Full description'),('requirements','System requirements'),('install','Installation steps'),('changelog','Changelog')] %}<label>{{l}}<textarea name="{{k}}" rows="3">{{t[k] if t else ''}}</textarea></label>{% endfor %}
<label>Status<select name="status">{% for s in ['draft','published','coming'] %}<option {{'selected' if t and t.status==s}}>{{s}}</option>{% endfor %}</select></label>
<label>File {% if t and t.filename %}(current: {{t.filename}}){% endif %}<input type="file" name="file"><small>ZIP, 7Z, RAR, TAR, GZ, EXE, MSI, MSIX, APK, JAR, DEB, PDF, TXT, PY, PS1, BAT, SH</small></label><button>Save tool</button></form>{% endblock %}"""
