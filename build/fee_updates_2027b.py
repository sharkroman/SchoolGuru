#!/usr/bin/env python3
"""Second batch of verified 2027 fees (checked 2026-12-22), for the private schools with the most Google impressions.

Run from the repo root:  python3 build/fee_updates_2027b.py   then   python3 build/generate.py
Same conventions as apply_fee_updates.py (tuition_* = tuition only; levies_annual = compulsory annual levies;
annual_tuition_aud = highest secondary year). Every figure was read from the school's own 2027 schedule.
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from apply_fee_updates import INDEX, apply_dom, apply_intl  # noqa: E402

CHECKED = '2026-12-22'

U = {
    'NSW-P10': dict(  # SCEGGS Darlinghurst
        fee_year=2027, src='https://www.sceggs.nsw.edu.au/wp-content/uploads/2026/12/2027-Schedule-of-Fees.pdf',
        y7=50800, y10=51324, y12=54708, levies=995,
        note='2027 schedule: Y7-8 $50,800, Y9-10 $51,324, Y11-12 $54,708; technology levy $995. Camps, senior excursions, sport and music tuition charged separately. Day school only.',
    ),
    'WA-P03': dict(  # Methodist Ladies' College Perth
        fee_year=2027, src='https://cms.mlc.wa.edu.au/wp-content/uploads/2026/12/2027-Fees-Charges-Local-ELC.pdf',
        y7=39975, y10=40320, y12=40320, enrol=8064, boarding=33624,
        note='2027 local schedule: Years 7-9 $39,975, Years 10-12 $40,320 (comprehensive fee incl. device, curricular camps and compulsory activities). 1.25% discount if paid in full by 29 Jan 2027. Registration $150; Confirming Fee $8,064 first daughter ($4,032 each additional; 25/50/75% off for Y10/11/12 entry). Boarding $33,624.',
        intl=dict(year=2027, src='https://cms.mlc.wa.edu.au/wp-content/uploads/2026/12/2027-Fees-Charges-FFPOS.pdf', y7_9=60657, y10_12=66027,
                  note='2027 FFPOS schedule (course fee): Years 7-9 $60,657, Years 10-12 $66,027, payable in two instalments.'),
    ),
    'QLD-P03': dict(  # Brisbane Grammar School
        fee_year=2027, src='https://www.brisbanegrammar.com/enrolments/school-fees',
        y7=38120, y10=38120, y12=38120, levies=1760, app=680, enrol=3250, boarding=37460,
        note='2027: tuition Y7-12 $38,120 (Y5-6 $31,880) + digital levy $1,760; all-inclusive co-curricular program. Application $680; confirmation $3,250 (about 3 years prior); advance fee $2,500 credited to first term. Boarding $37,460 (Y5-6 $30,040).',
    ),
    'VIC-P08': dict(  # Camberwell Girls Grammar School
        fee_year=2027, src='https://cggs.vic.edu.au/wp-content/uploads/2026/10/2027_Local-Business-Regulations_Fees.pdf',
        y7=38014, y10=41411, y12=42666, levies=2929,
        note='2027 net tuition after government funding: Y7 $38,014, Y10 $41,411, Y12 $42,666; plus composite fee (Y7 $2,961, Y10 $3,664, Y12 $2,929). Totals Y7 $41,775, Y12 $45,595. Gross tuition Y7 $47,354, Y12 $52,006. Confirmation $1,000.',
        intl=dict(year=2027, src='https://cggs.vic.edu.au/wp-content/uploads/2026/10/2027_International-Business-Regulations_Fees.pdf', y7_9=60226, y10_12=60226, enrol=1000,
                  note='2027 international fee A$60,226 for Years 9-12 (Year 9 only in the 7-9 band), billed per semester ($30,113); Year 9 program levy $800. Excludes confirmation fee and homestay.'),
    ),
    'QLD-P01': dict(  # Brisbane Girls Grammar School
        fee_year=2027, src='https://www.bggs.qld.edu.au/uploads/1796277405247.pdf',
        y7=36219, y10=36219, y12=36219,
        note='2027 all-inclusive tuition Y7-12 $36,219 (Y5-6 $31,148): covers academic camps, visual and performing arts, group music and excursions. 2% discount if paid in full by 27 Jan 2027. Excludes co-curricular/sporting camps and tours, textbooks, uniforms, devices. Advance fee $2,000 credited to fees. Day school only.',
    ),
    'WA-P06': dict(  # Christ Church Grammar School
        fee_year=2027, src='https://comms.ccgs.wa.edu.au/publication/ccgs/schedule-of-fees-and-charges.pdf',
        y7=39590, y10=39590, y12=39590, enrol=9898, boarding=33408,
        note='2027 schedule: comprehensive tuition Years 7-12 $39,590 (covers academic, co-curricular and pastoral programs, camps and excursions, textbooks, ICT), so no separate levies. Enrolment fee $9,898; application $200. Boarding $33,408.',
        intl=dict(year=2027, src='https://comms.ccgs.wa.edu.au/publication/ccgs/schedule-of-fees-and-charges.pdf', y7_9=62652, y10_12=62652, app=300, enrol=9898, boarding_annual=33408,
                  note='2027 overseas student comprehensive tuition $62,652 a year (Years 7-12), in two instalments. Excludes boarding ($33,408), enrolment fee ($9,898) and OSHC.'),
    ),
    'NSW-P01': dict(  # Sydney Grammar School
        fee_year=2027, src='https://www.sydgram.nsw.edu.au/admissions/fees/',
        y7=55293, y10=55293, y12=55293, enrol=9216,
        note='2027 Schedule of Fees (issued 1 Dec 2026): single tuition fee Forms I-VI $55,293, in three instalments of $18,431. Entrance fee = 1/6 of Form I tuition (about $9,216), payable on confirmation unless a Scholar.',
    ),
    'NSW-P09': dict(  # Roseville College
        fee_year=2027, src='https://www.roseville.nsw.edu.au/wp-content/uploads/2026/12/2027-Roseville-College-Fees.pdf',
        y7=39980, y10=40940, y12=42480,
        note='2027 school fee: Y7 $39,980 (+ camp $820), Y10 $40,940 (+ camp $1,360), Y11 $42,480 (+ camps $900), Y12 $42,480 billed over three terms. Covers tuition, compulsory activities, most excursions. Acceptance and finalisation fees per enrolment schedule.',
    ),
    'NSW-P06': dict(  # Ravenswood School for Girls
        fee_year=2027, src='https://www.ravenswood.nsw.edu.au/wp-content/uploads/2026/12/2027-Fees-and-Charges-Schedule-Domestic-Students.pdf',
        y7=45080, y10=45620, y12=47030, levies=800, boarding=41020,
        note='2027 tuition Y7-8 $45,080, Y9 $46,730, Y10 $45,620, Y11-12 $47,030; activity fee Y7 $2,600, Y10 $2,600 (+ $1,200 tech levy), Y12 $800. Application $400; provisional offer $1,900 + confirmed offer $2,500. Boarding $41,020. $500 discount for full payment by 30 Jan 2027.',
        intl=dict(year=2027, src='https://www.ravenswood.nsw.edu.au/wp-content/uploads/2026/12/2027-Fees-and-Charges-Schedule-Overseas-Students.pdf', y7_9=58550, y10_12=61810,
                  note='2027 overseas-student tuition: Years 7-8 A$58,550, Year 9 A$61,740, Year 10 A$60,280, Years 11-12 A$61,810 (band values use Year 7 and Year 11), plus the same activity fees. Excludes boarding, application/offer fees and OSHC.'),
    ),
    'QLD-P04': dict(  # St Margaret's Anglican Girls School
        fee_year=2027, src='https://www.stmargarets.qld.edu.au/ArticleDocuments/556/2027_Fees_Domestic_Final.pdf.aspx',
        y7=35220, y10=35220, y12=35220, app=250, enrol=1250, boarding=31452,
        note='2027 all-inclusive tuition Years 7-12 $35,220 (Year 12 billed over three terms); covers compulsory activities. 3% discount if paid by 31 Dec 2026 (2% by first day of Term 1). Boarding Years 5-11 $31,452 + boarders support group $120 + transport levy $275.',
    ),
    'VIC-P01': dict(  # Ballarat Clarendon College
        fee_year=2027, src='https://www.clarendon.vic.edu.au/wp-content/uploads/2026/10/2027-Domestic-Fee-Notice.pdf',
        y7=19160, y10=26220, y12=26700,
        note='2027 domestic fee notice: Y7 $19,160, Y8 $22,800, Y9 $24,180, Y10 $26,220, Y11 $26,680, Y12 $26,700. Tuition includes camps and excursions. Boarding and enrolment fees per the fee notice.',
    ),
    'QLD-P02': dict(  # Whitsunday Anglican School
        fee_year=2027, src='https://was.qld.edu.au/wp-content/uploads/2027-Domestic-Fee-Schedule_FINAL-with-Bus-fees-14122026.pdf',
        y7=12937, y10=14987, y12=14987,
        note='2027: tuition Y7-9 $12,937, Y10-12 $14,987. Curriculum levy Y7 $1,950 (other years per schedule). Boarding confirmation fee $1,065. Bus fees per schedule.',
    ),
    'VIC-P02': dict(  # Bacchus Marsh Grammar
        fee_year=2027, src='https://www.bmg.vic.edu.au/wp-content/uploads/2026/11/BMG-Fee-Schedule-2027.pdf',
        y7=15009, y10=16156, y12=16824, app=150,
        note='2027 tuition: Y7 $15,009, Y8 $14,998, Y9 $16,458, Y10 $16,156, Y11 $16,604, Y12 $16,824. Plus School Development Levy and optional program levies (Outdoor & Environmental Studies $1,100, Duke of Edinburgh $230). Application $150.',
    ),
    'ACT-P04': dict(  # Burgmann Anglican School
        fee_year=2027, src='https://media.digistormhosting.com.au/bas-au-act-70-website-2025/documents/Fee-Schedule/2027-Fee-Schedule.pdf?v=1790232144',
        y7=17100, y10=18300, y12=18300, levies=840,
        note='2027: tuition Middle School (Y6-8) $17,100, Senior School (Y9-12) $18,300. Annual fixed levy (incl. camps, excursions) Y7 $1,620, Y10 $750, Y12 $840.',
    ),
    'VIC-P05': dict(  # Melbourne Girls Grammar
        fee_year=2027, src='https://www.mggs.vic.edu.au/wp-content/uploads/2026/09/MGGS-Fees-Schedule-2027-Local-FINAL-1.pdf',
        y7=45160, y10=48768, y12=49900, boarding=38908,
        note='2027 local schedule: Y7 $45,160, Y8 $46,624, Y9-10 $48,768, Y11-12 $49,900. Boarding Years 7-12 $38,908. Camp levies and extra-curricular fees billed as incurred.',
    ),
    'QLD-P09': dict(  # Anglican Church Grammar School (Churchie)
        fee_year=2027, src='https://www.churchie.com.au/wp-content/uploads/2026/11/Fees-schedule-2027-residents.pdf',
        y7=35745, y10=35745, y12=35745, levies=1434, boarding=33552,
        note='2027: tuition Y7-12 $35,745; levies = book rental $254 + technology $1,180; building fund levy $1,170; Y7 outdoor education $475. Advance fee $3,000 credited to first term. Boarding $33,552.',
    ),
    'ACT-P02': dict(  # Canberra Grammar School
        fee_year=2027, src='https://cgs.act.edu.au/wp-content/uploads/2026/10/Fee-Schedule-2027-–-Oct-2026-FA.pdf',
        y7=36064, y10=36755, y12=37322,
        note='2027 schedule (Oct 2026): Y7 $36,064, Y8-10 $36,755, Y11-12 $37,322. School Renewal Charge one-off at entry (Year 11 entry $1,712). Co-curricular and P&F levies small.',
    ),
    'VIC-P06': dict(  # Melbourne Grammar School
        fee_year=2027, src='https://mgs.vic.edu.au/sites/default/files/2027_Fee_Schedule_Domestic.pdf',
        y7=45960, y10=48960, y12=48960, levies=475, boarding=38920,
        note='2027: tuition Y7 $45,960, Y10-12 $48,960; consolidated charge Y7 $1,306, Y10 $6,228 (covers camps/outdoor ed), Y12 $475. Boarding $38,320 + $600 consolidated = $38,920.',
    ),
    'NSW-P08': dict(  # Pymble Ladies' College
        fee_year=2027, src='https://www.pymblelc.nsw.edu.au/wp-content/uploads/2026/12/2027-College-fee-Structure-–-Final-1.pdf',
        y7=47350, y10=48230, y12=48525, boarding=38138,
        note='2027 tuition: Years 7-8 $47,350, Years 9-10 $48,230, Year 11 $48,525, Year 12 $48,525 (billed over three terms). Compulsory IT levy extra (device provided Y7-8 under the new technology model). Boarding $38,138.',
    ),
    'WA-P10': dict(  # Penrhos College
        fee_year=2027, src='https://media.digistormhosting.com.au/pc-au-wa-552-website-2023/documents/2027-Schedule-of-fees-and-charges.pdf?v=1796881971',
        y7=31803, y10=34065, y12=34065, levies=1050, boarding=34306,
        note='2027: tuition Years 7-9 $31,803, Years 10-12 $34,065; plus resource fee $200 and notebook levy $850 (totals $32,853 / $35,115). Boarding (Years 7-12) $34,306.',
    ),
}

_HAIL = dict(fee_year=2027, src='https://media.digistormhosting.com.au/h-au-vic-321-website/documents/2027-Notices/Fee-Schedules/01.-Haileybury-Schedule-of-Tuition-Fees-Charges-2027.pdf?v=1789599260',
             y7=43530, y10=43980, y12=43980, app=300, enrol=2800,
             note='2027 tuition: Years 7-8 $43,530, Years 9-12 $43,980 (same at all physical campuses). Application $300; enrolment fee $2,800 (incl. $1,500 entrance fee and $1,000 tuition prepayment).')
U.update({
    'VIC-P03': dict(_HAIL), 'VIC-P10': dict(_HAIL),
    'VIC-P04': dict(  # Ruyton Girls' School
        fee_year=2027, src='https://media.digistormhosting.com.au/rgs-au-vic-1073-website-2023/documents/Fees/Ruyton-2027-Fees-and-Charges-Schedule.pdf?v=1792387047',
        y7=41744, y10=45330, y12=46791,
        note='2027 tuition: Y7 $41,744, Y8-9 $44,179, Y10 $45,330, Y11-12 $46,791. Discount for annual payment in full.'),
    'WA-P09': dict(  # Perth College
        fee_year=2027, src='https://perthcollege.wa.edu.au/wp-content/uploads/2026/12/Schedule-of-Fees-2027-1.pdf',
        y7=33107, y10=34171, y12=34171, levies=2031, boarding=32369,
        note='2027: tuition Years 7-9 $33,107, Years 10-12 $34,171; plus annual charges $871 and $1,160. Boarding Years 7-12 $32,369. Textbooks extra (Y7-9 $550, Y10-12 $800).',
        intl=dict(year=2027, src='https://perthcollege.wa.edu.au/wp-content/uploads/2026/12/InternationalScheduleOfFees2027-1.pdf', y7_9=47120, y10_12=48941,
                  note='2027 international tuition: Years 7-8 $47,120, Years 9-12 $48,941, plus the same annual charges. International boarding $39,682.')),
    'ACT-P09': dict(  # Marist College Canberra
        fee_year=2027, src='https://media.digistormhosting.com.au/mcc-au-act-102-website-2025/documents/2027-School-Fee-Schedule-Final.pdf?v=1795135831',
        y7=15378, y10=15378, y12=17728, levies=2225,
        note='2027: tuition Years 7-10 $15,378, Years 11-12 $17,728; plus levies (Y7 $2,298, Y10 $3,800, Y12 $2,225). Totals Y7 $17,676, Y12 $19,953.'),
})


def main():
    h = open(INDEX, encoding='utf-8').read()
    m = re.search(r'(<script id="data" type="application/json">)(.*?)(</script>)', h, re.S)
    d = json.loads(m.group(2))
    S = {s['id']: s for s in d['schools']}
    for sid, u in U.items():
        s = S[sid]
        apply_dom(s, u)
        if 'intl' in u:
            apply_intl(s, u['intl'])
        if re.search(r'202[3-6]', s.get('tuition_note') or ''):
            s['tuition_note'] = ''
        s['fees_checked_on'] = CHECKED
    open(INDEX, 'w', encoding='utf-8').write(h[:m.start(2)] + json.dumps(d, separators=(',', ':'), ensure_ascii=False) + h[m.end(2):])
    print(f'updated {len(U)} schools to 2027 fees')


if __name__ == '__main__':
    main()
