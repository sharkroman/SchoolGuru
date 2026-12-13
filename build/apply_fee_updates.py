#!/usr/bin/env python3
"""Apply verified fee updates (from schools' own fee schedules) to the data embedded in public/index.html.

Run from the repo root:  python3 build/apply_fee_updates.py   then   python3 build/generate.py
Every figure below was read from the school's / department's own published schedule (checked 2026-12-14).
Conventions (match existing data): tuition_* = tuition only; levies_annual = compulsory annual levies (Y12 row);
annual_tuition_aud = highest secondary year's tuition; domestic_annual_cost_est_aud = that + levies.
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, 'public', 'index.html')
CHECKED = '2026-12-14'

# id: dict(dom=..., intl=..., top-level overrides)
U = {
    'VIC-P09': dict(  # Fintona Girls' School
        fee_year=2027, src='https://www.fintona.vic.edu.au/enrolment/fees/',
        y7=40424, y10=43040, y12=44916, levies=1520, app=150, enrol=1800,
        note='2027 tuition Y7 40,424 / Y10 43,040 / Y12 44,916. Levies: Camps & Excursions (Y7 3,450, Y10 2,300, Y12 920) and ICT (Y7/Y10 950, Y12 600). Application 150 (non-refundable); enrolment fee 1,800; 5,000 confirmation-of-place payment credited to first tuition account.',
        intl=dict(year=2027, src='https://www.fintona.vic.edu.au/enrolment/fees/', y7_9=57986, y10_12=64012, app=150,
                  note='2027 international tuition Y7-8 57,986, Y9-10 60,696, Y11-12 64,012, plus the same levies as domestic. Homestay not accepted: students must live with parents or an approved relative.'),
    ),
    'QLD-P08': dict(  # Matthew Flinders Anglican College
        fee_year=2027, src='https://www.mfac.edu.au/enrolments/fees-levies/',
        y7=24368, y10=24368, y12=24368, levies=2968, app=250, enrol=990,
        note='2027 tuition 24,368 for Years 7-12. Levies: Textbook & Resource 760; Year Level Programs (Y7 344, Y10 256, Y12 416); Technology (Y7 1,612, Y8-12 1,792). Registration 250, confirmation 990 (both non-refundable). Tuition GST-free.',
        intl=dict(year=2027, src='https://www.mfac.edu.au/enrolments/international-students/', y7_9=41230, y10_12=41230, app=250, enrol=1125,
                  homestay_weekly=395, homestay_placement_fee=492, oshc_annual_est=950,
                  note='2027 international tuition 41,230 a year (Years 7-12), payable six months in advance. Confirmation fee 1,125. Homestay 395/week (+62/week holding fee when away); placement 492 (Years 10-12 only). OSHC 500-950. QCAA levy (Y11-12) 884.80; uniform 800-1,000.'),
    ),
    'QLD-P06': dict(  # Somerset College
        fee_year=2027, src='https://media.digistormhosting.com.au/sc-au-qld-101-website/content/2027-Fee-Schedule-1.pdf',
        y7=23373, y10=23373, y12=23373, levies=2563, app=110, enrol=1875,
        note='2027 tuition 23,373 (Years 7-12) plus Services Fee (Y7-10 2,355; Y11-12 2,563). Application 110; enrolment 1,875 (non-refundable). 4% discount if paid in full by 5 Feb 2027. Not currently accepting new international students; no boarding.',
    ),
    'WA-P07': dict(  # St George's Anglican Grammar School
        fee_year=2027, src='https://media.digistormhosting.com.au/sgags-au-wa-139-website/documents/Other/2027-Fees-and-Charges-St-Georges-Anglican-Grammar-School.pdf',
        y7=13828, y10=13828, y12=15438, levies=1687, app=100,
        note='2027 tuition Y7-10 13,828, Y11 14,634, Y12 15,438. Plus School Development Fund 370, Resource Fee 612, Year Levy (Y7-8 718, Y9-12 655, includes camps and excursions), FOSG 50. Combined Y7 15,578, Y12 17,125. Application 100 (non-refundable). ATAR/elective subject charges extra.',
    ),
    'ACT-P01': dict(  # Canberra Girls Grammar School
        fee_year=2027, src='https://digistorm-websites.s3.ap-southeast-2.amazonaws.com/cggs-au-act-853-website/documents/Fee-schedules/2027-Domestic-Schedule-of-Fees.pdf',
        y7=33330, y10=34330, y12=36260, levies=780, app=240, enrol=2500, boarding=39030,
        note='2027 tuition Y7-8 33,330, Y9-10 34,330, Y11-12 36,260. Resource levy Y7 2,300, Y10 1,390, Y12 780. Application 240; enrolment 2,500 (non-refundable). Boarding full-time 39,030, weekly 34,130.',
        intl=dict(year=2027, src='https://digistorm-websites.s3.ap-southeast-2.amazonaws.com/cggs-au-act-853-website/documents/2027-International-Schedule-of-Fees-v3.pdf',
                  y7_9=49570, y10_12=53790, enrol=2500, boarding_annual=40170,
                  note='2027 international tuition Y7-8 49,570, Y9-10 51,510, Y11-12 53,790, billed in two instalments (50% on acceptance). Boarding full-time 40,170, weekly 34,130. Accepts international students Years 3-12.'),
    ),
    'SA-P06': dict(  # Saint Ignatius College
        fee_year=2027, src='https://cdn.ignatius.sa.edu.au/downloads/2027-Fees-Schedule_JS-SS.pdf',
        y7=17227, y10=17227, y12=19452, levies=4358, enrol=1200,
        note='2027 tuition Y7-10 17,227, Y11-12 19,452, plus compulsory fixed fee (Y7 4,973 incl. IT/laptop, Y8-12 4,358). Totals Y7 22,200, Y12 23,810. Confirmation of acceptance 1,200 (non-refundable). 3% discount if paid by 29 Jan 2027.',
    ),
    'TAS-P09': dict(  # Australian Christian College Launceston (K-10)
        fee_year=2027, src='https://www.acc.edu.au/launceston/on-campus/fees/',
        y7=4000, y10=4000, y12=4000,
        note='2027 secondary (Years 7-10) tuition 4,000 for the first child (2nd 3,520, 3rd 2,800, 4th+ free). School runs to Year 10. Technology, uniform and some year-group levies extra (amounts not published).',
    ),
    'ACT-P06': dict(  # Trinity Christian School
        fee_year=2027, src='https://publications.tcs.act.edu.au/Enrolments/FeeSchedule.pdf',
        y7=15565, y10=16095, y12=16625, app=100,
        note='2027 tuition (first child) Y7 15,565, Y10 16,095, Y11-12 16,625; sibling discounts built in. Application 100 (non-refundable).',
    ),
    'NT-P01': dict(  # The Essington School Darwin (2027 schedule published as DRAFT)
        fee_year=2027, src='https://www.essington.nt.edu.au/enrolment-at-essington/fee-schedule',
        y7=16390, y10=17478, y12=17478, levies=300, enrol=115,
        note='2027 tuition (draft schedule) Y7-9 16,390, Y10-12 17,478. Educational resource levy Y7-9 200, Y10 300. Enrolment fee 115. Camps extra (Y7 ~750). International fees on request (enrolments@essington.nt.edu.au).',
    ),
    'TAS-P07': dict(  # Devonport Christian School (P-9)
        fee_year=2026, src='https://dcs.tas.edu.au/wp-content/uploads/2025/10/2026-Fee-Schedule.pdf',
        y7=5573, y10=6200, y12=6200,
        note='2026 tuition Y7-8 5,573, Y9-10 6,200 (5% discount if paid by 2 March 2026). Year 10 VET course 200 extra.',
    ),
}
# International-only confirmations
INTL_ONLY = {
    'QLD-P05': dict(year=2026, src='https://staidans.s3.ap-southeast-2.amazonaws.com/uploads/PHOTOS-SCHOOL-COUNCIL/International-Fee-Schedule-2026-Final.pdf',
                    y7_9=49644, y10_12=49644, app=250, enrol=1250, homestay_weekly=346,
                    note='2026 international tuition 49,644 (Years 7-12; Year 12 over three terms). Application 250, enrolment confirmation 1,250, tuition deposit 5,000. Homestay via UIL: about 4,500 a term (~346/week) plus ~300 a year application fee.'),
}
# Queensland government international program (EQI), 2027
EQI = dict(year=2027, src='https://eqi.com.au/apply-now/fees', y7_9=17176, y10_12=19416, homestay_weekly=395, homestay_placement_fee=492,
           note='EQI 2027: junior (Years 7-10) 17,176, senior (Years 11-12) 19,416 a year. Homestay 395/week; placement 492 incl. airport pickup.')


def apply_dom(s, u):
    s.update(tuition_y7_aud=u['y7'], tuition_y12_aud=u['y12'], annual_tuition_aud=u['y12'],
             tuition_basis='official', fee_year=u['fee_year'], fee_source_url=u['src'])
    cd = s['cost_domestic']
    cd.update(tuition_y7=u['y7'], tuition_y10=u['y10'], tuition_y12=u['y12'], note=u['note'], source_url=u['src'])
    for k, f in (('levies', 'levies_annual'), ('app', 'application_fee'), ('enrol', 'enrolment_or_acceptance_fee'), ('boarding', 'boarding_annual')):
        if k in u:
            cd[f] = u[k]
    s['domestic_annual_cost_est_aud'] = u['y12'] + (cd.get('levies_annual') or 0)
    one_off = (cd.get('application_fee') or 0) + (cd.get('enrolment_or_acceptance_fee') or 0)
    if one_off:
        s['domestic_one_off_fees_aud'] = one_off
    if cd.get('boarding_annual'):
        s['domestic_boarding_aud'] = cd['boarding_annual']
    if u['y12'] and s.get('tuition_note', '').startswith(('Estimate', 'estimate')):
        s['tuition_note'] = ''


def apply_intl(s, i):
    s.update(intl_fee_y7_9_aud=i['y7_9'], intl_fee_y10_12_aud=i['y10_12'], intl_fee_display_aud=i['y10_12'],
             intl_fee_year=i['year'], intl_fee_basis='official', intl_fee_source_url=i['src'], intl_fee_note=i['note'])
    ci = s['cost_international']
    ci.update(tuition_y7_9=i['y7_9'], tuition_y10_12=i['y10_12'], note=i['note'], source_url=i['src'])
    for k, f in (('app', 'application_fee'), ('enrol', 'enrolment_or_confirmation_fee'), ('homestay_weekly', 'homestay_weekly'),
                 ('homestay_placement_fee', 'homestay_placement_fee'), ('oshc_annual_est', 'oshc_annual_est'), ('boarding_annual', 'boarding_annual')):
        if k in i:
            ci[f] = i[k]


def main():
    h = open(INDEX, encoding='utf-8').read()
    m = re.search(r'(<script id="data" type="application/json">)(.*?)(</script>)', h, re.S)
    d = json.loads(m.group(2))
    S = {s['id']: s for s in d['schools']}
    for sid, u in U.items():
        apply_dom(S[sid], u)
        if 'intl' in u:
            apply_intl(S[sid], u['intl'])
        S[sid]['fees_checked_on'] = CHECKED
    for sid, i in INTL_ONLY.items():
        apply_intl(S[sid], i)
        S[sid]['fees_checked_on'] = CHECKED
    n = 0
    for s in d['schools']:
        if s['sector'] == 'government' and s['state'] == 'QLD' and s.get('intl_fee_basis') == 'official':
            apply_intl(s, EQI)
            n += 1
    raw = json.dumps(d, separators=(',', ':'), ensure_ascii=False)
    open(INDEX, 'w', encoding='utf-8').write(h[:m.start(2)] + raw + h[m.end(2):])
    print(f'updated {len(U)} schools (domestic), {len(INTL_ONLY)} intl-only, {n} QLD government (EQI 2027)')


if __name__ == '__main__':
    main()
