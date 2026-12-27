from datetime import timedelta
from io import BytesIO

from lxml import html
from PyPDF2 import PdfReader
from odoo import Command, fields
from odoo.tests import HttpCase, tagged
from odoo.addons.smart_school_operations.qa.scenario import SchoolScenario

from ..family import Family, url


@tagged("post_install", "-at_install")
class TestFamilyPortal(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        s = cls.s = SchoolScenario(cls.env)
        s.ride(s.route("Maple bus"), s.e)
        s.hundred()
        cls.exam = s.publish()
        cls.bill = s.post()
        cls.payment = s.pay(cls.bill, 20000)
        cls.new = s.promote(cls.exam)
        cls.later = s.post(cls.new)
        cls.second = s.admit("Second child", 7, target=s.b)
        cls.link = s.e.student_id.guardian_ids
        cls.link.write({"academic_access": True, "financial_access": True})
        cls.second_link = cls.second.student_id.guardian_ids
        cls.second_link.write({"academic_access": True})
        other = cls.env["res.partner"].create({"name": "Different family"})
        s.parent = other
        cls.unrelated = s.admit("Unrelated child", 8, target=s.b)
        cls.unrelated.student_id.guardian_ids.write({"academic_access": True, "financial_access": True})
        s.parent = cls.link.partner_id

        def portal(partner, name):
            return cls.env["res.users"].with_context(no_reset_password=True).create({
                "partner_id": partner.id, "name": partner.name, "login": f"portal.{name}@example.invalid",
                "group_ids": [Command.set([cls.env.ref("base.group_portal").id])],
            })

        cls.parent = portal(s.parent, "primary")
        cls.other = portal(other, "other")
        cls.stranger = portal(cls.env["res.partner"].create({"name": "No grant"}), "unlinked")
        cls.path = url(s.e)
        cls.report = f"{cls.path}/report/{cls.exam.result_ids.id}.pdf"
        cls.allocation = cls.bill.invoice_id._get_reconciled_invoices_partials()[0][0][0].id
        cls.receipt = f"{cls.path}/receipt/{cls.bill.id}/{cls.allocation}.pdf"
        cls.env.flush_all()

    def login_as(self, user=None):
        self.env.flush_all()
        usr = user or self.parent
        self.authenticate(usr.login, usr.login)

    def get_page(self, path):
        self.env.flush_all()
        response = self.url_open(path, timeout=40)
        self.assertEqual(response.status_code, 200, response.text[:400])
        self.assertIn("no-store", response.headers["Cache-Control"])
        return html.fromstring(response.content)

    def denied(self, path):
        self.env.flush_all()
        res = self.url_open(path)
        self.assertEqual(res.status_code, 404, path)
        self.assertNotIn("Sample Pupil", res.text)
        self.assertIn("no-store", res.headers["Cache-Control"])

    def pdf(self, path):
        res = self.url_open(path, timeout=40)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.headers["Content-Type"], "application/pdf")
        self.assertIn("attachment", res.headers["Content-Disposition"])
        self.assertIn("no-store", res.headers["Cache-Control"])
        self.assertTrue(res.content.startswith(b"%PDF"))
        self.assertEqual(len(PdfReader(BytesIO(res.content)).pages), 1)

    def test_c01_home_and_year(self):
        self.login_as()
        home = html.fromstring(self.url_open("/my/home", timeout=40).content)
        card = home.xpath("//a[@href='/my/school']")
        self.assertTrue(card)
        self.assertNotIn("d-none", card[0].getparent().get("class", ""))
        tree = self.get_page(self.path)
        body = tree.get_element_by_id("school").text_content()
        for word in ("Sample Pupil", "10,000", "20,000", "30,000", "92%", "88%", "440/500",
                     "Mathematics", "Maple bus", "07:30", "Monday", "Room QA-201"):
            self.assertIn(word, body)
        self.assertNotIn("35,000", body)
        self.assertEqual(len(tree.xpath("//div[contains(@class,'ss-day ')]")), 100)
        self.assertIn(self.report, tree.xpath("//a/@href"))
        self.assertIn(self.receipt, tree.xpath("//a/@href"))
        self.assertNotIn("Unrelated child", body)

    def test_c01_documents(self):
        self.login_as()
        self.pdf(self.report)
        self.pdf(self.receipt)
        self.assertFalse(self.env["ir.attachment"].search_count([
            ("res_model", "=", "school.result"), ("res_id", "=", self.exam.result_ids.id)]))

    def test_c02_switch_year_and_child(self):
        self.login_as()
        new = self.get_page(url(self.new)).get_element_by_id("school").text_content()
        for item in ("35,000", self.s.grade8.name, "Roll 12", "No attendance yet", "No result yet"):
            self.assertIn(item, new)
        for item in ("440/500", "Maple bus", "10,000", "Mathematics"):
            self.assertNotIn(item, new)
        second = self.get_page(url(self.second))
        self.assertEqual(second.xpath("//main//h1/text()")[0], "Second child")
        self.assertFalse(second.xpath("//*[@id='fees']"))
        self.assertNotIn("Maple bus", second.text_content())
        self.denied(self.receipt.replace(self.path, url(self.new)))
        self.denied(self.report.replace(self.path, url(self.second)))
        self.denied(url(self.unrelated))

    def test_c02_separate_guardian(self):
        self.login_as(self.other)
        family = self.get_page("/my/school")
        self.assertIn("Unrelated child", family.text_content())
        self.assertNotIn("Sample Pupil", family.text_content())
        for target in [self.path, self.receipt, self.report]:
            self.denied(target)

    def test_c03_live_revocation(self):
        self.login_as()
        self.get_page(self.path)
        self.link.financial_access = False
        tree = self.get_page(self.path)
        self.assertFalse(tree.xpath("//*[@id='fees']"))
        self.assertIn("440/500", tree.text_content())
        self.denied(self.receipt)
        self.link.academic_access = False
        self.denied(self.path)
        self.denied(self.report)
        self.assertNotIn("Sample Pupil", self.get_page("/my/school").text_content())

    def test_finance_only(self):
        self.link.academic_access = False
        self.login_as()
        tree = self.get_page(self.path)
        self.assertIn("10,000", tree.text_content())
        for section in ["attendance", "results", "transport", "timetable"]:
            self.assertFalse(tree.xpath(f"//*[@id='{section}']"))
        self.denied(self.report)
        self.pdf(self.receipt)

    def test_dates_and_unlinked(self):
        self.login_as()
        today = fields.Date.today()
        self.link.valid_to = today - timedelta(days=2)
        self.denied(self.path)
        self.denied(self.receipt)
        self.link.write({"valid_from": today + timedelta(days=2), "valid_to": False})
        self.denied(self.report)
        self.login_as(self.stranger)
        self.assertIn("No student records", self.get_page("/my/school").text_content())
        self.denied(self.path)

    def test_no_portal_model_grants(self):
        for model in ["school.student", "school.enrollment", "school.guardian.link", "school.attendance",
                      "school.result", "school.mark", "school.bus.assignment", "school.billing.run"]:
            self.assertFalse(self.env[model].with_user(self.parent).has_access("read"))
        self.assertFalse(Family(self.env(user=self.s.manager)).links)

    def test_standard_invoice_boundary(self):
        original = self.bill.invoice_id
        normal = original.copy()
        normal.action_post()
        self.assertTrue(original.school_fee_document)
        self.assertFalse(normal.school_fee_document)
        self.assertTrue(normal.with_user(self.parent).has_access("read"))
        self.assertFalse(original.with_user(self.parent).has_access("read"))
        self.assertFalse(original.invoice_line_ids.with_user(self.parent).has_access("read"))
        self.assertTrue(original.with_user(self.s.billing).has_access("read"))
        self.link.financial_access = False
        self.login_as()
        tree = html.fromstring(self.url_open("/my/invoices").content)
        self.assertIn(normal.name, tree.text_content())
        self.assertNotIn(original.name, tree.text_content())
        response = self.url_open(f"/my/invoices/{original.id}", allow_redirects=False)
        self.assertIn("/my/school", response.headers["Location"])

    def test_unpaid_and_cancelled(self):
        self.login_as()
        self.payment.sudo().action_draft()
        self.payment.sudo().action_cancel()
        self.denied(self.receipt)
        view = self.get_page(self.path)
        self.assertIn("30,000", view.get_element_by_id("fees").text_content())
        self.assertFalse(view.xpath("//a[contains(@href,'/receipt/')]"))

    def test_superseded_marks(self):
        self.login_as()
        replacement = self.exam.browse(self.exam.action_replace()["res_id"])
        replacement.reason = "Review of scores"
        replacement.action_prepare()
        self.s.submit(replacement, [90, 90, 90, 90, 90])
        replacement.action_approve()
        tree = self.get_page(self.path)
        self.assertIn("440/500", tree.text_content())
        self.assertNotIn("450/500", tree.text_content())
        replacement.action_publish()
        self.denied(self.report)
        newer = self.get_page(self.path)
        self.assertIn("450/500", newer.text_content())
        self.assertNotIn("440/500", newer.text_content())

    def test_login_required(self):
        for path in ["/my/school", self.receipt, self.report]:
            res = self.url_open(path, allow_redirects=False)
            self.assertIn(res.status_code, (302, 303))
            self.assertIn("/web/login", res.headers["Location"])


    def test_grouped_payment_is_split_by_invoice(self):
        second_bill = self.s.as_user("billing.run", self.s.billing).create({
            "plan_id": self.bill.plan_id.id, "enrollment_id": self.second.id,
            "invoice_date": "2025-06-03"})
        second_bill.action_prepare()
        second_bill.invoice_id.action_post()
        invoices = self.bill.invoice_id | second_bill.invoice_id
        payment = self.env["account.payment.register"].with_user(self.s.billing).with_context(
            active_model="account.move", active_ids=invoices.ids).create({
                "payment_date": "2025-07-01", "journal_id": self.payment.journal_id.id,
                "payment_method_line_id": self.payment.payment_method_line_id.id,
                "currency_id": self.s.currency.id, "group_payment": True,
            })._create_payments()
        self.assertEqual(len(payment), 1)
        self.assertEqual(payment.amount, 40000)
        family = Family(self.env(user=self.parent))
        profile = family.select(self.s.e.student_id.id, self.s.year.id)
        receipts = profile.finance()["bills"][0]["receipts"]
        current = next(item for item in receipts if item["allocation"] != self.allocation)
        self.assertIn("10,000", current["amount"])
        payload = profile.receipt(current["run"], current["allocation"])
        self.assertNotIn("40,000", str(payload))
        self.assertNotIn(second_bill.invoice_id.name, str(payload))
        self.assertNotIn("Second child", str(payload))
        self.login_as()
        self.pdf(current["href"])

    def test_other_company_and_emergency_contact(self):
        other_company = self.env["res.company"].create({"name": "Test branch"})
        self.other.write({"company_ids": [Command.set([other_company.id])], "company_id": other_company.id})
        self.assertFalse(Family(self.env(user=self.other, context={
            "allowed_company_ids": [other_company.id]})).links)
        self.link.write({"relationship": "emergency", "financial_access": False, "academic_access": False})
        self.login_as()
        self.denied(self.path)
        self.denied(self.receipt)

    def test_ordinary_credit_and_revised_balance(self):
        refund = self.later.invoice_id._reverse_moves([{"date": self.later.invoice_id.date}], cancel=True)
        self.assertTrue(refund.school_fee_document)
        self.assertFalse(refund.with_user(self.parent).has_access("read"))
        self.login_as()
        tree = self.get_page(url(self.new))
        self.assertIn("Credit notes", tree.get_element_by_id("fees").text_content())
        self.assertIn("0", tree.xpath("//div[@class='ss-balance']/dd")[0].text_content())

