# School parent portal | 20.0.1.2.0

This is a component of School Management System. Use smart_school_communications/README.md for installation and upgrades. The combined release checks and demo instructions are in smart_school_communications/QA.md.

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
