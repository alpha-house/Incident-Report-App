"""
Local-only reference renderer for the "Print IR" feature.

Takes the print manifest (docs/incident-report-print-manifest.json) plus a
sample record (a dict of logical-name -> already-formatted display value,
mirroring what Dataverse's `@OData.Community.Display.V1.FormattedValue`
annotations provide) and produces the final printable HTML.

This script is NOT deployed. It exists to:
  1. Let a human sign off on the exact visual output before any Power
     Automate / command-bar work happens.
  2. Serve as the literal spec for the Select/join expression logic the
     Power Automate flow needs to replicate at runtime.

Usage:
    python scripts/render_incident_report_preview.py <record.json> <output.html>
"""
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "docs" / "incident-report-print-manifest.json"
SHELL_PATH = ROOT / "docs" / "print-templates" / "incident-report-shell.html"

HIGHLIGHT_FIELDS = [
    ("cp_incidentreport", "Incident Report #"),
    ("cp_dateofincident", "Date of Incident"),
    ("cp_incidentdate", "Date of Incident"),  # Boreal's distinct date field
    ("cp_incidentseverity", "Severity"),
    ("cp_pleaseselecttheserviceforthisreport", "Service"),
]

SEVERITY_BADGE_VALUES = {"Death", "Severe Harm", "Moderate Harm"}


def esc(value):
    if value is None:
        return ""
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def pick_variant(manifest, record):
    service_text = record.get("cp_pleaseselecttheserviceforthisreport")
    mapping = manifest["serviceToForm"]
    variant = mapping.get(service_text, mapping["default"])
    return variant


def build_highlight_cards(manifest, variant, record):
    used_fields = {f["field"] for sec in manifest["forms"][variant] for f in sec["fields"]}
    cards = []
    seen_labels = set()
    for field, label in HIGHLIGHT_FIELDS:
        if field not in used_fields or label in seen_labels:
            continue
        value = record.get(field)
        if not value:
            continue
        seen_labels.add(label)
        badge = ""
        if label == "Severity" and value in SEVERITY_BADGE_VALUES:
            badge = f' <span class="badge">{esc(value)}</span>'
            value_html = badge.strip()
        else:
            value_html = esc(value)
        cards.append(
            f'        <div class="info-item">\n'
            f'            <span class="label">{esc(label)}</span>\n'
            f'            <span class="value">{value_html}</span>\n'
            f"        </div>"
        )
    return "\n".join(cards)


def build_sections_html(manifest, variant, record):
    parts = []
    for section in manifest["forms"][variant]:
        rows = []
        for f in section["fields"]:
            field = f["field"]
            label = f["formLabel"] or manifest["fields"].get(field, {}).get("entityDisplayName", field)
            field_type = manifest["fields"].get(field, {}).get("type")
            value = record.get(field)

            if field_type == "signature":
                if value in (None, ""):
                    value_html = '<span class="field-value empty">Not signed</span>'
                else:
                    # value is a data:image/...;base64,... URI produced by the Signature
                    # control -- render it as an image, not as literal text.
                    value_html = f'<img class="signature-image" src="{esc(value)}" alt="{esc(label)}">'
                rows.append(
                    f"                <tr>\n"
                    f'                    <td class="field-label">{esc(label)}</td>\n'
                    f"                    <td>{value_html}</td>\n"
                    f"                </tr>"
                )
            elif value in (None, ""):
                value_html = '<span class="field-value empty">Not provided</span>'
                rows.append(
                    f"                <tr>\n"
                    f'                    <td class="field-label">{esc(label)}</td>\n'
                    f"                    <td>{value_html}</td>\n"
                    f"                </tr>"
                )
            else:
                rows.append(
                    f"                <tr>\n"
                    f'                    <td class="field-label">{esc(label)}</td>\n'
                    f'                    <td class="field-value">{esc(value)}</td>\n'
                    f"                </tr>"
                )
        section_html = (
            f'    <div class="section">\n'
            f"        <h2>{esc(section['section'])}</h2>\n"
            f'        <table class="field-table">\n' + "\n".join(rows) + "\n"
            f"        </table>\n"
            f"    </div>"
        )
        parts.append(section_html)
    return "\n\n".join(parts)


def render(record):
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    shell = SHELL_PATH.read_text(encoding="utf-8")

    variant = pick_variant(manifest, record)
    report_title = record.get("cp_incidentreport") or "Incident Report"
    variant_label = f"Fields shown reflect the '{variant}' incident report form."

    html = shell
    html = html.replace("{{REPORT_TITLE}}", esc(report_title))
    html = html.replace("{{VARIANT_LABEL}}", esc(variant_label))
    html = html.replace("{{HIGHLIGHT_CARDS}}", build_highlight_cards(manifest, variant, record))
    html = html.replace("{{SECTIONS_HTML}}", build_sections_html(manifest, variant, record))
    html = html.replace("{{GENERATED_AT}}", datetime.now().strftime("%Y-%m-%d %H:%M"))
    return html


def main():
    if len(sys.argv) != 3:
        print("Usage: python render_incident_report_preview.py <record.json> <output.html>")
        sys.exit(1)
    record = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    html = render(record)
    Path(sys.argv[2]).write_text(html, encoding="utf-8")
    print(f"Wrote {sys.argv[2]}")


if __name__ == "__main__":
    main()
