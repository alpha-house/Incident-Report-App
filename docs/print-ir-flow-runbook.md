# "Print Incident Report" flow — build runbook

Builds the Power Automate flow behind the "Print IR" command-bar button. This can't be created programmatically (no supported CLI/API path was available for either the flow or the web resource — see conversation history), so it's built by hand in the Power Automate designer using the exact configuration below.

**Environment:** Alpha House Sandbox (`https://orgebf6398d.crm3.dynamics.com`)
**Solution:** `IncidentReport`

## Web resources this flow depends on

Both already created:
- `cp_incidentreportprintmanifest` — Type: XML — WebResourceId: `5e770ace-599a-f111-b8dd-70a8a50e7321`
- `cp_incidentreportshelltemplate` — Type: HTML — WebResourceId: `4bf2a94d-629a-f111-b8dd-70a8a50e7321`

> **Action needed (branch `render-signature-as-human-readable`), two rounds of manifest changes so far:**
> 1. *Signature rendering*: `cp_managersignature`/`cp_writerssignature`/`cp_staffsignatures` are now typed `signature` in the manifest (they were plain text, which is why they rendered as a wall of raw `data:image/png;base64,...` text instead of the actual signature), and the shell template gained a `.signature-image` CSS rule.
> 2. *Staff lookup names*: 14 lookup fields pointing to `cp_staff` (Incident Recorded By, Reviewing Manager, Shift Supervisor, etc.) now carry a `relatedNameField="cp_employeename"` attribute, since their default value was the related record's abbreviated primary name (e.g. "C.Pa") rather than the actual employee name. This one needs a **flow change**, not just a content re-upload — see the new Step 4.5.
>
> **Before retesting, re-upload the content of both existing web resources** (same records, same IDs — edit → paste new content → save → publish): `cp_incidentreportprintmanifest` from [docs/incident-report-print-manifest.xml](incident-report-print-manifest.xml), and `cp_incidentreportshelltemplate` from [docs/print-templates/incident-report-shell.html](print-templates/incident-report-shell.html). Then add Step 4.5 to the flow and update `FieldValue`'s expression in Step 5 (both below).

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
  -> Condition: does RecipientEmail end with "alphahousecalgary.com"? If not, Terminate (Cancelled) and stop here.
  -> Get row (all 98 columns, explicit $select)
  -> Fetch manifest web resource -> decode -> parse as XML
  -> Fetch shell template web resource -> decode
  -> Determine matched variant (Generic / Boreal / Outreach) via XPath lookup against the manifest, with fallback to default
  -> Resolve cp_employeename for the 14 cp_staff lookup fields (manifest-flagged), since their default formatted value is the wrong column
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

### 1.5 Guard — Alpha House emails only

Only send the report if the entered address is on the Alpha House domain. This sits directly after the trigger, before any other action.

- Add a **Condition** action, rename it `Condition_AlphaHouseEmailOnly`.
- Left side: click into the box, go to **Dynamic content**, and pick your email input from the trigger (whatever you named it — "Email" in the screenshot, `RecipientEmail` if you used the name from Step 1 below). Do **not** type the key by hand — the internal key Power Automate generates (`text`, `text_1`, etc.) depends on the input's position among the trigger's inputs, so picking it from Dynamic content avoids hardcoding it wrong.
- Switch the condition to **Advanced mode** (the "Switch to text mode" / </> icon) and use:
  ```
  @endsWith(triggerBody()?['<pick from dynamic content — leave whatever it inserts>'], 'alphahousecalgary.com')
  ```
  In basic/dropdown mode this is: the email field **"ends with"** `alphahousecalgary.com`.
- In the **No** branch (condition false): add a **Terminate** action — Status: `Cancelled`, Message: `Recipient email must be an @alphahousecalgary.com address.` Terminate stops the entire run immediately, so nothing else in the flow (Get row, web resource fetches, Send email) executes — you don't need to move any of your existing downstream actions inside the **Yes** branch; they can stay exactly where they are in the main sequence, since a terminated run never reaches them.
- Leave the **Yes** branch empty.

If you already have "Initialize variable" / "Compose split email" steps from an earlier attempt at this same check, they're now redundant — `endsWith()` replaces whatever domain-splitting logic those were doing. Safe to delete them.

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

### 4.5 Resolve related `cp_staff` display names

**Why this exists:** 14 lookup fields (Incident Recorded By, Reviewing Manager, Shift Supervisor, all the "Name of ... Informed" fields, etc.) point to `cp_staff`. Dataverse's normal `@OData.Community.Display.V1.FormattedValue` annotation for a lookup always shows the *related record's primary name column* — on `cp_staff` that's `cp_name`, which turned out to hold an abbreviated form like "C.Pa" rather than the actual employee name. The full name lives in a different column on that same `cp_staff` record: `cp_employeename` ("Charles Paulinus"). Getting that value requires a real extra lookup, not just a different annotation. The manifest now flags exactly which 14 fields need this via a `relatedNameField="cp_employeename"` attribute on their `<field>` entry under `/manifest/fields`.

> **Design history, two dead ends before this one:** (1) an array of `"field::name"` strings searched with `filter()`/`item()` — failed because this runtime's inline `filter()` doesn't actually scope `item()` to the array being filtered; it silently fell through to the *outer* loop's current item instead (confirmed by testing with an empty array and getting the identical type error). (2) A single string variable built via a self-referencing `Set variable` inside the loop (`concat(variables('RelatedNamesBlob'), ...)`) — failed because Power Automate explicitly disallows a `Set variable` action from referencing the same variable it's setting. The design below keeps the **array** for accumulation (`Append to array variable` is specifically exempt from the self-reference restriction — that's what it's for), then flattens it to one delimited **string** with `join()` a single time, *after* the loop ends. Everything that searches within that string afterward (Step 5) uses only `indexOf`/`substring` on strings, which are already confirmed to work correctly here.

- **Compose** `RelatedNameFieldNodes`:
  ```
  xpath(outputs('Compose_ManifestXml'), '/manifest/fields/field[@relatedNameField]')
  ```
- **Initialize variable** `RelatedNameEntriesArray` (Array), value: `[]`
- **Apply to each** over `outputs('Compose_RelatedNameFieldNodes')` — rename the action to `Apply_to_each_related_name_fields`:
  - **Compose** `RelatedFieldXml`: `xml(items('Apply_to_each_related_name_fields'))`
  - **Compose** `RelatedFieldName`: `xpath(outputs('Compose_RelatedFieldXml'), 'string(/field/@name)')`
  - **Compose** `RelatedNameColumn`: `xpath(outputs('Compose_RelatedFieldXml'), 'string(/field/@relatedNameField)')`
  - **Compose** `RelatedRecordGuid` — every one of these 14 fields is a lookup, so it's always stored as `_logicalname_value`:
    ```
    outputs('Get_a_row_by_ID')?['body']?[concat('_', outputs('Compose_RelatedFieldName'), '_value')]
    ```
  - **Condition** `Condition_HasRelatedRecord`: `not(empty(outputs('Compose_RelatedRecordGuid')))` — skip the extra lookup entirely when the field is blank on this record (e.g. "Director That Was Called" often has no value).
    - **Yes** branch:
      - **Get a row by ID**, rename `Get_related_staff_record` — Table name: `Staff` (search the picker; the underlying table is `cp_staff`). Row ID: `outputs('Compose_RelatedRecordGuid')`. Advanced options → Select Columns: `outputs('Compose_RelatedNameColumn')` (paste that expression directly into the Select Columns box — it resolves to `cp_employeename`).
      - **Append to array variable** `RelatedNameEntriesArray`, value:
        ```
        concat(outputs('Compose_RelatedFieldName'), '::', coalesce(outputs('Get_related_staff_record')?['body']?[outputs('Compose_RelatedNameColumn')], ''))
        ```
- **After the loop ends** (next action in the main sequence, not nested inside the loop or either branch): **Compose** `RelatedNamesBlob` — the one-time, non-self-referencing flatten into `"field::name;;field::name;;..."`:
  ```
  join(variables('RelatedNameEntriesArray'), ';;')
  ```

This adds up to 14 extra Get-row calls per print — acceptable for an on-demand button click, not something running in bulk.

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
    - **Compose** `RelatedNameSearchKey` — the exact chunk-prefix to look for in `RelatedNamesBlob` (built in Step 4.5):
      ```
      concat(outputs('Compose_FieldName'), '::')
      ```
    - **Compose** `RelatedNameSearchIndex` — where that prefix starts in the blob, or `-1` if this field has no override entry at all (not one of the 14 `cp_staff` fields, or that record had no related row). `indexOf` on two **strings** is the one form of `indexOf` already confirmed to work in this runtime. Note this is `outputs('Compose_RelatedNamesBlob')`, not `variables(...)` — the blob is a Compose result from the end of Step 4.5, not a variable:
      ```
      indexOf(outputs('Compose_RelatedNamesBlob'), outputs('Compose_RelatedNameSearchKey'))
      ```
    - **Compose** `RelatedNameValueStart` — plain arithmetic, always safe to compute even when nothing was found (`RelatedNameSearchIndex` is `-1`) since `add()` doesn't care whether the result is a meaningful string position:
      ```
      add(outputs('Compose_RelatedNameSearchIndex'), length(outputs('Compose_RelatedNameSearchKey')))
      ```
    - **Compose** `RelatedNameRemainder` — everything in the blob starting right after the matched prefix. `substring()` in this runtime errors if the start index isn't strictly less than the string's length (not just non-negative), so this has to explicitly avoid calling `substring()` at all in the two cases where that could happen: nothing was found (`RelatedNameSearchIndex` is `-1`), or the match was the very last thing in the blob with nothing after it (an empty `cp_employeename`, or the last entry with no trailing `;;`) — both just become `''` directly instead of attempting the call:
      ```
      if(
        or(
          less(outputs('Compose_RelatedNameSearchIndex'), 0),
          greaterOrEquals(outputs('Compose_RelatedNameValueStart'), length(outputs('Compose_RelatedNamesBlob')))
        ),
        '',
        substring(outputs('Compose_RelatedNamesBlob'), outputs('Compose_RelatedNameValueStart'))
      )
      ```
    - **Compose** `RelatedNameEndIndex` — position of the next `;;` within `RelatedNameRemainder` (not within the whole blob), or `-1` if this was the last entry (nothing left to cut). `indexOf` never errors on an empty string, so this is always safe regardless of what `RelatedNameRemainder` came out as:
      ```
      indexOf(outputs('Compose_RelatedNameRemainder'), ';;')
      ```
    - **Compose** `RelatedNameResolved` — `null` if the field had no override entry at all; otherwise, if no `;;` follows (this was the last entry in the blob), the value is the whole remainder as-is; otherwise cut the remainder at the found `;;` position. The `substring()` call here is always in-bounds by construction, since `RelatedNameEndIndex` was found by searching *within* `RelatedNameRemainder` itself:
      ```
      if(
        less(outputs('Compose_RelatedNameSearchIndex'), 0),
        null,
        if(
          less(outputs('Compose_RelatedNameEndIndex'), 0),
          outputs('Compose_RelatedNameRemainder'),
          substring(outputs('Compose_RelatedNameRemainder'), 0, outputs('Compose_RelatedNameEndIndex'))
        )
      )
      ```
    - **Compose** `FieldValue` — no text fallback here (moved to `FieldRowHtml` below, since signature fields need a different empty message than plain-text ones). The first `coalesce` argument is `RelatedNameResolved`; when it's `null` (this field isn't one of the 14 `cp_staff` overrides, or that record had no related row), it falls through to the normal formatted/raw value exactly as before — fully backward-compatible for every other field:
      ```
      coalesce(
        outputs('Compose_RelatedNameResolved'),
        outputs('Get_a_row_by_ID')?['body']?[outputs('Compose_FieldFormattedKey')],
        outputs('Get_a_row_by_ID')?['body']?[outputs('Compose_FieldRawKey')]
      )
      ```
    - **Compose** `FieldRowHtml` — `cp_managersignature`/`cp_writerssignature`/`cp_staffsignatures` store a `data:image/...;base64,...` URI from the Signature control, not plain text, so they need an `<img>` tag rather than being dumped as text (this was the original bug — signature fields rendering as a giant wall of base64 text):
      ```
      if(
        equals(outputs('Compose_FieldType'), 'signature'),
        if(
          empty(outputs('Compose_FieldValue')),
          concat('<tr><td class="field-label">', outputs('Compose_FieldLabel'), '</td><td><span class="field-value empty">Not signed</span></td></tr>'),
          concat('<tr><td class="field-label">', outputs('Compose_FieldLabel'), '</td><td><img class="signature-image" src="', outputs('Compose_FieldValue'), '" alt="', outputs('Compose_FieldLabel'), '"></td></tr>')
        ),
        concat('<tr><td class="field-label">', outputs('Compose_FieldLabel'), '</td><td class="field-value">', coalesce(outputs('Compose_FieldValue'), 'Not provided'), '</td></tr>')
      )
      ```
    - **Append to array variable** `FieldRowsArray`, value: `outputs('Compose_FieldRowHtml')`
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
