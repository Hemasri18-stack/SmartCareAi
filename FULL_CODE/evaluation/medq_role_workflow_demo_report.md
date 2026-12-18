# MedQ role workflow demonstration report

## Implemented

- Added Patient/User, Nurse, and Doctor selectors to the existing MedQ demonstration login. The role is client-selected and grants no secure identity or authorization.
- Added dedicated Patient, Nurse, and Doctor dashboard views while retaining the existing application shell and original clinical navigation/components.
- Nurse registration uses the existing MedQ registration form. New records are appended to shared React state with synthetic IDs and visit IDs.
- Nurse dashboard lists and searches those records, displays intake/vitals, and offers a demonstration triage review action. A token can be generated once per record after triage, with sequential `MEDQ-001` style labels.
- Doctor dashboard lists tokenized waiting visits, supports token lookup, displays available intake and vitals, and permits manually entered notes, diagnosis and treatment. Saving marks the record completed in shared React state.
- Patient view displays a profile placeholder, local-only document filename/type/date metadata, a future LSTM placeholder, and queue/visit rows when an email-linked record exists.
- No API or backend auth was introduced. The existing frontend-only demonstration notice remains applicable.

## Shared-state and limitations

Shared records live only in the current React application session and are lost on refresh. The existing intake form does not collect account email, full demographics, address, emergency contact, surgeries, allergies, prior visits, GCS, or file content; therefore the patient dashboard cannot safely link a newly created visit to the demo login and presents placeholders. File selection is local UI metadata only; files are not uploaded, persisted, or protected. The triage-review action currently marks the record as priority 3 / General Medicine as demonstration workflow state; it is not a new clinical prediction and must not be used clinically. The doctor queue contains only visits for which a nurse has generated a token. No LSTM model is connected.

To complete the full workflow requested, follow-up work must extend the intake schema/UI with a synthetic account-link identifier and remaining demographic/history fields, ensure patient role switching maps to the same synthetic patient, and connect the nurse action to the existing triage engine instead of assigning a demonstration priority. Keep document content in memory only or use synthetic fixtures. No browser persistence of real medical information should be added.

## Verification

- `npm run build` completed successfully after the role dashboard changes.
- The complete interactive patient-to-nurse-to-doctor sequence was not run in a browser. The shared state logic and build were verified; patient-to-visit linking remains unimplemented as described above.

## Security and clinical scope

Role selection is a demonstration convenience, not authentication or authorization. The application has no backend access control in this prototype. Use synthetic records only. No diagnosis is automatically generated, no LSTM prediction is presented, and this is not a production clinical system.
