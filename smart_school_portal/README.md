# Smart School Parent Portal | Odoo 20.0.1.0.0

This bundle adds a read-only My School area to the native customer portal. It includes the five Step 5 modules unchanged. Install smart_school_portal to pull in the complete dependency chain. Existing staff should use School in the backend. Guardians use Odoo's portal login and My Account → My School.

## Staging installation

1. Use an Odoo 20 instance that supports custom Python add-ons, Python packages and system libraries. Back up the database and filestore. Test the rollout on a copy first.
2. Put the six folders side by side under a custom add-ons directory. Keep a single copy of each technical module. When upgrading from the supplied Step 5 bundle, only the smart_school_portal folder is new.
3. Install WeasyPrint 70.0 into the same Python environment used by Odoo. The host needs its runtime libraries including Pango and fonts appropriate for student names and currencies. The sample host had Latin and Gujarati fonts. The requirements file is in smart_school_portal. Install from the parent of that folder.

```sh
python -m pip install -r smart_school_portal/requirements.txt
python -c "from weasyprint import HTML; assert HTML(string='School').write_pdf().startswith(b'%PDF')"
```

4. Include the custom folder together with the standard add-on directories in addons_path. Restart Odoo. Update Apps List in developer mode and activate **Smart School - Parent Portal**. Alternatively use the server command below with a configured database connection and add-ons path.

```sh
odoo -d school_staging -i smart_school_portal --stop-after-init
```

5. For a later update of the installed bundle, use the update command. The reports in this portal are generated on demand. No additional PDF service is needed. Staff printing in the other add-ons still uses the server's own Odoo report configuration.

```sh
odoo -d school_staging -u smart_school_core,smart_school_academics,smart_school_fees,smart_school_services,smart_school_operations,smart_school_portal --stop-after-init
```

## Link a guardian

- Use **School → Students → Guardians** as a school administrator. Select the existing authorized contact, pupil and company. Set the parent or guardian relationship and validity dates. Calendar days include both endpoints. A blank end date remains valid. Use the school company's contact timezone, which defaults to UTC if unset.
- Grant Academic access for confirmed attendance, published results, report cards, timetable and bus details. Grant Financial access for posted bills, balances and receipts. Set these independently per child. Emergency contacts have neither permission.
- A valid link is required at the time of every school page and file request. A school administrator can remove a scope or end the link. Revocation stops the next request and cannot erase earlier downloads or a page already open in a browser.
- Grant portal access through Odoo's contact action on the **same contact**. Invitations are a separate administrator action. The add-on does not invite anyone or create automatic guardian credentials during admission. An internal account should keep using the backend.
- The school company must be among the portal user's permitted active companies. A shared contact alone is insufficient. A child must be active and have an enrollment. The link's permissions cover the child's year history while valid. This version has no separate grant per year.
- Sign in and open /my/school. Choose a child from My children when multiple pupils are linked. The initial selection uses alphabetical order and the most recently started school year. Change years to review the previous balance, placement, published scores and confirmed registers. A new year starts with its own attendance and bills.

## What guardians see

The screen uses English labels. Its Gujarati operating guide is separate. The selected-year balance is shown per currency. The receipt covers the reconciled payment allocation on the selected bill. For a grouped payment, it excludes any other child's share. Open credits reduce the linked invoice balance. A cancellation removes the old receipt and restores the posted residual according to accounting. Other financial entries can affect the balance without being cash payments.

Draft registers, unpublished results and unpublished correction versions are omitted. An approved correction replaces the previous portal version only upon publication. The staff records retain the earlier versions. The weekly timetable shows assignment dates intersected with the pupil's actual placement dates. Dated bus records are limited to that pupil.

### Existing Odoo features

This module adds read restrictions on linked school invoices, their linked credit notes and invoice lines for external users. These bills are shown through My School. The standard external invoice detail route redirects linked documents to My School. Ordinary business invoices retain the usual Odoo portal rights. Review this change with accounting before installing if the school uses standard customer invoice links, e-commerce or online collection. This version does not implement online payment.

The portal grants no blanket school-model access. It reads the permitted records server-side and passes selected values into QWeb. Each PDF is rendered in memory without creating a shared file. Review separately issued copies, shared file links, mail attachments, third-party controllers, custom account rules and the public web server's caching configuration independently. Use HTTPS and preserve the private no-store response headers. No reverse proxy or external app was tested here.

## Optional fictional demo

Use these commands only on a new, disposable database. The example sets up school users, sample accounting entries and a test payment configuration. It uses no real personal data. Run from the custom add-ons directory after the dependency setup. Use the sample prefix shown so the included scripts accept the database name.

```sh
odoo -d ss5_demo_parent -i smart_school_portal --with-demo --stop-after-init
odoo shell -d ss5_demo_parent < smart_school_operations/qa/grade_demo.py
odoo shell -d ss5_demo_parent < smart_school_portal/qa/enable_demo.py
```

In this test database the administrator can set a temporary local password for raj.patel@example.invalid. There is no bundled password. Sign in with that portal account. Choose Aarav and 2025-26 for INR 10,000 due, 92% attendance and the 88% published result. Select 2026-27 for the separate INR 35,000 invoice. Mira has academic access only. The guide shows an example company name and teacher name applied only to the visual demonstration database.

Read QA.md for verification details. Author Smart School Project and license OPL-1 are provisional packaging choices for the intended commercial project. Enterprise, a live school launch, app store publication and management dashboards are outside this step.
