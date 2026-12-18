import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle, CalendarDays, Check, ChevronRight, FileText, HeartPulse,
  MessageCircle, Pencil, Plus, ShieldCheck, Trash2, Upload, UserRound,
} from 'lucide-react';
import { calculateAge, documentMetadata, isSupportedMedicalDocument } from '../utils/patientData.js';

const emptyProfile = {
  name: '', date_of_birth: '', sex: '', phone: '', email: '', address: '',
  emergency_name: '', emergency_phone: '', emergency_relationship: '',
  conditions: '', surgeries: '', allergies: '', medications: '',
  hospitalizations: '', family_history: '', other_medical: '',
  bp_systolic: '', bp_diastolic: '', heart_rate: '', respiratory_rate: '',
  temperature: '', oxygen_saturation: '', pain_score: '',
};
const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const vitalLimits = {
  bp_systolic: [20, 300],
  bp_diastolic: [10, 200],
  heart_rate: [20, 300],
  respiratory_rate: [1, 100],
  temperature: [25, 45],
  oxygen_saturation: [0, 100],
  pain_score: [0, 10],
};
const vitalFields = [
  ['Systolic blood pressure', 'bp_systolic', 'mmHg'],
  ['Diastolic blood pressure', 'bp_diastolic', 'mmHg'],
  ['Heart rate', 'heart_rate', 'bpm'],
  ['Respiratory rate', 'respiratory_rate', '/min'],
  ['Body temperature', 'temperature', '°C'],
  ['Oxygen saturation', 'oxygen_saturation', '%'],
  ['Pain score', 'pain_score', '/10'],
];

export default function PatientWorkspace({ user, profile, patients, onSaveProfile }) {
  const [form, setForm] = useState(() => ({ ...emptyProfile, ...(profile || {}), email: profile?.email || user.email || '' }));
  const [documents, setDocuments] = useState(profile?.documents || []);
  const [editing, setEditing] = useState(!profile);
  const [errors, setErrors] = useState({});
  const [uploadError, setUploadError] = useState('');
  const [notice, setNotice] = useState('');

  const age = useMemo(() => calculateAge(form.date_of_birth), [form.date_of_birth]);
  const linkedVisits = patients
    .filter(patient => (
      profile && (patient.id === profile.patientId
        || (patient.email && patient.email.toLowerCase() === profile.email?.toLowerCase()))
    ))
    .flatMap(patient => {
      const visits = patient.visits || [];
      if (!patient.token) return visits;
      const latestVisit = patient.latestVisit;
      if (latestVisit?.id && visits.some(visit => visit.id === latestVisit.id)) {
        return visits.map(visit => visit.id === latestVisit.id
          ? { ...visit, ...latestVisit, token: patient.token, status: patient.status }
          : visit);
      }
      return [...visits, {
        ...(latestVisit || {}),
        id: latestVisit?.id || patient.id,
        token: patient.token,
        status: patient.status,
        triage_level: patient.triage_level ?? patient.level,
        department: patient.department,
        created_at: latestVisit?.created_at || patient.created_at,
      }];
    });

  const update = event => {
    const { name, value } = event.target;
    setForm(current => ({ ...current, [name]: value }));
    setErrors(current => ({ ...current, [name]: '' }));
    setNotice('');
  };

  const addDocuments = event => {
    const selected = Array.from(event.target.files || []);
    const rejected = selected.filter(file => !isSupportedMedicalDocument(file));
    if (rejected.length) {
      setUploadError(`${rejected.map(file => file.name).join(', ')}: use PDF, JPG, JPEG, or PNG files.`);
    } else {
      setUploadError('');
    }
    const accepted = selected.filter(isSupportedMedicalDocument);
    if (accepted.length) setDocuments(current => [...current, ...accepted.map(documentMetadata)]);
    event.target.value = '';
  };

  const save = event => {
    event.preventDefault();
    const nextErrors = {};
    if (!form.name.trim()) nextErrors.name = 'Enter your full name.';
    if (!emailPattern.test(form.email.trim())) nextErrors.email = 'Enter a valid email address.';
    if (form.date_of_birth && calculateAge(form.date_of_birth) === null) {
      nextErrors.date_of_birth = 'Enter a valid date of birth that is not in the future.';
    }
    if (Boolean(form.bp_systolic) !== Boolean(form.bp_diastolic)) {
      nextErrors.bp_systolic = 'Enter both blood pressure values, or leave both blank.';
    }
    for (const [field, [minimum, maximum]] of Object.entries(vitalLimits)) {
      if (form[field] === '') continue;
      const value = Number(form[field]);
      if (!Number.isFinite(value) || value < minimum || value > maximum) {
        nextErrors[field] = 'Check this value; it is outside the entry range.';
      }
    }
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length) return;

    const savedProfile = {
      ...form,
      name: form.name.trim(),
      email: form.email.trim(),
      age,
      documents,
    };
    const result = onSaveProfile(savedProfile);
    setForm(current => ({ ...current, id: result.id }));
    setEditing(false);
    setNotice('Profile updated in this demonstration session only. Nothing was sent to a hospital record.');
  };

  const field = (label, name, options = {}) => (
    <label className={`workspace-field ${options.wide ? 'wide' : ''}`}>
      <span>{label}{options.required && <i> *</i>}</span>
      {options.textarea
        ? <textarea name={name} value={form[name] || ''} onChange={update} rows={options.rows || 3}
            placeholder={options.placeholder || 'Add details if known'} aria-invalid={Boolean(errors[name])} />
        : <input name={name} type={options.type || 'text'} value={form[name] || ''} onChange={update}
            placeholder={options.placeholder || ''} aria-invalid={Boolean(errors[name])} />}
      {errors[name] && <small className="workspace-field-error">{errors[name]}</small>}
    </label>
  );

  if (!editing && profile) {
    return (
      <div className="workspace-page">
        <PageIntro eyebrow="PATIENT PORTAL · DEMONSTRATION" title={`Welcome, ${profile.name}`}
          description="Review your profile, self-reported information, and any linked demonstration visits."
          action={<div className="workspace-header-actions"><Link className="button primary" to="/voice-assistant"><MessageCircle size={15} /> Start symptom assessment</Link><button className="button secondary" onClick={() => { setForm({ ...emptyProfile, ...profile }); setDocuments(profile.documents || []); setEditing(true); }}>
            <Pencil size={15} /> Edit profile
          </button></div>} />
        <DemoNotice>Demonstration only. Do not enter real medical information. Profile details and file metadata exist only in this page session.</DemoNotice>
        {notice && <div className="workspace-success" role="status"><Check size={16} />{notice}</div>}
        <section className="workspace-profile-hero card">
          <div className="workspace-profile-icon"><UserRound size={23} /></div>
          <div><small>SESSION-ONLY DEMONSTRATION IDENTIFIER</small><h2>{profile.id || 'Not assigned'}</h2><p>This is not a permanent hospital patient ID.</p></div>
          <span className="workspace-demo-tag">DEMO PROFILE</span>
        </section>
        <div className="workspace-card-grid">
          <section className="card workspace-card">
            <SectionHeading icon={UserRound} title="Personal information" />
            <InfoRows rows={[
              ['Full name', profile.name], ['Date of birth', profile.date_of_birth || 'Not provided'],
              ['Age', ageLabel(profile.age)], ['Sex', profile.sex || 'Not provided'],
              ['Email', profile.email], ['Phone', profile.phone || 'Not provided'],
              ['Address', profile.address || 'Not provided'],
              ['Emergency contact', [profile.emergency_name, profile.emergency_relationship, profile.emergency_phone].filter(Boolean).join(' · ') || 'Not provided'],
            ]} />
          </section>
          <section className="card workspace-card">
            <SectionHeading icon={HeartPulse} title="Medical history" />
            <InfoRows rows={[
              ['Conditions', profile.conditions], ['Previous surgeries', profile.surgeries],
              ['Known allergies', profile.allergies], ['Current medications', profile.medications],
              ['Previous hospitalisations', profile.hospitalizations], ['Family history', profile.family_history],
              ['Other information', profile.other_medical],
            ]} />
          </section>
          <section className="card workspace-card">
            <SectionHeading icon={HeartPulse} title="Self-reported measurements" />
            <p className="workspace-subtle">Patient-entered values are unverified and are not clinical observations.</p>
            <InfoRows rows={vitalFields.map(([label, key, unit]) => [label, profile[key] ? `${profile[key]} ${unit}` : 'Not provided'])} />
          </section>
          <section className="card workspace-card">
            <SectionHeading icon={FileText} title="Medical documents" />
            <DocumentList documents={profile.documents || []} />
          </section>
        </div>
        <section className="card workspace-card">
          <SectionHeading icon={CalendarDays} title="Visits and queue" />
          {linkedVisits.length
            ? <div className="workspace-visit-list">{linkedVisits.map((visit, index) => (
              <article className="workspace-visit" key={`${visit.id || 'visit'}-${index}`}>
                <div><b>{visit.token ? `Demonstration token ${visit.token}` : 'Visit record'}</b><small>{visit.created_at ? new Date(visit.created_at).toLocaleString() : 'Visit time unavailable'}</small></div>
                <span>{visit.department || 'Department unavailable'}</span>
                <span>{visit.triage_level ? `Priority ${visit.triage_level}` : 'Priority not available'}</span>
                <span className="workspace-status">{visit.status || 'Status unavailable'}</span>
              </article>
            ))}</div>
            : <EmptyState>No linked visit, queue token, or live queue status is available.</EmptyState>}
        </section>
      </div>
    );
  }

  return (
    <div className="workspace-page">
      <PageIntro eyebrow="PATIENT PORTAL · DEMONSTRATION" title={profile ? 'Update your patient profile' : 'Create your patient profile'}
        description="Provide information you know. Measurements are optional and remain self-reported until verified by clinical staff." />
      <DemoNotice>Frontend demonstration only. Do not enter real medical information. Profile data and selected document details are kept temporarily in React memory and are not uploaded or saved to a hospital record.</DemoNotice>
      <form className="workspace-form" onSubmit={save} noValidate>
        <section className="card workspace-card">
          <SectionHeading icon={UserRound} title="Personal information" subtitle="Basic details used to prepare a patient profile." />
          <div className="workspace-grid">
            {field('Full name', 'name', { required: true })}
            {field('Email address', 'email', { type: 'email', required: true })}
            {field('Date of birth', 'date_of_birth', { type: 'date' })}
            <label className="workspace-field"><span>Age</span><div className="workspace-readonly">{ageLabel(age)}{age !== null && <small>Calculated from date of birth</small>}</div></label>
            <label className="workspace-field"><span>Sex (optional)</span><select name="sex" value={form.sex} onChange={update}><option value="">Not provided</option><option>Female</option><option>Male</option><option>Other</option><option>Prefer not to say</option></select></label>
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
          <SectionHeading icon={HeartPulse} title="Medical information" subtitle="Share relevant history if available; leave unknown details blank." />
          <div className="workspace-grid">
            {field('Existing medical conditions', 'conditions', { textarea: true })}
            {field('Previous surgeries', 'surgeries', { textarea: true })}
            {field('Known allergies', 'allergies', { textarea: true })}
            {field('Current medications', 'medications', { textarea: true })}
            {field('Previous hospitalisations', 'hospitalizations', { textarea: true })}
            {field('Relevant family medical history', 'family_history', { textarea: true })}
            {field('Other relevant information', 'other_medical', { textarea: true, wide: true })}
          </div>
        </section>

        <section className="card workspace-card">
          <SectionHeading icon={HeartPulse} title="Known measurements" subtitle="All fields are optional. Never estimate an unavailable measurement." />
          <div className="workspace-self-reported"><AlertCircle size={16} /> Patient-entered measurements are self-reported and unverified.</div>
          <div className="workspace-grid workspace-vitals-grid">
            {vitalFields.map(([label, name, unit]) => (
              <label className="workspace-field" key={name}>
                <span>{label}</span>
                <div className="workspace-input-unit"><input name={name} type="number" step="any" value={form[name] || ''} onChange={update} placeholder="Leave blank if unknown" aria-invalid={Boolean(errors[name])} /><small>{unit}</small></div>
                {errors[name] && <small className="workspace-field-error">{errors[name]}</small>}
              </label>
            ))}
          </div>
        </section>

        <section className="card workspace-card">
          <SectionHeading icon={Upload} title="Medical documents" subtitle="Choose relevant files. Only file details are shown; contents are not uploaded." />
          <label className="workspace-upload">
            <Upload size={19} />
            <span><b>Select medical documents</b><small>PDF, JPG, JPEG, or PNG · local selection only</small></span>
            <input type="file" multiple accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png" onChange={addDocuments} />
          </label>
          {uploadError && <p className="workspace-field-error" role="alert">{uploadError}</p>}
          <DocumentList documents={documents} onRemove={id => setDocuments(current => current.filter(document => document.id !== id))} />
          {documents.length > 0 && <p className="workspace-subtle">Selected file names and metadata only. No file has been uploaded to MedQ.</p>}
        </section>
        {errors.bp_systolic && <div className="workspace-error" role="alert">{errors.bp_systolic}</div>}
        <div className="workspace-form-actions">
          <span>* Required fields</span>
          <button className="button primary" type="submit"><Check size={16} />{profile ? 'Save profile in this session' : 'Create demonstration profile'}</button>
        </div>
      </form>
    </div>
  );
}

function PageIntro({ eyebrow, title, description, action }) {
  return <div className="page-intro"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>{action}</div>;
}

function DemoNotice({ children }) {
  return <div className="workspace-demo-notice"><ShieldCheck size={17} /><span>{children}</span></div>;
}

function SectionHeading({ icon: Icon, title, subtitle }) {
  return <div className="workspace-section-heading"><span><Icon size={18} /></span><div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div></div>;
}

function InfoRows({ rows }) {
  return <dl className="workspace-info-rows">{rows.map(([label, value]) => (
    <div key={label}><dt>{label}</dt><dd>{value || 'Not provided'}</dd></div>
  ))}</dl>;
}

function DocumentList({ documents, onRemove }) {
  return documents.length
    ? <div className="workspace-document-list">{documents.map(document => (
      <article className="workspace-document" key={document.id}>
        <FileText size={17} />
        <div><b>{document.name}</b><small>{document.type} · {formatBytes(document.size)} · {document.status} · {formatSelectedDate(document.selectedAt)}</small></div>
        {onRemove && <button type="button" aria-label={`Remove ${document.name}`} onClick={() => onRemove(document.id)}><Trash2 size={16} /></button>}
      </article>
    ))}</div>
    : <EmptyState>No documents selected.</EmptyState>;
}

function EmptyState({ children }) {
  return <div className="workspace-empty"><FileText size={18} /><span>{children}</span></div>;
}

function ageLabel(age) {
  return age === null || age === undefined || age === '' ? 'Not provided' : `${age} years`;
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
