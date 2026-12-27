"""Request-scoped projections. No portal record permissions or mutable session selection."""
from collections import defaultdict
from datetime import timedelta

from odoo import fields
from odoo.tools.misc import format_amount, format_date


def clock(hours):
    minutes = round(hours * 60)
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def url(enrollment):
    return f"/my/school/{enrollment.student_id.id}/{enrollment.year_id.id}"


class Family:
    """Resolve an exact signed-in contact. Carry only whitelisted values to QWeb."""

    def __init__(self, env):
        self.env = env
        self.links = {}
        user = env.user
        if not user.has_group("base.group_portal") or not user.active or not user.partner_id.active:
            return
        companies = env.companies & user.company_ids
        # Use the school clock for grant dates, never a timezone from the URL.
        for company in companies.sudo():
            zone = company.partner_id.tz or "UTC"
            today = fields.Date.context_today(company.with_context(tz=zone))
            links = env["school.guardian.link"].sudo().search([
                ("partner_id", "=", user.partner_id.id), ("company_id", "=", company.id),
                ("relationship", "in", ["parent", "guardian"]),
                ("student_id.active", "=", True), ("student_id.company_id", "=", company.id),
                ("valid_from", "<=", today), "|", ("valid_to", "=", False), ("valid_to", ">=", today),
                "|", ("academic_access", "=", True), ("financial_access", "=", True),
            ])
            for link in links:
                records = env["school.enrollment"].sudo().search([
                    ("company_id", "=", company.id), ("student_id", "=", link.student_id.id),
                    ("year_id.company_id", "=", company.id),
                ]).sorted(lambda r: r.year_id.date_start, reverse=True)
                if records:
                    self.links[link.student_id.id] = (link, records, today, zone)

    def select(self, child=None, year=None):
        if not self.links:
            return None
        if child is None and year is None:
            child = min(self.links, key=lambda k: (self.links[k][0].student_id.name.casefold(), k))
        if child not in self.links:
            return None
        link, enrollments, today, zone = self.links[child]
        current = self._default(enrollments, today) if year is None else enrollments.filtered(
            lambda row: row.year_id.id == year)
        if len(current) != 1:
            return None
        return SchoolYear(self.env, link, current, today, zone)

    @staticmethod
    def _default(enrollments, today):
        started = enrollments.filtered(lambda r: r.year_id.date_start <= today)
        return started[:1] or enrollments[-1:]

    def menu(self, page):
        pupils = []
        for sid, (link, records, today, _zone) in self.links.items():
            pupils.append({"name": link.student_id.name, "number": link.student_id.admission_no,
                           "school": link.company_id.name, "current": sid == page.child.id,
                           "url": url(self._default(records, today))})
        years = [{"name": e.year_id.name, "url": url(e), "current": e.id == page.record.id}
                 for e in self.links[page.child.id][1]]
        return {"children": sorted(pupils, key=lambda p: p["name"].casefold()), "years": years}


class SchoolYear:
    def __init__(self, env, link, enrollment, today, zone):
        self.env = env
        self.link = link
        self.record = enrollment
        self.child = enrollment.student_id
        self.today = today
        self.zone = zone
        self.company = enrollment.company_id
        self.domain = [("company_id", "=", self.company.id), ("enrollment_id", "=", enrollment.id)]
        self.path = url(enrollment)

    def _date(self, value, pattern="d MMM yyyy"):
        return format_date(self.env, value, date_format=pattern) if value else ""

    def _school_date(self, stamp):
        return self._date(fields.Datetime.context_timestamp(
            self.company.with_context(tz=self.zone), stamp).date())

    def _find(self, model, extra=None, order=None):
        return self.env[model].sudo().search(self.domain + (extra or []), order=order)

    def identity(self):
        return {"school": self.company.name, "student": self.child.name, "admission": self.child.admission_no,
                "year": self.record.year_id.name, "url": self.path, "today": self._date(self.today),
                "initials": "".join(w[0] for w in self.child.name.split()[:2]).upper()}

    def overview(self):
        data = self.identity()
        if self.link.academic_access:
            data["academic"] = self.academic()
        if self.link.financial_access:
            data["finance"] = self.finance()
        return data

    def _money(self, amount, currency):
        return format_amount(self.env, amount, currency, trailing_zeroes=False)

    def finance(self):
        if not self.link.financial_access:
            return None
        invoices = []
        totals = defaultdict(float)
        runs = self._find("school.billing.run", [
            ("invoice_id.state", "=", "posted"), ("invoice_id.move_type", "=", "out_invoice"),
            ("invoice_id.company_id", "=", self.company.id),
        ], order="invoice_date desc, id desc")
        for run in runs:
            invoice = run.invoice_id
            currency = invoice.currency_id
            if currency != run.currency_id or invoice.partner_id != self.record.billing_partner_id:
                continue
            allocated = 0.0
            receipts = []
            other = []
            for partial, amount, counterpart in invoice._get_reconciled_invoices_partials()[0]:
                move = counterpart.move_id
                if move.company_id != self.company or move.state != "posted":
                    continue
                payment = move.origin_payment_id
                if ((payment and payment.payment_type == "inbound"
                     and payment.state not in ("canceled", "draft", "rejected")) or move.statement_line_id):
                    # A single payment can settle siblings' bills. Never expose its full
                    # payment amount, other reconciliation lines or payer information.
                    allocated += amount
                    receipts.append({
                        "allocation": partial.id, "run": run.id, "ref": payment.name or move.name,
                        "date": self._date(move.date), "amount": self._money(amount, currency),
                        "href": f"{self.path}/receipt/{run.id}/{partial.id}.pdf",
                    })
                elif move.move_type != "out_refund":
                    other.append({"date": self._date(move.date), "amount": self._money(amount, currency)})
            balance = run._balance()
            totals[currency] += balance
            invoices.append({
                "number": invoice.name, "installment": run.installment,
                "plan": run.plan_id.name, "date": self._date(invoice.invoice_date),
                "due": self._date(invoice.invoice_date_due), "currency": currency.name,
                "total": self._money(invoice.amount_total, currency),
                "paid": self._money(allocated, currency),
                "balance": self._money(balance, currency),
                "credits": self._money(run.credits, currency) if run.credits else "",
                "receipts": receipts, "adjustments": other,
                "components": [{"label": item.name, "value": self._money(item.price_total, currency)}
                               for item in invoice.invoice_line_ids if item.display_type == "product"],
            })
        return {"bills": invoices, "balances": [self._money(value, c) for c, value in totals.items()]}

    def receipt(self, run, allocation):
        if self.link.financial_access:
            for bill in self.finance()["bills"]:
                for row in bill["receipts"]:
                    if row["run"] == run and row["allocation"] == allocation:
                        return {"profile": self.identity(), "bill": bill, "payment": row}
        return None

    def results(self):
        if not self.link.academic_access:
            return []
        results = self._find("school.result", [
            ("exam_id.state", "=", "published"), ("exam_id.company_id", "=", self.company.id),
            ("exam_id.section_id.year_id", "=", self.record.year_id.id),
        ])
        replaced = set(results.exam_id.replaces_id.ids)
        cards = []
        for r in results.sorted(lambda x: (x.exam_id.day, x.published_at, x.id), reverse=True):
            if r.exam_id.id in replaced:
                continue
            cards.append({
                "id": r.id, "title": r.exam_id.name, "exam_date": self._date(r.exam_id.day),
                "issued": self._school_date(r.published_at), "version": r.version,
                "pupil": r.pupil, "class": r.class_label, "roll": r.roll_no,
                "percent": f"{r.percentage:g}%", "score": f"{r.total:g}/{r.maximum:g}",
                "pass": r.outcome == "pass", "href": f"{self.path}/report/{r.id}.pdf",
                "lines": [{"name": x["name"], "score": "A" if x["absent"] else f'{x["score"]:g}',
                           "maximum": f'{x["max"]:g}', "minimum": f'{x["pass"]:g}',
                           "pass": not x["absent"] and x["score"] >= x["pass"]}
                          for x in r.breakdown],
            })
        return cards

    def card(self, report):
        for row in self.results():
            if row["id"] == report:
                return {"profile": self.identity(), "result": row}
        return None

    def academic(self):
        if not self.link.academic_access:
            return None
        places = self._find("school.placement", order="date_from desc")
        active = places.filtered(lambda p: p.date_from <= self.today)[:1] or places[-1:]
        lines = self._find("school.attendance", [("state", "=", "confirmed")], order="day desc")
        by_month = {}
        for line in lines:
            month = self._date(line.day, "MMMM yyyy")
            group = by_month.setdefault(month, {"name": month, "days": [], "present": 0,
                                                "absent": 0, "leave": 0})
            group["days"].append({"day": self._date(line.day, "EEE d"), "status": line.status,
                                  "section": line.placement_id.section_id.name})
            group[line.status] += 1
        summary = self.record._attendance_data()
        pct = summary["percent"]
        summary.update({"rate": f"{pct:g}%" if pct is not None else "", "months": list(by_month.values())})
        rides = self._find("school.bus.assignment", order="date_from desc, id")
        return {
            "grade": self.record.grade_id.name, "section": active.section_id.name if active else "",
            "roll": active.roll_no if active else "", "attendance": summary, "results": self.results(),
            "timetable": self._schedule(places),
            "routes": [{"name": a.route_id.name, "inbound": a.trip == "in", "bus": a.route_id.bus,
                        "from": a.pickup_id.name, "to": a.drop_id.name, "pickup": clock(a.pickup_id.time),
                        "drop": clock(a.drop_id.time), "starts": self._date(a.date_from), "ends": self._date(a.date_to)}
                       for a in rides],
        }

    def _schedule(self, placements):
        periods = self.env["school.slot"].sudo().search([
            ("company_id", "=", self.company.id), ("section_id", "in", placements.section_id.ids),
        ], order="weekday, start_time, id")
        days = defaultdict(list)
        for period in periods:
            task = period.assignment_id
            for p in placements.filtered(lambda x: x.section_id == task.section_id):
                first, last = max(p.date_from, task.date_from), min(p.date_to, task.date_to)
                weekday = int(period.weekday)
                if first + timedelta(days=(weekday - first.weekday()) % 7) > last:
                    continue
                days[weekday].append({
                    "start": clock(period.start_time), "end": clock(period.end_time),
                    "subject": task.subject_id.name, "teacher": task.teacher_id.user_id.name,
                    "room": period.room, "section": p.section_id.name,
                    "from": self._date(first), "to": self._date(last),
                })
        return [{"day": self._date(self.record.year_id.date_start + timedelta(
            days=(d - self.record.year_id.date_start.weekday()) % 7), "EEEE"), "periods": days[d]}
                for d in sorted(days)]

