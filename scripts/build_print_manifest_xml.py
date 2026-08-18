"""
Compiles docs/incident-report-print-manifest.json into
docs/incident-report-print-manifest.xml.

Why: the sandbox environment's web resource type picklist only offers
HTML, CSS, JScript, XML, PNG, JPG, GIF, ICO, XSL -- no JSON/Text -- so the
manifest that gets uploaded as a Dataverse web resource (for the Power
Automate flow to fetch at runtime) has to be XML. JSON stays the source of
truth in the repo because it's easier to hand-edit; this script keeps the
XML twin in sync with it.

Usage:
    python scripts/build_print_manifest_xml.py
"""
import json
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

ROOT = Path(__file__).resolve().parent.parent
JSON_PATH = ROOT / "docs" / "incident-report-print-manifest.json"
XML_PATH = ROOT / "docs" / "incident-report-print-manifest.xml"


def build_xml(manifest):
    lines = ['<?xml version="1.0" encoding="utf-8"?>']
    lines.append(f'<manifest entity={quoteattr(manifest["entity"])}>')

    lines.append("  <fields>")
    for name, meta in manifest["fields"].items():
        attrs = (
            f'name={quoteattr(name)} type={quoteattr(meta["type"])} '
            f'entityDisplayName={quoteattr(meta["entityDisplayName"])}'
        )
        if "relatedEntity" in meta:
            attrs += f' relatedEntity={quoteattr(meta["relatedEntity"])}'
        if "relatedNameField" in meta:
            attrs += f' relatedNameField={quoteattr(meta["relatedNameField"])}'
        lines.append(f'    <field {attrs} />')
    lines.append("  </fields>")

    lines.append("  <forms>")
    for variant, sections in manifest["forms"].items():
        lines.append(f'    <form variant={quoteattr(variant)}>')
        for section in sections:
            lines.append(f'      <section name={quoteattr(section["section"])}>')
            for f in section["fields"]:
                lines.append(
                    f'        <field name={quoteattr(f["field"])} formLabel={quoteattr(f["formLabel"])} />'
                )
            lines.append("      </section>")
        lines.append("    </form>")
    lines.append("  </forms>")

    s2f = manifest["serviceToForm"]
    default = s2f.get("default", "Generic")
    lines.append(f'  <serviceToForm default={quoteattr(default)}>')
    for service, variant in s2f.items():
        if service in ("default", "note"):
            continue
        lines.append(f'    <map service={quoteattr(service)} variant={quoteattr(variant)} />')
    lines.append("  </serviceToForm>")

    lines.append("</manifest>")
    return "\n".join(lines)


def main():
    manifest = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    xml = build_xml(manifest)
    XML_PATH.write_text(xml, encoding="utf-8")
    print(f"Wrote {XML_PATH} ({len(xml)} bytes)")


if __name__ == "__main__":
    main()
