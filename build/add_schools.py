#!/usr/bin/env python3
"""Promote schools to full profiles (or add brand-new ones) using fees read from each school's own published schedule.

Run from the repo root:  python3 build/add_schools.py   then   python3 build/generate.py
Idempotent: re-running replaces the records it manages (matched by id).
Data for each school lives in build/new_schools/*.json (one list of school specs per file).
Conventions match build/apply_fee_updates.py: tuition_* = tuition only, levies_annual = compulsory annual
levies for the senior year, annual_tuition_aud = highest secondary year's tuition.
"""
import copy, glob, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, 'public', 'index.html')
SPECS = os.path.join(ROOT, 'build', 'new_schools')

HOUSING = ['house_median_aud', 'house_median_month', 'house_median_basis', 'house_growth_10y_pct', 'house_sales_12m',
           'unit_median_aud', 'unit_median_month', 'unit_median_basis', 'unit_growth_10y_pct', 'unit_sales_12m',
           'house_rent_weekly_aud', 'unit_rent_weekly_aud', 'annual_rent_aud', 'annual_rent_basis', 'housing_data_suburb']
ACARA = ['acara_sml_id', 'acara_year_range', 'icsea', 'icsea_percentile', 'sea_bottom_pct', 'sea_lower_mid_pct',
         'sea_upper_mid_pct', 'sea_top_pct', 'enrol_total', 'enrol_girls', 'enrol_boys', 'teaching_fte',
         'students_per_teacher', 'lbote_pct', 'indigenous_pct', 'enrol_change_5y_pct', 'remoteness', 'sa4_name',
         'lga', 'lat', 'lon', 'nearest_capital', 'capital_distance_km', 'cricos_status', 'cricos_provider_code',
         'cricos_provider_name', 'acara_type', 'enrol_by_year', 'governing_body', 'website', 'gender_detail', 'postcode']


def blank(template):
    s = {}
    for k, v in template.items():
        s[k] = {kk: None for kk in v} if isinstance(v, dict) else ([] if isinstance(v, list) else None)
    return s


def basic_rows(d):
    b = d['basic']
    out = {}
    for r in b['rows']:
        x = dict(zip(b['cols'], r))
        for k, v in b['dict'].items():
            if k in x and isinstance(x[k], int) and isinstance(v, list):
                x[k] = v[x[k]]
        out[x['id']] = x
    return out


def build(spec, template, basic, full, previous):
    s = blank(template)
    src = basic.get(spec.get('basic_id')) or previous.get(spec['id']) or {}
    for k in ACARA + ['name', 'state', 'sector', 'gender', 'suburb', 'year_levels']:
        if src.get(k) is not None:
            s[k] = src[k]
    for k in ('name', 'state', 'sector', 'gender', 'suburb', 'postcode', 'year_levels', 'address', 'website', 'founded_year',
              'boarding', 'ib_offered', 'entry_type', 'senior_certificate', 'profile', 'highlights', 'specialties',
              'enrol_total', 'lat', 'lon', 'nearest_capital', 'cricos_provider_code', 'gender_detail', 'aliases'):
        if k in spec:
            s[k] = spec[k]
    s['id'] = spec['id']
    if not spec.get('profile'):
        kind = {'government': 'government', 'catholic': 'Catholic', 'independent': 'independent'}.get(s.get('sector'), '')
        g = {'coed': 'co-educational', 'girls': 'girls\'', 'boys': 'boys\''}.get(s.get('gender'), '')
        city = s.get('nearest_capital') or ''
        n = s.get('enrol_total')
        s['profile'] = (f"{s['name']} is {'an' if kind[:1].lower() in 'aeiou' else 'a'} {kind} {g} school for {s.get('year_levels') or 'its year levels'} "
                        f"in {s['suburb']}{', ' + city if city and city != s['suburb'] else ''}" + (f", with about {n:,} students." if n else '.'))
    s['tier'] = 'full'
    s['boarding'] = bool(spec.get('boarding', False))
    s['ib_offered'] = bool(spec.get('ib_offered', False))
    s['fees_checked_on'] = spec['checked']
    s['source_urls'] = spec.get('sources', [])
    s['admissions'] = dict(s['admissions'] or {}, entry_type=spec.get('entry_type'),
                           selective_or_test=spec.get('selective_or_test'), catchment_or_zone=spec.get('catchment_or_zone'),
                           main_entry_points=spec.get('main_entry_points'))
    s['programs'] = dict(s['programs'] or {}, senior_certificate=spec.get('senior_certificate'))
    # housing: reuse an existing full school's figures for the same suburb
    for x in full:
        if x['state'] == s['state'] and str(x.get('postcode')) == str(s.get('postcode')) and \
                (x.get('housing_data_suburb') or x['suburb']).lower() == (s['suburb'] or '').lower() and x.get('house_median_aud'):
            for k in HOUSING:
                s[k] = x.get(k)
            s['housing_proxy'] = False
            break
    # fees
    dom = spec.get('dom')
    cd = s['cost_domestic']
    if s['sector'] == 'government':
        s.update(annual_tuition_aud=0, tuition_y7_aud=0, tuition_y12_aud=0, tuition_basis='official_policy',
                 tuition_note='Government school: no tuition for citizens/permanent residents; voluntary contributions and materials charges are separate.',
                 fee_year=spec.get('fee_year'), fee_source_url=spec.get('fee_src'), extra_annual_aud=spec.get('extra'),
                 extra_basis='official' if spec.get('extra') else None)
        cd.update(tuition_y7=0, tuition_y10=0, tuition_y12=0, note=spec.get('fee_note'))
    elif dom:
        s.update(tuition_y7_aud=dom.get('y7'), tuition_y12_aud=dom.get('y12'), annual_tuition_aud=dom.get('y12'),
                 tuition_basis='official', fee_year=dom['year'], fee_source_url=dom['src'], tuition_note='')
        cd.update(tuition_y7=dom.get('y7'), tuition_y10=dom.get('y10'), tuition_y12=dom.get('y12'),
                  levies_annual=dom.get('levies'), application_fee=dom.get('app'),
                  enrolment_or_acceptance_fee=dom.get('enrol'), boarding_annual=dom.get('boarding'),
                  note=dom.get('note'), source_url=dom['src'])
        s['domestic_annual_cost_est_aud'] = (dom.get('y12') or 0) + (dom.get('levies') or 0) or None
        one = (dom.get('app') or 0) + (dom.get('enrol') or 0)
        s['domestic_one_off_fees_aud'] = one or None
        s['domestic_boarding_aud'] = dom.get('boarding')
    else:
        s.update(tuition_basis='pending', fee_year=None,
                 tuition_note=spec.get('fee_note') or 'Domestic fees are not published online; contact the school.')
    it = spec.get('intl')
    s['intl_accepts_y7_9'] = s['intl_accepts_y10_12'] = spec.get('intl_accepts', 'unknown')
    s['intl_acceptance_note'] = spec.get('intl_note')
    s['intl_acceptance_basis'] = 'official'
    if it:
        s.update(intl_fee_y7_9_aud=it.get('y7_9'), intl_fee_y10_12_aud=it.get('y10_12'), intl_fee_display_aud=it.get('y10_12'),
                 intl_fee_year=it['year'], intl_fee_basis='official', intl_fee_source_url=it['src'], intl_fee_note=it.get('note'))
        s['cost_international'].update(tuition_y7_9=it.get('y7_9'), tuition_y10_12=it.get('y10_12'),
                                       application_fee=it.get('app'), enrolment_or_confirmation_fee=it.get('enrol'),
                                       homestay_weekly=it.get('homestay_weekly'), oshc_annual_est=it.get('oshc'),
                                       boarding_annual=it.get('boarding'), note=it.get('note'), source_url=it['src'])
    else:
        s['intl_fee_basis'] = 'not_applicable' if spec.get('intl_accepts') == 'no' else 'pending'
    return s


def main():
    h = open(INDEX, encoding='utf-8').read()
    m = re.search(r'(<script id="data" type="application/json">)(.*?)(</script>)', h, re.S)
    d = json.loads(m.group(2))
    specs = []
    for f in sorted(glob.glob(os.path.join(SPECS, '*.json'))):
        specs += json.load(open(f, encoding='utf-8'))
    template = copy.deepcopy(d['schools'][0])
    basic = basic_rows(d)
    ids = {sp['id'] for sp in specs}
    previous = {x['id']: x for x in d['schools'] if x['id'] in ids}
    full = [x for x in d['schools'] if x['id'] not in ids]
    new = [build(sp, template, basic, full, previous) for sp in specs]
    d['schools'] = full + new
    # drop promoted schools from the basic tier so they are not listed twice
    promoted = {sp.get('basic_id') for sp in specs if sp.get('basic_id')}
    b = d['basic']
    b['rows'] = [r for r in b['rows'] if r[0] not in promoted]
    d['meta']['tiers'] = {'full': len(d['schools']), 'basic': len(b['rows'])}
    raw = json.dumps(d, separators=(',', ':'), ensure_ascii=False)
    open(INDEX, 'w', encoding='utf-8').write(h[:m.start(2)] + raw + h[m.end(2):])
    print(f'{len(new)} managed profiles; {len(d["schools"])} full, {len(b["rows"])} basic')


if __name__ == '__main__':
    main()
