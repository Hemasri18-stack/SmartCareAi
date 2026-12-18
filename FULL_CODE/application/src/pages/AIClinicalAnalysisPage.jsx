import { useEffect, useMemo, useState } from 'react';
import { Activity, AlertTriangle, Clock3, FileText, HeartPulse, ShieldCheck, Sparkles, Users } from 'lucide-react';
import './workspaces.css';
import './AIClinicalAnalysisPage.css';

const levels = ['1', '2', '3', '4', '5'];
const text = value => value === null || value === undefined || value === '' ? 'Not recorded' : String(value);
const priorityOf = patient => patient.triage_level ?? patient.level ?? patient.latestVisit?.assessment?.triage_level ?? patient.triage_result?.triage_level;

function vitalRows(patient, visit) {
  const systolic = visit?.bp_systolic ?? patient.bp_systolic;
  const diastolic = visit?.bp_diastolic ?? patient.bp_diastolic;
  return [
    ['Blood pressure', systolic || diastolic ? `${systolic ?? '—'}/${diastolic ?? '—'} mmHg` : patient.bp],
    ['Heart rate', visit?.heart_rate ?? visit?.pulse_bpm ?? patient.heart_rate ?? patient.pulse_bpm ?? patient.pulse],
    ['Temperature', visit?.temperature ?? visit?.temp_c ?? patient.temperature ?? patient.temp_c ?? patient.temp],
    ['Oxygen saturation', visit?.oxygen_saturation ?? visit?.spo2_pct ?? patient.oxygen_saturation ?? patient.spo2_pct ?? patient.spo2],
    ['Respiratory rate', visit?.respiratory_rate ?? patient.respiratory_rate ?? patient.resp],
    ['Pain score', visit?.pain_score ?? patient.pain_score ?? patient.pain],
  ];
}

function assessmentFor(patient, assessments) {
  const visitId = patient.latestVisit?.id || patient.latestVisit?.visit_id;
  return patient.latestVisit?.assessment
    || patient.triage_result
    || assessments.find(item => (item.patientId === patient.id || item.visitId === visitId))?.assessment
    || null;
}

function queueRank(patient, activeQueue) {
  const index = activeQueue.findIndex(row => row.id === patient.id);
  return index < 0 ? 'Not available' : index + 1;
}

export default function AIClinicalAnalysisPage({ patients, clinicalAssessments = [], emergencyEvents = [], queueOrder = [], initialPatientId, demoMode = true }) {
  const [selectedId, setSelectedId] = useState(initialPatientId || patients[0]?.id || '');
  useEffect(() => {
    if (initialPatientId && patients.some(patient => patient.id === initialPatientId)) setSelectedId(initialPatientId);
  }, [initialPatientId, patients]);
  const selected = patients.find(patient => patient.id === selectedId);
  const visit = selected?.latestVisit || selected?.visits?.[selected.visits.length - 1] || null;
  const assessment = selected ? assessmentFor(selected, clinicalAssessments) : null;
  const level = assessment?.triage_level ?? assessment?.predicted_level ?? (selected ? priorityOf(selected) : null);
  const priorityCounts = useMemo(() => levels.map(priority => ({
    priority,
    count: patients.filter(patient => String(priorityOf(patient)) === priority).length,
  })), [patients]);
  const queuePatients = queueOrder.length ? queueOrder : patients.filter(patient => patient.token && patient.status !== 'Completed');
  const activeAlerts = emergencyEvents.filter(event => event.status !== 'resolved');
  const waiting = patients.filter(patient => patient.status === 'Waiting').length;
  const consulting = patients.filter(patient => patient.status === 'In consultation').length;
  const completed = patients.filter(patient => patient.status === 'Completed').length;
  const redFlags = assessment?.red_flags || [];
  const warnings = assessment?.warnings || [];
  const docs = selected?.documents || [];
  const department = assessment?.department || assessment?.recommended_department || visit?.department || selected?.department;
  const complaint = visit?.chief_complaint || visit?.complaint || selected?.complaint || selected?.chief_complaint;
  const rawToken = selected?.token || visit?.token;
  const tokenType = selected?.token_type === 'demonstration' || visit?.token_type === 'demonstration'
    ? 'Temporary demonstration token'
    : rawToken ? 'Token type not confirmed' : 'Pending / unavailable';
  const maxPriorityCount = Math.max(1, ...priorityCounts.map(item => item.count));

  return (
    <div className="workspace-page clinical-analysis-page">
      <PageIntro />
      <div className="workspace-demo-notice"><ShieldCheck size={17} /><span>{demoMode ? 'Demonstration/session records only. Analytics below are calculated from records currently available in this frontend; they are not live hospital metrics.' : 'Only data returned by the connected application services is shown. Missing values are not inferred.'}</span></div>

      <section className="card workspace-card">
        <div className="workspace-section-heading"><span><Users size={18} /></span><div><h2>Select patient or visit</h2><p>Choose an available record by patient ID, name, or queue token. Identifiers remain in this session, not in the page URL.</p></div></div>
        <label className="clinical-analysis-select"><span>Patient / visit</span><select value={selectedId} onChange={event => setSelectedId(event.target.value)}><option value="">Select a record</option>{patients.map(patient => <option key={patient.id} value={patient.id}>{patient.id} · {patient.name} {patient.token ? `· ${patient.token}` : ''}</option>)}</select></label>
      </section>

      <section className="clinical-analytics-grid" aria-label="Queue analytics">
        {[
          ['Active alerts', activeAlerts.length, AlertTriangle],
          ['Waiting', waiting, Clock3],
          ['Under consultation', consulting, Activity],
          ['Completed', completed, ShieldCheck],
        ].map(([label, count, Icon]) => <article className="card clinical-analytics-card" key={label}><Icon size={17} /><span>{label}</span><b>{count}</b><small>{demoMode ? 'Current demonstration records' : 'Current connected records'}</small></article>)}
      </section>

      <section className="card workspace-card clinical-priority-summary">
        <div className="workspace-section-heading"><span><Activity size={18} /></span><div><h2>Patients by available priority</h2><p>Fixture priorities are not clinical assessments. Only an actual response is identified as assessed.</p></div></div>
        <div className="clinical-priority-bars">{priorityCounts.map(item => <div key={item.priority}><span>Level {item.priority}</span><i><b style={{ width: `${(item.count / maxPriorityCount) * 100}%` }} /></i><strong>{item.count}</strong></div>)}</div>
      </section>

      {!selected ? <div className="card workspace-empty">Select a patient or visit to review available information.</div> : <>
        <div className="clinical-analysis-grid">
          <section className="card workspace-card">
            <div className="workspace-section-heading"><span><Users size={18} /></span><div><h2>Patient & visit information</h2><p>{selected.id} · {visit?.id || visit?.visit_id || 'Visit ID not available'}</p></div></div>
            <InfoRows rows={[
              ['Patient name', selected.name],
              ['Patient ID', selected.id],
              ['Visit ID', visit?.id || visit?.visit_id],
              ['Age', selected.age == null && visit?.age_years == null ? null : `${visit?.age_years ?? selected.age} years`],
              ['Chief complaint', complaint],
              ['Symptoms', visit?.symptoms],
              ['Onset / duration', [visit?.onset, visit?.duration].filter(Boolean).join(' · ')],
              ['Medical history', visit?.relevant_history || selected.conditions],
              ['Allergies', visit?.allergies || selected.allergies],
              ['Current medications', visit?.medications || selected.medications],
              ['Uploaded documents', docs.length ? `${docs.length} file metadata item(s); contents not available here` : 'None available'],
            ]} />
          </section>
          <section className="card workspace-card">
            <div className="workspace-section-heading"><span><HeartPulse size={18} /></span><div><h2>Available measurements</h2><p>Recorded values only; no normal values are assumed.</p></div></div>
            <InfoRows rows={vitalRows(selected, visit).map(([label, value]) => [label, value == null || value === '' ? 'Not recorded' : value])} />
            <p className="workspace-subtle">Measurement verification: {assessment?.data_quality?.measurement_verification_required ? 'Required by the assessment response' : assessment ? 'No verification status returned' : 'Not assessed'}.</p>
          </section>
        </div>

        <section className="card workspace-card clinical-triage-result">
          <div className="workspace-section-heading"><span><Sparkles size={18} /></span><div><h2>Available triage result</h2><p>Assessment, priority and recommendations are shown only when returned by the existing assessment workflow.</p></div></div>
          {assessment ? <>
            <div className={`clinical-priority-result ${String(level) === '1' || String(level) === '2' || assessment.safety_status === 'EMERGENCY' ? 'is-high-priority' : ''}`}>
              <span>Returned priority</span><strong>{level === 'ABSTAIN' ? 'ABSTAIN — nurse review' : level ? `Level ${level}` : 'No priority returned'}</strong>
              <small>{assessment.safety_status || 'Safety status not returned'} · {assessment.assessment_method || 'Assessment method not returned'}</small>
            </div>
            <InfoRows rows={[
              ['Department recommendation', department],
              ['Red flags returned', redFlags.length ? redFlags.join(', ') : 'None returned'],
              ['Safety-rule escalation', assessment.override_reasons?.length ? assessment.override_reasons.join('; ') : assessment.safety_status || 'Not returned'],
              ['Invalid / missing measurement warnings', [...(assessment.data_quality?.invalid_vitals || []).map(item => `${item.name}: ${item.reason}`), ...warnings].join('; ') || 'No warning returned'],
              ['Manual review', assessment.nurse_alert ? 'Required by assessment alert' : assessment.triage_level === 'ABSTAIN' ? 'Required' : 'Clinician confirmation required'],
              ['Assessment status', assessment.status || 'Response received; lifecycle status not returned'],
            ]} />
            <div className="clinical-evidence">
              <h3>Why this patient received this priority</h3>
              <p>This panel presents returned evidence only; it does not generate hidden model reasoning.</p>
              <ul>
                {complaint && <li><b>Reported symptoms:</b> {complaint}</li>}
                {vitalRows(selected, visit).filter(([, value]) => value !== null && value !== undefined && value !== '').map(([label, value]) => <li key={label}><b>Recorded {label.toLowerCase()}:</b> {value}</li>)}
                {redFlags.map(flag => <li key={flag}><b>Existing red-flag match:</b> {flag}</li>)}
                {(assessment.override_reasons || []).map(reason => <li key={reason}><b>Existing safety-rule trigger:</b> {reason}</li>)}
                {assessment.data_quality?.measurement_verification_required && <li><b>Measurement verification:</b> Required by the returned assessment.</li>}
                {!complaint && !redFlags.length && !(assessment.override_reasons || []).length && <li>No additional evidence details were returned.</li>}
              </ul>
            </div>
          </> : <div className="workspace-inline-warning"><AlertTriangle size={16} /><span>{selected.triage_level || selected.level ? `Level ${selected.triage_level ?? selected.level} is a sample/fixture priority, not an actual assessment result.` : 'No assessment result is available for this patient. The assessment backend is not connected; no clinical prediction was generated.'}</span></div>}
        </section>

        <section className="card workspace-card">
          <div className="workspace-section-heading"><span><Clock3 size={18} /></span><div><h2>Token & queue analysis</h2><p>Queue details are only shown when present in the current record set.</p></div></div>
          <InfoRows rows={[
            ['Patient ID', selected.id],
            ['Visit ID', visit?.id || visit?.visit_id],
            ['Queue token', rawToken],
            ['Token type', tokenType],
            ['Priority', assessment ? level : selected.triage_level ?? selected.level],
            ['Queue position', rawToken ? queueRank(selected, queuePatients) : 'Not available'],
            ['Department', department],
            ['Arrival time', visit?.created_at || selected.created_at || selected.arrival],
            ['Queue status', selected.status],
            ['Assigned doctor', selected.assigned_doctor],
          ]} />
          <div className="clinical-token-visual"><span>Priority queue position</span><b>{rawToken ? `#${queueRank(selected, queuePatients)}` : 'Pending / unavailable'}</b><small>{rawToken ? `${tokenType}. Queue order is a frontend view and may not reflect a live hospital queue.` : 'No token is generated by this page.'}</small></div>
        </section>
      </>}
    </div>
  );
}

function PageIntro() {
  return <div className="page-intro"><div><div className="eyebrow">CLINICAL DECISION SUPPORT</div><h1>AI Clinical Analysis</h1><p>Review actual available triage output, recorded patient information, and token status. Missing information stays explicit.</p></div></div>;
}

function InfoRows({ rows }) {
  return <dl className="workspace-info-rows">{rows.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{text(value)}</dd></div>)}</dl>;
}
