import { AlertTriangle, ArrowUpRight, Check, Clock3, ShieldAlert } from 'lucide-react';
import './EmergencyAlertCenter.css';

const urgencyOrder = { emergency: 0, urgent: 1, review: 2 };
const activeStatuses = new Set(['new', 'acknowledged_nurse', 'acknowledged_doctor', 'under_review', 'escalated']);

function ordered(events) {
  return [...events].sort((a, b) => (
    (urgencyOrder[a.urgency] ?? 3) - (urgencyOrder[b.urgency] ?? 3)
    || new Date(a.createdAt || 0).getTime() - new Date(b.createdAt || 0).getTime()
  ));
}

function timestamp(value) {
  if (!value) return 'Time unavailable';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'Time unavailable' : date.toLocaleString();
}

function eventStatus(event) {
  return String(event.status || 'new').replaceAll('_', ' ');
}

function AlertDetails({ event }) {
  const vitals = Object.entries(event.vitals || {}).filter(([, value]) => value !== null && value !== undefined && value !== '');
  return (
    <dl className="emergency-alert-facts">
      <div><dt>Patient</dt><dd>{event.patientName || 'Not linked'}{event.patientId ? ` · ${event.patientId}` : ''}</dd></div>
      <div><dt>Visit / token</dt><dd>{event.visitId || 'Visit unavailable'} · {event.queueToken || 'Token unavailable'}</dd></div>
      <div><dt>Priority / department</dt><dd>{event.priority || 'Not returned'} · {event.department || 'Not returned'}</dd></div>
      <div><dt>Chief complaint</dt><dd>{event.complaint || 'Not recorded'}</dd></div>
      <div><dt>Red flags</dt><dd>{event.redFlags?.length ? event.redFlags.join(', ') : 'None returned / not available'}</dd></div>
      <div><dt>Available measurements</dt><dd>{vitals.length ? vitals.map(([key, value]) => `${key}: ${value}`).join(' · ') : 'Not recorded'}</dd></div>
      <div><dt>Relevant medical history</dt><dd>{event.medicalHistory || 'Not recorded'}</dd></div>
      <div><dt>Uploaded documents</dt><dd>{event.documentsAvailable === true ? 'Metadata available' : event.documentsAvailable === false ? 'None recorded' : 'Availability not returned'}</dd></div>
      <div><dt>Arrival time</dt><dd>{timestamp(event.arrivalTime)}</dd></div>
      <div><dt>Alert source / time</dt><dd>{event.source || 'Source unavailable'} · {timestamp(event.createdAt)}</dd></div>
      {event.reason && <div className="emergency-alert-reason"><dt>Reason for review</dt><dd>{event.reason}</dd></div>}
    </dl>
  );
}

function AlertActions({ event, role, onUpdate, onOpenAssessment }) {
  const acknowledged = event.acknowledgedBy || [];
  return (
    <div className="emergency-alert-actions">
      {event.patientId && <button type="button" className="button secondary" onClick={() => onOpenAssessment?.(event.patientId, event.visitId)}>
        <ArrowUpRight size={15} /> Open patient assessment
      </button>}
      {event.status !== 'resolved' && !acknowledged.includes(role) && <button type="button" className="button secondary" onClick={() => onUpdate(event.id, { action: 'acknowledge', role })}>
        <Check size={15} /> Acknowledge
      </button>}
      {event.status !== 'resolved' && event.status !== 'under_review' && <button type="button" className="button secondary" onClick={() => onUpdate(event.id, { action: 'status', status: 'under_review' })}>
        <Clock3 size={15} /> Start clinical review
      </button>}
      {role === 'nurse' && event.status !== 'resolved' && event.urgency !== 'emergency' && <button type="button" className="button danger" onClick={() => onUpdate(event.id, { action: 'escalate' })}>
        <AlertTriangle size={15} /> Escalate as emergency
      </button>}
      {role !== 'patient' && event.status !== 'resolved' && <button type="button" className="button resolve" onClick={() => onUpdate(event.id, { action: 'status', status: 'resolved' })}>
        <Check size={15} /> Mark resolved
      </button>}
    </div>
  );
}

export function EmergencyAlertOverlay({ events, role, onUpdate, onOpenAssessment }) {
  const active = ordered(events.filter(event => activeStatuses.has(event.status || 'new')));
  if (role === 'patient' || !active.length) return null;
  return (
    <section className={`emergency-overlay ${active.some(event => event.urgency === 'emergency' || event.status === 'escalated') ? 'is-emergency' : 'is-urgent'}`}
      role="alert" aria-live="assertive" aria-label="Unresolved clinical alerts">
      <div className="emergency-overlay-heading">
        <ShieldAlert size={25} />
        <div><strong>{active.some(event => event.urgency === 'emergency' || event.status === 'escalated') ? 'EMERGENCY ALERT — IMMEDIATE CLINICAL REVIEW' : 'URGENT STAFF REVIEW REQUIRED'}</strong>
          <span>{active.length} unresolved alert{active.length === 1 ? '' : 's'} · in this demonstration session only; no cross-device delivery</span></div>
      </div>
      <div className="emergency-overlay-list">{active.map(event => (
        <article className="emergency-overlay-event" key={event.id}>
          <div className="emergency-overlay-summary">
            <b>{event.patientName || 'Patient not linked'}{event.patientId ? ` · ${event.patientId}` : ''}</b>
            <span>{event.priority || 'Priority not returned'} · {event.reason || event.complaint || 'Reason unavailable'}</span>
            <small>Status: {eventStatus(event)} · {timestamp(event.createdAt)}</small>
          </div>
          <AlertActions event={event} role={role} onUpdate={onUpdate} onOpenAssessment={onOpenAssessment} />
        </article>
      ))}</div>
    </section>
  );
}

export default function EmergencyAlertPanel({ events, role, onUpdate, onOpenAssessment }) {
  const active = ordered(events.filter(event => activeStatuses.has(event.status || 'new')));
  const history = ordered(events.filter(event => !activeStatuses.has(event.status || 'new')));
  return (
    <section className="card emergency-alert-panel" aria-label="Emergency alert center">
      <div className="emergency-panel-heading">
        <span><ShieldAlert size={19} /></span>
        <div><h2>Emergency & urgent alerts</h2><p>Unresolved alerts remain visible until explicitly resolved. Acknowledgement does not indicate clinical safety.</p></div>
        <b>{active.length} active</b>
      </div>
      <p className="emergency-demo-note">Demonstration events are held in this browser session only. Live event detection and cross-device delivery are not connected.</p>
      {active.length ? <div className="emergency-alert-list">{active.map(event => (
        <article className={`emergency-alert-card ${event.urgency === 'emergency' || event.status === 'escalated' ? 'is-emergency' : 'is-urgent'}`} key={event.id}>
          <div className="emergency-alert-card-heading">
            <AlertTriangle size={20} />
            <div><strong>{event.urgency === 'emergency' || event.status === 'escalated' ? 'EMERGENCY ALERT' : 'URGENT REVIEW'}</strong>
              <span>{eventStatus(event)}{event.acknowledgedBy?.length ? ` · acknowledged by ${event.acknowledgedBy.join(', ')}` : ''}</span></div>
          </div>
          <AlertDetails event={event} />
          <AlertActions event={event} role={role} onUpdate={onUpdate} onOpenAssessment={onOpenAssessment} />
        </article>
      ))}</div> : <p className="emergency-empty">No active alerts in this session. Live emergency detection is not connected.</p>}
      <details className="emergency-history">
        <summary>Alert history ({history.length})</summary>
        {history.length ? <div className="emergency-alert-list">{history.map(event => (
          <article className="emergency-history-item" key={event.id}>
            <b>{event.patientName || 'Patient not linked'} · {eventStatus(event)}</b>
            <span>{event.reason || event.complaint || 'Reason unavailable'} · {timestamp(event.createdAt)}</span>
          </article>
        ))}</div> : <p>No resolved alerts in this session.</p>}
      </details>
    </section>
  );
}
