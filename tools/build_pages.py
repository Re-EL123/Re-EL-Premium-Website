#!/usr/bin/env python3
"""Build the secondary pages from index.html.

Every page shares the loader, nav, mobile menu, footer, cursor and script
tags that already exist on the homepage; this module slices that chrome out
of index.html rather than duplicating it, so a change to the header is
propagated to every page the next time you run it.

    python3 tools/build_pages.py
"""
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://www.re-el.co.za"
TODAY = date.today().isoformat()
SRC = (ROOT / "index.html").read_text(encoding="utf-8")


def between(a, b, src=SRC):
    i = src.index(a)
    return src[i:src.index(b, i)]


# --------------------------------------------------------------------------
# chrome lifted from index.html
# --------------------------------------------------------------------------
HEAD_BASE = SRC[:SRC.index("<title>")]
HEAD_ICONS = between("<!-- Icons / app -->", "<!-- Open Graph -->")
ASSETS = between("<!-- Fonts", "<!-- Structured data -->")
BODY_PRE = between("<body>", "<!-- ================= NAV ================= -->")
NAV = between("<!-- ================= NAV ================= -->", "<main id=\"home\">")
FOOTER = between("<!-- ================= FOOTER ================= -->", "<!-- Scripts -->")
SCRIPTS = between("<!-- Scripts -->", "</body>")


def localize(h):
    """Root-relative asset paths + section links that point at the homepage."""
    h = h.replace('href="assets/', 'href="/assets/')
    h = h.replace('src="assets/', 'src="/assets/')
    h = re.sub(r'href="#(?!main\b)', 'href="/#', h)
    # on a subpage the skip link must target this page's <main>
    h = h.replace('href="/#home">Skip to main content', 'href="#main">Skip to main content')
    return h


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def esc(t):
    return (t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def meta(name, content, prop=False):
    k = "property" if prop else "name"
    return f'<meta {k}="{name}" content="{esc(content)}" />'


def breadcrumb_ld(path, trail):
    items = [{"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"}]
    for pos, (name, href) in enumerate(trail, start=2):
        items.append({"@type": "ListItem", "position": pos, "name": name,
                      "item": SITE + href})
    return {
        "@type": "BreadcrumbList",
        "@id": f"{SITE}{path}#breadcrumb",
        "itemListElement": items,
    }


def organization_ld():
    """The same entity as the homepage graph, defined on every page."""
    return {
        "@type": ["Organization", "LocalBusiness"],
        "@id": SITE + "/#organization",
        "name": "Re-EL Branding & Technologies",
        "alternateName": "Re-EL",
        "url": SITE + "/",
        "description": "Re-EL designs, builds and supports software, web, automation, integration and AI solutions that turn business problems into scalable technology.",
        "logo": {"@type": "ImageObject", "url": SITE + "/assets/img/icon-512.png",
                 "width": 512, "height": 512},
        "image": SITE + "/assets/img/og-image.png",
        "email": "info@re-el.co.za",
        "telephone": "+27-81-386-4024",
        "priceRange": "R1,500+",
        # Re-EL publishes no public street address. Add a PostalAddress here
        # if there is ever a premises customers can actually visit.
        "areaServed": {"@type": "Country", "name": "South Africa"},
        "sameAs": [
            "https://github.com/Re-EL123",
            "https://www.google.com/maps/place/?q=place_id:ChIJGewHGuZDoSIRIAemzCgvq78",
        ],
    }


def website_ld():
    return {
        "@type": "WebSite",
        "@id": SITE + "/#website",
        "url": SITE + "/",
        "name": "Re-EL",
        "inLanguage": "en-ZA",
        "publisher": {"@id": SITE + "/#organization"},
    }


def crumbs(trail):
    """trail = [(label, href), ...] without Home."""
    out = ['<nav class="breadcrumb container" aria-label="Breadcrumb"><ol>']
    out.append('<li><a href="/">Home</a></li>')
    for i, (label, href) in enumerate(trail):
        last = i == len(trail) - 1
        if last:
            out.append(f'<li><span aria-current="page">{esc(label)}</span></li>')
        else:
            out.append(f'<li><a href="{href}">{esc(label)}</a></li>')
    out.append("</ol></nav>")
    return "\n".join(out)


def cards(items):
    out = ['<div class="card-grid">']
    for kicker, title, text, href in items:
        out.append(
            f'  <a class="info-card" href="{href}" data-reveal data-hover>\n'
            f'    <span class="card-kicker">{esc(kicker)}</span>\n'
            f'    <h3>{esc(title)}</h3>\n'
            f'    <p>{esc(text)}</p>\n'
            f'    <span class="card-arrow">View &rarr;</span>\n'
            f'  </a>'
        )
    out.append("</div>")
    return "\n".join(out)


def page(path, title, description, body, ld_nodes, og_type="website"):
    """Assemble a complete HTML document."""
    canonical = SITE + path

    # Generated pages share the homepage's nav and footer. Put their content
    # on the same light palette by reusing the homepage's .section-light.
    body = body.replace('<section class="section section-dark">',
                        '<section class="section section-light section-dark">')
    body = body.replace('<section class="section">',
                        '<section class="section section-light">')

    graph = [organization_ld(), website_ld()]
    for node in ld_nodes:
        graph.append(node)
    webpage = next((n for n in graph if n.get("@type") == "WebPage"), None)
    if webpage is None:
        graph.append({
            "@type": "WebPage",
            "@id": canonical + "#webpage",
            "url": canonical,
            "name": title,
            "dateModified": TODAY,
            "inLanguage": "en-ZA",
            "isPartOf": {"@id": SITE + "/#website"},
            "about": {"@id": SITE + "/#organization"},
        })
    else:
        webpage.setdefault("dateModified", TODAY)

    head = [
        HEAD_BASE,
        f"<title>{esc(title)}</title>",
        meta("description", description),
        meta("author", "Re-EL Branding & Technologies"),
        meta("robots", "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1"),
        f'<link rel="canonical" href="{canonical}" />',
        meta("theme-color", "#000000"),
        meta("color-scheme", "light dark"),
        "",
        localize(HEAD_ICONS),
        "<!-- Open Graph -->",
        meta("og:type", og_type, prop=True),
        meta("og:locale", "en_ZA", prop=True),
        meta("og:site_name", "Re-EL Branding & Technologies", prop=True),
        meta("og:title", title, prop=True),
        meta("og:description", description, prop=True),
        meta("og:url", canonical, prop=True),
        meta("og:image", f"{SITE}/assets/img/og-image.png", prop=True),
        meta("og:image:type", "image/png", prop=True),
        meta("og:image:width", "1200", prop=True),
        meta("og:image:height", "630", prop=True),
        meta("og:image:alt", "Re-EL. Technology that moves businesses forward.", prop=True),
        "",
        "<!-- Twitter -->",
        meta("twitter:card", "summary_large_image"),
        meta("twitter:title", title),
        meta("twitter:description", description),
        meta("twitter:image", f"{SITE}/assets/img/og-image.png"),
        meta("twitter:image:alt", "Re-EL. Technology that moves businesses forward."),
        "",
        localize(ASSETS),
        "<!-- Structured data -->",
        '<script type="application/ld+json">',
        json.dumps({"@context": "https://schema.org", "@graph": graph},
                   ensure_ascii=False, indent=2),
        "</script>",
        "</head>",
    ]
    doc = [
        "\n".join(head),
        localize(BODY_PRE),
        localize(NAV),
        body,
        localize(FOOTER),
        localize(SCRIPTS),
        "</body>",
        "</html>",
        "",
    ]
    out = ROOT / path.lstrip("/")
    if path.endswith("/"):
        out = out / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(doc), encoding="utf-8")
    return out


def service_icon(name):
    m = re.search(
        r'(<svg[^>]*>.*?</svg>)\s*<h3>' + re.escape(name) + r"</h3>",
        SRC, re.S)
    return m.group(1) if m else ""


def work_icon(marker):
    """SVG inside the work-visual block whose class matches the marker slug.
    Videos were replaced by animated icons (V2.1), so look up by class, not media."""
    slug_map = {
        "work-clockkit-poster.jpg": "wv-clockkit",
        "work-rev-poster.jpg": "wv-rev",
        "work-chatre-poster.jpg": "wv-chatre",
        "work-webstudio-poster.jpg": "wv-webstudio",
    }
    cls = slug_map.get(marker, "")
    if cls:
        m = re.search(r'<div class="work-visual ' + re.escape(cls) + r'">(.*?)<div class="work-info">', SRC, re.S)
        if m:
            svg = re.search(r"(<svg[^>]*>.*?</svg>)", m.group(1), re.S)
            if svg:
                return svg.group(1)
    m = re.search(r'<div class="work-visual[^"]*"><svg[^>]*>.*?</svg>', SRC, re.S)
    if m:
        svg = re.search(r"(<svg[^>]*>.*?</svg>)", m.group(0), re.S)
        return svg.group(1) if svg else ""
    return ""


# --------------------------------------------------------------------------
# content
# --------------------------------------------------------------------------
SERVICES = [
    dict(
        slug="software-development", name="Software",
        title="Custom Software Development in South Africa | Re-EL",
        desc="Custom platforms, business systems and internal tools built around how your company actually works. Designed, engineered and supported by Re-EL.",
        lead="Custom platforms, business systems and internal tools built around how your company actually works.",
        intro=[
            "Most businesses do not need another off-the-shelf product with a subscription attached. They need a system that matches the way their team already works: the same approvals, the same naming and the same exceptions, without forcing everyone to bend to somebody else's roadmap.",
            "Re-EL designs and builds that system end to end: the data model, the business logic, the interface and the deployment. You own the result.",
        ],
        includes=[
            ("Business systems", "Order, stock, job, case and reporting systems shaped around your existing process."),
            ("Internal tools", "Admin consoles, dashboards and operational tooling that replace spreadsheet chains."),
            ("Customer-facing platforms", "Portals, self-service areas and account experiences with authentication and roles."),
            ("Data & reporting", "Structured storage, audit trails and reporting views that answer real questions."),
        ],
        related_note="Scope, complexity and requirements drive the estimate. Applications start at R5,000.",
        related=["custom-software-vs-off-the-shelf", "website-cost-south-africa"],
    ),
    dict(
        slug="web-development", name="Web Development",
        h1="Web Development Company in South Africa",
        title="Web Development Company in South Africa | Re-EL",
        desc="Corporate websites, landing pages and web apps engineered for performance, accessibility and conversion by Re-EL.",
        lead="Corporate websites, landing pages and web apps engineered for performance and conversion.",
        intro=[
            "A website is usually the first thing a buyer checks before they contact you, and the slowest, least maintained thing in the business. We build sites that load quickly, read clearly and hold up. The technical foundations are the same ones we use for applications.",
            "Every build ships with semantic markup, real accessibility affordances, self-hosted assets and structured data, so the page works for people and for search engines.",
            "That is what a web development company in South Africa should deliver: a fast, accessible site that is supported after launch, not a template that ages the moment it ships.",
        ],
        includes=[
            ("Corporate websites", "Multi-section marketing sites with a CMS-ready structure and consistent design system."),
            ("Landing pages", "Focused single-purpose pages built to convert a specific campaign or offer."),
            ("Web applications", "Interactive, stateful products that behave like software rather than a brochure."),
            ("Performance & SEO", "Core Web Vitals, semantic headings, metadata and schema markup built in from the start."),
        ],
        related_note="Websites start at R2,500.",
        related=["website-cost-south-africa", "choose-web-development-company-south-africa"],
    ),
    dict(
        slug="automation", name="Automation",
        title="Workflow Automation Services South Africa | Re-EL",
        desc="Remove repetitive manual work with workflow automation connected directly to your systems. Built and maintained by Re-EL.",
        lead="Remove repetitive manual work with workflow automation connected directly to your systems.",
        intro=[
            "If a person is copying data between two tools, re-typing an email that follows the same template every week, or chasing an approval that lives in someone's inbox, that is a machine doing a human's job badly.",
            "We map the workflow first, then automate the parts that add no judgement. Where a human decision belongs, it stays with a human. The system just stops making them do the typing.",
        ],
        includes=[
            ("Process automation", "Scheduled and event-driven jobs that move data, generate documents and trigger hand-offs."),
            ("Approvals & notifications", "Routed approvals with a clear record of who acted, when and why."),
            ("Document generation", "Quotes, invoices, reports and CVs produced from structured input instead of copy-paste."),
            ("System-to-system sync", "Keeping records consistent across the tools you already pay for."),
        ],
        related_note="Automation projects start at R1,500.",
        related=["custom-software-vs-off-the-shelf"],
    ),
    dict(
        slug="api-integration", name="API & Integration",
        title="API & System Integration Services | Re-EL",
        desc="Connect payments, CRMs, databases and third-party services to the systems you run. Integration work by Re-EL.",
        lead="Connect the tools you already use: payments, CRMs, databases and third-party services.",
        intro=[
            "Businesses rarely suffer from having too few tools. They suffer from the gap between them: the sale is in one system, the invoice in another, and the truth lives in somebody's memory.",
            "We close that gap. Re-EL builds the integrations, the webhooks and the glue code, with retries, logging and failure handling so that a broken third-party call does not quietly lose your data.",
        ],
        includes=[
            ("Payment integration", "Gateway integration for online payments and reconciliation against your own records."),
            ("CRM & marketing tools", "Two-way synchronisation so a lead entered once is correct everywhere."),
            ("Database integration", "Reporting and operational access to the data already sitting in your systems."),
            ("Third-party APIs", "Shipping, accounting, communications and any service with a documented API."),
        ],
        related_note="Integration work is quoted per connection. Applications start at R5,000.",
        related=["custom-software-vs-off-the-shelf"],
    ),
    dict(
        slug="tech-support", name="Tech Support",
        title="Website & Software Maintenance South Africa | Re-EL",
        desc="Ongoing maintenance, bug fixing and optimisation for the software and websites you already run. Support from Re-EL.",
        lead="Ongoing maintenance, bug fixing and optimisation. Technology does not stop at deployment.",
        intro=[
            "Deployment is not the end of a project; it is the point at which the system starts taking real load from real users. Things drift. Dependencies age, browsers change, content goes stale, and small bugs surface once a hundred people are using the thing.",
            "Our support engagement keeps the system healthy: monitoring, fixes, updates and incremental improvements on a predictable monthly basis.",
        ],
        includes=[
            ("Bug fixing", "Reproducing, diagnosing and resolving defects reported by your team or your customers."),
            ("Maintenance", "Dependency updates, security patches, browser compatibility and content changes."),
            ("Optimisation", "Performance, conversion and accessibility improvements measured against real usage."),
            ("Continuous improvement", "Small, regular releases so the product keeps moving instead of piling up."),
        ],
        related_note="Support starts at R2,500 per month.",
        related=["choose-web-development-company-south-africa"],
    ),
    dict(
        slug="ui-ux-design", name="UI / UX Design",
        h1="UI/UX Design Services in South Africa",
        title="UI/UX Design Services South Africa | Re-EL",
        desc="Interfaces designed around real users: clear, fast and trustworthy UI and UX design from Re-EL.",
        lead="Interfaces designed around real users, built to feel fast, clear and trustworthy.",
        intro=[
            "Design here is not decoration applied after the fact. Interface decisions decide whether a form gets completed, whether an operator finds the right record, and whether anyone trusts the numbers on the dashboard.",
            "We design in the browser as well as on the canvas, so what is approved is what ships, including the empty states, the error states and the keyboard behaviour nobody screenshots.",
            "Our UI/UX design services cover interface design, user flows and prototyping for South African businesses that need a product people can actually use.",
        ],
        includes=[
            ("Interface design", "Component libraries, layout systems and visual language built from your brand, not a theme."),
            ("User experience", "Flows, information architecture and interaction models shaped around how the task is really done."),
            ("Prototyping", "Clickable, testable prototypes used to settle arguments before engineering starts."),
            ("Design systems", "Documented, reusable components so the tenth screen is consistent with the first."),
        ],
        related_note="Design is scoped together with the build. Quote on request.",
        related=["ui-ux-design-services-south-africa", "choose-web-development-company-south-africa"],
    ),
    dict(
        slug="business-email", name="Business Email",
        title="Professional Business Email South Africa | Re-EL Mailer",
        desc="Professional email on your domain with Re-EL Mailer. Setup, hosting and support.",
        lead="Professional email on your domain. Setup and support by Re-EL.",
        intro=[
            "Clients trust a business that answers from its own domain. Re-EL Mailer puts you on email you own.",
            "Live at mailer.re-el.co.za. We set up mailboxes, migrate old mail, and support you after.",
        ],
        includes=[
            ("Domain email", "you@yourcompany.co.za. Your domain, your brand."),
            ("Setup & migration", "Mailboxes created, old mail moved, devices configured."),
            ("Ongoing support", "Account help when you need it."),
        ],
        related_note="Business email is quoted per mailbox. Talk to us.",
    ),
    dict(
        slug="company-profiles", name="Company Profiles",
        title="Company Profiles & Business Plans South Africa | Re-EL",
        desc="Company profiles, business plans and company registration packs for new and growing businesses by Re-EL.",
        lead="Company profiles and business plans that open doors.",
        intro=[
            "Tenders, clients and banks ask for one thing first: who you are and what you do, on paper.",
            "We write and design company profiles and business plans you can send with confidence.",
        ],
        includes=[
            ("Company profiles", "Polished profiles for tenders, clients and partners."),
            ("Business plans", "Plans for new businesses, funding and tenders."),
            ("Company setup packs", "Documents styled to match your profile."),
        ],
        related_note="Profiles are quoted per project.",
        related=["reel-brand-identity-case-study"],
    ),
    dict(
        slug="branding", name="Branding & Graphics",
        title="Logo Design & Graphic Design South Africa | Re-EL",
        desc="Logo design, brand identity and graphic design for businesses by Re-EL.",
        lead="Logos and graphics that make your business easy to trust.",
        intro=[
            "Before clients read a word, they judge the logo and the look. We make that judgement easy.",
            "Logos, flyers, signage and full visual identity. Designed and delivered by Re-EL.",
        ],
        includes=[
            ("Logo design", "Primary logo plus variants for print and digital."),
            ("Graphic design", "Flyers, posters, signage, social graphics."),
            ("Brand identity", "Consistent colours, fonts and files across everything."),
        ],
        related_note="Design is quoted per project.",
        related=["logo-design-south-africa", "logo-design-prices-south-africa", "reel-brand-identity-case-study"],
    ),
]

# Published starting prices, reused in Service schema on each service page.
SERVICE_PRICES = {
    "software-development": "5000",
    "web-development": "2500",
    "automation": "1500",
    "tech-support": "2500",
}

WORK = [
    dict(
        slug="clock-kit", name="Clock-Kit", marker="work-clockkit-poster.jpg",
        title="Clock-Kit: Workforce Management Platform Case Study | Re-EL",
        desc="Clock-Kit is a workforce attendance and clocking platform built by Re-EL to simplify shift tracking and reporting for teams.",
        cat="Workforce Management Platform",
        summary="Location-aware clocking, offline-safe sync, leave & shifts, signed timesheets.",
        stack=["JavaScript", "React", "Node.js", "MongoDB"],
        live="https://www.clock-kit.rf.gd/",
        overview=[
            "Attendance data is only useful if it is complete, unambiguous and easy to report on. Clock-Kit exists to replace the informal systems that quietly lose hours every pay cycle: paper registers, group chats and spreadsheets.",
            "The platform gives teams a clear record of who clocked in, who did not, and what happened on each shift, then turns that record into reporting that a manager can act on without exporting anything by hand.",
        ],
        built=[
            "Employee clock-in and clock-out flows with a clear, low-friction interface for staff on the floor.",
            "Shift and attendance records structured for reliable reporting rather than free-text notes.",
            "Reporting views that summarise attendance by period so managers do not rebuild the data themselves.",
            "An administrative area for managing the people, shifts and rules behind the records.",
        ],
    ),
    dict(
        slug="re-v", name="Re-V", marker="work-rev-poster.jpg",
        title="Re-V: CV and Career Technology Platform Case Study | Re-EL",
        desc="Re-V is a CV generation and career technology platform built by Re-EL to help job seekers build professional, structured CVs.",
        cat="CV & Career Technology Platform",
        summary="A CV generation and career technology platform helping job seekers build professional, structured CVs.",
        stack=["React", "Node.js", "PDF Engine"],
        live="",
        overview=[
            "A CV is a structured document that most people assemble in a word processor, one inconsistent template at a time. Re-V treats it as data: capture the content once, then render it properly every time.",
            "The platform guides the writer through the sections a recruiter actually reads and produces a clean, consistently formatted document instead of a layout the applicant had to fight with.",
        ],
        built=[
            "Guided CV capture that breaks an intimidating document into manageable, prompted sections.",
            "A structured content model so the same information renders correctly on screen and on paper.",
            "A PDF generation engine on the server that produces consistent, readable output for every entry.",
            "Editing and re-export flows so a CV can be tailored for a role without starting over.",
        ],
    ),
    dict(
        slug="chatre", name="Chatre", marker="work-chatre-poster.jpg",
        title="Chatre: Developer Productivity Platform Case Study | Re-EL",
        desc="Chatre turns repetitive technical work into a simple workflow: draft, refactor and document output, then move results into the tools you already use.",
        cat="Developer Productivity Platform",
        summary="Draft, refactor and document technical work, then move results straight into your workflow.",
        stack=["Automation", "APIs", "Workflow"],
        live="",
        overview=[
            "Technical teams lose time to the same shapes of work repeatedly: summarising, drafting, transforming output from one tool into input for another, and re-deriving things that could be generated.",
            "Chatre puts those steps behind one product surface. API keys, rate limits, retries and output handling are solved once instead of in every project.",
        ],
        built=[
            "A single workspace for drafting, refining and reusing technical output.",
            "API integration layer that manages service access, throttling and failure handling in one place.",
            "Automation hooks that move results out of the chat and into the workflow they belong to.",
            "Structured output handling so responses can be used as input downstream instead of copy-pasted.",
        ],
    ),
    dict(
        slug="webstudio", name="Re-EL WebStudio", marker="work-webstudio-poster.jpg",
        title="Re-EL WebStudio: Website Creation Platform Case Study | Re-EL",
        desc="Re-EL WebStudio is an internal platform by Re-EL for designing and shipping client websites faster, without losing quality.",
        cat="Website Creation Platform",
        summary="An internal platform for designing and shipping client websites faster, without losing quality.",
        stack=["React", "Design Systems", "Automation"],
        live="",
        overview=[
            "Every client site starts from the same unglamorous foundation: navigation, headings, metadata, performance budgets, accessibility, deployment. Re-EL WebStudio is where that foundation lives so each project starts from it rather than rebuilding it.",
            "It is our own tooling, the platform behind how we deliver client work faster without cutting the checks that make the work good.",
        ],
        built=[
            "A reusable component and design-system layer so new sites inherit a consistent visual language.",
            "Templated page structures with the accessibility and semantic markup already in place.",
            "Automation around build, asset processing and deployment to remove the manual release step.",
            "A shared foundation for performance, metadata and structured data across every project.",
        ],
    ),
]

POSTS = [
    dict(
        slug="website-cost-south-africa",
        title="How much does a website cost in South Africa?",
        desc="A clear, grounded breakdown of what Re-EL projects actually cost: websites from R2,500, applications from R5,000, automation from R1,500 and support from R2,500/month.",
        date="2026-10-07",
        date_display="7 October 2026",
        reading="5 min read",
        body="""
<h2>The short answer</h2>
<p>Re-EL publishes starting prices because guessing is disrespectful to everyone involved:</p>
<ul>
  <li><strong>Websites: from R2,500.</strong> Corporate sites, landing pages and web apps engineered for performance and conversion.</li>
  <li><strong>Applications: from R5,000.</strong> Custom platforms, business systems and internal tools built around how your company actually works.</li>
  <li><strong>Automation: from R1,500.</strong> Workflow automation that removes repetitive manual work and connects directly to your systems.</li>
  <li><strong>Support: from R2,500/mo.</strong> Ongoing maintenance, bug fixing and optimisation after launch.</li>
</ul>
<p>Those are floors, not fixed menu prices. Every project is different, so every quote is built from scope, complexity and requirements rather than a generic one-size-fits-all package.</p>

<h2>Website prices in South Africa</h2>
<p>Website cost in South Africa depends on scope, integrations and how ready your content is. As a guide, a corporate website starts at R2,500 and a web application at R5,000, while automation starts at R1,500 and ongoing support at R2,500 per month. See our <a href="/services/web-development/">web development services</a> and <a href="/services/software-development/">custom software development</a> pages for what is included at each level.</p>

<h2>What actually moves the number</h2>
<p>Three things, in rough order of impact.</p>
<h3>1. Scope</h3>
<p>The number of distinct screens, roles and integrations is the largest driver. A five-page corporate site and a customer portal with authentication, payments and reporting are not the same object, and no honest estimate treats them as one.</p>
<h3>2. Integration</h3>
<p>Connecting payments, a CRM, a database or any third-party service adds real engineering: authentication, error handling, retries, reconciliation. Each connection is quoted on its own so you can see where the money goes.</p>
<h3>3. Content and readiness</h3>
<p>Projects slow down when copy, photography and approvals arrive late. Having your content organised before the build starts is the cheapest saving available to you.</p>

<h2>What is not optional</h2>
<p>Some things are part of how Re-EL builds, not line items you have to argue for:</p>
<ul>
  <li>Self-hosted fonts and assets, with no third-party requests slowing the page down or leaking your visitors' data.</li>
  <li>Semantic heading structure, alt text and keyboard-visible focus states.</li>
  <li>Core Web Vitals work: lazy media, sized image slots and minimal layout shift.</li>
  <li>Metadata, canonical URLs and structured data so search engines understand the page.</li>
</ul>

<h2>How to get an accurate number</h2>
<p>Send the enquiry form with as much of the following as you already know:</p>
<ul>
  <li>What problem the thing solves, in one sentence.</li>
  <li>Who uses it: customers, staff, or both.</li>
  <li>What it has to connect to.</li>
  <li>What happens today instead.</li>
  <li>When you need it by, if that date is real.</li>
</ul>

<h2>Common questions</h2>
<p><strong>How much does a website cost in South Africa?</strong> Re-EL websites start at R2,500, applications at R5,000, automation at R1,500 and support at R2,500 per month. The final figure depends on scope, integrations and content readiness.</p>
<p><strong>What is included in the starting price?</strong> Semantic markup, accessible components, self-hosted assets, Core Web Vitals work, metadata and structured data. Every quote is scoped to the brief rather than a fixed package.</p>
<p><strong>Do you offer website maintenance?</strong> Yes. Ongoing maintenance, bug fixing and optimisation start at R2,500 per month. See the <a href="/services/tech-support/">tech support page</a> for details.</p>

<h2>Related reading</h2>
<ul>
  <li><a href="/insights/choose-web-development-company-south-africa/">How to choose a web development company in South Africa</a></li>
  <li><a href="/insights/custom-software-vs-off-the-shelf/">Custom software vs off-the-shelf</a></li>
  <li><a href="/insights/ui-ux-design-services-south-africa/">What UI/UX design services include</a></li>
</ul>

<p>That is enough for a scoping conversation and a dated schedule with the quote. <a href="/#contact">Start a project</a>, message Re-EL on <a href="https://wa.me/27813864024" target="_blank" rel="noopener">WhatsApp</a>, or read more on the <a href="/services/">services pages</a>.</p>
""",
        faq=[
            ("How much does a website cost in South Africa?",
             "Re-EL websites start at R2,500, applications at R5,000, automation at R1,500 and support at R2,500 per month. The final figure depends on scope, integrations and content readiness."),
            ("What is included in the starting price?",
             "Semantic markup, accessible components, self-hosted assets, Core Web Vitals work, metadata and structured data. Every quote is scoped to the brief rather than a fixed package."),
            ("Do you offer website maintenance?",
             "Yes. Ongoing maintenance, bug fixing and optimisation start at R2,500 per month. See the <a href=\"/services/tech-support/\">tech support page</a> for details."),
        ],
    ),
    dict(
        slug="ui-ux-design-services-south-africa",
        title="UI/UX Design Services in South Africa: What You Actually Get",
        desc="A practical guide to UI/UX design services in South Africa: what is included, why it matters, and how Re-EL designs interfaces that actually ship.",
        date="2026-12-04", date_display="4 December 2026", reading="6 min read",
        body="""
<h2>What UI/UX design services include</h2>
<p>UI/UX design services are the decisions that determine whether someone can complete a task without stopping to think. In practice that means interface design, user flows, information architecture, prototyping and a documented design system your team can keep using.</p>
<ul>
  <li><strong>Interface design</strong>: layout, type, colour and components built from your brand rather than a theme.</li>
  <li><strong>User experience</strong>: the order of steps, the language on each screen and the path a person takes to finish.</li>
  <li><strong>Prototyping</strong>: clickable flows used to settle arguments before engineering starts.</li>
  <li><strong>Design systems</strong>: reusable components so the tenth screen matches the first.</li>
  <li><strong>Accessibility</strong>: keyboard behaviour, focus states, contrast and empty/error states designed up front.</li>
</ul>

<h2>Why it matters for South African businesses</h2>
<p>Most customers arrive on a phone, often on a metered connection. A heavy, confused interface costs you the enquiry before anyone reads your copy. Good design here is not decoration; it is the difference between a form that gets completed and one that gets abandoned. Our <a href="/services/web-development/">web development team</a> builds the same performance and accessibility checks into every page.</p>

<h2>UI design vs UX design</h2>
<p>UI is what the product looks and feels like. UX is how easily someone gets what they came for. You need both: a beautiful flow that confuses people fails, and a perfectly logical flow nobody trusts fails too. We design in the browser as well as on the canvas, so what is approved is what ships.</p>

<h2>What do UI/UX design services cost?</h2>
<p>Re-EL scopes design together with the build rather than selling it as a standalone rate card. The number depends on the number of screens, the complexity of the flows and whether a design system already exists. Ask for a scoped quote and you will get a dated schedule with it. Our <a href="/insights/website-cost-south-africa/">website cost guide</a> explains the same pricing approach for web projects.</p>

<h2>How to choose a UI/UX partner</h2>
<p>Look for real case studies, not mood boards. Ask to see empty states and error states, ask how accessibility is handled, and ask whether the designers work with engineers. A portfolio of pretty screens tells you very little about whether the product works.</p>

<p>Read more on our <a href="/services/ui-ux-design/">UI/UX design services page</a>, or <a href="/#contact">send Re-EL a brief</a> for a scoped quote.</p>
""",
    ),
    dict(
        slug="choose-web-development-company-south-africa",
        title="How to Choose a Web Development Company in South Africa",
        desc="A practical checklist for choosing a web development company in South Africa: portfolio, process, performance, accessibility, pricing and support after launch.",
        date="2026-12-04", date_display="4 December 2026", reading="6 min read",
        body="""
<h2>Start with the problem, not the technology</h2>
<p>Before comparing web developers in South Africa, write down what the site has to do: generate enquiries, explain a service, sell a product or support customers. A company that starts by asking about that outcome is more useful than one that starts with a framework.</p>

<h2>Check the work, not the sales deck</h2>
<p>Open previous sites on a phone. Do they load quickly? Can you read the text? Is it clear what the business does within ten seconds? A portfolio is only useful when you actually use it. You can see what Re-EL has built on our <a href="/work/">work page</a> and on the <a href="/services/web-development/">web development page</a>.</p>

<h2>Ask about performance and accessibility</h2>
<p>Ask how images and fonts are served, whether the markup is semantic, and how keyboard users move through the site. If nobody can answer those questions, the site will be slow and hard to use no matter how good the mockup looked.</p>

<h2>Ask what happens after launch</h2>
<p>Deployment is the beginning of real use, not the end of the project. Dependencies age, content goes stale and bugs surface once a hundred people are on the site. Ask about maintenance and response times up front. Re-EL support starts at R2,500 per month; see <a href="/services/tech-support/">tech support</a>.</p>

<h2>Understand the price</h2>
<p>Corporate websites from Re-EL start at R2,500 and web applications at R5,000. The number moves with scope, integrations and how ready your content is. Our <a href="/insights/website-cost-south-africa/">website cost guide</a> breaks those factors down honestly.</p>

<h2>Questions to ask before you sign</h2>
<ul>
  <li>Who owns the code, the design files and the domain?</li>
  <li>What exactly is included in the quote, and what would cost extra?</li>
  <li>How will you update content after launch?</li>
  <li>What happens if the site breaks on a Friday afternoon?</li>
  <li>Can I speak to a previous client?</li>
</ul>

<p>Those questions separate a web development company from a template reseller. If you want a second opinion on a brief, <a href="/#contact">send it to Re-EL</a> or message us on <a href="https://wa.me/27813864024" target="_blank" rel="noopener">WhatsApp</a>.</p>
""",
    ),
    dict(
        slug="custom-software-vs-off-the-shelf",
        title="Custom Software vs Off-the-Shelf: A South African Guide",
        desc="When custom software development makes sense and when an off-the-shelf tool is enough. A practical guide from Re-EL's South African development team.",
        date="2026-12-04", date_display="4 December 2026", reading="6 min read",
        body="""
<h2>The question to ask first</h2>
<p>Does the tool fit how your business works, or will your business have to change to fit the tool? That single question decides most custom software vs off-the-shelf conversations.</p>

<h2>When off-the-shelf wins</h2>
<p>If your process is ordinary, the tool is mature and the cost is modest, buy it. Email, accounting, basic CRM and scheduling are solved problems. Paying someone to rebuild them is rarely good business.</p>

<h2>When custom software wins</h2>
<p>Custom development earns its cost when the process is genuinely yours: approvals with your rules, records that must connect to your other systems, reporting nobody else can produce, or a customer experience that is part of your competitive advantage. You also own the result instead of renting it. See <a href="/services/software-development/">custom software development</a>.</p>

<h2>The middle option: connect what you already have</h2>
<p>Often the answer is neither a rebuild nor another subscription. A well-built integration moves data between the tools you already pay for and removes the manual copying in between. Re-EL does that through <a href="/services/api-integration/">API and system integration</a> and <a href="/services/automation/">workflow automation</a>.</p>

<h2>What does custom software development cost in South Africa?</h2>
<p>Re-EL applications start at R5,000. Scope, complexity and integrations drive the final figure, and every quote comes with a dated schedule. The <a href="/insights/website-cost-south-africa/">website cost guide</a> explains the same approach for web work.</p>

<h2>How to decide</h2>
<ol>
  <li>Write down the process as it actually happens today.</li>
  <li>Mark the steps where people copy, re-type or chase information.</li>
  <li>Check whether an existing tool solves those steps without changing the process.</li>
  <li>If it does not, scope the smallest system that fixes them.</li>
  <li>Start there and improve it later rather than building everything at once.</li>
</ol>

<p>Whether you are in Johannesburg, Cape Town or elsewhere in South Africa, <a href="/#contact">send Re-EL the brief</a> and we will tell you honestly whether custom, off-the-shelf or an integration is the right call.</p>
""",
    ),
    dict(
        slug="logo-design-south-africa",
        title="Logo Design in South Africa: Cost, Deliverables and What to Ask",
        desc="What to expect from logo design in South Africa: deliverables, files, timelines and the questions to ask before you commission a brand identity.",
        date="2026-12-04", date_display="4 December 2026", reading="5 min read",
        body="""
<h2>What you should receive</h2>
<p>A logo is a system, not one image. A proper package includes the primary mark, simplified and monochrome versions, a clear-space rule, agreed colours and typography, and the source files you can actually edit. If you only receive a JPEG, you do not own a usable brand.</p>

<h2>Logo design vs brand identity</h2>
<p>A logo identifies you. A brand identity is the consistent way colour, type, imagery and language work together everywhere: the site, the proposal, the signage and the quote. Re-EL's <a href="/services/branding/">branding and graphic design service</a> covers the full identity, and our own <a href="/insights/reel-brand-identity-case-study/">brand identity case study</a> shows how a mark becomes a system.</p>

<h2>What affects the price</h2>
<p>There is no honest fixed price for identity work without a brief. The number moves with the number of concepts, the depth of the system and the number of applications you need. Re-EL quotes each branding project; the <a href="/insights/logo-design-prices-south-africa/">logo pricing guide</a> explains what moves the number.</p>

<h2>Working across South Africa</h2>
<p>Re-EL works with businesses across South Africa, including Cape Town, Johannesburg and Gauteng, remotely. You do not need a designer in the same city; you need clear briefs, shared files and a process that shows you the work before it is final.</p>

<h2>Questions to ask a designer</h2>
<ul>
  <li>Will I get the source files, and in what formats?</li>
  <li>Does the mark work in one colour and at favicon size?</li>
  <li>How many revision rounds are included?</li>
  <li>Who owns the copyright once the invoice is paid?</li>
  <li>Can the identity extend to a website and a company profile?</li>
</ul>

<p>Ready to start? <a href="/#contact">Send Re-EL a brief</a> or read more about <a href="/services/company-profiles/">company profiles</a>.</p>
""",
    ),
    dict(
        slug="logo-design-prices-south-africa",
        title="Logo Design Prices in South Africa: What Moves the Number",
        desc="A South African guide to logo design pricing: scope, deliverables and revisions, and why Re-EL quotes each branding project instead of publishing a fixed rate card.",
        date="2026-12-04", date_display="4 December 2026", reading="5 min read",
        body="""
<h2>Why there is no single price</h2>
<p>Logo design prices in South Africa vary because the briefs vary. A single mark for a side project and a full identity for a company that is about to tender for work are not the same object. Any fixed number quoted without seeing the brief is a guess.</p>

<h2>What moves the number</h2>
<ul>
  <li><strong>Scope</strong>: one mark, or a mark plus typography, colour system and usage rules.</li>
  <li><strong>Deliverables</strong>: logo files only, or business cards, profiles, signage and a website to match.</li>
  <li><strong>Revisions</strong>: how many rounds are included and how decisions get made.</li>
  <li><strong>Research and originality</strong>: a mark that has to be distinctive takes more work than a template edit.</li>
</ul>

<h2>What to compare in a quote</h2>
<p>Compare what you receive, not just the headline number. Ask about source files, monochrome versions, clear-space rules and ownership. A cheaper quote that leaves you with a single JPEG costs more later. Our <a href="/insights/logo-design-south-africa/">logo design guide</a> lists the full deliverable checklist.</p>

<h2>How Re-EL prices branding</h2>
<p>Branding and graphics are quoted per project. You get a scoped quote and a dated schedule, the same way we price <a href="/insights/website-cost-south-africa/">websites</a> and <a href="/services/software-development/">applications</a>. There is no hidden package you have to buy into.</p>

<h2>Get an accurate number</h2>
<p>Tell us what the identity has to work on, who will see it and when you need it. Then <a href="/#contact">send Re-EL the brief</a> or message us on <a href="https://wa.me/27813864024" target="_blank" rel="noopener">WhatsApp</a>. See the <a href="/services/branding/">branding service page</a> for what is included.</p>
""",
    ),
    dict(
        slug="reel-brand-identity-case-study",
        title="Building the Re-EL Identity: A Branding Case Study",
        desc="How the Re-EL scarab, sun and technology system was built: the thinking, the visual language and the files that keep a brand consistent.",
        date="2026-12-04", date_display="4 December 2026", reading="5 min read",
        body="""
<h2>The brief</h2>
<p>Re-EL needed to look like a technology company capable of business software, websites, automation and support, not a freelance portfolio. The identity had to feel South African without falling into cliche, and it had to work from a favicon up to a full proposal.</p>

<h2>The idea: scarab, sun and movement</h2>
<p>The scarab represents movement, transformation and the continuous creation of value. Paired with a golden sun arc, it becomes a visual metaphor for taking an idea through design and code to a working system. That metaphor still drives the site's motion language: orbital paths, energy lines and connected nodes.</p>

<h2>From mark to system</h2>
<p>A single symbol is not an identity. The system defines the palette, the typography pairing, the geometric motifs and the rules for using them. Re-EL uses deep navy, slate, gold, white and black, with Space Grotesk for display, Inter for body and a monospace face for technical labels. The result is recognisable even when the logo is absent.</p>

<h2>What a client brand package includes</h2>
<p>The same approach applies to client work: a primary mark and variants, a colour and type system, source files, usage rules and the applications the business actually needs, from a <a href="/services/company-profiles/">company profile</a> to a website. See the <a href="/services/branding/">branding and graphics service</a> for the full scope.</p>

<h2>Why it matters commercially</h2>
<p>Before a client reads a word, they judge the logo and the look. A consistent identity makes a small team look capable and makes a proposal easier to trust. That is the job the Re-EL identity does every day.</p>

<p>Want an identity with that level of consistency? <a href="/#contact">Send Re-EL a brief</a>.</p>
""",
    ),
]


# --------------------------------------------------------------------------
# builders
# --------------------------------------------------------------------------
def build_service(s, all_services):
    path = f"/services/{s['slug']}/"
    trail = [("Services", "/services/"), (s["name"], path)]
    icons = service_icon(s["name"])

    incl = "\n".join(
        f"      <article class=\"info-card\" data-reveal>\n"
        f"        <span class=\"card-kicker\">{esc(k)}</span>\n"
        f"        <h3>{esc(k)}</h3>\n"
        f"        <p>{esc(v)}</p>\n"
        f"      </article>"
        for k, v in s["includes"])

    others = [(o["name"], o["lead"], f"/services/{o['slug']}/")
              for o in all_services if o["slug"] != s["slug"]]
    reading = [p for p in POSTS if p["slug"] in s.get("related", [])]
    related_cards = (cards([("Insight", p["title"], p["desc"],
                             f"/insights/{p['slug']}/") for p in reading])
                     if reading else "")

    body = f"""<main id="main">
{crumbs(trail)}
  <header class="page-hero container">
    <p class="eyebrow" data-reveal><span class="page-icon">{icons}</span> SERVICE</p>
    <h1 data-reveal>{esc(s.get('h1', s['name']))}</h1>
    <p class="lead" data-reveal>{esc(s['lead'])}</p>
    <div class="hero-tags" data-reveal><span>Strategy</span><span>Design</span><span>Build</span><span>Support</span></div>
  </header>

  <section class="section section-dark">
    <div class="container prose">
      {''.join(f'<p data-reveal>{esc(p)}</p>' for p in s['intro'])}
      <h2 data-reveal>What this covers</h2>
      <div class="card-grid">{incl}
      </div>
      <p data-reveal><strong>{esc(s['related_note'])}</strong> <a href="/#pricing">See the full price list</a>, or <a href="/#contact">send an enquiry</a> for a scoped quote.</p>
      <h2 data-reveal>How Re-EL works</h2>
      <p data-reveal>Discovery first, then design, then build, then deploy. The same <a href="/#process">four-step process</a> runs on every engagement, with a dated schedule issued alongside the quote so you know what happens when.</p>
    </div>
  </section>

  <section class="section">
    <div class="container">
      <p class="eyebrow" data-reveal>OTHER CAPABILITIES</p>
      <h2 class="section-title" data-reveal="split">Keep exploring.</h2>
      {cards([("Service", n, t, h) for n, t, h in others])}
    </div>
  </section>

{f'''  <section class="section section-light">
    <div class="container">
      <p class="eyebrow" data-reveal>RELATED READING</p>
      <h2 class="section-title" data-reveal="split">Guides that go deeper.</h2>
      {related_cards}
    </div>
  </section>
''' if related_cards else ''}
  <section class="cta-section page-cta">
    <div class="container">
      <h2 data-reveal>Have a technology problem?</h2>
      <p data-reveal>Let's turn it into a working solution.</p>
      <div class="hero-cta" data-reveal>
        <a href="/#contact" class="btn btn-primary" data-hover>Start a Project</a>
        <a href="mailto:info@re-el.co.za" class="btn btn-ghost" data-hover>Email Re-EL</a>
      </div>
    </div>
  </section>
</main>"""

    service_node = {
        "@type": "Service",
        "@id": f"{SITE}{path}#service",
        "name": s["name"],
        "serviceType": s["name"] + " in South Africa",
        "description": s["desc"],
        "provider": {"@id": SITE + "/#organization"},
        "areaServed": {"@type": "Country", "name": "South Africa"},
        "url": SITE + path,
    }
    if s["slug"] in SERVICE_PRICES:
        service_node["offers"] = {
            "@type": "Offer",
            "lowPrice": SERVICE_PRICES[s["slug"]],
            "priceCurrency": "ZAR",
            "url": SITE + "/#pricing",
        }

    ld = [breadcrumb_ld(path, trail), service_node]
    return page(path, s["title"], s["desc"], body, ld)


def build_work(w, all_work):
    path = f"/work/{w['slug']}/"
    trail = [("Work", "/work/"), (w["name"], path)]
    icon = work_icon(w["marker"])

    tags = "".join(f"<span>{esc(t)}</span>" for t in w["stack"])
    built = "\n".join(f"        <li>{esc(b)}</li>" for b in w["built"])
    live = (f'\n            <a href="{w["live"]}" target="_blank" rel="noopener" class="work-link" data-hover>Visit the live product &rarr;</a>'
            if w["live"] else "")

    others = [(o["name"], o["summary"], f"/work/{o['slug']}/")
              for o in all_work if o["slug"] != w["slug"]]

    body = f"""<main id="main">
{crumbs(trail)}
  <header class="page-hero container">
    <p class="eyebrow" data-reveal><span class="page-icon">{icon}</span> CASE STUDY</p>
    <h1 data-reveal>{esc(w['name'])}</h1>
    <p class="lead" data-reveal>{esc(w['summary'])}</p>
    <div class="hero-tags" data-reveal>{tags}</div>
  </header>

  <section class="section section-dark">
    <div class="container prose">
      <p class="card-kicker" data-reveal>{esc(w['cat'])}</p>
      {''.join(f'<p data-reveal>{esc(p)}</p>' for p in w['overview'])}
      <h2 data-reveal>What we built</h2>
      <ul data-reveal>{built}</ul>{live}
    </div>
  </section>

  <section class="section">
    <div class="container">
      <p class="eyebrow" data-reveal>MORE WORK</p>
      <h2 class="section-title" data-reveal="split">Real products. Real systems.</h2>
      {cards([("Case study", n, t, h) for n, t, h in others])}
    </div>
  </section>

  <section class="cta-section page-cta">
    <div class="container">
      <h2 data-reveal>Want something built like this?</h2>
      <p data-reveal>Let's turn your problem into a working solution.</p>
      <div class="hero-cta" data-reveal>
        <a href="/#contact" class="btn btn-primary" data-hover>Discuss a build</a>
        <a href="/work/" class="btn btn-ghost" data-hover>All work</a>
      </div>
    </div>
  </section>
</main>"""

    ld = [
        breadcrumb_ld(path, trail),
        {
            "@type": "CreativeWork",
            "@id": f"{SITE}{path}#work",
            "name": w["name"],
            "description": w["summary"],
            "creator": {"@id": SITE + "/#organization"},
            "keywords": ", ".join(w["stack"]),
        },
    ]
    return page(path, w["title"], w["desc"], body, ld)


def build_work_index():
    path = "/work/"
    trail = [("Work", path)]
    rows = cards([("Case study", w["name"], w["summary"], f"/work/{w['slug']}/")
                  for w in WORK])
    heading = ('      <p class="eyebrow" data-reveal>PORTFOLIO</p>\n'
               '      <h2 class="section-title" data-reveal="split">Real products. Real systems.</h2>')

    body = f"""<main id="main">
{crumbs(trail)}
  <header class="page-hero container">
    <p class="eyebrow" data-reveal>PORTFOLIO</p>
    <h1 data-reveal>Work</h1>
    <p class="lead" data-reveal>Real products. Real systems. Four builds that show how Re-EL scopes, engineers and ships technology.</p>
  </header>

  <section class="section section-dark">
    <div class="container">
      {heading}
      {rows}
    </div>
  </section>

  <section class="cta-section page-cta">
    <div class="container">
      <h2 data-reveal>Have a technology problem?</h2>
      <p data-reveal>Let's turn it into a working solution.</p>
      <div class="hero-cta" data-reveal>
        <a href="/#contact" class="btn btn-primary" data-hover>Start a Project</a>
        <a href="/services/" class="btn btn-ghost" data-hover>See services</a>
      </div>
    </div>
  </section>
</main>"""

    ld = [
        breadcrumb_ld(path, trail),
        {"@type": "CollectionPage", "@id": f"{SITE}{path}#collection",
         "name": "Re-EL work", "isPartOf": {"@id": SITE + "/#website"}},
    ]
    return page(path, "Work | Re-EL case studies",
                "Four Re-EL builds: Clock-Kit, Re-V, Chatre and Re-EL WebStudio. Real products and real systems.",
                body, ld)


def build_services_index():
    path = "/services/"
    trail = [("Services", path)]
    rows = cards([("Service", s["name"], s["lead"], f"/services/{s['slug']}/")
                  for s in SERVICES])
    heading = ('      <p class="eyebrow" data-reveal>CAPABILITIES</p>\n'
               '      <h2 class="section-title" data-reveal="split">A full technology engine, not a freelance gig.</h2>')
    body = f"""<main id="main">
{crumbs(trail)}
  <header class="page-hero container">
    <p class="eyebrow" data-reveal>CAPABILITIES</p>
    <h1 data-reveal>Services</h1>
    <p class="lead" data-reveal>A full technology engine, not a freelance gig. Six capabilities that cover strategy, design, build and the years afterwards.</p>
  </header>

  <section class="section section-dark">
    <div class="container">
      {heading}
      {rows}
    </div>
  </section>

  <section class="cta-section page-cta">
    <div class="container">
      <h2 data-reveal>Not sure which one you need?</h2>
      <p data-reveal>Describe the problem and we will scope it.</p>
      <div class="hero-cta" data-reveal>
        <a href="/#contact" class="btn btn-primary" data-hover>Start a Project</a>
        <a href="/#pricing" class="btn btn-ghost" data-hover>See pricing</a>
      </div>
    </div>
  </section>
</main>"""
    ld = [
        breadcrumb_ld(path, trail),
        {"@type": "ItemList", "@id": f"{SITE}{path}#list",
         "name": "Re-EL services",
         "itemListElement": [{"@type": "ListItem", "position": i, "name": s["name"],
                              "url": SITE + f"/services/{s['slug']}/"}
                             for i, s in enumerate(SERVICES, 1)]},
    ]
    return page(path, "Services | Re-EL",
                "Software development, web development, automation, API integration, tech support and UI/UX design from Re-EL.",
                body, ld)


def build_insights_index():
    path = "/insights/"
    trail = [("Insights", path)]
    rows = []
    for p in POSTS:
        rows.append(
            f'      <a class="info-card" href="/insights/{p["slug"]}/" data-reveal data-hover>\n'
            f'        <span class="card-kicker">{esc(p["date_display"])} &middot; {esc(p["reading"])}</span>\n'
            f'        <h3>{esc(p["title"])}</h3>\n'
            f'        <p>{esc(p["desc"])}</p>\n'
            f'        <span class="card-arrow">Read &rarr;</span>\n'
            f'      </a>')
    heading = ('      <p class="eyebrow" data-reveal>LATEST</p>\n'
               '      <h2 class="section-title" data-reveal="split">Read before you buy.</h2>')

    body = f"""<main id="main">
{crumbs(trail)}
  <header class="page-hero container">
    <p class="eyebrow" data-reveal>INSIGHTS</p>
    <h1 data-reveal>Notes on building technology</h1>
    <p class="lead" data-reveal>Practical writing on scope, cost and delivery from the Re-EL team. No fluff, no inflated claims.</p>
  </header>

  <section class="section section-dark">
    <div class="container">
      {heading}
      <div class="card-grid">
{chr(10).join(rows)}
      </div>
    </div>
  </section>

  <section class="cta-section page-cta">
    <div class="container">
      <h2 data-reveal>Have a question we have not answered?</h2>
      <p data-reveal>Ask it directly.</p>
      <div class="hero-cta" data-reveal>
        <a href="/#contact" class="btn btn-primary" data-hover>Contact Re-EL</a>
        <a href="/#faq" class="btn btn-ghost" data-hover>Read the FAQ</a>
      </div>
    </div>
  </section>
</main>"""
    ld = [
        breadcrumb_ld(path, trail),
        {"@type": "Blog", "@id": f"{SITE}{path}#blog", "name": "Re-EL Insights",
         "publisher": {"@id": SITE + "/#organization"}},
    ]
    return page(path, "Insights | Re-EL",
                "Writing from Re-EL on website cost, scope, delivery and building technology in South Africa.",
                body, ld, og_type="website")


def build_post(p):
    path = f"/insights/{p['slug']}/"
    trail = [("Insights", "/insights/"), ("Article", path)]
    body = f"""<main id="main">
{crumbs(trail)}
  <header class="page-hero container">
    <p class="eyebrow" data-reveal>INSIGHTS</p>
    <h1 data-reveal>{esc(p['title'])}</h1>
    <p class="lead" data-reveal>{esc(p['desc'])}</p>
    <div class="hero-tags" data-reveal><span>{esc(p['date_display'])}</span><span>{esc(p['reading'])}</span></div>
  </header>

  <section class="section section-dark">
    <div class="container prose" data-reveal>
{p['body']}
    </div>
  </section>

  <section class="cta-section page-cta">
    <div class="container">
      <h2 data-reveal>Want a scoped number for your project?</h2>
      <p data-reveal>Send the brief and we will come back with a quote.</p>
      <div class="hero-cta" data-reveal>
        <a href="/#contact" class="btn btn-primary" data-hover>Start a Project</a>
        <a href="/#faq" class="btn btn-ghost" data-hover>Read the FAQ</a>
      </div>
    </div>
  </section>
</main>"""

    ld = [
        breadcrumb_ld(path, trail),
        {"@type": "WebPage", "@id": SITE + path, "name": p["title"],
         "isPartOf": {"@id": SITE + "/#website"}},
        {
            "@type": "Article",
            "@id": f"{SITE}{path}#article",
            "headline": p["title"],
            "description": p["desc"],
            "datePublished": p["date"],
            "dateModified": p["date"],
            "author": {"@type": "Organization", "name": "Re-EL Branding & Technologies",
                       "@id": SITE + "/#organization"},
            "publisher": {"@id": SITE + "/#organization"},
            "mainEntityOfPage": {"@id": SITE + path},
        },
    ]
    if p.get("faq"):
        ld.append({
            "@type": "FAQPage",
            "@id": SITE + path + "#faq",
            "mainEntity": [
                {"@type": "Question", "name": q,
                 "acceptedAnswer": {"@type": "Answer",
                                    "text": re.sub(r"<[^>]+>", "", a)}}
                for q, a in p["faq"]
            ],
        })
    return page(path, p["title"] + " | Re-EL", p["desc"], body, ld, og_type="article")


def build_thank_you():
    path = "/thank-you.html"
    body = """<main id="main">
  <section class="section" style="padding-top:180px;">
    <div class="container prose" style="text-align:center; max-width:640px; margin:0 auto;">
      <p class="eyebrow" data-reveal>MESSAGE SENT</p>
      <h1 data-reveal style="margin-top:16px;">Thank you.</h1>
      <p data-reveal>Your enquiry is with Re-EL. We will reply to the address you provided, usually within one business day.</p>
      <p data-reveal>If it is urgent, message us on <a href="https://wa.me/27813864024" target="_blank" rel="noopener">WhatsApp</a> or email <a href="mailto:info@re-el.co.za">info@re-el.co.za</a>.</p>
      <div class="hero-cta" data-reveal style="justify-content:center;">
        <a href="/" class="btn btn-primary" data-hover>Back to home</a>
        <a href="/work/" class="btn btn-ghost" data-hover>See our work</a>
      </div>
    </div>
  </section>
</main>"""
    ld = [{"@type": "WebPage", "@id": SITE + path, "name": "Thank you",
           "isPartOf": {"@id": SITE + "/#website"}}]
    return page(path, "Thank you | Re-EL",
                "Your enquiry has been sent to Re-EL. We will reply to the address you provided, or you can reach us immediately on WhatsApp or by email.", body, ld)


def build_404():
    """404 must not be indexed, and should not depend on the homepage build."""
    path = "/404.html"
    body = """<main id="main">
  <section class="section" style="padding-top:180px;">
    <div class="container prose" style="text-align:center; max-width:640px; margin:0 auto;">
      <p class="eyebrow">404</p>
      <h1 style="margin-top:16px;">That page is not here.</h1>
      <p>The link may be old, or the address may have a typo. Everything Re-EL publishes is reachable from the homepage.</p>
      <div class="hero-cta" style="justify-content:center;">
        <a href="/" class="btn btn-primary">Back to home</a>
        <a href="/services/" class="btn btn-ghost">Browse services</a>
      </div>
    </div>
  </section>
</main>"""
    ld = [{"@type": "WebPage", "@id": SITE + path, "name": "Page not found"}]
    doc = page(path, "Page not found | Re-EL",
               "The page you were looking for does not exist on re-el.co.za. Head back to the homepage, or browse Re-EL services, work and insights.", body, ld)
    # rewrite robots for the error page
    t = doc.read_text(encoding="utf-8")
    t = t.replace('content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1"',
                  'content="noindex, follow"', 1)
    doc.write_text(t, encoding="utf-8")
    return doc



# --------------------------------------------------------------------------
# Products (V2, Better World)
# --------------------------------------------------------------------------
PRODUCTS = [
    dict(
        slug="clock-kit", name="Clock-Kit",
        cat="Transforming workforce management",
        title="Clock-Kit: Workforce Management Platform | Re-EL",
        desc="Clock-Kit is a Re-EL workforce attendance and clocking platform. Employers onboard teams; employees clock in/out and managers get trusted reporting.",
        summary="Location-aware clocking, offline-safe sync, leave & shifts, signed timesheets.",
        stack=["JavaScript","React","Node.js","MongoDB"],
        audiences=["For Employers","For Employees"],
        tenant_cta="I want Clock-Kit for my team (employer).",
        user_cta="I am an employee/staff and want to join Clock-Kit.",
        live="https://www.clock-kit.rf.gd/",
        problem="Paper sheets, WhatsApp forwards, buddy punching. Timesheets disputed every month.",
        solution="Location-aware, offline-safe clocking. Hosts review, sign and bill from one source of truth.",
        tenant_benefits=["Add shifts, staff and rules in one admin area","Trusted attendance records for payroll","Period reporting without manual exports","Onboarding and training for your team"],
        user_benefits=["Simple clock-in/out from any device","Clear personal attendance history","No paperwork, no queues"],
        steps=["Talk to Re-EL","We scope shifts, staff and rules","Team onboarding + go-live"],
        logo="/assets/img/clock-kit-logo.svg",
        visual="pv-clock",
    ),
    dict(
        slug="laundromaster", name="LaundroMaster",
        cat="Connecting businesses with opportunities",
        title="LaundroMaster: Laundry Platform for Tenants and Customers | Re-EL",
        desc="LaundroMaster connects laundry businesses as tenants with customers who book and pay. Re-EL. A better tomorrow, naturally.",
        summary="Find nearby laundromats, compare prices, book pickup, pay securely, track stages.",
        stack=["React","Node.js","Payments","Marketplace"],
        audiences=["For Tenants / Laundries","For Customers"],
        tenant_cta="I own a laundry and want to join LaundroMaster as a tenant.",
        user_cta="I want to use LaundroMaster as a customer.",
        live="https://laundromaster.re-el.co.za/apps/customer/",
        problem="Laundries depend on walk-ins and phone calls; customers can't discover, compare or book nearby providers in one place.",
        solution="LaundroMaster onboards laundries as tenants who list services and receive bookings, while customers find, book and pay nearby providers.",
        tenant_benefits=["Tenant storefront with services, pricing and availability","Bookings and payments handled in one flow","Discovery to customers in your area","Onboarding, training and ongoing support"],
        user_benefits=["Find nearby laundries and compare services","Book and pay without phone tag","Track order status"],
        steps=["Join as tenant (or as customer)","We set up your store / account","Go live and get bookings"],
        logo="/assets/img/laundromaster-logo.png",
        visual="pv-laundry",
    ),
    dict(
        slug="re-el-ecd", name="Re-EL ECD",
        cat="Empowering early childhood development",
        title="Re-EL ECD: Early Childhood Development Platform | Re-EL",
        desc="Re-EL ECD helps ECD centres, educators and parents with enrolment, records and communication, empowering early childhood development.",
        summary="Enrolment, learners, curriculum, assessments, attendance, finance, safety, parents.",
        stack=["React","Node.js","Records","Communication"],
        audiences=["For Centres","For Educators","For Parents"],
        tenant_cta="I run an ECD centre and want to onboard to Re-EL ECD.",
        user_cta="I am an educator/parent and want to join Re-EL ECD.",
        live="https://ecd.re-el.co.za",
        problem="ECD centres juggle enrolment, attendance, records and parent updates across paper, chats and spreadsheets.",
        solution="Re-EL ECD brings enrolment, records and parent communication into one trusted place, so educators focus on children's development.",
        tenant_benefits=["Centre admin: enrolment, staff and groups","Records that stay organised and retrievable","Parent communication in one place","Training for educators and admin"],
        user_benefits=["Educators: less admin, clearer records","Parents: stay informed on your child's progress"],
        steps=["Onboard your centre","We configure rooms, staff and enrolment","Go live with parent access"],
        logo="/assets/img/ecd-logo.png",
        visual="pv-ecd",
    ),
    dict(
        slug="mailer", name="Re-EL Mailer",
        cat="Professional business email",
        title="Re-EL Mailer: Professional Business Email | Re-EL",
        desc="Re-EL Mailer: professional business email on your domain, set up and supported by Re-EL. Live at mailer.re-el.co.za.",
        summary="Professional email on your domain. Setup, hosting and support.",
        stack=["Business Email","Domain Hosting","Support"],
        audiences=["For Businesses"],
        tenant_cta="I want professional business email for my company.",
        user_cta="I want professional business email for my company.",
        live="https://mailer.re-el.co.za",
        problem="Gmail addresses and shared inboxes look unprofessional and lose client trust.",
        solution="Re-EL Mailer puts your company on email on your own domain, set up and supported by Re-EL.",
        tenant_benefits=["Email on your domain (e.g. you@yourcompany.co.za)","Setup and migration handled","Ongoing support"],
        user_benefits=["Professional sender address","Works on any device"],
        steps=["Tell us your domain","We set up your mailboxes","Start sending"],
        logo="/assets/img/mailer-mark.svg",
        visual="pv-clock",
    ),
]

def build_product(pr, all_products):
    path = f"/products/{pr['slug']}/"
    trail = [("Products", "/products/"), (pr["name"], path)]
    tags = "".join(f"<span>{esc(t)}</span>" for t in pr["stack"])
    tenant_li = "\n".join(f"        <li>{esc(b)}</li>" for b in pr["tenant_benefits"])
    user_li = "\n".join(f"        <li>{esc(b)}</li>" for b in pr["user_benefits"])
    steps = "\n".join(f"        <div class=\"step3\" data-reveal><span class=\"s-num\">0{i+1}</span><h3>{esc(s.split(' (')[0])}</h3><p>{esc(s)}</p></div>" for i, s in enumerate(pr["steps"]))
    others = [(o["name"], o["summary"], f"/products/{o['slug']}/") for o in all_products if o["slug"] != pr["slug"]]
    live_link = f'<a href="{pr["live"]}" target="_blank" rel="noopener" class="btn btn-primary btn-small" data-hover>Visit live product</a>' if pr["live"] else ""
    body = f"""<main id="main">
{crumbs(trail)}
  <header class="page-hero container">
    <p class="eyebrow" data-reveal>PRODUCT · {esc(pr["cat"])}</p>
    <h1 data-reveal>{esc(pr["name"])}</h1>
    {f'<img src="{pr["logo"]}" alt="{esc(pr["name"])} logo" style="height:64px;width:auto;object-fit:contain;margin:12px 0 4px;" loading="lazy" decoding="async" />' if pr.get("logo") else ""}
    <p class="lead" data-reveal>{esc(pr["summary"])}</p>
    <div class="hero-tags" data-reveal>{tags}</div>
    <div class="dual-ctas" data-reveal>
      <a href="https://wa.me/27813864024" data-wa-msg="Hi Re-EL, {esc(pr["tenant_cta"])}" class="btn btn-primary" data-hover>Join as Business / Tenant</a>
      <a href="https://wa.me/27813864024" data-wa-msg="Hi Re-EL, {esc(pr["user_cta"])}" class="btn btn-ghost" data-hover>Join as User</a>
    </div>
  </header>
  <section class="section section-dark">
    <div class="container prose">
      <h2 data-reveal>The problem</h2>
      <p data-reveal>{esc(pr["problem"])}</p>
      <h2 data-reveal>The Re-EL solution</h2>
      <p data-reveal>{esc(pr["solution"])}</p>
    </div>
  </section>
  <section class="section">
    <div class="container">
      <p class="eyebrow" data-reveal>WHO IT'S FOR</p>
      <h2 class="section-title" data-reveal="split">Built for both sides of the platform.</h2>
      <div class="audience-banner">
        <div class="aud tenant" data-reveal><h3>Businesses &amp; tenants</h3><ul>{tenant_li}</ul><a href="https://wa.me/27813864024" data-wa-msg="Hi Re-EL, {esc(pr["tenant_cta"])}" class="btn btn-primary btn-small" data-hover>Onboard my organisation</a></div>
        <div class="aud" data-reveal><h3>Users, staff &amp; families</h3><ul>{user_li}</ul><a href="https://wa.me/27813864024" data-wa-msg="Hi Re-EL, {esc(pr["user_cta"])}" class="btn btn-ghost btn-small" data-hover>Get access</a></div>
      </div>
      <div class="steps-3">{steps}</div>
    </div>
  </section>
  <section class="section section-dark">
    <div class="container">
      <p class="eyebrow" data-reveal>MORE PRODUCTS</p>
      <h2 class="section-title" data-reveal="split">Possibilities, built.</h2>
      {cards([("Product", n, s, h) for n, s, h in others])}
    </div>
  </section>
  <section class="cta-section page-cta scarab-cta">
    <div class="container">
      <h2 data-reveal>Imagine what we can build.</h2>
      <p data-reveal>A better tomorrow. Naturally.</p>
      <svg class="scarab-line" viewBox="0 0 720 80" aria-hidden="true" focusable="false"><path d="M20,65 C120,10 220,75 360,40 C500,10 600,70 700,30"/></svg>
      <p class="scarab-flow"><span>IDEA</span><b>&rarr;</b><span>DESIGN</span><b>&rarr;</b><span>CODE</span><b>&rarr;</b><span>SYSTEM</span><b>&rarr;</b><span>IMPACT</span></p>
      <div class="hero-cta" data-reveal>
        <a href="/#contact" class="btn btn-primary" data-hover>Start a Project</a>
        <a href="/products/" class="btn btn-ghost" data-hover>All products</a>
      </div>
    </div>
  </section>
</main>"""
    ld = [
        breadcrumb_ld(path, trail),
        {"@type": "SoftwareApplication", "@id": f"{SITE}{path}#app", "name": pr["name"], "applicationCategory": "BusinessApplication", "operatingSystem": "Web", "creator": {"@id": SITE + "/#organization"}, "description": pr["summary"], "url": (pr["live"] if pr["live"] else SITE + path)},
    ]
    return page(path, pr["title"], pr["desc"], body, ld)

def build_products_index():
    path = "/products/"
    trail = [("Products", path)]
    rows = cards([("Product", pr["name"], pr["summary"], f"/products/{pr['slug']}/") for pr in PRODUCTS])
    body = f"""<main id="main">
{crumbs(trail)}
  <header class="page-hero container">
    <p class="eyebrow" data-reveal>OUR PRODUCTS</p>
    <h1 data-reveal>Products</h1>
    <p class="lead" data-reveal>Imagine a better world. Now imagine what we can build: Clock-Kit, LaundroMaster and Re-EL ECD. Every product is a step towards something better.</p>
  </header>
  <section class="section section-dark">
    <div class="container">
      <p class="eyebrow" data-reveal>POSSIBILITIES, BUILT</p>
      <h2 class="section-title" data-reveal="split">Real products. Real systems.</h2>
      {rows}
    </div>
  </section>
  <section class="cta-section page-cta">
    <div class="container">
      <h2 data-reveal>Not sure which product you need?</h2>
      <p data-reveal>Describe the problem and we will scope it.</p>
      <div class="hero-cta" data-reveal>
        <a href="/#contact" class="btn btn-primary" data-hover>Talk to Re-EL</a>
        <a href="/#contact" class="btn btn-ghost" data-hover>Start a Project</a>
      </div>
    </div>
  </section>
</main>"""
    ld = [
        breadcrumb_ld(path, trail),
        {"@type": "CollectionPage", "@id": f"{SITE}{path}#collection", "name": "Re-EL products", "isPartOf": {"@id": SITE + "/#website"}},
    ]
    return page(path, "Products: Clock-Kit, LaundroMaster, Re-EL ECD | Re-EL", "Re-EL products: Clock-Kit workforce management, LaundroMaster laundry marketplace, and Re-EL ECD early childhood development.", body, ld)

def build_results():
    path = "/results/"
    trail = [("Results", path)]
    body = f"""<main id="main">
{crumbs(trail)}
  <header class="page-hero container">
    <p class="eyebrow" data-reveal>QUALITY RESULTS</p>
    <h1 data-reveal>Results</h1>
    <p class="lead" data-reveal>We don't just build technology. We build possibilities, then we prove they work. Quality measured in outcomes, not adjectives.</p>
  </header>
  <section class="section section-dark">
    <div class="container">
      <div class="stats-row">
        <div class="stat" data-reveal><strong><span data-count="99" data-suffix="%+">0</span></strong><span>Uptime target</span></div>
        <div class="stat" data-reveal><strong><span data-count="48" data-suffix="h">0</span></strong><span>Support response</span></div>
        <div class="stat" data-reveal><strong><span data-count="100" data-suffix="%">0</span></strong><span>Custom-built</span></div>
        <div class="stat" data-reveal><strong><span data-count="7" data-suffix="-step">0</span></strong><span>Discovery to support</span></div>
      </div>
      <div class="results-grid">
        <article class="result-card" data-reveal><div class="r-metric">Clock-Kit</div><h3>Attendance you can trust</h3><p>Structured clock-in/out, period reporting, payroll from a complete record.</p></article>
        <article class="result-card" data-reveal><div class="r-metric">LaundroMaster</div><h3>Tenants + customers</h3><p>Laundry tenants onboarded, customers booking and paying in one flow.</p></article>
        <article class="result-card" data-reveal><div class="r-metric">Re-EL ECD</div><h3>Centres that thrive</h3><p>Enrolment, records and parent communication. Less admin, more development.</p></article>
        <article class="result-card" data-reveal><div class="r-metric">Standard</div><h3>Tested, accessible, supported</h3><p>Quality process from discovery to continuous improvement.</p></article>
      </div>
      <div class="before-after" data-reveal>
        <div class="ba before"><h4>Before Re-EL</h4><ul><li>Paper, chats and spreadsheets</li><li>Manual reporting every cycle</li><li>Disconnected tools</li><li>No support after launch</li></ul></div>
        <div class="ba after"><h4>With Re-EL</h4><ul><li>Structured records and reporting</li><li>Automated, connected workflows</li><li>Designed around real users</li><li>Ongoing support and training</li></ul></div>
      </div>
      <p data-reveal style="margin-top:32px;"><a class="work-link" href="/products/">Explore products &rarr;</a> <a class="work-link work-link-ext" href="/work/">Custom builds &rarr;</a></p>
    </div>
  </section>
  <section class="cta-section page-cta scarab-cta">
    <div class="container">
      <h2 data-reveal>Imagine what we can build.</h2>
      <p data-reveal>A better tomorrow. Naturally.</p>
      <div class="hero-cta" data-reveal><a href="/#contact" class="btn btn-primary" data-hover>Start a Project</a></div>
    </div>
  </section>
</main>"""
    ld = [breadcrumb_ld(path, trail), {"@type": "CollectionPage", "@id": f"{SITE}{path}#collection", "name": "Re-EL results"}]
    return page(path, "Results & Quality Standards | Re-EL", "Re-EL quality results: outcomes, quality standards, support SLAs and proof across Clock-Kit, LaundroMaster and Re-EL ECD.", body, ld)

def build_service_icon_map():
    """`<h3>Name</h3>` -> preceding inline SVG, shared by every service page."""
    return {m.group(2): m.group(1)
            for m in re.finditer(r"(<svg[^>]*>.*?</svg>)\s*<h3>([^<]+)</h3>", SRC, re.S)}



def build_sitemap():
    """Regenerate sitemap.xml from the page list. Utility pages are excluded."""
    urls = [(f"/", "1.0", "monthly", TODAY),
            ("/products/", "0.95", "monthly", TODAY),
            ("/results/", "0.9", "monthly", TODAY),
            ("/services/", "0.9", "monthly", TODAY),
            ("/work/", "0.9", "monthly", TODAY),
            ("/insights/", "0.8", "weekly", TODAY)]
    urls += [(f"/services/{x['slug']}/", "0.8", "monthly", TODAY) for x in SERVICES]
    urls += [(f"/work/{x['slug']}/", "0.7", "yearly", TODAY) for x in WORK]
    urls += [(f"/products/{x['slug']}/", "0.9", "monthly", TODAY) for x in PRODUCTS]
    urls += [(f"/insights/{x['slug']}/", "0.6", "yearly", TODAY) for x in POSTS]

    rows = ["<?xml version=\"1.0\" encoding=\"UTF-8\"?>",
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, prio, freq, mod in sorted(urls, key=lambda u: (u[0] != "/", u[0])):
        rows += ["  <url>",
                 f"    <loc>{SITE}{loc}</loc>",
                 f"    <lastmod>{mod}</lastmod>",
                 f"    <changefreq>{freq}</changefreq>",
                 f"    <priority>{prio}</priority>",
                 "  </url>"]
    rows.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(rows) + "\n", encoding="utf-8")
    return len(urls)



def main():
    build_service_icon_map()
    out = [build_products_index(), build_results()]
    for pr in PRODUCTS:
        out.append(build_product(pr, PRODUCTS))
    out.append(build_services_index())
    for s in SERVICES:
        out.append(build_service(s, SERVICES))
    out.append(build_work_index())
    for w in WORK:
        out.append(build_work(w, WORK))
    out.append(build_insights_index())
    for p in POSTS:
        out.append(build_post(p))
    out.append(build_thank_you())
    out.append(build_404())
    print(f"  wrote sitemap.xml ({build_sitemap()} urls)")
    for f in out:
        print("  wrote", f.relative_to(ROOT))


if __name__ == "__main__":
    main()
