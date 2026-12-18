import { useMemo, useState } from 'react';
import {
  AlertCircle, ArrowRight, CalendarDays, Check, ClipboardList, FileText,
  HeartPulse, Search, ShieldCheck, Stethoscope, UserRound,
} from 'lucide-react';
import EmergencyAlertPanel from '../components/EmergencyAlertCenter.jsx';

const emptyConsultation = { notes: '', observations: '', diagnosis: '', treatment: '', followUp: '' };
const searchText = patient => [
  patient.id, patient.token, patient.name, patient.email, patient.phone, patient.contact,
].map(value => String(value || '').toLowerCase()).join(' ');

export default function DoctorWorkspace({ patients, onUpdate, emergencyEvents = [], onAlertUpdate, onOpenAssessment }) {
  const [query, setQuery] = useState('');
  const [selectedId, setSelectedId] = useState('');
  const [consultation, setConsultation] = useState(emptyConsultation);
  const [notice, setNotice] = useState('');
  const results = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return patients.filter(patient => !needle || searchText(patient).includes(needle));
  }, [patients, query]);
  const selected = patients.find(patient => patient.id === selectedId);
  const activeQueue = patients.filter(patient => patient.token && patient.status !== 'Completed');

  const selectPatient = patient => {
    setSelectedId(patient.id);
    setConsultation({ ...emptyConsultation, ...(patient.consultation || {}) });
    setNotice('');
  };
  const updateConsultation = event => {
    setConsultation(current => ({ ...current, [event.target.name]: event.target.value }));
    setNotice('');
  };
  const saveConsultation = event => {
    event.preventDefault();
    if (!selected) return;
    onUpdate(selected.id, {
      consultation: { ...consultation, updatedAt: new Date().toISOString() },
      status: 'Completed',
    });
    setNotice('Consultation draft updated in React memory only. It has not been saved to a hospital record.');
  };

  const visit = selected?.latestVisit || selected?.visits?.[selected.visits.length - 1] || null;
  const assessment = visit?.assessment || selected?.triage_result || null;
  const reportedPriority = assessment?.triage_level ?? assessment?.predicted_level;
  const samplePriority = !assessment && Number(selected?.triage_level ?? selected?.level)
    ? selected?.triage_level ?? selected?.level
    : null;
  const bloodPressure = visit?.bp_systolic || selected?.bp_systolic
    ? `${visit?.bp_systolic ?? selected?.bp_systolic}/${visit?.bp_diastolic ?? selected?.bp_diastolic ?? '—'} mmHg`
    : selected?.bp || null;
  const vitals = [
    ['Blood pressure', bloodPressure, ''],
    ['Heart rate', visit?.heart_rate ?? selected?.heart_rate ?? selected?.pulse_bpm ?? selected?.pulse, 'bpm'],
    ['Respiratory rate', visit?.respiratory_rate ?? selected?.respiratory_rate ?? selected?.resp, '/min'],
    ['Temperature', visit?.temperature ?? selected?.temperature ?? selected?.temp_c ?? selected?.temp, '°C'],
    ['Oxygen saturation', visit?.oxygen_saturation ?? selected?.oxygen_saturation ?? selected?.spo2_pct ?? selected?.spo2, '%'],
  ];

  return (
    <div className="workspace-page">
      <PageIntro eyebrow="DOCTOR DASHBOARD · DEMONSTRATION" title="Consultation workspace"
        description="Find a patient by queue token or patient ID, then review the available visit information." />
      <DemoNotice />
      <EmergencyAlertPanel events={emergencyEvents} role="doctor" onUpdate={onAlertUpdate} onOpenAssessment={onOpenAssessment} />

      <section className="card workspace-card">
        <div className="workspace-section-heading">
          <span><Search size={18} /></span>
          <div><h2>Find patient or queue token</h2><p>Searches only the current synthetic and session-only records.</p></div>
        </div>
        <label className="workspace-search">
          <Search size={17} />
          <input value={query} onChange={event => setQuery(event.target.value)} placeholder="Enter token, patient ID, name, or contact" />
        </label>
        <div className="workspace-patient-results">
          {results.map(patient => (
            <button type="button" className={`workspace-patient-result ${selectedId === patient.id ? 'selected' : ''}`}
              key={patient.id} onClick={() => selectPatient(patient)}>
              <span className="workspace-patient-avatar"><UserRound size={17} /></span>
              <span className="workspace-patient-result-copy"><b>{patient.name}</b><small>{patient.token ? `${patient.token} · ` : ''}{patient.id} · {patient.age ?? 'Age not provided'} years</small></span>
              <span className="workspace-status">{patient.status || 'Status unavailable'}</span>
              <ArrowRight size={16} />
            </button>
          ))}
          {!results.length && <EmptyState>No record matches this token or patient identifier.</EmptyState>}
        </div>
      </section>

      {!selected && (
        <section className="card workspace-card">
          <div className="workspace-section-heading"><span><ClipboardList size={18} /></span><div><h2>Active demonstration queue</h2><p>Only session records with a demonstration token are listed. No live hospital queue is connected.</p></div></div>
          {activeQueue.length
            ? <div className="workspace-recent-list">{activeQueue.map(patient => (
              <button type="button" key={patient.id} onClick={() => selectPatient(patient)}>
                <span><b>{patient.token}</b><small>{patient.name} · {patient.id}</small></span>
                <span>Priority {patient.triage_level ?? patient.level ?? 'Unavailable'}</span>
                <span>{patient.department || 'Department not available'}</span>
                <span>{patient.status}</span>
              </button>
            ))}</div>
            : <EmptyState>No demonstration tokens have been issued.</EmptyState>}
        </section>
      )}

      {selected && (
        <>
          <div className="workspace-detail-grid">
            <section className="card workspace-card">
              <div className="workspace-section-heading"><span><UserRound size={18} /></span><div><h2>Patient profile</h2><p>{selected.id} · {selected.name}</p></div></div>
              <InfoRows rows={[
                ['Age', selected.age == null ? 'Not provided' : `${selected.age} years`],
                ['Contact', selected.phone || selected.contact || selected.email],
                ['Medical history', selected.conditions],
                ['Allergies', selected.allergies],
                ['Current medications', selected.medications],
              ]} />
            </section>
            <section className="card workspace-card">
              <div className="workspace-section-heading"><span><ClipboardList size={18} /></span><div><h2>Visit information</h2><p>{visit?.created_at ? new Date(visit.created_at).toLocaleString() : 'No visit timestamp available'}</p></div></div>
              <InfoRows rows={[
                ['Queue token', selected.token ? `${selected.token}${selected.token_type === 'demonstration' ? ' · demonstration only' : ''}` : 'No token available'],
                ['Chief complaint', visit?.complaint || selected.complaint || selected.chief_complaint],
                ['Symptoms', visit?.symptoms],
                ['Onset / duration', [visit?.onset, visit?.duration].filter(Boolean).join(' · ')],
                ['Nurse assessment', visit?.relevant_history || selected.relevant_history],
                ['Status', selected.status],
                ['Assigned doctor', selected.assigned_doctor || 'Not assigned'],
              ]} />
            </section>
            <section className="card workspace-card">
              <div className="workspace-section-heading"><span><HeartPulse size={18} /></span><div><h2>Recorded vital signs</h2><p>Values shown as recorded; verification is not implied.</p></div></div>
              <InfoRows rows={vitals.map(([label, value, unit]) => [label, value === null || value === undefined || value === '' ? 'Not recorded' : `${value}${unit ? ` ${unit}` : ''}`])} />
              <p className="workspace-subtle">Patient-entered profile measurements are self-reported. Visit measurements are shown as recorded; verification is not implied.</p>
            </section>
            <section className="card workspace-card">
              <div className="workspace-section-heading"><span><ShieldCheck size={18} /></span><div><h2>Triage review</h2><p>Clinical priority must come from an actual assessment response.</p></div></div>
              {assessment
                ? <InfoRows rows={[
                  ['Triage priority', reportedPriority ? `Level ${reportedPriority}` : 'No level returned'],
                  ['Department recommendation', assessment.department || assessment.recommended_department || 'Not returned'],
                  ['Red flags', assessment.red_flags?.length ? assessment.red_flags.join(', ') : 'None reported by assessment'],
                  ['Escalation', assessment.safety_status || (assessment.nurse_alert ? 'Nurse alert created' : 'Not returned')],
                ]} />
                : <div className="workspace-inline-warning"><AlertCircle size={16} /><span>{samplePriority ? `Sample priority: Level ${samplePriority}. This is fictional fixture data, not a clinical triage result.` : 'AI assessment unavailable — backend integration pending. No clinical prediction is shown.'}</span></div>}
            </section>
            <section className="card workspace-card">
              <div className="workspace-section-heading"><span><FileText size={18} /></span><div><h2>Patient documents</h2><p>Metadata only. No document contents are stored or uploaded here.</p></div></div>
              {(selected.documents || []).length
                ? <div className="workspace-document-list">{selected.documents.map(document => <div className="workspace-document" key={document.id}><FileText size={17} /><div><b>{document.name}</b><small>{document.type} · local selection only · {formatSelectedDate(document.selectedAt)}</small></div></div>)}</div>
                : <EmptyState>No patient documents are available.</EmptyState>}
            </section>
            <section className="card workspace-card">
              <div className="workspace-section-heading"><span><CalendarDaysIcon /></span><div><h2>Previous visits</h2><p>Available demonstration history.</p></div></div>
              {(selected.visits || []).length
                ? <div className="workspace-history">{selected.visits.map((item, index) => <p key={item.id || index}>{item.created_at ? new Date(item.created_at).toLocaleString() : 'Session visit'} · {item.complaint || 'Complaint not recorded'} · {item.status || 'Status unavailable'}</p>)}</div>
                : <EmptyState>No previous visit history is linked.</EmptyState>}
            </section>
          </div>

          <section className="card workspace-card">
            <div className="workspace-section-heading"><span><Stethoscope size={18} /></span><div><h2>Consultation</h2><p>Demonstration notes are temporary and are not saved to a hospital record.</p></div></div>
            <form className="workspace-grid" onSubmit={saveConsultation}>
              <TextField name="notes" label="Consultation notes" value={consultation.notes} onChange={updateConsultation} />
              <TextField name="observations" label="Clinical observations" value={consultation.observations} onChange={updateConsultation} />
              <TextField name="diagnosis" label="Diagnosis" value={consultation.diagnosis} onChange={updateConsultation} />
              <TextField name="treatment" label="Treatment / prescription notes" value={consultation.treatment} onChange={updateConsultation} />
              <TextField name="followUp" label="Follow-up instructions" value={consultation.followUp} onChange={updateConsultation} wide />
              <div className="workspace-form-actions wide">
                <span>Saving updates this page session only.</span>
                <button className="button primary" type="submit"><Check size={15} /> Save demonstration consultation</button>
              </div>
            </form>
            {notice && <div className="workspace-success" role="status"><Check size={16} />{notice}</div>}
          </section>
        </>
      )}
    </div>
  );
}

function PageIntro({ eyebrow, title, description }) {
  return <div className="page-intro"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div></div>;
}

function DemoNotice() {
  return <div className="workspace-demo-notice"><ShieldCheck size={17} /><span>Demonstration access only — this role is selected for navigation, not authentication. Do not enter real patient information.</span></div>;
}

function InfoRows({ rows }) {
  return <dl className="workspace-info-rows">{rows.map(([label, value]) => (
    <div key={label}><dt>{label}</dt><dd>{value || 'Not provided'}</dd></div>
  ))}</dl>;
}

function TextField({ name, label, value, onChange, wide = false }) {
  return <label className={`workspace-field ${wide ? 'wide' : ''}`}><span>{label}</span><textarea name={name} value={value} onChange={onChange} rows="3" /></label>;
}

function EmptyState({ children }) {
  return <div className="workspace-empty"><Search size={18} /><span>{children}</span></div>;
}

function CalendarDaysIcon() {
  return <CalendarDays size={18} />;
}

function formatSelectedDate(value) {
  if (!value) return 'Selection date unavailable';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'Selection date unavailable' : `Selected ${date.toLocaleDateString()}`;
}
