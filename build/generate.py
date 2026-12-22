#!/usr/bin/env python3
"""Generate static SEO pages for SchoolGuru from the data embedded in public/index.html.

Run from the repo root:  python3 build/generate.py
Writes public/schools/, public/states/, public/lists/, public/sitemap.xml, public/llms.txt.
"""
import html, json, os, re, shutil, datetime
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, 'public')
SITE = 'https://schoolguru.com.au'
TODAY = datetime.date.today().isoformat()
FEE_YEAR = 2027  # the fee year people are searching for

STATE_NAME = {'NSW': 'New South Wales', 'VIC': 'Victoria', 'QLD': 'Queensland', 'WA': 'Western Australia',
              'SA': 'South Australia', 'TAS': 'Tasmania', 'ACT': 'Australian Capital Territory', 'NT': 'Northern Territory'}
STATE_CITY = {'NSW': 'Sydney', 'VIC': 'Melbourne', 'QLD': 'Brisbane', 'WA': 'Perth', 'SA': 'Adelaide',
              'TAS': 'Hobart', 'ACT': 'Canberra', 'NT': 'Darwin'}
STATE_ORDER = ['NSW', 'VIC', 'QLD', 'WA', 'SA', 'ACT', 'TAS', 'NT']
SECTOR = {'government': 'government', 'independent': 'independent', 'catholic': 'Catholic'}
GENDER = {'coed': 'co-educational', 'girls': 'girls', 'boys': 'boys', 'unknown': ''}
ENTRY = {'selective_test': 'Selective (entrance test)', 'catchment': 'Local catchment / zone',
         'application_interview': 'Application and interview', 'mixed': 'Mixed (catchment plus other pathways)',
         'open': 'Open enrolment'}

e = lambda s: html.escape(str(s), quote=True)


def slugify(s):
    s = re.sub(r"[’'`]", '', s.lower())
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def money(v):
    if v is None or v == '':
        return None
    try:
        return '$' + format(int(round(float(v))), ',')
    except (TypeError, ValueError):
        return None


def host(u):
    return re.sub(r'^https?://(www\.)?', '', u).rstrip('/')


def month(m):
    if not m:
        return ''
    try:
        return datetime.date(int(m[:4]), int(m[5:7]), 1).strftime('%B %Y')
    except ValueError:
        return m


def nice_date(iso):
    try:
        return datetime.date.fromisoformat(iso[:10]).strftime('%-d %B %Y')
    except (TypeError, ValueError):
        return iso or ''


def checked(s):
    return s.get('fees_checked_on') or CHECKED


def old_fees(s):
    fy = s.get('fee_year')
    return bool(fy) and fy < FEE_YEAR and s['sector'] != 'government'


def ref_note(s):
    if not old_fees(s):
        return ''
    return (f'<p class="m ref">{FEE_YEAR} fees for {e(s["name"])} were not published when we last checked, '
            f'so the figures shown are the school&rsquo;s {s["fee_year"]} fees, used as a reference.</p>')


def fee_range(s):
    y7, y12 = s.get('tuition_y7_aud'), s.get('tuition_y12_aud')
    vals = sorted(v for v in (y7, y12) if v)
    if not vals:
        return None
    return money(vals[0]) if vals[0] == vals[-1] else f"{money(vals[0])}–{money(vals[-1])}"


def intl_fee(s):
    return s.get('intl_fee_display_aud') or s.get('intl_fee_y10_12_aud') or s.get('international_senior_aud')


def load():
    h = open(os.path.join(PUB, 'index.html'), encoding='utf-8').read()
    d = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', h, re.S).group(1))
    return d


# ---------- page shell ----------

def page(path, title, desc, body, crumbs, jsonld=None):
    """crumbs: list of (name, url) from Home down to this page."""
    url = SITE + path
    bl = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': SITE + u} for i, (n, u) in enumerate(crumbs)]}
    lds = [bl] + (jsonld or [])
    ld = '\n'.join('<script type="application/ld+json">%s</script>' % json.dumps(x, ensure_ascii=False).replace('</', '<\\/') for x in lds)
    nav = ' › '.join('<a href="%s">%s</a>' % (u, e(n)) for n, u in crumbs[:-1]) + ' › <span>%s</span>' % e(crumbs[-1][0])
    return f'''<!DOCTYPE html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="SchoolGuru">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<link rel="stylesheet" href="/assets/site.css">
{ld}
<script src="/analytics.js" defer></script>
</head>
<body>
<header class="top"><div class="wrap"><a class="brand" href="/">SchoolGuru</a>
<nav><a href="/schools/">Schools</a><a href="/states/">States</a><a href="/lists/">Guides</a><a href="/#/secondary">Atlas</a></nav></div></header>
<main class="wrap">
<p class="crumbs">{nav}</p>
{body}
</main>
<footer><div class="wrap">SchoolGuru is a research compilation, not an official ranking or valuation. Fees and prices change: always check with the school. · <a href="/privacy/">Privacy Policy</a></div></footer>
</body>
</html>
'''


def write(path, content):
    fp = os.path.join(PUB, path.strip('/'), 'index.html')
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    open(fp, 'w', encoding='utf-8').write(content)


def ad(slot):
    return f'<div class="ad-slot" data-slot="{slot}"></div>'


# ---------- school facts ----------

def describe(s):
    parts = [SECTOR.get(s['sector'], s['sector']), GENDER.get(s['gender'], '')]
    kind = ' '.join(p for p in parts if p)
    lv = s.get('year_levels') or ''
    board = ' with boarding' if s.get('boarding') else ''
    return f"{kind} school{board} in {s['suburb']}, {s['state']}" + (f" ({lv})" if lv else '')


def fee_sentence(s):
    y7, y12, fy = s.get('tuition_y7_aud'), s.get('tuition_y12_aud'), s.get('fee_year')
    if s['sector'] == 'government':
        extra = money(s.get('extra_annual_aud'))
        t = f"As a government school, {s['name']} charges no tuition fees to Australian citizens and permanent residents"
        t += f"; expect around {extra} a year in voluntary contributions and materials charges (estimate)." if extra else '.'
        acc, fee = s.get('intl_accepts_y10_12'), money(intl_fee(s))
        if acc == 'yes' and fee:
            t += f" International students pay about {fee} a year in tuition ({s.get('intl_fee_year') or FEE_YEAR})."
        elif acc == 'no':
            t += " It does not enrol international student-visa holders."
        return t
    if y7 or y12:
        lo, hi = sorted(x for x in (y7, y12) if x) if (y7 and y12) else ([y7 or y12] * 2)
        rng = money(lo) if lo == hi else f"{money(lo)} to {money(hi)}"
        basis = {'official': 'as published by the school', 'secondary_source': 'from a secondary source',
                 'estimate': 'estimated'}.get(s.get('tuition_basis'), '')
        yr = f" in {fy}" if fy else ''
        return f"Annual tuition at {s['name']} is {rng}{yr} for Years 7 to 12 ({basis})."
    return f"Tuition fees for {s['name']} are not yet confirmed; check the school's website."


def intl_sentence(s):
    acc = s.get('intl_accepts_y10_12') or s.get('intl_accepts_y7_9')
    fee = money(s.get('intl_fee_display_aud') or s.get('intl_fee_y10_12_aud') or s.get('international_senior_aud'))
    note = s.get('intl_acceptance_note') or ''
    if acc == 'yes':
        t = f"Yes. {s['name']} accepts international students"
        t += f", with international tuition of about {fee} a year ({s.get('intl_fee_year') or s.get('fee_year')})." if fee else '.'
        return t + (' ' + note if note else '')
    if acc == 'no':
        return f"No. {note}" if note else f"No, {s['name']} does not currently enrol international student-visa holders."
    return note or 'Not confirmed. Contact the school or its state international education office.'


def admissions_sentence(s):
    a = s.get('admissions') or {}
    bits = [ENTRY.get(s.get('entry_type'), '')]
    for k in ('selective_or_test', 'catchment_or_zone', 'main_entry_points'):
        if a.get(k):
            bits.append(str(a[k]))
    bits = [b for b in bits if b]
    return '. '.join(b.rstrip('.') for b in bits) + '.' if bits else ''


def housing_sentence(s):
    sub = s.get('housing_data_suburb') or s['suburb']
    hm, um, mo = money(s.get('house_median_aud')), money(s.get('unit_median_aud')), month(s.get('house_median_month'))
    hr, ur = money(s.get('house_rent_weekly_aud')), money(s.get('unit_rent_weekly_aud'))
    if not (hm or um):
        return ''
    t = f"The median house price in {sub} is {hm}" if hm else f"The median unit price in {sub} is {um}"
    if hm and um:
        t += f" and the median unit price is {um}"
    t += f" ({mo})." if mo else '.'
    if hr or ur:
        t += ' Typical weekly rent: ' + ', '.join(x for x in (f"{hr} for a house" if hr else '', f"{ur} for a unit" if ur else '') if x) + '.'
    if s.get('housing_proxy'):
        t += f" (Figures are for nearby {sub}, used as a proxy.)"
    return t


def rows(pairs):
    return '<table class="facts">' + ''.join(f'<tr><th>{e(k)}</th><td>{v}</td></tr>' for k, v in pairs if v not in (None, '', '—', '$0')) + '</table>'


def school_page(s, slug, siblings):
    name = s['name']
    desc_line = describe(s)
    fee = fee_sentence(s)
    intl = intl_sentence(s)
    adm = admissions_sentence(s)
    hs = housing_sentence(s)
    cd = s.get('cost_domestic') or {}
    ci = s.get('cost_international') or {}
    prog = s.get('programs') or {}

    art = 'an' if desc_line[:1].lower() in 'aeiou' else 'a'
    lede = f"<p class='lede'><strong>{e(name)}</strong> is {art} {e(desc_line)}. {e(fee)}"
    if hs:
        lede += ' ' + e(hs)
    lede += '</p>'

    fees = rows([
        ('Tuition, Year 7', money(s.get('tuition_y7_aud')) if s['sector'] != 'government' else 'No tuition (citizens/PR)'),
        ('Tuition, Year 10', money(cd.get('tuition_y10'))),
        ('Tuition, Year 12', money(s.get('tuition_y12_aud')) if s['sector'] != 'government' else None),
        ('Voluntary contributions & materials (est.)' if s['sector'] == 'government' else 'Other annual charges (est.)', money(s.get('extra_annual_aud'))),
        ('Compulsory levies (annual)', money(cd.get('levies_annual'))),
        ('Application fee', money(cd.get('application_fee'))),
        ('Enrolment / acceptance fee', money(cd.get('enrolment_or_acceptance_fee'))),
        ('Boarding (annual)', money(cd.get('boarding_annual') or s.get('domestic_boarding_aud'))),
        ('Fee schedule year', s.get('fee_year')),
        ('Fee source', f'<a href="{e(s["fee_source_url"])}" rel="nofollow noopener">school / official source</a>' if s.get('fee_source_url') else None),
    ])
    intl_rows = rows([
        ('Accepts international students (Years 10–12)', {'yes': 'Yes', 'no': 'No'}.get(s.get('intl_accepts_y10_12'), 'Unconfirmed')),
        ('International tuition, Years 7–9', money(s.get('intl_fee_y7_9_aud') or ci.get('tuition_y7_9'))),
        ('International tuition, Years 10–12', money(s.get('intl_fee_y10_12_aud') or ci.get('tuition_y10_12'))),
        ('Homestay (weekly)', money(ci.get('homestay_weekly'))),
        ('Student health cover (OSHC, est. annual)', money(ci.get('oshc_annual_est'))),
        ('Estimated first-year total', money(s.get('intl_total_first_year_aud'))),
        ('CRICOS provider code', e(s['cricos_provider_code']) if s.get('cricos_provider_code') else None),
    ])
    profile_rows = rows([
        ('Sector', e(SECTOR.get(s['sector'], s['sector']).capitalize())),
        ('Students', e(GENDER.get(s['gender'], '').capitalize() or '—')),
        ('Year levels', e(s.get('year_levels') or '')),
        ('Entry', e(ENTRY.get(s.get('entry_type'), ''))),
        ('Senior certificate', e(s.get('senior_certificate') or prog.get('senior_certificate') or '')),
        ('International Baccalaureate', 'Yes' if s.get('ib_offered') else None),
        ('Boarding', 'Yes' if s.get('boarding') else 'No'),
        ('Founded', s.get('founded_year')),
        ('Enrolment', format(s['enrol_total'], ',') + ' students' if s.get('enrol_total') else None),
        ('Students per teacher', s.get('students_per_teacher')),
        ('ICSEA (socio-educational advantage)', s.get('icsea')),
        ('Address', e(s.get('address') or f"{s['suburb']} {s['state']} {s.get('postcode', '')}")),
        ('Website', f'<a href="{e(s["website"])}" rel="noopener">{e(host(s["website"]))}</a>' if s.get('website') else None),
    ])
    housing_rows = rows([
        ('Median house price', money(s.get('house_median_aud'))),
        ('Median unit price', money(s.get('unit_median_aud'))),
        ('House price change, 10 years', f"{s['house_growth_10y_pct']:+.0f}%" if isinstance(s.get('house_growth_10y_pct'), (int, float)) else None),
        ('Weekly rent, house', money(s.get('house_rent_weekly_aud'))),
        ('Weekly rent, unit', money(s.get('unit_rent_weekly_aud'))),
        ('Data month', month(s.get('house_median_month'))),
    ])
    hl = ''.join(f'<li>{e(x)}</li>' for x in (s.get('highlights') or []))
    spec = ', '.join(s.get('specialties') or [])
    srcs = ''.join(f'<li><a href="{e(u)}" rel="nofollow noopener">{e(host(u)[:70])}</a></li>' for u in (s.get('source_urls') or [])[:12])

    faqs = [(f"How much are the fees at {name}?", fee),
            (f"Does {name} accept international students?", intl)]
    if adm:
        faqs.append((f"How do you get into {name}?", adm))
    if hs:
        faqs.append((f"How much does a house cost near {name}?", hs))
    faq_html = ''.join(f'<h3>{e(q)}</h3><p>{e(a)}</p>' for q, a in faqs)

    sib = ''.join(f'<li><a href="/schools/{sl}/">{e(x["name"])}</a> <span class="m">{e(x["suburb"])} · {e(fee_short(x))}</span></li>' for x, sl in siblings)

    body = f'''<h1>{e(name)}</h1>
{lede}
{ad('school-top')}
<h2>Fees and costs ({FEE_YEAR})</h2>{fees}\n{ref_note(s)}<p class="m">Fees checked {e(nice_date(checked(s)))}.</p>
<h2>International students</h2><p>{e(intl)}</p>{intl_rows}
<h2>School profile</h2>
{('<p>' + e(s['profile']) + '</p>') if s.get('profile') else ''}
{profile_rows}
{('<p><strong>Known for:</strong> ' + e(spec) + '</p>') if spec else ''}
{('<ul class="hl">' + hl + '</ul>') if hl else ''}
{('<h2>Admissions</h2><p>' + e(adm) + '</p>') if adm else ''}
{ad('school-mid')}
{('<h2>Housing near ' + e(name) + '</h2><p>' + e(hs) + '</p>' + housing_rows) if hs else ''}
<h2>Frequently asked questions</h2>{faq_html}
<h2>Other {e(STATE_NAME[s["state"]])} schools</h2><ul class="list">{sib}</ul>
<p><a href="/states/{s["state"].lower()}/">All {e(s["state"])} schools on SchoolGuru →</a></p>
<h2>Sources</h2><ul class="src">{srcs}</ul>
<p class="m">Fees checked {e(nice_date(checked(s)))}. Spotted an error? Email <a href="mailto:hello@schoolguru.com.au">hello@schoolguru.com.au</a>.</p>'''

    school_ld = {'@context': 'https://schema.org', '@type': ['School', 'EducationalOrganization'], 'name': name,
                 'url': SITE + f'/schools/{slug}/',
                 'address': {'@type': 'PostalAddress', 'streetAddress': (s.get('address') or '').split(',')[0],
                             'addressLocality': s['suburb'], 'addressRegion': s['state'],
                             'postalCode': s.get('postcode'), 'addressCountry': 'AU'}}
    if s.get('lat') and s.get('lon'):
        school_ld['geo'] = {'@type': 'GeoCoordinates', 'latitude': s['lat'], 'longitude': s['lon']}
    if s.get('website'):
        school_ld['sameAs'] = [s['website']]
    if s.get('founded_year'):
        school_ld['foundingDate'] = str(s['founded_year'])
    faq_ld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faqs]}

    title, desc = title_desc(s)
    return page(f'/schools/{slug}/', title, desc[:300], body,
                [('Home', '/'), ('Schools', '/schools/'), (STATE_NAME[s['state']], f"/states/{s['state'].lower()}/"), (name, f'/schools/{slug}/')],
                [school_ld, faq_ld, {'@context': 'https://schema.org', '@type': 'WebPage', 'url': SITE + f'/schools/{slug}/', 'name': title, 'dateModified': checked(s)}])


def title_desc(s):
    name, Y = s['name'], FEE_YEAR
    acc, ifee = s.get('intl_accepts_y10_12'), money(intl_fee(s))
    entry = {'selective_test': 'selective entry test', 'catchment': 'local catchment', 'application_interview': 'application and interview',
             'mixed': 'catchment plus other pathways', 'open': 'open enrolment'}.get(s.get('entry_type'), '')
    hm = money(s.get('house_median_aud'))
    if s['sector'] == 'government':
        extra = money(s.get('extra_annual_aud'))
        tail = f"No Tuition, ~{extra}/yr Costs" if extra else "No Tuition for Locals"
        if acc == 'yes' and ifee and (s.get('intl_fee_year') or 0) >= Y:
            tail = f"Free for Locals, Intl {ifee}"
        title = f"{name} Fees {Y}: {tail}"
        if len(title) > 62:
            title = f"{name} Fees {Y}: No Tuition"
        desc = f"{name} ({s['suburb']}, {s['state']}) charges no tuition for local students" + \
               (f"; about {extra} a year in voluntary contributions." if extra else '.') + \
               (f" International students: {ifee} a year ({s.get('intl_fee_year') or Y})." if acc == 'yes' and ifee else ' Not open to international students.' if acc == 'no' else '')
        for extra_bit in ((f" Entry: {entry}." if entry else ''), (f" Median house nearby {hm}." if hm else '')):
            if len(desc + extra_bit) <= 160:
                desc += extra_bit
        return title, desc
    rng = fee_range(s)
    cd = s.get('cost_domestic') or {}
    if rng and not old_fees(s):
        title = f"{name} Fees {Y}: {rng} a Year"
        if len(title) > 62:
            title = f"{name} Fees {Y}: {rng}"
    else:
        title = f"{name} Fees {Y}: Tuition, Entry & Costs"
        if len(title) > 62:
            title = f"{name} Fees {Y}: Tuition & Costs"
        if len(title) > 62:
            title = f"{name} Fees {Y}"
    if rng:
        yr = f" (based on {s['fee_year']} fees)" if old_fees(s) else ''
        desc = f"{name} {Y} fees: tuition {rng} a year{yr}."
    else:
        desc = f"{name} fees {Y}: tuition not yet confirmed."
    one = (cd.get('application_fee') or 0) + (cd.get('enrolment_or_acceptance_fee') or 0)
    bits = [f" One-off fees {money(one)}." if one else '',
            f" International: {ifee} a year." if acc == 'yes' and ifee else ' No international students.' if acc == 'no' else '',
            f" Entry: {entry}." if entry else '', f" Median house nearby {hm}." if hm else '']
    for b in bits:
        if b and len(desc + b) <= 160:
            desc += b
    return title, desc


def fee_short(s):
    if s['sector'] == 'government':
        return 'no tuition (government)'
    y = s.get('tuition_y12_aud') or s.get('tuition_y7_aud')
    return f"{money(y)} a year" if y else 'fees unconfirmed'


def table(schools, slugs, cols=('fee', 'intl', 'house')):
    head = '<tr><th>School</th><th>Suburb</th><th>Type</th>' + \
           ('<th>Tuition (Y12)</th>' if 'fee' in cols else '') + ('<th>Intl tuition</th>' if 'intl' in cols else '') + \
           ('<th>Median house</th>' if 'house' in cols else '') + '</tr>'
    body = ''
    for s in schools:
        t = ' '.join(x for x in (SECTOR.get(s['sector']), GENDER.get(s['gender'])) if x)
        fee = 'No tuition' if s['sector'] == 'government' else (money(s.get('tuition_y12_aud') or s.get('tuition_y7_aud')) or '—')
        if old_fees(s) and fee != '—':
            fee += f' <small class="m">({s["fee_year"]})</small>'
        intl = money(s.get('intl_fee_display_aud') or s.get('intl_fee_y10_12_aud')) or ('—' if s.get('intl_accepts_y10_12') != 'no' else 'Not accepted')
        body += f'<tr><td><a href="/schools/{slugs[s["id"]]}/">{e(s["name"])}</a></td><td>{e(s["suburb"])}, {e(s["state"])}</td><td>{e(t)}</td>' + \
                (f'<td>{fee}</td>' if 'fee' in cols else '') + (f'<td>{intl}</td>' if 'intl' in cols else '') + \
                (f'<td>{money(s.get("house_median_aud")) or "—"}</td>' if 'house' in cols else '') + '</tr>'
    return f'<div class="tw"><table class="grid"><thead>{head}</thead><tbody>{body}</tbody></table></div>'


def item_list_ld(name, schools, slugs):
    return {'@context': 'https://schema.org', '@type': 'ItemList', 'name': name, 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'url': SITE + f'/schools/{slugs[s["id"]]}/', 'name': s['name']} for i, s in enumerate(schools)]}


def main():
    global CHECKED
    d = load()
    S = d['schools']
    CHECKED = d['meta'].get('checked_on', TODAY)
    for sub in ('schools', 'states', 'lists'):
        shutil.rmtree(os.path.join(PUB, sub), ignore_errors=True)

    slugs, used = {}, set()
    for s in S:
        sl = slugify(s['name'])
        if sl in used:
            sl = f"{sl}-{slugify(s['suburb'])}"
        used.add(sl)
        slugs[s['id']] = sl

    by_state = defaultdict(list)
    for s in S:
        by_state[s['state']].append(s)
    urls = ['/', '/privacy/', '/schools/', '/states/', '/lists/']

    # School pages
    for s in S:
        sib = sorted((x for x in by_state[s['state']] if x is not s), key=lambda x: x['name'])[:12]
        write(f'/schools/{slugs[s["id"]]}/', school_page(s, slugs[s['id']], [(x, slugs[x['id']]) for x in sib]))
        urls.append(f'/schools/{slugs[s["id"]]}/')

    # State pages
    st_links = ''
    for st in STATE_ORDER:
        L = sorted(by_state[st], key=lambda x: x['name'])
        priv = [x for x in L if x['sector'] != 'government' and (x.get('tuition_y12_aud') or x.get('tuition_y7_aud'))]
        fees = sorted(x.get('tuition_y12_aud') or x.get('tuition_y7_aud') for x in priv)
        intl = [x for x in L if x.get('intl_accepts_y10_12') == 'yes']
        lede = (f"SchoolGuru profiles {len(L)} schools in {STATE_NAME[st]}: {sum(1 for x in L if x['sector']=='government')} government and "
                f"{len(L) - sum(1 for x in L if x['sector']=='government')} non-government. ")
        if fees:
            lede += f"Published non-government tuition ranges from {money(fees[0])} to {money(fees[-1])} a year. "
        lede += f"{len(intl)} of these schools accept international students in Years 10–12."
        body = f'<h1>Schools in {e(STATE_NAME[st])}: fees and house prices</h1><p class="lede">{e(lede)}</p>{ad("state-top")}' + \
               table(L, slugs) + \
               f'<h2>Guides for {e(st)}</h2><ul class="list"><li><a href="/lists/private-school-fees-{STATE_CITY[st].lower()}/">Private school fees in {e(STATE_CITY[st])}</a></li>' + \
               f'<li><a href="/lists/international-student-schools-{st.lower()}/">{e(st)} schools that accept international students</a></li></ul>'
        write(f'/states/{st.lower()}/', page(f'/states/{st.lower()}/', f"Schools in {STATE_NAME[st]}: Fees, International Students & House Prices",
                                              f"Compare {len(L)} {STATE_NAME[st]} schools by tuition, international student fees and nearby median house prices.",
                                              body, [('Home', '/'), ('States', '/states/'), (STATE_NAME[st], f'/states/{st.lower()}/')],
                                              [item_list_ld(f'Schools in {STATE_NAME[st]}', L, slugs)]))
        urls.append(f'/states/{st.lower()}/')
        st_links += f'<li><a href="/states/{st.lower()}/">{e(STATE_NAME[st])}</a> <span class="m">{len(L)} schools</span></li>'
    write('/states/', page('/states/', 'Australian Schools by State | SchoolGuru', 'Browse Australian school fees, international student information and house prices by state and territory.',
                           f'<h1>Schools by state and territory</h1><ul class="list">{st_links}</ul>', [('Home', '/'), ('States', '/states/')]))

    # List pages
    lists = []

    def add_list(slug, title, h1, intro, L, cols=('fee', 'intl', 'house')):
        if len(L) < 3:
            return
        body = f'<h1>{e(h1)}</h1><p class="lede">{e(intro)}</p>{ad("list-top")}' + table(L, slugs, cols) + \
               f'<p class="m">Fees marked with an earlier year are that year\'s fees, used as a reference until the school publishes {FEE_YEAR} fees. ' + \
               f'Fees are annual tuition for the year shown on each school page, from the school or official sources where available. Check with each school before enrolling. Data checked {e(CHECKED)}.</p>'
        write(f'/lists/{slug}/', page(f'/lists/{slug}/', title, intro[:300], body,
                                      [('Home', '/'), ('Guides', '/lists/'), (h1, f'/lists/{slug}/')], [item_list_ld(h1, L, slugs)]))
        urls.append(f'/lists/{slug}/')
        lists.append((slug, h1, len(L)))

    fee_of = lambda x: x.get('tuition_y12_aud') or x.get('tuition_y7_aud') or 0
    priv_all = sorted((x for x in S if x['sector'] != 'government' and fee_of(x)), key=fee_of, reverse=True)
    yr = max((x.get('fee_year') or 0) for x in S) or ''
    add_list('most-expensive-private-schools-australia', f'Most Expensive Private Schools in Australia ({yr} Fees)',
             f'Most expensive private schools in Australia ({yr})',
             f"The {min(20, len(priv_all))} highest annual tuition fees among the private schools SchoolGuru profiles. The top fee is {money(fee_of(priv_all[0]))} a year at {priv_all[0]['name']}.",
             priv_all[:20])
    for st in STATE_ORDER:
        city = STATE_CITY[st]
        L = sorted((x for x in priv_all if x['state'] == st), key=fee_of, reverse=True)
        if L:
            add_list(f'private-school-fees-{city.lower()}', f'Private School Fees in {city} ({yr}): Compare Tuition',
                     f'Private school fees in {city} ({yr})',
                     f"Annual tuition at {len(L)} private schools in and around {city}, from {money(fee_of(L[-1]))} to {money(fee_of(L[0]))}, with international fees and nearby house prices.", L)
        I = sorted((x for x in by_state[st] if x.get('intl_accepts_y10_12') == 'yes'), key=lambda x: x['name'])
        add_list(f'international-student-schools-{st.lower()}', f'{STATE_NAME[st]} Schools for International Students: Fees & Entry',
                 f'{STATE_NAME[st]} schools that accept international students',
                 f"{len(I)} {STATE_NAME[st]} schools on SchoolGuru accept international students in Years 10–12. Compare international tuition and local house prices.", I)
    intl_all = sorted((x for x in S if x.get('intl_accepts_y10_12') == 'yes' and (x.get('intl_fee_display_aud') or x.get('intl_fee_y10_12_aud'))),
                      key=lambda x: x.get('intl_fee_display_aud') or x.get('intl_fee_y10_12_aud'))
    if intl_all:
        f0 = intl_all[0].get('intl_fee_display_aud') or intl_all[0].get('intl_fee_y10_12_aud')
        add_list('international-student-school-fees-australia', 'International Student School Fees in Australia: Compare Schools',
                 'International student school fees in Australia',
                 f"Annual international tuition at {len(intl_all)} Australian schools, lowest first, starting at {money(f0)}.", intl_all)
    for g, label in (('girls', 'Girls'), ('boys', 'Boys')):
        L = sorted((x for x in S if x['gender'] == g), key=lambda x: (x['state'], x['name']))
        add_list(f'{g}-schools-australia', f'{label} Schools in Australia: Fees & Locations', f'{label} schools in Australia',
                 f"{len(L)} single-sex {g} schools across Australia, with tuition, international fees and nearby house prices.", L)
    L = sorted((x for x in S if x.get('entry_type') == 'selective_test'), key=lambda x: (x['state'], x['name']))
    add_list('selective-entry-schools-australia', 'Selective Entry Schools in Australia (Entrance Test)', 'Selective entry schools in Australia',
             f"{len(L)} schools on SchoolGuru that admit students through an entrance test, listed by state.", L)
    L = sorted((x for x in S if x.get('boarding')), key=fee_of, reverse=True)
    add_list('boarding-schools-australia', 'Boarding Schools in Australia: Tuition & Locations', 'Boarding schools in Australia',
             f"{len(L)} Australian schools with boarding on SchoolGuru, with day tuition and international fees.", L)
    L = sorted((x for x in S if x.get('ib_offered')), key=lambda x: (x['state'], x['name']))
    add_list('ib-schools-australia', 'International Baccalaureate (IB) Schools in Australia', 'IB schools in Australia',
             f"{len(L)} schools on SchoolGuru that offer the International Baccalaureate, with fees and locations.", L)

    li = ''.join(f'<li><a href="/lists/{sl}/">{e(h)}</a> <span class="m">{n} schools</span></li>' for sl, h, n in lists)
    write('/lists/', page('/lists/', 'School Fee Guides & Lists | SchoolGuru', 'Guides comparing Australian school fees, international student options, boarding, IB and selective schools.',
                          f'<h1>Guides and lists</h1><ul class="list">{li}</ul>', [('Home', '/'), ('Guides', '/lists/')]))

    # Schools index
    blocks = ''
    for st in STATE_ORDER:
        blocks += f'<h2>{e(STATE_NAME[st])}</h2><ul class="cols">' + ''.join(
            f'<li><a href="/schools/{slugs[x["id"]]}/">{e(x["name"])}</a></li>' for x in sorted(by_state[st], key=lambda x: x['name'])) + '</ul>'
    write('/schools/', page('/schools/', 'All School Profiles | SchoolGuru', f'Fees, international student information and house prices for {len(S)} Australian schools.',
                            f'<h1>School profiles</h1><p class="lede">Detailed fees, international student information, admissions and nearby house prices for {len(S)} Australian schools.</p>{blocks}',
                            [('Home', '/'), ('Schools', '/schools/')]))

    # Sitemap and llms.txt
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + \
         ''.join(f'  <url><loc>{SITE}{u}</loc><lastmod>{TODAY}</lastmod></url>\n' for u in urls) + '</urlset>\n'
    open(os.path.join(PUB, 'sitemap.xml'), 'w').write(sm)
    llms = f"""# SchoolGuru

> Australian school fees, international student information, admissions and nearby house prices. Research compilation from school websites, state education departments, ACARA My School and property data publishers. Not an official ranking. Data checked {CHECKED}.

## Guides
""" + ''.join(f"- [{h}]({SITE}/lists/{sl}/)\n" for sl, h, n in lists) + "\n## States\n" + \
        ''.join(f"- [{STATE_NAME[st]}]({SITE}/states/{st.lower()}/)\n" for st in STATE_ORDER) + \
        f"\n## School profiles\n- [All {len(S)} school profiles]({SITE}/schools/)\n"
    open(os.path.join(PUB, 'llms.txt'), 'w').write(llms)
    print(f"{len(urls)} URLs: {len(S)} schools, {len(STATE_ORDER)} states, {len(lists)} lists")


CHECKED = TODAY
if __name__ == '__main__':
    main()
