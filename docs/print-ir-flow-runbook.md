# "Print Incident Report" flow — build runbook

Builds the Power Automate flow behind the "Print IR" command-bar button. This can't be created programmatically (no supported CLI/API path was available for either the flow or the web resource — see conversation history), so it's built by hand in the Power Automate designer using the exact configuration below.

**Environment:** Alpha House Sandbox (`https://orgebf6398d.crm3.dynamics.com`)
**Solution:** `IncidentReport`

## Web resources this flow depends on

Both already created:
- `cp_incidentreportprintmanifest` — Type: XML — WebResourceId: `5e770ace-599a-f111-b8dd-70a8a50e7321`
- `cp_incidentreportshelltemplate` — Type: HTML — WebResourceId: `4bf2a94d-629a-f111-b8dd-70a8a50e7321`

### How to find a web resource's ID yourself

Two ways, from easiest to most reliable:

1. **From the maker portal URL.** Open the solution → click the web resource to open its record. The URL bar will contain a GUID, e.g. `.../webresource/4bf2a94d-629a-f111-b8dd-70a8a50e7321/edit?...` — that GUID is the WebResourceId.
2. **From a solution export** (what was used to confirm the two IDs above — works even without portal access, and doubles as a way to verify the uploaded content matches what's in this repo):
   ```
   pac solution export --name IncidentReport --path ./solutions/IncidentReport.zip --managed false
   pac solution unpack --zipfile ./solutions/IncidentReport.zip --folder ./solutions/IncidentReport --allowDelete true
   ```
   Then look in `solutions/IncidentReport/WebResources/` — each web resource has a plain file (its actual content) and a `<name>.data.xml` sidecar file containing its `<WebResourceId>`, `<Name>`, `<WebResourceType>`, etc.

## Flow overview

```
Trigger: When a row is selected (cp_incidentreport) + text input "RecipientEmail"
  -> Get row (all 98 columns, explicit $select)
  -> Fetch manifest web resource -> decode -> parse as XML
  -> Fetch shell template web resource -> decode
  -> Determine matched variant (Generic / Boreal / Outreach) via XPath lookup against the manifest, with fallback to default
  -> Loop sections -> loop fields -> build <tr> rows -> join into section cards -> join into full body
  -> Replace shell placeholders with computed values
  -> base64-encode final HTML
  -> Send an email (V2) to RecipientEmail with the HTML as a file attachment
```

## Step-by-step

### 1. Trigger

- New flow → **Microsoft Dataverse** → **When a row is selected**
- Table name: `Incident Reports`
- Scope: `Organization`
- Click **Add an input** → **Text** → name it `RecipientEmail`, display name "Recipient Email"
  - ⚠️ **Verify this live before building further**: model-driven "Run a Flow" ribbon buttons are documented to prompt for extra trigger inputs like this before running, but confirm it actually shows a fill-in dialog in this app/environment. If it doesn't, fall back to auto-filling the recipient from `Office365Users.MyProfile().Mail` (current user's email) and drop the manual entry, or ask me and we'll add a small canvas-app dialog instead.

### 2. Get the record

Action: **Microsoft Dataverse → Get a row by ID**
- Table name: `Incident Reports`
- Row ID: dynamic content from the trigger (`cp_incidentreportid` / "Incident Report" unique identifier)
- Under **Advanced options → Select Columns**, paste this exact comma-separated list (all 98 fields used across the 3 variants, so the record has everything regardless of which variant ends up matching):

```
ahb_residency,cp_actiontaken,cp_actiontakenasaresultofoutsideassistance,cp_approvalrequestercomments,cp_approverscomments,cp_area,cp_arethereadditionalclientsinvolved,cp_authoritieshavebeeninformedwithin24hours,cp_buildingnameoraddress,cp_calledat,cp_cidentandinjuryreportsenttomanagerandhr,cp_client,cp_clientreinformedofrightson,cp_clientstaffhospitalizationduetoinjury,cp_cpireviewassignedto,cp_cpireviewrequired,cp_dateandtimeinformed,cp_datecanadianaccreditationcouncilinformed,cp_datecpireviewcompleted,cp_datecpireviewwasassigned,cp_dateforwardedtocac,cp_dateforwardedtofunder,cp_dateforwardedtolicensing,cp_datefunderinformed,cp_dateincidentreportsenttohrandmanager,cp_dateinvestigationcompleted,cp_dateinvestigationwasassigned,cp_datelicensinginformed,cp_dateofincident,cp_datepresentedatdirectorsmeeting,cp_datereviewed,cp_deathofclientstaffvolunteer,cp_descriptionofincident,cp_didtheinjuryresultinanactivewcbclaim,cp_directorrecommendations,cp_directorthatwascalled,cp_emspolicearrivedat,cp_followuptypeneeded,cp_hmisfilenumber,cp_ifemployeeleftworkforrecovery,cp_incidentcategory,cp_incidentcategory2,cp_incidentrecordedby,cp_incidentreport,cp_incidentrequiresclientbereinformedofrights,cp_incidentseverity,cp_incidenttype,cp_investigationassignedto,cp_irapprovalstatus,cp_levelofintoxication,cp_listinjuredstaffandinjuries,cp_managercomments,cp_managersignature,cp_managersignoffdate,cp_modifiedworkprovided,cp_nameofdirectorinformed,cp_nameofmanagerinformed,cp_nameofseniordirectorinformed,cp_naturaldisasterorfire,cp_oisclinicinfoprovided,cp_otherpeopleinvolved,cp_outsideassistancerequired,cp_outsidepersonnelnamebadge,cp_overdosestatsaddedtooverdosestatcollections,cp_peopleinvolved,cp_pleaseselecttheserviceforthisreport,cp_protocolsfollowed,cp_relatedincident,cp_requestapproval,cp_reviewingmanager,cp_shiftsupervisor,cp_shiftsupervisormanagerpresent,cp_significantpropertydamage,cp_sstlmngronsite,cp_staffassaultresultingininjury,cp_staffdebriefdone,cp_staffinjuryresultedinlosttime,cp_staffnotpresentfordebrief,cp_staffpresentfordebrief,cp_staffrefuseddebrief,cp_staffsignatures,cp_supplementaryremarks,cp_timeofincident,cp_traumaticincidentriskofpsychinjury,cp_typeofaidprovided,cp_vehicleaccidentresultinginstaffinjury,cp_vehicleaccidentwithclientsinvehicle,cp_wasdirectorcalled,cp_wasthereastaffinjury,cp_wcbclaimdetails,cp_whenwasstaffdebriefed,cp_whoconductedstaffdebrief,cp_whoconductedstaffdebrief02,cp_workersnotpresentfordebrief,cp_workerspresentfordebrief,cp_writerssignature,ownerid,owningbusinessunit
```

Rename this action to `Get_a_row_by_ID` (its default name — keep it, later expressions reference it by this name).

### 3. Fetch the two web resources

> **Note:** this environment's Dataverse connector doesn't offer a "Send an HTTP request to Dataverse" action (confirmed from the full action list) — and the generic "HTTP" action sends no authentication at all, which is what caused the earlier 401. Web resources are just rows in the standard `webresourceset` table, so **"Get a row by ID"** (the same action type as "Get IR by ID") works directly and needs no auth workaround.

Action A — **Microsoft Dataverse → Get a row by ID**, rename to `Get_manifest_webresource`:
- Table name: search for "Web Resource" in the table picker. If it doesn't appear in the searchable list, use the field's "Enter custom value" option and type `webresourceset` directly.
- Row ID: `5e770ace-599a-f111-b8dd-70a8a50e7321`
- Advanced options → Select Columns: `content`

Action B — same action type, rename to `Get_shell_webresource`:
- Table name: same as above (`webresourceset`)
- Row ID: `4bf2a94d-629a-f111-b8dd-70a8a50e7321`
- Advanced options → Select Columns: `content`

Then two **Compose** actions:
- `Compose_ManifestXml` → Inputs (paste in expression editor):
  ```
  xml(base64ToString(body('Get_manifest_webresource')?['content']))
  ```
- `Compose_ShellHtml` →
  ```
  base64ToString(body('Get_shell_webresource')?['content'])
  ```

### 4. Determine the matched variant

Get the service field's label text. In the Get-row dynamic content picker, use the **label/text** version of "Please Select The Service For This Report" (not the numeric value). Call this dynamic content `ServiceLabel` wherever referenced below (Power Automate will show it as a field you can insert directly — you don't need a variable for it, just reference it inline; the expressions below use `outputs('Get_a_row_by_ID')?['body']?['cp_pleaseselecttheserviceforthisreport@OData.Community.Display.V1.FormattedValue']` for this).

- **Initialize variable** `MatchedVariant` (String), value:
  ```
  xpath(outputs('Compose_ManifestXml'), concat('string(//serviceToForm/map[@service="', outputs('Get_a_row_by_ID')?['body']?['cp_pleaseselecttheserviceforthisreport@OData.Community.Display.V1.FormattedValue'], '"]/@variant)'))
  ```
- **Condition**: `empty(variables('MatchedVariant'))` is true →
  - **Set variable** `MatchedVariant` =
    ```
    xpath(outputs('Compose_ManifestXml'), 'string(//serviceToForm/@default)')
    ```

### 5. Build the section/field HTML

- **Initialize variable** `SectionsHtmlArray` (Array), value: `[]`
- **Compose** `SectionNodes`:
  ```
  xpath(outputs('Compose_ManifestXml'), concat('/manifest/forms/form[@variant="', variables('MatchedVariant'), '"]/section'))
  ```
- **Apply to each** over `outputs('Compose_SectionNodes')` — **rename this action itself** to `Apply_to_each_sections` (via the "..." menu → Rename), so its current-item reference is unambiguous once there's a nested loop inside it. Don't type `item()` by hand — click into the Compose action's Input box, go to the Dynamic content tab, and pick "Current item" from this loop; the designer will insert `items('Apply_to_each_sections')` for you.
  - **Compose** `SectionXml`: `xml(items('Apply_to_each_sections'))`
  - **Compose** `SectionName`: `xpath(outputs('Compose_SectionXml'), 'string(/section/@name)')`
  - **Compose** `FieldNodes`: `xpath(outputs('Compose_SectionXml'), '/section/field')`
  - **Initialize variable** `FieldRowsArray` (Array) — if the designer won't let you Initialize inside a loop, add it once before Step 5 and instead **Set variable** `FieldRowsArray` = `[]` here, at the top of each outer iteration.
  - **Apply to each** over `outputs('Compose_FieldNodes')` — nested inside the sections loop. **Rename this action too**, to `Apply_to_each_fields`, then pick "Current item" from *this* loop's dynamic content (not the outer one) to get `items('Apply_to_each_fields')`.
    - **Compose** `FieldXml`: `xml(items('Apply_to_each_fields'))`
    - **Compose** `FieldName`: `xpath(outputs('Compose_FieldXml'), 'string(/field/@name)')`
    - **Compose** `FieldLabel`: `xpath(outputs('Compose_FieldXml'), 'string(/field/@formLabel)')`
    - **Compose** `FieldType`: `xpath(outputs('Compose_ManifestXml'), concat('string(/manifest/fields/field[@name="', outputs('Compose_FieldName'), '"]/@type)'))`
    - **Compose** `FieldRawKey` — lookup columns are stored as `_logicalname_value` in the Dataverse Web API, everything else uses the plain logical name:
      ```
      if(equals(outputs('Compose_FieldType'), 'lookup'), concat('_', outputs('Compose_FieldName'), '_value'), outputs('Compose_FieldName'))
      ```
    - **Compose** `FieldFormattedKey`:
      ```
      if(equals(outputs('Compose_FieldType'), 'lookup'), concat('_', outputs('Compose_FieldName'), '_value@OData.Community.Display.V1.FormattedValue'), concat(outputs('Compose_FieldName'), '@OData.Community.Display.V1.FormattedValue'))
      ```
    - **Compose** `FieldValue`:
      ```
      coalesce(outputs('Get_a_row_by_ID')?['body']?[outputs('Compose_FieldFormattedKey')], outputs('Get_a_row_by_ID')?['body']?[outputs('Compose_FieldRawKey')], 'Not provided')
      ```
    - **Append to array variable** `FieldRowsArray`, value:
      ```
      concat('<tr><td class="field-label">', outputs('Compose_FieldLabel'), '</td><td class="field-value">', outputs('Compose_FieldValue'), '</td></tr>')
      ```
  - (back in the outer loop, after the inner loop ends) **Compose** `SectionHtml`:
    ```
    concat('<div class="section"><h2>', outputs('Compose_SectionName'), '</h2><table class="field-table">', join(variables('FieldRowsArray'), ''), '</table></div>')
    ```
  - **Append to array variable** `SectionsHtmlArray`, value: `outputs('Compose_SectionHtml')`

### 6. Assemble and send

- **Compose** `AllSectionsHtml`: `join(variables('SectionsHtmlArray'), '')`
- **Compose** `ReportTitle` — pulled out into its own step so it's easy to reuse below and easy to debug on its own:
  ```
  coalesce(outputs('Get_a_row_by_ID')?['body']?['cp_incidentreport'], 'Incident Report')
  ```
- **Compose** `FinalHtml` — every substituted value is wrapped in `coalesce(..., '')` so a null anywhere (e.g. the record's auto-generated name not populated yet if its "Incident Report - Set Name" workflow hasn't run) can't crash the whole `replace()` chain:
  ```
  replace(replace(replace(replace(outputs('Compose_ShellHtml'), '{{REPORT_TITLE}}', outputs('Compose_ReportTitle')), '{{VARIANT_LABEL}}', coalesce(concat('Fields shown reflect the ''', variables('MatchedVariant'), ''' incident report form.'), '')), '{{HIGHLIGHT_CARDS}}', ''), '{{SECTIONS_HTML}}', coalesce(outputs('Compose_AllSectionsHtml'), ''))
  ```
  (This drops the highlight-cards row entirely — a deliberate simplification vs. the local preview tool, since the same info already appears in the Report Header / Incident Type section tables. Ask if you'd rather keep them; it's a straightforward addition later.)
- **Compose** `FinalHtmlWithDate`:
  ```
  replace(outputs('Compose_FinalHtml'), '{{GENERATED_AT}}', formatDateTime(convertFromUtc(utcNow(), 'Mountain Standard Time'), 'yyyy-MM-dd HH:mm'))
  ```
- **Send an email (V2)** (Office 365 Outlook):
  - To: `triggerBody()['RecipientEmail']` (or the dynamic-content "Recipient Email" from the trigger)
  - Subject: `concat('Incident Report - ', outputs('Compose_ReportTitle'))`
  - Body: a short plain-text note, e.g. "Attached is the incident report you requested. Open the attachment in a browser for correct formatting."
  - Attachments → Add attachment:
    - Name: `concat(outputs('Compose_ReportTitle'), '.html')`
    - Content (base64): `base64(outputs('Compose_FinalHtmlWithDate'))`

## Notes for future maintenance

- Adding Shelter/Housing/PBSH/Transitional Housing forms later: build the form in the maker portal, add a new `<form variant="...">` block (and `<map service="..." variant="..."/>` entries) to `docs/incident-report-print-manifest.json`, run `python scripts/build_print_manifest_xml.py`, and re-paste the regenerated XML into the `cp_incidentreportprintmanifest` web resource content. **No flow changes needed** — this is the whole point of driving the field list from the manifest instead of hardcoding it in the flow.
- If the nested-loop/XPath approach above proves too fragile to debug by hand, the fallback is hardcoding 3 separate branches (one per variant) with each field wired via the point-and-click dynamic content picker instead of expressions — much more verbose to build (no reuse across the ~30-70 fields per branch) but avoids expression authoring entirely. Ask if you want that version instead.
