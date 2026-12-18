import { useMemo, useState } from 'react';
import {
  AlertCircle, ArrowRight, CalendarDays, Check, Clock3, FileText,
  HeartPulse, Plus, Search, ShieldCheck, Sparkles, Stethoscope, UserRound, Users,
} from 'lucide-react';
import EmergencyAlertPanel from '../components/EmergencyAlertCenter.jsx';

const emptyVisit = {
  complaint: '', symptoms: '', onset: '', duration: '', severity: '',
  relevant_history: '', allergies: '', medications: '',
  bp_systolic: '', bp_diastolic: '', heart_rate: '', respiratory_rate: '',
  temperature: '', oxygen_saturation: '',
};

export default function NurseWorkspace({
  patients, onRegister, onTriage, onStartVisit, onDemoToken, onQueue,
  emergencyEvents = [], onAlertUpdate, onOpenAssessment,
  voiceReviews = [], onReviewVoice, onEscalateVoice,
}) {
  const [query, setQuery] = useState('');
  const [selectedId, setSelectedId] = useState('');
  const [visit, setVisit] = useState(emptyVisit);
  const [visitErrors, setVisitErrors] = useState({});
  const [notice, setNotice] = useState('');
  const [reviewedSamplePriority, setReviewedSamplePriority] = useState(false);

  const rows = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return patients.filter(patient => !needle || [
      patient.id, patient.name, patient.username, patient.email, patient.contact, patient.phone,
    ].some(value => String(value || '').toLowerCase().includes(needle)));
  }, [patients, query]);
  const selected = patients.find(patient => patient.id === selectedId);
  const counts = [
    ['Patients in directory', patients.length, Users, 'Fictional + session-only records'],
    ['Waiting', patients.filter(patient => patient.status === 'Waiting').length, Clock3, 'Demonstration statuses'],
    ['High priority samples', patients.filter(patient => ['1', '2'].includes(String(patient.triage_level ?? patient.level))).length, AlertCircle, 'Seed sample only'],
    ['In consultation', patients.filter(patient => patient.status === 'In consultation').length, Stethoscope, 'Demonstration statuses'],
    ['Completed', patients.filter(patient => patient.status === 'Completed').length, Check, 'Demonstration statuses'],
  ];
  const recent = [...patients].sort((a, b) => (
    new Date(b.created_at || 0).getTime() - new Date(a.created_at || 0).getTime()
  )).slice(0, 5);
  const sampleLevel = selected?.triage_level ?? selected?.level;
  const canIssueSampleToken = Boolean(selected && Number(sampleLevel) >= 1 && Number(sampleLevel) <= 5 && reviewedSamplePriority);

  const choosePatient = patient => {
    setSelectedId(patient.id);
    setVisit({
      ...emptyVisit,
      complaint: patient.latestVisit?.complaint || patient.complaint || patient.chief_complaint || '',
      relevant_history: patient.conditions || '',
      allergies: patient.allergies || '',
      medications: patient.medications || '',
    });
    setReviewedSamplePriority(false);
    setVisitErrors({});
    setNotice('');
  };

  const updateVisit = event => {
    setVisit(current => ({ ...current, [event.target.name]: event.target.value }));
    setVisitErrors(current => ({ ...current, [event.target.name]: '' }));
    setNotice('');
  };

  const saveVisit = event => {
    event.preventDefault();
    if (!selected) return;
    const nextErrors = {};
    if (!visit.complaint.trim()) nextErrors.complaint = 'Enter the patient’s chief complaint.';
    if (Boolean(visit.bp_systolic) !== Boolean(visit.bp_diastolic)) {
      nextErrors.bp_systolic = 'Enter both blood pressure values, or leave both blank.';
    }
    setVisitErrors(nextErrors);
    if (Object.keys(nextErrors).length) return;
    onStartVisit(selected.id, { ...visit, complaint: visit.complaint.trim() });
    setNotice('A new demonstration visit was added in this session. No hospital record or queue entry was created.');
    setVisit(current => ({ ...current, symptoms: '', onset: '', duration: '', severity: '' }));
  };

  const openTriage = () => {
    if (!selected) return;
    onTriage(selected.id);
  };

  const generateToken = () => {
    if (!canIssueSampleToken) return;
    onDemoToken(selected.id);
    setNotice('A demonstration token was added to this session only. It is not a hospital queue token.');
  };

  return (
    <div className="workspace-page">
      <PageIntro eyebrow="NURSE DASHBOARD · DEMONSTRATION" title="OPD intake & patient flow"
        description="Find an existing patient, record a new visit, and open the existing triage workflow."
        action={<div className="workspace-header-actions">
          <button className="button secondary" onClick={onQueue}><Clock3 size={15} /> Open queue</button>
          <button className="button primary" onClick={onRegister}><Plus size={15} /> Register new patient</button>
        </div>} />
      <DemoNotice />
      <EmergencyAlertPanel events={emergencyEvents} role="nurse" onUpdate={onAlertUpdate} onOpenAssessment={onOpenAssessment} />

      <section className="card workspace-card">
        <div className="workspace-section-heading">
          <span><FileText size={18} /></span>
          <div><h2>Voice Assessment Review</h2><p>Patient-reported answers are not clinically verified. Review and confirm before using them in assessment.</p></div>
          <Tag>{voiceReviews.filter(item => item.status !== 'reviewed').length} pending</Tag>
        </div>
        {voiceReviews.length ? <div className="voice-review-list">{voiceReviews.map(review => (
          <article className="voice-review-card" key={review.id}>
            <div className="voice-review-heading">
              <div><b>{review.patientName || 'Patient not linked'}{review.patientId ? ` · ${review.patientId}` : ''}</b><small>{review.languageLabel} · {new Date(review.createdAt).toLocaleString()} · {review.completionStatus}</small></div>
              <Tag>{review.status === 'reviewed' ? 'Reviewed' : 'Requires nurse review'}</Tag>
            </div>
            <p><b>Original complaint:</b> {review.originalComplaint || 'Not provided'}</p>
            <p><b>Review note:</b> {review.emergencyRequested ? 'Patient requested immediate staff review; ordinary questions stopped.' : 'No emergency was inferred by the voice interface.'}</p>
            <details>
              <summary>Conversation transcript ({review.answers?.length || 0} answers)</summary>
              <div className="voice-review-transcript">{(review.answers || []).map((item, index) => <p key={`${item.key}-${index}`}><b>{item.question}</b><span>{item.answer || 'Not answered'}</span></p>)}</div>
            </details>
            <div className="workspace-form-actions">
              {review.patientId && <button className="button secondary" type="button" onClick={() => onTriage(review.patientId)}>Open triage for this patient</button>}
              <button className="button secondary" type="button" disabled={review.status === 'reviewed'} onClick={() => onReviewVoice(review.id)}>
                <Check size={15} /> {review.status === 'reviewed' ? 'Review confirmed' : 'Confirm nurse review'}
              </button>
              <button className="button danger" type="button" onClick={() => onEscalateVoice(review.id)}>Escalate to emergency review</button>
            </div>
          </article>
        ))}</div> : <EmptyState>No voice assessments are awaiting review in this session.</EmptyState>}
      </section>

      <div className="workspace-kpi-grid">
        {counts.map(([label, count, Icon, caption]) => (
          <article className="card workspace-kpi" key={label}>
            <div><span>{label}</span><i><Icon size={17} /></i></div>
            <strong>{count}</strong>
            <small>{caption}</small>
          </article>
        ))}
      </div>

      <section className="card workspace-card">
        <div className="workspace-section-heading">
          <span><Search size={18} /></span>
          <div><h2>Patient search & identification</h2><p>Search by demo patient ID, username, name, phone, or email. Select the existing record for a return visit.</p></div>
        </div>
        <label className="workspace-search">
          <Search size={17} />
          <input value={query} onChange={event => setQuery(event.target.value)} placeholder="Search patient ID, name, phone, or email" />
        </label>
        <div className="workspace-patient-results">
          {rows.map(patient => (
            <button type="button" className={`workspace-patient-result ${selectedId === patient.id ? 'selected' : ''}`}
              key={patient.id} onClick={() => choosePatient(patient)}>
              <span className="workspace-patient-avatar">{patient.name?.slice(0, 1) || <UserRound size={17} />}</span>
              <span className="workspace-patient-result-copy"><b>{patient.name}</b><small>{patient.id} · {patient.age ?? 'Age not provided'} years · {patient.phone || patient.contact || patient.email || 'Contact not provided'}</small></span>
              <span className="workspace-status">{patient.status || 'Status unavailable'}</span>
              <ArrowRight size={16} />
            </button>
          ))}
          {!rows.length && <EmptyState>No matching demonstration patient. Register a new patient profile if needed.</EmptyState>}
        </div>
      </section>

      {selected && (
        <>
          <section className="card workspace-card">
            <div className="workspace-section-heading">
              <span><UserRound size={18} /></span>
              <div><h2>{selected.name}</h2><p>{selected.id} · Existing patient record · {selected.age ?? 'Age not provided'} years · {selected.sex || 'Sex not recorded'}</p></div>
              <Tag>DEMO RECORD</Tag>
            </div>
            <div className="workspace-card-grid">
              <InfoBlock title="Contact" lines={[selected.email, selected.phone || selected.contact, selected.address]} />
              <InfoBlock title="Medical history" lines={[selected.conditions, selected.surgeries, selected.hospitalizations, selected.family_history]} />
              <InfoBlock title="Allergies & medications" lines={[`Allergies: ${selected.allergies || 'Not recorded'}`, `Medications: ${selected.medications || 'Not recorded'}`]} />
              <InfoBlock title="Previously selected documents" lines={(selected.documents || []).map(document => (
                `${document.name} · ${document.type || 'Type unavailable'} · ${document.status || 'Metadata only'} · ${formatSelectedDate(document.selectedAt)}`
              ))} />
            </div>
            <div className="workspace-history">
              <b>Previous visits</b>
              {(selected.visits || []).length
                ? (selected.visits || []).map((item, index) => <p key={item.id || index}>{item.created_at ? new Date(item.created_at).toLocaleString() : 'Session visit'} · {item.complaint || 'Complaint not recorded'} · {item.status || 'Status unavailable'}</p>)
                : <p>No previous visit is linked to this demonstration profile.</p>}
            </div>
          </section>

          <section className="card workspace-card">
            <div className="workspace-section-heading">
              <span><CalendarDays size={18} /></span>
              <div><h2>New visit assessment</h2><p>Each arrival is a new visit linked to this patient, not a duplicate patient registration.</p></div>
            </div>
            <form className="workspace-grid" onSubmit={saveVisit} noValidate>
              <Field label="Chief complaint" name="complaint" value={visit.complaint} onChange={updateVisit} error={visitErrors.complaint} required wide />
              <Field label="Main symptoms & associated symptoms" name="symptoms" value={visit.symptoms} onChange={updateVisit} wide textarea />
              <Field label="Symptom onset" name="onset" value={visit.onset} onChange={updateVisit} placeholder="When did symptoms begin?" />
              <Field label="Duration" name="duration" value={visit.duration} onChange={updateVisit} placeholder="As reported" />
              <label className="workspace-field"><span>Severity</span><select name="severity" value={visit.severity} onChange={updateVisit}><option value="">Not recorded</option><option>Mild</option><option>Moderate</option><option>Severe</option><option>Not reported</option></select></label>
              <Field label="Relevant medical history" name="relevant_history" value={visit.relevant_history} onChange={updateVisit} textarea />
              <Field label="Known allergies" name="allergies" value={visit.allergies} onChange={updateVisit} textarea />
              <Field label="Current medications" name="medications" value={visit.medications} onChange={updateVisit} textarea />
              <div className="workspace-vitals-callout"><HeartPulse size={16} /> Enter measured values only. Leave unavailable measurements blank; no normal values are inserted.</div>
              {[
                ['Systolic BP', 'bp_systolic', 'mmHg'], ['Diastolic BP', 'bp_diastolic', 'mmHg'],
                ['Heart rate', 'heart_rate', 'bpm'], ['Respiratory rate', 'respiratory_rate', '/min'],
                ['Temperature', 'temperature', '°C'], ['Oxygen saturation', 'oxygen_saturation', '%'],
              ].map(([label, name, unit]) => (
                <Field key={name} label={label} name={name} type="number" value={visit[name]} onChange={updateVisit} unit={unit} error={name === 'bp_systolic' ? visitErrors.bp_systolic : ''} />
              ))}
              <div className="workspace-form-actions wide">
                <span>Measurements are entered by staff. Unknown values stay blank.</span>
                <button className="button primary" type="submit"><Check size={15} /> Record demonstration visit</button>
              </div>
            </form>
            {notice && <div className="workspace-success" role="status"><Check size={16} />{notice}</div>}
            <div className="workspace-flow-actions">
              <div><Sparkles size={17} /><span><b>AI-assisted triage</b><small>AI assessment unavailable — backend integration pending.</small></span></div>
              <button className="button secondary" onClick={openTriage}><Sparkles size={15} /> Open triage assessment</button>
            </div>
          </section>

          <section className="card workspace-token-panel">
            <div><span className="workspace-token-icon"><Clock3 size={18} /></span><div><h2>Token workflow</h2><p>Only pre-labelled sample priorities can be used to preview a demonstration token. No live priority or persistent queue token is available.</p></div></div>
            <label className="workspace-check"><input type="checkbox" checked={reviewedSamplePriority} disabled={!Number(sampleLevel)} onChange={event => setReviewedSamplePriority(event.target.checked)} /><span>I reviewed this sample record’s demonstration priority{Number(sampleLevel) ? ` (Level ${sampleLevel})` : ''}.</span></label>
            <button className="button secondary" disabled={!canIssueSampleToken || Boolean(selected.token)} onClick={generateToken}>
              {selected.token ? `Demo token: ${selected.token}` : 'Generate demonstration token'}
            </button>
            {!Number(sampleLevel) && <small className="workspace-subtle">A token cannot be previewed without a genuine triage result or a labelled sample priority.</small>}
          </section>
        </>
      )}

      <section className="card workspace-card">
        <div className="workspace-section-heading"><span><Clock3 size={18} /></span><div><h2>Recent registrations</h2><p>Session-only records; not live hospital totals.</p></div></div>
        <div className="workspace-recent-list">{recent.map(patient => (
          <div key={patient.id}><span><b>{patient.name}</b><small>{patient.id}</small></span><span>{patient.created_at ? new Date(patient.created_at).toLocaleString() : patient.arrival || 'Sample record'}</span><span>{patient.status || 'Status unavailable'}</span></div>
        ))}</div>
      </section>
    </div>
  );
}

function PageIntro({ eyebrow, title, description, action }) {
  return <div className="page-intro"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>{action}</div>;
}

function DemoNotice() {
  return <div className="workspace-demo-notice"><ShieldCheck size={17} /><span>Demonstration workspace only. All displayed records and metrics are fictional or held temporarily in page memory. This is not a live hospital system.</span></div>;
}

function Field({ label, name, value, onChange, type = 'text', placeholder, error, required, textarea, wide, unit }) {
  return (
    <label className={`workspace-field ${wide ? 'wide' : ''}`}>
      <span>{label}{required && <i> *</i>}</span>
      <div className={unit ? 'workspace-input-unit' : ''}>
        {textarea
          ? <textarea name={name} value={value} onChange={onChange} rows="3" placeholder={placeholder || 'Enter if known'} aria-invalid={Boolean(error)} />
          : <input name={name} type={type} value={value} onChange={onChange} placeholder={placeholder || 'Enter if known'} aria-invalid={Boolean(error)} />}
        {unit && <small>{unit}</small>}
      </div>
      {error && <small className="workspace-field-error">{error}</small>}
    </label>
  );
}

function InfoBlock({ title, lines }) {
  const available = lines.filter(value => value && value !== 'Not recorded');
  return <div className="workspace-info-block"><b>{title}</b>{available.length ? available.map((line, index) => <span key={index}>{line}</span>) : <span>Not available</span>}</div>;
}

function EmptyState({ children }) {
  return <div className="workspace-empty"><UserRound size={18} /><span>{children}</span></div>;
}

function Tag({ children }) {
  return <span className="workspace-demo-tag">{children}</span>;
}

function formatSelectedDate(value) {
  if (!value) return 'Selection date unavailable';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'Selection date unavailable' : `Selected ${date.toLocaleDateString()}`;
}
