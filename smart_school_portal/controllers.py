from weasyprint import HTML
from weasyprint.urls import URLFetcher

from odoo import http
from odoo.http import request
from odoo.http.stream import content_disposition
from odoo.addons.account.controllers.portal import PortalAccount

from .family import Family


def private(response):
    response.headers["Cache-Control"] = "private, no-store, max-age=0"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def unavailable():
    return private(request.make_response("School record unavailable.", status=404))


def download(data, template, filename):
    if not data:
        return unavailable()
    data["school_document_title"] = request.env._("Payment receipt") if template == "receipt_pdf" else request.env._("Report card")
    body = request.env["ir.qweb"]._render("smart_school_portal." + template, data)
    # The receipt and report are standalone templates with local CSS. Never
    # register a shared attachment, embed the general account receipt, or fetch assets.
    pdf = HTML(string=str(body), url_fetcher=URLFetcher(
        allowed_protocols=set(), allow_redirects=False, fail_on_errors=True)).write_pdf()
    return private(request.make_response(pdf, headers=[
        ("Content-Type", "application/pdf"), ("Content-Disposition", content_disposition(filename)),
    ]))


class ParentPortal(PortalAccount):
    @http.route(["/my/school", "/my/school/<int:child>/<int:year>"],
                type="http", auth="user", website=True, methods=["GET"])
    def my_school(self, child=None, year=None, **kw):
        family = Family(request.env)
        page = family.select(child, year)
        if not page and (child is not None or year is not None):
            return unavailable()
        values = self._prepare_portal_layout_values()
        values.update({"page_name": "my_school", "profile": None, "children": [], "years": []})
        if page:
            values.update(family.menu(page))
            values["profile"] = page.overview()
        return private(request.render("smart_school_portal.my_school", values))

    @http.route("/my/school/<int:child>/<int:year>/report/<int:report>.pdf",
                type="http", auth="user", methods=["GET"])
    def school_report(self, child, year, report, **kw):
        page = Family(request.env).select(child, year)
        return download(page and page.card(report), "report_pdf", f"School-report-{report}.pdf")

    @http.route("/my/school/<int:child>/<int:year>/receipt/<int:run>/<int:allocation>.pdf",
                type="http", auth="user", methods=["GET"])
    def school_receipt(self, child, year, run, allocation, **kw):
        page = Family(request.env).select(child, year)
        return download(page and page.receipt(run, allocation), "receipt_pdf",
                        f"School-receipt-{run}-{allocation}.pdf")

    @http.route()
    def portal_my_invoice_detail(self, invoice_id, access_token=None, report_type=None, download=False, **kw):
        # Keep the generic invoice detail/share route separate from school statements.
        # An accounting contact alone is not a current guardian grant.
        if request.env.user.share:
            invoice = request.env["account.move"].sudo().browse(invoice_id).exists()
            if invoice and invoice.school_fee_document:
                return private(request.redirect("/my/school"))
        return super().portal_my_invoice_detail(
            invoice_id, access_token=access_token, report_type=report_type, download=download, **kw)

