> Historical component test record. Use smart_school_communications/QA.md for the current combined release and installation checks.

# Parent portal checks | Step 6

Observed on 27 December 2026 with Odoo 20.0-20261227 Community, PostgreSQL 16.2, Python 3.12 and WeasyPrint 70.0. The database fixtures contain fictional names and school transactions. No external users were contacted.

| Run | Observed result |
| --- | --- |
| Install the portal on a populated Step 5 demo copy, then update all six modules | 59 passed, zero failures or errors |
| Install smart_school_portal on a fresh database without demo records | 59 passed, zero failures or errors |
| Update all six modules on that fresh database | 59 passed, zero failures or errors |

Each run used the same 18 admissions, 26 operations and 15 portal test methods. The updates reload the installed release. They do not cover migration from another major version of Odoo.

## Portal coverage

- C01 covered the portal home card, selected year, fee totals, 100 attendance records, published report, bus, timetable, private responses, and downloadable one-page PDF files.
- C02 covered switching academic years and linked siblings, the unrelated family's independent portal, and matching the school year and child on document requests.
- C03 covered removal of financial permission during the same login, then removal of the remaining permission. New downloads and the previous child view became unavailable. Dates, an unlinked user, an emergency contact and an account in another company were checked separately.
- Independent checks covered standard invoice and line permissions, a normal business invoice, a reversed school invoice, a cancelled payment, a financial-only contact, published corrections, signed-out behavior and absence of direct portal access grants to school models.
- A grouped INR 40,000 payment settled INR 10,000 on one pupil's invoice and INR 30,000 on the other. The first pupil's new receipt contains only its INR 10,000 allocation.

## Browser exercise outside the automated test count

An isolated local Odoo instance was opened in headless Chromium 158. The desktop viewport was 1376 by 960 and the phone-sized viewport was 390 by 844. The browser used the Odoo login form and My School card, selected Aarav's 2025-26 record, downloaded both PDF files, expanded the attendance history, switched to Mira, then returned to Aarav's 2026-27 record. The checks found no horizontal document overflow at the tested sizes. The PDFs were rendered for visual inspection. The sample outputs are the browser downloads from that test, with no changes to the document content.

This was a viewport check, not a test on physical phones. Other browsers, other add-on combinations, live hosting, mobile apps, Enterprise and high load remain untested. These tests do not constitute an independent production privacy or accounting review.

## Reproduce on a disposable test database

```sh
TAGS=/smart_school_core:TestSchoolAdmission,/smart_school_operations:TestOperations,/smart_school_portal:TestFamilyPortal
MODS=smart_school_core,smart_school_academics,smart_school_services,smart_school_fees,smart_school_operations,smart_school_portal
odoo -d ss6_clean_test -i smart_school_portal --test-tags "$TAGS" --stop-after-init
odoo -d ss6_clean_test -u "$MODS" --test-tags "$TAGS" --stop-after-init
```

Use the Odoo test server with HTTP available. The included HttpCase suite uses Odoo test helpers and PyPDF2. Start from an isolated test database because standard number sequences can move forward during automated tests.
