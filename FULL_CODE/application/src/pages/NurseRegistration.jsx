import { useState } from 'react';
import { AlertCircle, Check, FileText, HeartPulse, ShieldCheck, Upload, UserRound } from 'lucide-react';
import { calculateAge, documentMetadata, isSupportedMedicalDocument } from '../utils/patientData.js';

const initialForm = {
  name: '', date_of_birth: '', age: '', sex: '', email: '', phone: '', contact: '',
  address: '', emergency_name: '', emergency_phone: '', emergency_relationship: '',
  complaint: '', symptoms: '', onset: '', duration: '', severity: '',
  conditions: '', surgeries: '', allergies: '', medications: '',
  hospitalizations: '', family_history: '', other_medical: '',
  bp_systolic: '', bp_diastolic: '', pulse: '', temp: '', spo2: '', resp: '', pain: '',
};
const ranges = {
  pulse: [20, 250], temp: [25, 45], spo2: [0, 100], resp: [4, 80], pain: [0, 10],
  bp_systolic: [20, 300], bp_diastolic: [10, 200],
};
const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function NurseRegistration({ onSave, toast }) {
  const [form, setForm] = useState(initialForm);
  const [documents, setDocuments] = useState([]);
  const [errors, setErrors] = useState({});
  const [uploadError, setUploadError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [draftSaved, setDraftSaved] = useState(false);
  const age = form.date_of_birth ? calculateAge(form.date_of_birth) : (form.age === '' ? null : Number(form.age));

  const update = event => {
    const { name, value } = event.target;
    setForm(current => ({
      ...current,
      [name]: value,
      ...(name === 'date_of_birth' && value
        ? { age: calculateAge(value) ?? '' }
        : {}),
    }));
    setErrors(current => ({ ...current, [name]: '' }));
    setDraftSaved(false);
  };

  const addDocuments = event => {
    const selected = Array.from(event.target.files || []);
    const rejected = selected.filter(file => !isSupportedMedicalDocument(file));
    setUploadError(rejected.length
      ? `${rejected.map(file => file.name).join(', ')}: use PDF, JPG, JPEG, or PNG files.`
      : '');
    const accepted = selected.filter(isSupportedMedicalDocument);
    if (accepted.length) setDocuments(current => [...current, ...accepted.map(documentMetadata)]);
    event.target.value = '';
  };

  const validate = () => {
    const next = {};
    if (!form.name.trim()) next.name = 'Enter the patient’s full name.';
    if (form.date_of_birth && calculateAge(form.date_of_birth) === null) {
      next.date_of_birth = 'Enter a valid date of birth that is not in the future.';
    }
    if (!form.date_of_birth && form.age !== ''
      && (!Number.isFinite(Number(form.age)) || Number(form.age) < 0 || Number(form.age) > 120)) {
      next.age = 'Enter an age from 0 to 120, or clear the field.';
    }
    if (form.email && !emailPattern.test(form.email.trim())) next.email = 'Enter a valid email address.';
    if (!form.complaint.trim()) next.complaint = 'Enter the patient’s chief complaint.';
    if (Boolean(form.bp_systolic) !== Boolean(form.bp_diastolic)) {
      next.bp_systolic = 'Enter both blood pressure values, or leave both blank.';
    }
    Object.entries(ranges).forEach(([name, [minimum, maximum]]) => {
      if (form[name] === '') return;
      const value = Number(form[name]);
      if (!Number.isFinite(value) || value < minimum || value > maximum) {
        next[name] = 'Check this value; it is outside the entry range.';
      }
    });
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const submit = async event => {
    event.preventDefault();
    if (submitting || !validate()) return;
    setSubmitting(true);
    const patient = {
      ...form,
      name: form.name.trim(),
      email: form.email.trim() || null,
      phone: form.phone.trim() || null,
      contact: form.phone.trim() || form.contact.trim() || null,
      age: age ?? null,
      age_years: age ?? null,
      chief_complaint: form.complaint.trim(),
      complaint: form.complaint.trim(),
      symptoms: form.symptoms.trim() || null,
      bp: form.bp_systolic && form.bp_diastolic ? `${form.bp_systolic}/${form.bp_diastolic}` : null,
      pulse_bpm: numericOrNull(form.pulse),
      temp_c: numericOrNull(form.temp),
      spo2_pct: numericOrNull(form.spo2),
      respiratory_rate: numericOrNull(form.resp),
      pain_score: numericOrNull(form.pain),
      documents,
    };
    try {
      const saved = await onSave(patient);
      if (saved === false) return;
      setForm(initialForm);
      setDocuments([]);
      setErrors({});
      setDraftSaved(false);
    } catch (error) {
      setErrors(current => ({ ...current, form: error.message || 'The demonstration profile could not be added.' }));
    } finally {
      setSubmitting(false);
    }
  };

  const field = (label, name, options = {}) => (
    <label className={`workspace-field ${options.wide ? 'wide' : ''}`}>
      <span>{label}{options.required && <i> *</i>}</span>
      {options.textarea
        ? <textarea name={name} value={form[name]} onChange={update} rows={options.rows || 3}
            placeholder={options.placeholder || 'Enter if known'} aria-invalid={Boolean(errors[name])} />
        : <div className={options.unit ? 'workspace-input-unit' : ''}>
          <input name={name} type={options.type || 'text'} min={options.min} max={options.max} step={options.type === 'number' ? 'any' : undefined}
            value={form[name]} onChange={update} placeholder={options.placeholder || ''} aria-invalid={Boolean(errors[name])}
            disabled={name === 'age' && Boolean(form.date_of_birth)} />
          {options.unit && <small>{options.unit}</small>}
        </div>}
      {errors[name] && <small className="workspace-field-error">{errors[name]}</small>}
    </label>
  );

  return (
    <div className="workspace-page">
      <PageIntro eyebrow="NURSE INTAKE · DEMONSTRATION" title="Register a new patient"
        description="Create a temporary patient profile and first visit. Search for an existing patient before creating another record." />
      <div className="workspace-demo-notice"><ShieldCheck size={17} /><span>Demonstration only. Do not enter real patient information. This profile, visit, and file metadata stay in memory for this session and are not saved to a hospital record.</span></div>
      <form className="workspace-form" onSubmit={submit} noValidate>
        <section className="card workspace-card">
          <SectionHeading icon={UserRound} title="Personal information" subtitle="Age is calculated from date of birth when provided." />
          <div className="workspace-grid">
            {field('Full name', 'name', { required: true })}
            {field('Email address', 'email', { type: 'email' })}
            {field('Date of birth', 'date_of_birth', { type: 'date' })}
            {field('Age', 'age', { type: 'number', min: 0, max: 120, unit: 'years' })}
            <label className="workspace-field"><span>Sex (if recorded)</span><select name="sex" value={form.sex} onChange={update}><option value="">Not recorded</option><option>Female</option><option>Male</option><option>Other</option><option>Prefer not to say</option></select></label>
            {field('Phone number', 'phone', { type: 'tel' })}
            {field('Address', 'address', { textarea: true, wide: true, rows: 2 })}
          </div>
          <div className="workspace-section-divider"><h3>Emergency contact</h3></div>
          <div className="workspace-grid">
            {field('Contact name', 'emergency_name')}
            {field('Relationship', 'emergency_relationship')}
            {field('Contact phone', 'emergency_phone', { type: 'tel' })}
          </div>
        </section>

        <section className="card workspace-card">
          <SectionHeading icon={HeartPulse} title="Medical history" subtitle="Record what the patient reports or what is already in the available record." />
          <div className="workspace-grid">
            {field('Existing medical conditions', 'conditions', { textarea: true })}
            {field('Previous surgeries', 'surgeries', { textarea: true })}
            {field('Known allergies', 'allergies', { textarea: true })}
            {field('Current medications', 'medications', { textarea: true })}
            {field('Previous hospitalisations', 'hospitalizations', { textarea: true })}
            {field('Relevant family history', 'family_history', { textarea: true })}
            {field('Other relevant information', 'other_medical', { textarea: true, wide: true })}
          </div>
        </section>

        <section className="card workspace-card">
          <SectionHeading icon={FileText} title="First visit assessment" subtitle="Capture the patient’s current reason for attending; a returning patient should use the existing record." />
          <div className="workspace-grid">
            {field('Chief complaint', 'complaint', { required: true, wide: true })}
            {field('Main and associated symptoms', 'symptoms', { textarea: true, wide: true })}
            {field('Symptom onset', 'onset')}
            {field('Duration', 'duration')}
            <label className="workspace-field"><span>Severity</span><select name="severity" value={form.severity} onChange={update}><option value="">Not recorded</option><option>Mild</option><option>Moderate</option><option>Severe</option><option>Not reported</option></select></label>
          </div>
        </section>

        <section className="card workspace-card">
          <SectionHeading icon={HeartPulse} title="Vital signs" subtitle="Only enter measurements actually observed. Leave unavailable values blank." />
          <div className="workspace-vitals-callout"><AlertCircle size={16} /> No values are inferred or filled in automatically.</div>
          <div className="workspace-grid workspace-vitals-grid">
            {field('Systolic blood pressure', 'bp_systolic', { type: 'number', min: 20, max: 300, unit: 'mmHg' })}
            {field('Diastolic blood pressure', 'bp_diastolic', { type: 'number', min: 10, max: 200, unit: 'mmHg' })}
            {field('Heart rate', 'pulse', { type: 'number', min: 20, max: 250, unit: 'bpm' })}
            {field('Respiratory rate', 'resp', { type: 'number', min: 4, max: 80, unit: '/min' })}
            {field('Temperature', 'temp', { type: 'number', min: 25, max: 45, unit: '°C' })}
            {field('Oxygen saturation', 'spo2', { type: 'number', min: 0, max: 100, unit: '%' })}
            {field('Pain score', 'pain', { type: 'number', min: 0, max: 10, unit: '/10' })}
          </div>
        </section>

        <section className="card workspace-card">
          <SectionHeading icon={Upload} title="Medical documents" subtitle="Only supported file names and metadata are kept for the demo. No file contents are uploaded." />
          <label className="workspace-upload"><Upload size={19} /><span><b>Select reports or records</b><small>PDF, JPG, JPEG, or PNG · local selection only</small></span><input type="file" multiple accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png" onChange={addDocuments} /></label>
          {uploadError && <p className="workspace-field-error" role="alert">{uploadError}</p>}
          {documents.length > 0 && <div className="workspace-document-list">{documents.map(document => <div className="workspace-document" key={document.id}><FileText size={17} /><div><b>{document.name}</b><small>{document.type} · {formatBytes(document.size)} · {document.status} · {formatSelectedDate(document.selectedAt)}</small></div><button type="button" aria-label={`Remove ${document.name}`} onClick={() => setDocuments(current => current.filter(item => item.id !== document.id))}>Remove</button></div>)}</div>}
          {!documents.length && <p className="workspace-subtle">No documents selected.</p>}
        </section>

        {errors.form && <div className="workspace-error" role="alert">{errors.form}</div>}
        <div className="workspace-form-actions">
          <span>{draftSaved ? 'Draft is still on this page only.' : '* Required fields'}</span>
          <div className="workspace-header-actions">
            <button type="button" className="button secondary" onClick={() => { setDraftSaved(true); toast('Draft remains temporarily in this page only.'); }}>Keep draft on page</button>
            <button type="submit" className="button primary" disabled={submitting}>{submitting ? 'Adding profile…' : 'Create demonstration profile'} <Check size={15} /></button>
          </div>
        </div>
      </form>
    </div>
  );
}

function PageIntro({ eyebrow, title, description }) {
  return <div className="page-intro"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div></div>;
}

function SectionHeading({ icon: Icon, title, subtitle }) {
  return <div className="workspace-section-heading"><span><Icon size={18} /></span><div><h2>{title}</h2><p>{subtitle}</p></div></div>;
}

function numericOrNull(value) {
  return value === '' ? null : Number(value);
}

function formatBytes(bytes = 0) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatSelectedDate(value) {
  if (!value) return 'Selection date unavailable';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'Selection date unavailable' : `Selected ${date.toLocaleDateString()}`;
}
