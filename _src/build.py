"""
VaciF English static site builder.

Pure-Python (stdlib only). Reads page fragments from _src/pages/, wraps them in the shared
layout (head, header, footer, consultation form) and writes plain static HTML into ../site/.

    python _src/build.py

Page fragment format (pages/<path>.html):

    <!--
    title: Network Security Solutions
    description: Meta description (150-160 chars).
    vi: https://vacif.com/giai-phap-dich-vu-an-ninh-mang/
    nav: solutions
    cta: true
    -->
    ...body html...

Placeholders available inside fragments:
    {{root}}          relative path to site root ("" or "../")
    {{icon:NAME}}     inline SVG icon (see ICONS below)
"""
import hashlib, json, os, re, shutil, sys
from datetime import date
from html import escape

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.normpath(os.path.join(HERE, "..", "site"))
PAGES = os.path.join(HERE, "pages")

# ---------------------------------------------------------------- config
CONFIG = {
    "base_url": "https://vacif.com/en/",          # canonical base (trailing slash)
    "vi_home": "https://vacif.com/",
    "company": "VACIF Co., Ltd",
    "brand": "VaciF",
    "phone": "+84 28 7303 5399",
    "phone_href": "+842873035399",
    "emails": {"sales": "sales@vacif.com", "info": "info@vacif.com",
               "support": "support@vacif.com", "recruit": "recruit@vacif.com"},
    "hq": "70 Giai Phong Street, Tan Son Nhat Ward, Ho Chi Minh City, Vietnam",
    "rep": "10th Floor, Viet A Building, 9 Duy Tan Street, Cau Giay Ward, Hanoi, Vietnam",
    "hours": "Mon – Fri, 8:30 AM – 5:30 PM (GMT+7)",
    "linkedin": "https://www.linkedin.com/company/vacif/",
    "zalo": "https://zalo.me/84862308878",
    "web3forms_key": "c1f642d3-c410-4943-a042-3a71664d3693",  # get a free key at https://web3forms.com
    "profile_pdf": "",                             # e.g. "assets/files/VaciF-Company-Profile-EN.pdf"
}

NAV = {
    "solutions": {
        "label": "Solutions", "href": "solutions/",
        "items": [
            ("solutions/network-security.html", "Cybersecurity", "NGFW, IPS, EDR/XDR, 24/7 SOC", "shield"),
            ("solutions/data-protection.html", "Data Protection", "DLP, encryption, access control", "lock"),
            ("solutions/backup-recovery.html", "Backup & Disaster Recovery", "Immutable backup, RPO/RTO, DR", "refresh"),
            ("solutions/information-security.html", "Information Security", "SIEM, SOC, risk & compliance", "eye"),
            ("solutions/digital-infrastructure.html", "Digital Infrastructure", "Network, servers, Wi-Fi, CCTV", "server"),
            ("solutions/it-management-maintenance.html", "IT Management & Maintenance", "Managed IT services, 24/7 support", "cog"),
        ],
    },
    "services": {
        "label": "Services", "href": "services/",
        "items": [
            ("services/firewall-as-a-service.html", "Firewall Leasing", "Fully managed firewall subscription", "flame"),
            ("services/security-as-a-service.html", "Security Solution Leasing", "Multi-layer security on an OPEX model", "layers"),
            ("services/security-assessment.html", "Security Assessment & Pentesting", "VA, penetration testing, audits", "search"),
            ("services/vietnam-security-level-compliance.html", "Vietnam Security Level Compliance", "Information system security levels 1–5", "award"),
            ("services/iso-27001-consulting.html", "ISO/IEC 27001 Consulting", "ISMS design & certification readiness", "file"),
        ],
    },
    "products": {
        "label": "Partners & Products", "href": "products/",
        "items": [
            ("products/sophos.html", "Sophos", "", ""),
            ("products/fortinet.html", "Fortinet", "", ""),
            ("products/palo-alto-networks.html", "Palo Alto Networks", "", ""),
            ("products/check-point.html", "Check Point", "", ""),
            ("products/searchinform.html", "SearchInform", "", ""),
            ("products/zecurion.html", "Zecurion", "", ""),
            ("products/veeam.html", "Veeam", "", ""),
            ("products/acronis.html", "Acronis", "", ""),
            ("products/proxmox.html", "Proxmox", "", ""),
            ("products/vergeio.html", "VergeIO", "", ""),
            ("products/wasabi.html", "Wasabi", "", ""),
            ("products/allied-telesis.html", "Allied Network Technologies", "", ""),
        ],
    },
}

# Lucide-style 24x24 stroke icons
ICONS = {
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "shield-check": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
    "lock": '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "key": '<circle cx="7.5" cy="15.5" r="5.5"/><path d="m21 2-9.6 9.6"/><path d="m15.5 7.5 3 3L22 7l-3-3"/>',
    "refresh": '<path d="M21 12a9 9 0 0 1-15.5 6.2L3 16"/><path d="M3 12a9 9 0 0 1 15.5-6.2L21 8"/><path d="M21 3v5h-5"/><path d="M3 21v-5h5"/>',
    "eye": '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    "server": '<rect x="2" y="3" width="20" height="8" rx="2"/><rect x="2" y="13" width="20" height="8" rx="2"/><path d="M6 7h.01M6 17h.01"/>',
    "cog": '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
    "flame": '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.4-.5-2-1-3-1.1-2.1-.2-4 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.2.4-2.3 1-3.2.3 1.4 1.3 2.7 2.5 2.7z"/>',
    "layers": '<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "award": '<circle cx="12" cy="8" r="6"/><path d="M15.5 13 17 22l-5-3-5 3 1.5-9"/>',
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M9 13h6M9 17h6"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.7 4 3 9 3s9-1.3 9-3V5"/><path d="M3 12c0 1.7 4 3 9 3s9-1.3 9-3"/>',
    "cloud": '<path d="M17.5 19H9a7 7 0 1 1 6.7-9h1.8a4.5 4.5 0 1 1 0 9z"/>',
    "network": '<rect x="9" y="2" width="6" height="6" rx="1"/><rect x="2" y="16" width="6" height="6" rx="1"/><rect x="16" y="16" width="6" height="6" rx="1"/><path d="M5 16v-3h14v3M12 8v5"/>',
    "wifi": '<path d="M5 12.6a10 10 0 0 1 14 0"/><path d="M8.5 16.1a5 5 0 0 1 7 0"/><path d="M2 8.8a15 15 0 0 1 20 0"/><path d="M12 20h.01"/>',
    "camera": '<path d="M23 7 16 12l7 5z"/><rect x="1" y="5" width="15" height="14" rx="2"/>',
    "phone": '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/>',
    "mail": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 6-10 7L2 6"/>',
    "map-pin": '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0z"/><circle cx="12" cy="10" r="3"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><path d="M2 12h20"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8"/>',
    "headset": '<path d="M3 14h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-7a9 9 0 0 1 18 0v7a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3"/>',
    "chart": '<path d="M3 3v18h18"/><path d="m19 9-5 5-4-4-3 3"/>',
    "alert": '<path d="m21.7 18-8-14a2 2 0 0 0-3.4 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.7-3z"/><path d="M12 9v4M12 17h.01"/>',
    "zap": '<path d="M13 2 3 14h9l-1 8 10-12h-9z"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "check-circle": '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "handshake": '<path d="m11 17 2 2a1 1 0 1 0 3-3"/><path d="m14 14 2.5 2.5a1 1 0 1 0 3-3l-3.9-3.9a3 3 0 0 0-4.2 0l-.9.9a1 1 0 1 1-3-3l2.8-2.8a5.8 5.8 0 0 1 7.1-.9l.5.3a4 4 0 0 0 2.6.6H21"/><path d="m21 3 1 11h-2M3 3 2 14l6.5 6.5a1 1 0 1 0 3-3M3 4h8"/>',
    "building": '<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M9 22v-4h6v4M8 6h.01M16 6h.01M12 6h.01M12 10h.01M12 14h.01M16 10h.01M16 14h.01M8 10h.01M8 14h.01"/>',
    "factory": '<path d="M2 20a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8l-7 5V8l-7 5V4a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2z"/><path d="M17 18h1M12 18h1M7 18h1"/>',
    "bank": '<path d="M3 22h18M6 18v-7M10 18v-7M14 18v-7M18 18v-7M12 2l8 5H4z"/>',
    "truck": '<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2M15 18H9M19 18h2a1 1 0 0 0 1-1v-3.7a1 1 0 0 0-.2-.6l-3.5-4.3A1 1 0 0 0 17.5 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>',
    "heart": '<path d="M19 14c1.5-1.5 3-3.2 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.8 0-3 .5-4.5 2-1.5-1.5-2.7-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4 3 5.5l7 7z"/>',
    "store": '<path d="m2 7 4.4-4.4A2 2 0 0 1 7.8 2h8.4a2 2 0 0 1 1.4.6L22 7"/><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><path d="M2 7h20v2a3 3 0 0 1-5 2 3 3 0 0 1-5 0 3 3 0 0 1-5 0 3 3 0 0 1-5-2z"/>',
    "graduation": '<path d="M22 10 12 5 2 10l10 5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/>',
    "monitor": '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>',
    "cpu": '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/>',
    "hard-drive": '<path d="M22 12H2"/><path d="M5.5 5.1 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.5-6.9A2 2 0 0 0 16.8 4H7.2a2 2 0 0 0-1.7 1.1z"/><path d="M6 16h.01M10 16h.01"/>',
    "wallet": '<path d="M21 12V7H5a2 2 0 0 1 0-4h14v4"/><path d="M3 5v14a2 2 0 0 0 2 2h16v-5"/><path d="M18 12a2 2 0 0 0 0 4h4v-4z"/>',
    "trending": '<path d="m22 7-8.5 8.5-5-5L2 17"/><path d="M16 7h6v6"/>',
    "clipboard": '<rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="m9 14 2 2 4-4"/>',
    "bug": '<rect x="8" y="6" width="8" height="14" rx="4"/><path d="m19 7-3 2M5 7l3 2M19 19l-3-2M5 19l3-2M20 13h-4M4 13h4M10 4l1 2M14 4l-1 2"/>',
    "scale": '<path d="m16 16 3-8 3 8c-.9.7-1.9 1-3 1s-2.1-.3-3-1zM2 16l3-8 3 8c-.9.7-1.9 1-3 1s-2.1-.3-3-1z"/><path d="M7 21h10M12 3v18M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>',
    "arrow-right": '<path d="M5 12h14M12 5l7 7-7 7"/>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5M12 15V3"/>',
    "linkedin": '<path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-4 0v7h-4v-7a6 6 0 0 1 6-6z"/><rect x="2" y="9" width="4" height="12"/><circle cx="4" cy="4" r="2"/>',
    "message": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "chevron-down": '<path d="m6 9 6 6 6-6"/>',
    "menu": '<path d="M4 6h16M4 12h16M4 18h16"/>',
    "x": '<path d="M18 6 6 18M6 6l12 12"/>',
    "box": '<path d="M21 16V8a2 2 0 0 0-1-1.7l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.7l7 4a2 2 0 0 0 2 0l7-4a2 2 0 0 0 1-1.7z"/><path d="M3.3 7 12 12l8.7-5M12 22V12"/>',
    "fingerprint": '<path d="M2 12C2 6.5 6.5 2 12 2a10 10 0 0 1 8 4"/><path d="M5 19.5C5.5 18 6 15 6 12a6 6 0 0 1 .3-2"/><path d="M17.3 21.8c.1-.6.7-3.8.7-5.8"/><path d="M12 12c0 4-1 7-2.5 9.5"/><path d="M9 6.8A6 6 0 0 1 18 12c0 .5 0 1.3-.1 2"/><path d="M12 9a3 3 0 0 0-3 3c0 1.7-.3 4-1 6"/><path d="M22 16c.2-2 .1-5.4 0-6"/>',
}


def icon(name, cls="ico"):
    body = ICONS.get(name)
    if body is None:
        print(f"  ! unknown icon '{name}'", file=sys.stderr)
        body = ICONS["check-circle"]
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{body}</svg>')


# ---------------------------------------------------------------- layout parts
def topbar(r):
    c = CONFIG
    return f'''<div class="topbar">
  <div class="container topbar__inner">
    <p class="topbar__tagline">VaciF – Enterprise Network &amp; Cybersecurity Solutions in Vietnam</p>
    <div class="topbar__links">
      <a href="tel:{c["phone_href"]}">{icon("phone")}{c["phone"]}</a>
      <span class="topbar__mails">{icon("mail")}<a href="mailto:{c["emails"]["sales"]}">{c["emails"]["sales"]}</a> &amp; <a href="mailto:{c["emails"]["info"]}">{c["emails"]["info"]}</a></span>
    </div>
  </div>
</div>'''


def header(r, nav_key, vi_url):
    def mega(key, cols=False):
        sec = NAV[key]
        items = []
        for href, label, desc, ic in sec["items"]:
            if ic:
                items.append(f'<li><a class="mega__link" href="{r}{href}"><span class="mega__ico">{icon(ic)}</span>'
                             f'<span><strong>{escape(label)}</strong><small>{escape(desc)}</small></span></a></li>')
            else:
                items.append(f'<li><a class="mega__link mega__link--plain" href="{r}{href}">{escape(label)}</a></li>')
        cls = "mega mega--cols" if cols else "mega"
        active = ' is-active' if nav_key == key else ''
        return f'''<li class="nav__item has-mega{active}">
        <a class="nav__link" href="{r}{sec["href"]}" aria-haspopup="true" aria-expanded="false">{sec["label"]}{icon("chevron-down", "ico nav__caret")}</a>
        <div class="{cls}"><ul>{"".join(items)}</ul>
          <a class="mega__all" href="{r}{sec["href"]}">View all {sec["label"].lower()} {icon("arrow-right")}</a></div>
      </li>'''

    def simple(key, label, href):
        active = ' is-active' if nav_key == key else ''
        return f'<li class="nav__item{active}"><a class="nav__link" href="{r}{href}">{label}</a></li>'

    return f'''<header class="site-header" id="top">
  <div class="container header__inner">
    <a class="brand" href="{r}index.html" aria-label="VaciF home"><img src="{r}assets/images/logo/vacif-logo-white.png" alt="VaciF" width="132" height="66"></a>
    <nav class="nav" id="site-nav" aria-label="Main">
      <ul class="nav__list">
      {mega("solutions")}
      {mega("services")}
      {mega("products", cols=True)}
      {simple("about", "About Us", "about.html")}
      {simple("contact", "Contact", "contact.html")}
      </ul>
      <div class="nav__mobile-cta"><a class="btn btn--primary" href="#consult">Request Consultation</a></div>
    </nav>
    <div class="header__actions">
      <div class="lang" role="group" aria-label="Language">
        <span class="lang__opt is-current" aria-current="true">EN</span>
        <a class="lang__opt" href="{vi_url}" hreflang="vi" lang="vi">VI</a>
      </div>
      <a class="btn btn--light btn--sm header__cta" href="#consult">Get a Quote</a>
      <button class="nav-toggle" type="button" aria-controls="site-nav" aria-expanded="false" aria-label="Open menu">{icon("menu")}</button>
    </div>
  </div>
</header>'''


def consult(r):
    c = CONFIG
    sol = "".join(f'<option>{escape(l)}</option>' for _, l, _, _ in NAV["solutions"]["items"])
    ser = "".join(f'<option>{escape(l)}</option>' for _, l, _, _ in NAV["services"]["items"])
    return f'''<section class="consult" id="consult" aria-labelledby="consult-title">
  <div class="container consult__inner">
    <div class="consult__intro">
      <p class="eyebrow eyebrow--light">Talk to an expert</p>
      <h2 id="consult-title">Connect with VaciF specialists — the right solution for your business.</h2>
      <p>Tell us about your environment and goals. A VaciF engineer will get back to you within one business day with practical recommendations — in English or Vietnamese.</p>
      <ul class="consult__points">
        <li>{icon("check-circle")}Free initial assessment &amp; solution design</li>
        <li>{icon("check-circle")}Vendor-neutral advice across 20+ technology brands</li>
        <li>{icon("check-circle")}Local engineering teams in Ho Chi Minh City &amp; Hanoi</li>
      </ul>
      <img class="consult__art" src="{r}assets/images/illustrations/hero.webp" alt="" loading="lazy" width="560" height="380">
    </div>
    <form class="form card" data-form action="https://api.web3forms.com/submit" method="POST" novalidate>
      <input type="hidden" name="access_key" value="{c["web3forms_key"]}">
      <input type="hidden" name="subject" value="[vacif.com/en] New consultation request">
      <input type="hidden" name="from_name" value="VaciF English Website">
      <input type="checkbox" name="botcheck" class="hp" tabindex="-1" autocomplete="off">
      <div class="form__row">
        <label class="field"><span>Full name *</span><input name="name" required autocomplete="name"></label>
        <label class="field"><span>Company *</span><input name="company" required autocomplete="organization"></label>
      </div>
      <div class="form__row">
        <label class="field"><span>Business email *</span><input type="email" name="email" required autocomplete="email"></label>
        <label class="field"><span>Phone</span><input type="tel" name="phone" autocomplete="tel"></label>
      </div>
      <label class="field"><span>Area of interest</span>
        <select name="interest"><option value="">Select a topic…</option>
          <optgroup label="Solutions">{sol}</optgroup><optgroup label="Services">{ser}</optgroup>
          <option>Partner products / licensing</option><option>Other</option></select></label>
      <label class="field"><span>How can we help? *</span><textarea name="message" rows="4" required></textarea></label>
      <label class="check"><input type="checkbox" name="consent" required> <span>I agree to VaciF processing my data according to the <a href="{r}privacy-policy.html">Privacy Policy</a>.</span></label>
      <button class="btn btn--primary btn--block" type="submit">Send Request {icon("arrow-right")}</button>
      <p class="form__status" role="status" aria-live="polite"></p>
    </form>
  </div>
</section>'''


def footer(r):
    c = CONFIG
    def col(key):
        return "".join(f'<li><a href="{r}{h}">{escape(l)}</a></li>' for h, l, _, _ in NAV[key]["items"])
    year = date.today().year
    return f'''<footer class="site-footer">
  <div class="container footer__grid">
    <div class="footer__brand">
      <img src="{r}assets/images/logo/vacif-logo-white.png" alt="VaciF" width="150" height="75" loading="lazy">
      <p><strong>{c["company"]}</strong> — Focusing On Value. Cybersecurity, data protection and digital infrastructure partner for enterprises in Vietnam since 2018.</p>
      <div class="footer__social">
        <a href="{c["linkedin"]}" aria-label="LinkedIn" rel="noopener" target="_blank">{icon("linkedin")}</a>
        <a href="{c["zalo"]}" aria-label="Zalo" rel="noopener" target="_blank">{icon("message")}</a>
        <a href="mailto:{c["emails"]["info"]}" aria-label="Email">{icon("mail")}</a>
      </div>
    </div>
    <div><h3>Solutions</h3><ul>{col("solutions")}</ul></div>
    <div><h3>Services</h3><ul>{col("services")}</ul></div>
    <div class="footer__contact"><h3>Contact</h3>
      <ul>
        <li>{icon("phone")}<a href="tel:{c["phone_href"]}">{c["phone"]}</a></li>
        <li>{icon("mail")}<span>Sales: <a href="mailto:{c["emails"]["sales"]}">{c["emails"]["sales"]}</a><br>Support: <a href="mailto:{c["emails"]["support"]}">{c["emails"]["support"]}</a></span></li>
        <li>{icon("map-pin")}<span><strong>Head Office:</strong> {c["hq"]}</span></li>
        <li>{icon("map-pin")}<span><strong>Representative Office:</strong> {c["rep"]}</span></li>
        <li>{icon("clock")}<span>{c["hours"]}</span></li>
      </ul>
    </div>
  </div>
  <div class="footer__bottom">
    <div class="container footer__bottom-inner">
      <p>&copy; {year} {c["company"]}. All rights reserved.</p>
      <p><a href="{r}about.html">About</a> · <a href="{r}products/">Partners</a> · <a href="{r}privacy-policy.html">Privacy Policy</a> · <a href="{r}sitemap.xml">Sitemap</a> · <a href="{c["vi_home"]}" hreflang="vi">Tiếng Việt</a></p>
    </div>
  </div>
</footer>
<a class="to-top" href="#top" aria-label="Back to top">{icon("chevron-down")}</a>'''


def org_jsonld():
    c = CONFIG
    data = {
        "@context": "https://schema.org", "@type": "Organization",
        "name": c["company"], "alternateName": "VaciF", "url": c["base_url"],
        "logo": c["base_url"] + "assets/images/logo/favicon-192.png", "foundingDate": "2018",
        "slogan": "Focusing On Value", "email": c["emails"]["info"], "telephone": c["phone"],
        "address": [
            {"@type": "PostalAddress", "streetAddress": "70 Giai Phong Street, Tan Son Nhat Ward",
             "addressLocality": "Ho Chi Minh City", "addressCountry": "VN"},
            {"@type": "PostalAddress", "streetAddress": "10th Floor, Viet A Building, 9 Duy Tan Street, Cau Giay Ward",
             "addressLocality": "Hanoi", "addressCountry": "VN"}],
        "contactPoint": [{"@type": "ContactPoint", "telephone": c["phone"], "contactType": "sales",
                          "email": c["emails"]["sales"], "availableLanguage": ["English", "Vietnamese"]},
                         {"@type": "ContactPoint", "telephone": c["phone"], "contactType": "technical support",
                          "email": c["emails"]["support"], "availableLanguage": ["English", "Vietnamese"]}],
        "sameAs": [c["linkedin"], c["vi_home"]],
    }
    return json.dumps(data, ensure_ascii=False)


def page_html(meta, body, rel_out):
    depth = rel_out.count("/")
    r = "../" * depth
    c = CONFIG
    url_path = rel_out[:-len("index.html")] if rel_out.endswith("index.html") else rel_out
    canonical = c["base_url"] + url_path
    vi = meta.get("vi") or c["vi_home"]
    title = meta["title"]
    full_title = title if "VaciF" in title else f"{title} | VaciF"
    desc = meta.get("description", "")
    og_img = c["base_url"] + meta.get("og_image", "assets/images/illustrations/hero.webp")
    body = body.replace("{{root}}", r)
    body = re.sub(r"\{\{icon:([a-z0-9-]+)\}\}", lambda m: icon(m.group(1)), body)
    cta = "" if str(meta.get("cta", "true")).lower() == "false" else consult(r)
    robots = '<meta name="robots" content="noindex">\n' if meta.get("noindex") else ""
    extra_ld = ""
    if depth or rel_out != "index.html":
        crumbs = [{"@type": "ListItem", "position": 1, "name": "Home", "item": c["base_url"]}]
        if meta.get("parent"):
            p_name, p_href = meta["parent"].split("|")
            crumbs.append({"@type": "ListItem", "position": 2, "name": p_name, "item": c["base_url"] + p_href})
        crumbs.append({"@type": "ListItem", "position": len(crumbs) + 1, "name": meta.get("crumb", title), "item": canonical})
        extra_ld = ('\n<script type="application/ld+json">' +
                    json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": crumbs},
                               ensure_ascii=False) + "</script>")
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(full_title)}</title>
<meta name="description" content="{escape(desc)}">
{robots}<link rel="canonical" href="{canonical}">
<link rel="alternate" hreflang="en" href="{canonical}">
<link rel="alternate" hreflang="vi" href="{vi}">
<link rel="alternate" hreflang="x-default" href="{vi}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="VaciF">
<meta property="og:title" content="{escape(full_title)}">
<meta property="og:description" content="{escape(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og_img}">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#2017ed">
<link rel="icon" href="{r}assets/images/logo/favicon-32.png" sizes="32x32">
<link rel="icon" href="{r}assets/images/logo/favicon-192.png" sizes="192x192">
<link rel="apple-touch-icon" href="{r}assets/images/logo/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{r}assets/css/style.css?v={CSS_VER}">
<script>document.documentElement.classList.add('js');</script>
<script type="application/ld+json">{org_jsonld()}</script>{extra_ld}
</head>
<body class="page-{meta.get("nav", "page")}">
<a class="skip-link" href="#main">Skip to content</a>
{topbar(r)}
{header(r, meta.get("nav", ""), vi)}
<main id="main">
{body}
{cta}
</main>
{footer(r)}
<script src="{r}assets/js/main.js?v={JS_VER}" defer></script>
</body>
</html>
'''


def parse(path):
    raw = open(path, encoding="utf-8").read()
    m = re.match(r"\s*<!--(.*?)-->\s*", raw, re.S)
    meta = {}
    if m:
        for line in m.group(1).strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        raw = raw[m.end():]
    return meta, raw


def build():
    CSS_PARTS = ["tokens.css", "base.css", "layout.css", "components.css", "pages.css"]
    css_dir = os.path.join(SITE, "assets", "css")
    bundle = []
    for part in CSS_PARTS:
        p = os.path.join(css_dir, part)
        if os.path.exists(p):
            bundle.append(f"/* ===== {part} ===== */\n" + open(p, encoding="utf-8").read())
    bundle_css = "\n".join(bundle)
    open(os.path.join(css_dir, "style.css"), "w", encoding="utf-8").write(bundle_css)
    global CSS_VER, JS_VER
    CSS_VER = hashlib.md5(bundle_css.encode("utf-8")).hexdigest()[:8]
    js_path = os.path.join(SITE, "assets", "js", "main.js")
    JS_VER = hashlib.md5(open(js_path, "rb").read()).hexdigest()[:8]

    urls = []
    for dirpath, _, files in os.walk(PAGES):
        for f in sorted(files):
            if not f.endswith(".html"):
                continue
            src = os.path.join(dirpath, f)
            rel = os.path.relpath(src, PAGES).replace(os.sep, "/")
            meta, body = parse(src)
            out = os.path.join(SITE, rel)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, "w", encoding="utf-8").write(page_html(meta, body, rel))
            if not meta.get("noindex"):
                path = rel[:-len("index.html")] if rel.endswith("index.html") else rel
                urls.append(path)
            print("built", rel)

    today = date.today().isoformat()
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in sorted(urls, key=lambda x: (x.count("/"), x)):
        pr = "1.0" if u == "" else ("0.8" if u.endswith("/") or u.count("/") == 0 else "0.7")
        sm.append(f"  <url><loc>{CONFIG['base_url']}{u}</loc><lastmod>{today}</lastmod><priority>{pr}</priority></url>")
    sm.append("</urlset>")
    open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(sm) + "\n")
    open(os.path.join(SITE, "robots.txt"), "w", encoding="utf-8").write(
        f"User-agent: *\nAllow: /\n\nSitemap: {CONFIG['base_url']}sitemap.xml\n")
    print(f"\n{len(urls)} indexable pages -> {SITE}")


if __name__ == "__main__":
    build()
