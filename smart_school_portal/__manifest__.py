{
    "name": "Smart School - Parent Portal",
    "summary": "My School for guardians, year history, fee receipts and published report cards",
    "version": "20.0.1.0.0",
    "author": "Smart School Project",
    "category": "Education",
    "license": "OPL-1",
    "depends": ["portal", "account", "smart_school_operations"],
    "external_dependencies": {"python": ["weasyprint"]},
    "data": ["security/ir.access.csv", "views/portal.xml", "views/documents.xml"],
    "assets": {
        "web.assets_frontend": ["smart_school_portal/static/src/parent.css"],
    },
    "application": True,
    "installable": True,
}
