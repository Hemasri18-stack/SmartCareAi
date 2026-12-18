import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, NavLink, Navigate, Route, Routes, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { Activity, ActivitySquare, AlertCircle, AlertTriangle, ArrowDownRight, ArrowRight, ArrowUpRight, Bell, CalendarDays, Check, ChevronDown, ChevronLeft, ChevronRight, CircleHelp, ClipboardList, Clock3, Download, FileBarChart2, FileHeart, HeartPulse, LayoutDashboard, ListFilter, Menu, MessageCircle, MoreHorizontal, Plus, Search, Settings, ShieldCheck, SlidersHorizontal, Sparkles, Stethoscope, UserRound, Users, X, } from 'lucide-react';
import { motion } from 'framer-motion';
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import './triage-results.css';
import { patients as seedPatients, acuity, arrivals, departments, stages } from './data/demo.js';
import { analyticsService, apiConfigured, apiUrlConfigured, evaluationService, healthService, nurseAlertService, patientService, queueService, safetyPolicyService, triageService } from './services/api.js';
import AuthScreen from './pages/AuthScreen.jsx';
import PatientWorkspace from './pages/PatientWorkspace.jsx';
import NurseWorkspace from './pages/NurseWorkspace.jsx';
import DoctorWorkspace from './pages/DoctorWorkspace.jsx';
import NurseRegistration from './pages/NurseRegistration.jsx';
import './pages/workspaces.css';
import ConversationalTriage from './components/ConversationalTriage.jsx';
import EmergencyAlertCenter, { EmergencyAlertOverlay } from './components/EmergencyAlertCenter.jsx';
import AIClinicalAnalysisPage from './pages/AIClinicalAnalysisPage.jsx';
import baselineScore from '../../evaluation/baseline_train_score.json';
import waitReport from '../../evaluation/wait_reduction_report.json';

const nav = [
 {label:'Overview',to:'/',icon:LayoutDashboard,group:'WORKSPACE'},
 {label:'Register patient',to:'/register',icon:Plus,group:'WORKSPACE'},
 {label:'Patient records',to:'/patients',icon:Users,group:'WORKSPACE'},
 {label:'Triage assessment',to:'/triage',icon:Sparkles,group:'WORKSPACE'},
 {label:'AI Clinical Analysis',to:'/clinical-analysis',icon:ActivitySquare,group:'WORKSPACE'},
 {label:'AI Voice Assistant',to:'/voice-assistant',icon:MessageCircle,group:'WORKSPACE'},
 {label:'Live queue',to:'/queue',icon:ClipboardList,group:'WORKSPACE'},
 {label:'Departments',to:'/departments',icon:Stethoscope,group:'OPERATIONS'},
 {label:'Analytics & reports',to:'/analytics',icon:FileBarChart2,group:'OPERATIONS'},
 {label:'Model insights',to:'/insights',icon:ActivitySquare,group:'INTELLIGENCE'},
 {label:'System monitoring',to:'/system',icon:Activity,group:'INTELLIGENCE'},
 {label:'Settings',to:'/settings',icon:Settings,group:'PREFERENCES'},
];
const headings = {'/':'Overview dashboard','/register':'Patient registration','/patients':'Patient records','/triage':'AI triage assessment','/clinical-analysis':'AI Clinical Analysis','/conversation':'AI Voice Assistant','/voice-assistant':'AI Voice Assistant','/queue':'Live patient queue','/departments':'Department overview','/analytics':'Analytics & reports','/insights':'Model insights','/system':'System monitoring','/settings':'Settings'};
function App(){
 const [collapsed,setCollapsed]=useState(false),[drawer,setDrawer]=useState(false),[clock,setClock]=useState(new Date()),[query,setQuery]=useState(''),[toast,setToast]=useState(''),[profileOpen,setProfileOpen]=useState(false);
 const [user,setUser]=useState(null);
 const [list,setList]=useState(seedPatients);
 const [patientProfiles,setPatientProfiles]=useState({});
 const [emergencyEvents,setEmergencyEvents]=useState([]);
 const [voiceReviews,setVoiceReviews]=useState([]);
 const [clinicalAssessments,setClinicalAssessments]=useState([]);
 const [analysisSelection,setAnalysisSelection]=useState({patientId:'',visitId:''});
 const [triageSelection,setTriageSelection]=useState('');
 const demoPatientSequence=useRef(seedPatients.length+1),demoVisitSequence=useRef(1),demoTokenSequence=useRef(1);
 const [health,setHealth]=useState(apiUrlConfigured?'checking':'demo'),[nurseAlerts,setNurseAlerts]=useState([]),[alertApiError,setAlertApiError]=useState(''),[queueRefreshKey,setQueueRefreshKey]=useState(0); const location=useLocation(); const navigate=useNavigate();
 const addEmergencyEvent=useCallback(alert=>{
  if(!alert)return;
  const level=alert.priority??alert.triage_level??alert.level;
  const redFlags=Array.isArray(alert.red_flags)?alert.red_flags:[];
  const urgency=alert.urgency
   || (alert.safety_status==='EMERGENCY'||Number(level)===1||Number(level)===2||redFlags.length?'emergency'
    :alert.safety_status==='URGENT'||level==='ABSTAIN'||Number(level)===3?'urgent':'review');
  const id=String(alert.id||alert.assessment_id||`local-alert-${Date.now()}-${Math.random().toString(36).slice(2,7)}`);
  const event={
   id,urgency,source:alert.source||alert.alert_source||'Existing assessment / demonstration event',
   category:alert.category||alert.alert_type||'clinical_review',
   patientId:alert.patientId||alert.patient_id||null,
   patientName:alert.patientName||alert.patient_name||null,
   visitId:alert.visitId||alert.visit_id||null,
   queueToken:alert.queueToken||alert.queue_token||alert.token||null,
   priority:level==null?'Not returned':level==='ABSTAIN'?'ABSTAIN — nurse review':`Level ${level}`,
   department:alert.department||alert.recommended_department||null,
   complaint:alert.complaint||alert.chief_complaint||null,
   redFlags, vitals:alert.vitals||alert.measurements||{},
   reason:alert.reason||alert.message||alert.safety_status||'Immediate clinical review requested.',
   createdAt:alert.createdAt||alert.created_at||new Date().toISOString(),
   arrivalTime:alert.arrivalTime||alert.arrival_time||null,
   status:alert.status||'new',
   acknowledgedBy:Array.isArray(alert.acknowledgedBy)?alert.acknowledgedBy:[],
   medicalHistory:alert.medicalHistory||alert.medical_history||null,
   documentsAvailable:alert.documentsAvailable??alert.documents_available??null,
  };
  setEmergencyEvents(current=>current.some(item=>item.id===id)?current:[event,...current]);
 },[]);
 const updateEmergencyEvent=useCallback((id,change)=>{
  setEmergencyEvents(current=>current.map(event=>{
   if(event.id!==id||event.status==='resolved')return event;
   if(change.action==='acknowledge'){
    const acknowledgedBy=[...new Set([...(event.acknowledgedBy||[]),change.role])];
    return {...event,acknowledgedBy,status:event.status==='escalated'?'escalated':`acknowledged_${change.role}`};
   }
   if(change.action==='escalate')return {...event,urgency:'emergency',category:'nurse_escalated_emergency',status:'escalated',reason:`Nurse escalated for immediate clinical review. ${event.reason||''}`.trim()};
   return {...event,status:change.status};
  }));
 },[]);
 useEffect(()=>{sessionStorage.removeItem('smartcare-demo-session')},[]);
 useEffect(()=>{const t=setInterval(()=>setClock(new Date()),30000);return()=>clearInterval(t)},[]);
 const refreshHealth=useCallback(async()=>{
  try{
   const status=await healthService.check();
   setHealth(status.healthy&&apiConfigured&&status.authenticationEnabled?'connected':status.healthy?'auth-required':'offline');
  }catch{setHealth(apiUrlConfigured?'offline':'demo')}
 },[]);
 useEffect(()=>{if(apiUrlConfigured)void refreshHealth()},[refreshHealth]);
 const refreshPatients=useCallback(async()=>{
  if(!apiConfigured)return;
  const response=await patientService.list();
  setList(response.data);
 },[]);
 useEffect(()=>{
  if(!apiConfigured||user?.authType!=='oidc')return;
  refreshPatients().catch(()=>setHealth('offline'));
 },[refreshPatients,user?.authType,user?.id]);
 useEffect(()=>{
  if(!apiConfigured||user?.authType!=='oidc'||user.role==='patient'){
   setNurseAlerts([]);
   setAlertApiError('');
   return;
  }
  let mounted=true;
  const refresh=()=>nurseAlertService.list().then(response=>{if(mounted){setNurseAlerts(response.data);setAlertApiError('')}}).catch(error=>{if(mounted)setAlertApiError(`Nurse-alert service unavailable: ${error.message}`)});
  refresh();
  const timer=setInterval(refresh,5000);
  return()=>{mounted=false;clearInterval(timer)};
 },[user?.authType,user?.id,user?.role]);
 useEffect(()=>{
  nurseAlerts.forEach(alert=>addEmergencyEvent(alert));
 },[nurseAlerts,addEmergencyEvent]);
 useEffect(()=>{setDrawer(false)},[location.pathname]);
 useEffect(()=>{if(user&&['/login','/create-account','/forgot-password','/auth/callback'].includes(location.pathname))navigate('/',{replace:true})},[user,location.pathname,navigate]);
 useEffect(()=>{if(!toast)return;const t=setTimeout(()=>setToast(''),3200);return()=>clearTimeout(t)},[toast]);
 const title=headings[location.pathname]||'MedQ';
 const filtered=useMemo(()=>list.filter(p=>`${p.id} ${p.name} ${p.complaint}`.toLowerCase().includes(query.toLowerCase())),[list,query]);
 const queueOrder=useMemo(()=>list.filter(patient=>patient.token&&patient.status!=='Completed').sort(compareQueuePriorityAndArrival),[list]);
 const openClinicalAnalysis=(patientId='',visitId='')=>{
  setAnalysisSelection({patientId:patientId||'',visitId:visitId||''});
  navigate('/clinical-analysis');
 };
 const recordClinicalAssessment=(assessment,context={})=>{
  if(!assessment)return;
  const form=context.form||{};
  const patient=list.find(item=>item.id===context.patientId||item.id===form.visit_id
   ||item.latestVisit?.id===form.visit_id||item.latestVisit?.visit_id===form.visit_id
   ||item.visits?.some(visit=>visit.id===form.visit_id||visit.visit_id===form.visit_id));
  const patientId=patient?.id||context.patientId||assessment.patient_id||null;
  const visitId=form.visit_id||context.visitId||assessment.visit_id||patient?.latestVisit?.id||null;
  const assessmentId=assessment.assessment_id||assessment.id||assessment.nurse_alert?.id||`${patientId||'unlinked'}-${Date.now()}`;
  const record={id:String(assessmentId),patientId,visitId,assessment,form,createdAt:new Date().toISOString()};
  setClinicalAssessments(current=>[record,...current.filter(item=>item.id!==record.id)]);
  if(patient){
   const vitalFields=['bp_systolic','bp_diastolic','pulse_bpm','temp_c','spo2_pct','respiratory_rate','pain_score'];
   const visitUpdates=Object.fromEntries(vitalFields.filter(key=>form[key]!==undefined&&form[key]!==null&&form[key]!=='').map(key=>[key,form[key]]));
   const latestVisit={...(patient.latestVisit||{}),...visitUpdates,assessment,complaint:form.chief_complaint||patient.latestVisit?.complaint||patient.complaint||null,created_at:patient.latestVisit?.created_at||new Date().toISOString()};
   setList(current=>current.map(item=>item.id===patient.id?{
    ...item,triage_result:assessment,triage_level:assessment.triage_level??assessment.predicted_level??item.triage_level,
    level:assessment.triage_level??assessment.predicted_level??item.level,
    department:assessment.department||assessment.recommended_department||item.department,
    latestVisit,visits:item.visits?.length?item.visits.map(visit=>visit.id===visitId||visit.visit_id===visitId?{...visit,...latestVisit}:visit):[latestVisit],
   }:item));
  }
  const level=assessment.triage_level??assessment.predicted_level;
  const flags=assessment.red_flags||[];
  const severity=assessment.safety_status==='EMERGENCY'||assessment.nurse_alert?.urgency==='emergency'||Number(level)===1||Number(level)===2||flags.length?'emergency'
   :assessment.safety_status==='URGENT'||assessment.nurse_alert?.urgency==='urgent'||level==='ABSTAIN'||Number(level)===3?'urgent':null;
  if(severity){
   const values=form;
   addEmergencyEvent({
    id:assessment.nurse_alert?.id||assessment.assessment_id||assessment.id||`assessment-${Date.now()}`,
    urgency:severity,source:assessment.override_reasons?.length?'Existing safety-rule trigger':assessment.nurse_alert?.source||'Existing triage assessment',
    category:assessment.safety_status==='EMERGENCY'?'safety_rule_or_high_risk':assessment.nurse_alert?.urgency==='emergency'?'nurse_escalated':'assessment_review',
    patientId,patientName:patient?.name,visitId,queueToken:patient?.token||patient?.latestVisit?.token,
    priority:level==null?'Not returned':level==='ABSTAIN'?'ABSTAIN — nurse review':`Level ${level}`,
    department:assessment.department||assessment.recommended_department,
    complaint:form.chief_complaint||patient?.latestVisit?.complaint||patient?.complaint,
    red_flags:flags,
    vitals:{'Blood pressure':values.bp_systolic&&values.bp_diastolic?`${values.bp_systolic}/${values.bp_diastolic} mmHg`:null,'Heart rate':values.pulse_bpm,'Temperature':values.temp_c,'Oxygen saturation':values.spo2_pct,'Respiratory rate':values.respiratory_rate},
    reason:assessment.override_reasons?.join('; ')||assessment.nurse_alert?.reason||assessment.safety_status|| (level==='ABSTAIN'?'Assessment could not safely determine a priority; nurse review required.':`Returned triage priority ${level} requires clinical review.`),
    createdAt:new Date().toISOString(),arrivalTime:patient?.created_at,
    medicalHistory:patient?.conditions,documentsAvailable:Boolean(patient?.documents?.length),
   });
  }
 };
 const saveVoiceReview=review=>setVoiceReviews(current=>[review,...current.filter(item=>item.id!==review.id)]);
 const confirmVoiceReview=id=>setVoiceReviews(current=>current.map(item=>item.id===id?{...item,status:'reviewed',reviewedAt:new Date().toISOString()}:item));
 const escalateVoiceReview=id=>{
  const review=voiceReviews.find(item=>item.id===id);
  if(!review)return;
  addEmergencyEvent({
   id:`nurse-escalation-${review.id}`,urgency:'emergency',category:'nurse_escalated_emergency',
   source:'Nurse-escalated voice assessment · demonstration',patientId:review.patientId,patientName:review.patientName,
   visitId:review.visitId,complaint:review.originalComplaint,priority:'Requires immediate human assessment',
   reason:'Nurse escalated the patient-reported voice assessment for immediate clinical review.',
   createdAt:new Date().toISOString(),
  });
  setVoiceReviews(current=>current.map(item=>item.id===id?{...item,status:'escalated'}:item));
 };
 const addPatient=async(p)=>{
  const email=p.email?.trim().toLowerCase();
  const phone=(p.phone||p.contact||'').replace(/\D/g,'');
  const duplicate=list.find(patient=>(
   (email&&patient.email?.trim().toLowerCase()===email)
   || (phone&&String(patient.phone||patient.contact||'').replace(/\D/g,'')===phone)
  ));
  if(duplicate){
   setToast(`Possible existing patient found: ${duplicate.id}. Select that record instead of creating a duplicate.`);
   return false;
  }
  const id=`DEMO-P-${String(demoPatientSequence.current++).padStart(6,'0')}`;
  const createdAt=new Date().toISOString();
  const visit={
   ...p,id:`DEMO-V-${String(demoVisitSequence.current++).padStart(6,'0')}`,
   created_at:createdAt,status:'Nurse review',department:'Pending triage',
  };
  const record={
   ...p,id,status:'Nurse review',wait:0,triage_level:null,level:null,
   department:'Pending triage',created_at:createdAt,
   documents:p.documents||[],visits:[visit],latestVisit:visit,
  };
  setList(items=>[record,...items]);
  setToast('Demonstration profile added to this session only. No hospital record was created.');
  return true;
 };
 const continueDemo=profile=>{setUser(profile);navigate('/',{replace:true})};
 const savePatientProfile=profile=>{
  const email=profile.email.trim().toLowerCase();
  const existing=list.find(patient=>patient.email?.trim().toLowerCase()===email);
  const currentProfile=patientProfiles[email];
  const id=currentProfile?.id||existing?.id||`DEMO-P-${String(demoPatientSequence.current++).padStart(6,'0')}`;
  const saved={...profile,id,patientId:existing?.id||id};
  setPatientProfiles(current=>({...current,[email]:saved}));
  setList(items=>existing
   ?items.map(patient=>patient.id===existing.id?{...patient,...saved,visits:patient.visits||[]}:patient)
   :[{...saved,status:'Profile saved',visits:[],documents:saved.documents||[]},...items]);
  return saved;
 };
 const startDemoVisit=(patientId,details)=>{
  const visit={...details,id:`DEMO-V-${String(demoVisitSequence.current++).padStart(6,'0')}`,created_at:new Date().toISOString(),status:'Nurse review',department:'Pending triage'};
   setList(items=>items.map(patient=>patient.id===patientId
    ?{...patient,visits:[...(patient.visits||[]),visit],latestVisit:visit,status:'Nurse review',department:'Pending triage'}
   :patient));
  setToast('Demonstration visit recorded in this session. No triage result or queue token was created.');
  return visit;
 };
 const createDemoToken=patientId=>{
  const token=`DEMO-Q-${String(demoTokenSequence.current++).padStart(4,'0')}`;
  setList(items=>items.map(patient=>patient.id===patientId
   ?{...patient,token,token_type:'demonstration',status:'Waiting',latestVisit:{...(patient.latestVisit||{}),token,status:'Waiting'}}
   :patient));
  setQueueRefreshKey(value=>value+1);
  setToast(`${token} is a temporary demonstration token only; no real queue entry was created.`);
 };
 const signOut=()=>{setUser(null);navigate('/login',{replace:true})};
 if(!user)return <Routes>
  <Route path="/login" element={<AuthScreen onDemoLogin={continueDemo}/>}/>
  <Route path="/" element={<Navigate to="/login" replace/>}/>
  <Route path="*" element={<Navigate to="/login" replace/>}/>
 </Routes>;
 const role=user.role||'doctor';
 const roleNav=role==='patient'?nav.filter(n=>['/','/patients','/voice-assistant','/settings'].includes(n.to))
  :role==='nurse'?nav.filter(n=>['/','/register','/patients','/triage','/clinical-analysis','/voice-assistant','/queue'].includes(n.to))
   :role==='doctor'?nav.filter(n=>['/','/patients','/clinical-analysis','/voice-assistant','/queue'].includes(n.to)):[];
 const canStaff=role!=='patient';
 return <div className="app-shell">
   {drawer&&<button className="drawer-scrim" aria-label="Close navigation" onClick={()=>setDrawer(false)} />}
   <aside className={`sidebar ${collapsed?'is-collapsed':''} ${drawer?'is-open':''}`}>
    <Link to="/" className="brand"><span className="brand-mark"><HeartPulse size={21}/></span>{!collapsed&&<span className="brand-copy"><b>MedQ</b><small>CLINICAL OPERATIONS</small></span>}</Link>
    <button className="collapse-toggle" onClick={()=>setCollapsed(!collapsed)} title={collapsed?'Expand sidebar':'Collapse sidebar'}>{collapsed?<ChevronRight size={15}/>:<ChevronLeft size={15}/>}</button>
    <div className="nav-list">{roleNav.map((item,i)=><div key={item.to}>{(i===0||roleNav[i-1].group!==item.group)&&!collapsed&&<div className="nav-group">{item.group}</div>}<NavLink end={item.to==='/'} to={item.to} title={collapsed?item.label:''} className={({isActive})=>`nav-item ${isActive?'active':''}`}><item.icon size={18}/>{!collapsed&&<><span>{role==='patient'&&item.to==='/patients'?'My profile':item.label}</span>{item.badge&&role!=='patient'&&<em>{item.badge}</em>}</>}</NavLink></div>)}</div>
    {!collapsed&&<div className="sidebar-bottom"><div className="support-card"><span className="support-icon"><CircleHelp size={17}/></span><b>Need a hand?</b><p>Visit the workspace guide for a quick walkthrough.</p><button onClick={()=>setToast('Use the sidebar to explore each workspace.')}>Open guide <ArrowRight size={13}/></button></div><div className="sidebar-foot"><span className="avatar avatar-small">{(user.name||'M').slice(0,1).toUpperCase()}</span><div><b>{user.name||'MedQ user'}</b><small>Demonstration access</small></div><MoreHorizontal size={17}/></div></div>}
   </aside>
   <main className="main-area">
    <header className="topbar"><div className="top-left"><button className="mobile-menu icon-button" onClick={()=>setDrawer(true)} aria-label="Open navigation"><Menu size={19}/></button><div><div className="breadcrumb">Workspace <span>/</span> <b>{title}</b></div><div className="page-title">{role==='patient'&&location.pathname==='/'?'My care overview':title}</div></div></div><div className="top-actions">{canStaff&&<label className="global-search"><Search size={16}/><input aria-label="Search patients" placeholder="Search patients..." value={query} onChange={e=>setQuery(e.target.value)}/><kbd>⌘ K</kbd></label>}<div className={`status-pill ${health==='connected'?'online':['offline','auth-required'].includes(health)?'offline':''}`}><i/>{health==='connected'?'API connected':health==='checking'?'Checking API':health==='auth-required'?'OIDC setup required':health==='offline'?'API unavailable':'Demo mode'}</div><span className="top-divider"/><span className="clock"><CalendarDays size={15}/>{clock.toLocaleDateString('en-IN',{day:'2-digit',month:'short'})} <b>{clock.toLocaleTimeString('en-IN',{hour:'2-digit',minute:'2-digit'})}</b></span><button className="icon-button notification" title="Notifications" onClick={()=>setToast('You’re all caught up.')} aria-label="Notifications"><Bell size={18}/><i/></button><div className="profile-menu-wrap"><button className="profile-trigger" onClick={()=>setProfileOpen(!profileOpen)} aria-expanded={profileOpen} aria-label="Account menu"><span className="avatar">{(user.name||'M').slice(0,1).toUpperCase()}</span><ChevronDown size={14}/></button>{profileOpen&&<div className="profile-dropdown"><b>{user.name}</b><small>{user.email}</small><span className="profile-role">{role} · demonstration mode</span><button className="signout" onClick={signOut}>Exit demonstration</button></div>}</div></div></header>
    <div className="workspace-top-notice"><ShieldCheck size={15}/><span>DEMONSTRATION VIEW · Role selection is navigation only, not authentication. Patient and visit changes remain in memory for this session.</span></div>
    {canStaff&&<EmergencyAlertOverlay events={emergencyEvents} role={role} onUpdate={updateEmergencyEvent} onOpenAssessment={openClinicalAnalysis}/>}
    {canStaff&&location.pathname==='/queue'&&(nurseAlerts.length>0||alertApiError)&&<NurseAlertBanner alerts={nurseAlerts} patients={list} error={alertApiError} onLinkPatient={async(id,patientId)=>{try{const response=await nurseAlertService.linkPatient(id,patientId);setNurseAlerts(items=>items.map(item=>item.id===id?response.data:item));setEmergencyEvents(items=>items.map(item=>item.id===id?{...item,patientId,patientName:list.find(patient=>patient.id===patientId)?.name}:item));setToast('Alert linked to the existing patient record.');return true}catch(error){setToast(`Could not link alert: ${error.message}`);return false}}} onAcknowledge={async id=>{try{await nurseAlertService.acknowledge(id);updateEmergencyEvent(id,{action:'acknowledge',role:'nurse'});setNurseAlerts(items=>items.filter(item=>item.id!==id));setQueueRefreshKey(value=>value+1);setToast('Nurse alert acknowledged; it remains unresolved until clinical review.')}catch(error){setToast(`Could not acknowledge alert: ${error.message}`)}}}/>}
    <div className="page-wrap"><Routes>
     <Route path="/" element={role==='patient'?<PatientWorkspace user={user} profile={patientProfiles[user.email?.toLowerCase()]} patients={list} onSaveProfile={savePatientProfile}/>:role==='nurse'?<NurseWorkspace patients={list} onRegister={()=>navigate('/register')} onTriage={id=>{setTriageSelection(id);navigate('/triage')}} onStartVisit={startDemoVisit} onDemoToken={createDemoToken} onQueue={()=>navigate('/queue')} emergencyEvents={emergencyEvents} onAlertUpdate={updateEmergencyEvent} onOpenAssessment={openClinicalAnalysis} voiceReviews={voiceReviews} onReviewVoice={confirmVoiceReview} onEscalateVoice={escalateVoiceReview}/>:<DoctorWorkspace patients={list} onUpdate={(id,updates)=>setList(items=>items.map(item=>item.id===id?{...item,...updates}:item))} emergencyEvents={emergencyEvents} onAlertUpdate={updateEmergencyEvent} onOpenAssessment={openClinicalAnalysis}/>}/>
     <Route path="/register" element={canStaff?<NurseRegistration onSave={addPatient} toast={setToast}/>:<Navigate to="/" replace/>}/>
     <Route path="/patients" element={role==='patient'?<PatientWorkspace user={user} profile={patientProfiles[user.email?.toLowerCase()]} patients={list} onSaveProfile={savePatientProfile}/>:<PatientRecords patients={filtered} toast={setToast}/>}/>
     <Route path="/queue" element={canStaff?<Queue patients={filtered} toast={setToast} refreshKey={queueRefreshKey}/>:<Navigate to="/" replace/>}/>
     <Route path="/triage" element={canStaff?<Triage patients={list} toast={setToast} initialPatientId={triageSelection} onQueueRefresh={()=>setQueueRefreshKey(value=>value+1)} onPatientRefresh={()=>refreshPatients().catch(error=>setToast(`Patient records could not be refreshed: ${error.message}`))} onAlertCreated={alert=>{setNurseAlerts(items=>[alert,...items.filter(item=>item.id!==alert.id)]);addEmergencyEvent(alert)}} onAssessmentReceived={recordClinicalAssessment}/>:<Navigate to="/" replace/>}/>
     <Route path="/clinical-analysis" element={canStaff?<AIClinicalAnalysisPage patients={list} clinicalAssessments={clinicalAssessments} emergencyEvents={emergencyEvents} queueOrder={queueOrder} initialPatientId={analysisSelection.patientId} demoMode={!apiConfigured}/>:<Navigate to="/" replace/>}/>
     <Route path="/voice-assistant" element={<ConversationalTriage patients={list} user={user} onQueueRefresh={()=>setQueueRefreshKey(value=>value+1)} onAlertCreated={addEmergencyEvent} onConversationComplete={saveVoiceReview} onAssessmentReceived={recordClinicalAssessment}/>}/>
     <Route path="/conversation" element={<Navigate to="/voice-assistant" replace/>}/>
     <Route path="/departments" element={canStaff?<Departments/>:<Navigate to="/" replace/>}/>
     <Route path="/analytics" element={canStaff&&role!=='nurse'?<Analytics toast={setToast}/>:<Navigate to="/" replace/>}/>
     <Route path="/insights" element={role==='admin'?<Insights/>:<Navigate to="/" replace/>}/>
     <Route path="/system" element={canStaff?<System health={health} onRefresh={refreshHealth}/>:<Navigate to="/" replace/>}/>
     <Route path="/settings" element={<SettingsPage toast={setToast}/>}/>
     <Route path="*" element={<Navigate to="/" replace/>}/>
    </Routes></div>
   </main>
   {toast&&<motion.div initial={{opacity:0,y:12}} animate={{opacity:1,y:0}} className="toast"><Check size={16}/>{toast}</motion.div>}
 </div>
}

function PageIntro({eyebrow,title,description,action}){return <div className="page-intro"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>{action}</div>}
function Button({children,variant='primary',...props}){return <button className={`button ${variant}`} {...props}>{children}</button>}
function Tag({children,tone='neutral'}){return <span className={`tag ${tone}`}>{children}</span>}
function isAbstained(patient){return patient.requires_nurse_assessment===true||patient.triage_level==='ABSTAIN'||patient.level==='ABSTAIN'}
function needsNurseReview(patient){return patient.status==='Nurse review'||isAbstained(patient)}
function hasQueuePresence(patient){return Boolean(patient.arrival||patient.arrived_at||patient.latestVisit||(patient.visits||[]).length||patient.token||patient.status==='Escalated')}
function queuePriority(patient){if(String(patient.status).toLowerCase()==='escalated')return 0;if(String(patient.triage_level??patient.level)==='1')return 1;if(String(patient.triage_level??patient.level)==='2')return 2;if(needsNurseReview(patient))return 3;if(String(patient.triage_level??patient.level)==='3')return 4;if(String(patient.triage_level??patient.level)==='4')return 5;if(String(patient.triage_level??patient.level)==='5')return 6;return 7}
function queueArrivalTime(patient){
 for(const value of [patient.arrived_at,patient.created_at,patient.arrival_timestamp]){
  const timestamp=Date.parse(value||'');
  if(Number.isFinite(timestamp))return timestamp;
 }
 const clock=String(patient.arrival||'').match(/^(\d{1,2}):(\d{2})$/);
 if(clock){
  const now=new Date();
  return new Date(now.getFullYear(),now.getMonth(),now.getDate(),Number(clock[1]),Number(clock[2])).getTime();
 }
 const wait=Number(patient.wait_minutes??patient.wait);
 return Number.isFinite(wait)?-wait:Number.MAX_SAFE_INTEGER;
}
function compareQueuePriorityAndArrival(a,b){
 return queuePriority(a)-queuePriority(b)||queueArrivalTime(a)-queueArrivalTime(b);
}
function formatArrival(value){
 if(!value)return '';
 const date=new Date(value);
 return Number.isNaN(date.getTime())?'':date.toLocaleTimeString('en-IN',{hour:'2-digit',minute:'2-digit'});
}
function PatientPriority({patient}){const level=patient.triage_level??patient.level;return isAbstained(patient)?<Tag tone="orange">Nurse review · ABSTAIN</Tag>:Number(level)?<Tag tone={`level-${level}`}>Level {level}</Tag>:<Tag tone="neutral">Unassessed</Tag>}
function patientStatusTone(status){return status==='Nurse review'||status==='Clinical review'?'orange':status==='In consultation'?'blue':'green'}
function NurseAlertBanner({alerts,error,patients=[],onLinkPatient,onAcknowledge}){
 const [selectedPatients,setSelectedPatients]=useState({});
 const emergency=alerts.filter(alert=>alert.urgency==='emergency');
 return <section className={`nurse-alert-banner ${emergency.length?'emergency':''}`} role="alert" aria-live="assertive">
  {emergency.length>0?<><AlertTriangle size={30}/><div><strong>EMERGENCY — NURSE ACTION REQUIRED</strong><p>{emergency[0].reason}</p><small>{emergency[0].complaint}</small><small>{emergency[0].association_status==='unlinked'?`Unlinked assessment · ${emergency[0].assessment_ids?.[0]||'no patient record'}`:`Patient record · ${emergency[0].patient_id}`}</small></div></>:<><AlertCircle size={22}/><div><strong>{alerts.length?`Nurse review required (${alerts.length})`:'Nurse-alert monitoring unavailable'}</strong><p>{alerts[0]?.reason}</p>{alerts[0]&&<small>{alerts[0].association_status==='unlinked'?`Unlinked assessment · ${alerts[0].assessment_ids?.[0]||'no patient record'}`:`Patient record · ${alerts[0].patient_id}`}</small>}</div></>}
  <div className="nurse-alert-actions">{alerts.slice(0,3).map(alert=><div key={alert.id}><button type="button" onClick={()=>onAcknowledge(alert.id)}>Acknowledge {alert.urgency==='emergency'?'emergency':'alert'}</button>{alert.association_status==='unlinked'&&<label><span>Link to an existing patient record</span><select aria-label={`Patient record for alert ${alert.id}`} value={selectedPatients[alert.id]||''} onChange={event=>setSelectedPatients(current=>({...current,[alert.id]:event.target.value}))}><option value="">Select record</option>{patients.map(patient=><option key={patient.id} value={patient.id}>{patient.id} · {patient.name}</option>)}</select><button type="button" disabled={!selectedPatients[alert.id]} onClick={async()=>{if(await onLinkPatient(alert.id,selectedPatients[alert.id]))setSelectedPatients(current=>({...current,[alert.id]:''}))}}>Link record</button></label>}</div>)}</div>
  {error&&<small className="nurse-alert-error">{error}</small>}
 </section>
}
function Dashboard({patients,toast,user}){
 const [live,setLive]=useState(null);
 useEffect(()=>{if(apiConfigured&&user?.authType==='oidc'&&user.role!=='nurse')analyticsService.get().then(r=>setLive(r.data)).catch(()=>setLive(null))},[user?.authType,user?.role]);
 const liveAcuity=live?.triage_distribution?[1,2,3,4,5].map(level=>({name:`Level ${level}`,value:Number(live.triage_distribution[level]||0),color:acuity[level-1]?.color})).filter(a=>a.value>0):acuity;
 const totalLive=liveAcuity.reduce((sum,a)=>sum+(Number(a.value)||0),0);
 const kpis=[
  ['Patients today',live?.patient_count??String(patients.length),live?'live records':'demo records',live?'from the connected database':'from browser-only sample data',Users,'blue'],
  ['Currently waiting',live?.waiting??'0',live?'queue status':'demo status',live?'not discharged':'example queue only',Clock3,'amber'],
  ['AI assessments',live?.assessments??'0',live?'live assessments':'not connected',live?'completed by the backend':'backend unavailable',Sparkles,'lavender'],
  ['Average wait','—','not available','Not calculated by the backend',Activity,'green']
 ];
 const display=patients.slice(0,5);
 return <>
  <div className="welcome-row"><PageIntro eyebrow={live?'LIVE OPD BACKEND SNAPSHOT':'DEMO MEDQ WORKSPACE'} title={`Good morning, ${(user?.name||'Doctor').split(' ')[0]}`} description={live?'Here’s what’s happening across your OPD today.':'Sample OPD activity from the browser demo; no live hospital records are shown.'}/><div className="demo-badge"><span/> {live?'LIVE BACKEND':'DEMO DATA'}</div></div>
  <div className="kpi-grid">{kpis.map(([label,value,trend,sub,Icon,tone],i)=><motion.div key={label} className="card kpi-card" initial={{opacity:0,y:8}} animate={{opacity:1,y:0}} transition={{delay:i*.06}}><div className="kpi-top"><span>{label}</span><span className={`kpi-icon ${tone}`}><Icon size={17}/></span></div><strong>{value}</strong><div className="kpi-foot"><span className={i===1?'warning-text':'positive'}>{i===1?<AlertCircle size={13}/>:<ArrowUpRight size={13}/>} {trend}</span><span>{sub}</span></div></motion.div>)}</div>
  <section className="flow-card card"><div className="section-head"><div><h2>Patient flow</h2><p>Today’s activity across the care pathway</p></div><Tag tone="teal"><span className="pulse-dot"/> DEMO SNAPSHOT</Tag></div><div className="flow-track">{stages.map((s,i)=><div className="flow-step" key={s.label}><div className={`flow-icon flow-${i}`}>{i===0?<UserRound size={18}/>:i===1?<Check size={18}/>:i===2?<Sparkles size={18}/>:i===3?<Stethoscope size={18}/>:<ClipboardList size={18}/>}</div><div className="flow-count">{s.count}</div><div className="flow-label">{s.label}</div>{i<stages.length-1&&<div className="flow-connector"><ArrowRight size={15}/></div>}</div>)}</div></section>
  <div className="chart-grid"><section className="card chart-card arrivals-card"><div className="section-head"><div><h2>Patient arrivals</h2><p>Hourly arrivals · demonstration dataset</p></div><button className="select-like">Today <ChevronDown size={14}/></button></div><div className="chart-legend"><span><i className="legend-teal"/> Arrivals</span><b>177 <small>total</small></b></div><div className="chart-area"><ResponsiveContainer width="100%" height="100%"><AreaChart data={arrivals} margin={{top:8,right:8,left:-22,bottom:0}}><defs><linearGradient id="arrivalFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#258f91" stopOpacity={.2}/><stop offset="95%" stopColor="#258f91" stopOpacity={0}/></linearGradient></defs><CartesianGrid stroke="#edf1f4" vertical={false}/><XAxis dataKey="time" axisLine={false} tickLine={false} tick={{fill:'#8795a3',fontSize:11}} dy={8}/><YAxis axisLine={false} tickLine={false} tick={{fill:'#8795a3',fontSize:11}}/><Tooltip contentStyle={{border:'1px solid #e8edf0',borderRadius:12,fontSize:12}}/><Area type="monotone" dataKey="patients" stroke="#258f91" strokeWidth={2.5} fill="url(#arrivalFill)" activeDot={{r:5}}/></AreaChart></ResponsiveContainer></div></section>
   <section className="card chart-card acuity-card"><div className="section-head"><div><h2>Triage distribution</h2><p>{live?'Across backend patient assessments':'Across demo visits'}</p></div><button className="icon-button" onClick={()=>toast(live?'Triage mix reflects live backend assessments.':'Triage mix reflects labelled demo distribution.')} aria-label="Triage chart details"><MoreHorizontal size={18}/></button></div><div className="donut-wrap"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={liveAcuity} dataKey="value" nameKey="name" innerRadius={62} outerRadius={84} paddingAngle={3} stroke="none">{liveAcuity.map((entry,i)=><Cell key={i} fill={entry.color}/>)}</Pie><Tooltip formatter={(v,n)=>[`${v}${live?' records':'%'}`,n]} contentStyle={{borderRadius:12,fontSize:12}}/></PieChart></ResponsiveContainer><div className="donut-center"><b>{totalLive||100}{live?'':'%'}</b><span>{live?'records':'of visits'}</span></div></div><div className="acuity-legend">{liveAcuity.map(a=><span key={a.name}><i style={{background:a.color}}/>{a.name.replace('Level ','L')} <b>{live?a.value:`${a.value}%`}</b></span>)}</div></section></div>
  <section className="card table-card"><div className="section-head"><div><h2>Recent patient activity</h2><p>Latest registrations and queue status</p></div><div className="head-actions"><button className="outline-button" onClick={()=>toast('Filters are ready when live data is connected.')}><SlidersHorizontal size={15}/> Filters</button><Link to="/patients" className="text-link">View all <ArrowRight size={14}/></Link></div></div><PatientTable patients={display} onAction={()=>toast('Patient details are available in Patient records.')}/></section>
  <div className="dashboard-note"><ShieldCheck size={16}/> <span>AI outputs are decision support only and require review by qualified clinical staff.</span><span>{live?'Live totals come from the patient backend; arrival history remains a demo series.':'All names and metrics shown are fictional demo data.'}</span></div>
 </>
}

function PatientTable({patients,onAction}){return <div className="table-scroll"><table><thead><tr><th>Patient</th><th>Arrival</th><th>Chief complaint</th><th>Priority</th><th>Department</th><th>Status</th><th></th></tr></thead><tbody>{patients.length?patients.map((p,i)=><tr key={p.id}><td><div className="patient-cell"><span className={`patient-avatar pa-${i%4}`}>{p.name.charAt(0)}</span><span><b>{p.name}</b><small>{p.id} · {p.age} yrs</small></span></div></td><td>{p.arrival}</td><td className="complaint-cell">{p.complaint}</td><td><PatientPriority patient={p}/></td><td>{p.department}</td><td><Tag tone={patientStatusTone(p.status)}>{p.status}</Tag></td><td><button className="icon-button row-more" onClick={onAction} aria-label="Patient actions"><MoreHorizontal size={17}/></button></td></tr>):<tr><td colSpan="7"><div className="empty-state"><Search size={21}/><b>No matching patients</b><span>Try another patient ID or name.</span></div></td></tr>}</tbody></table></div>}

function PatientRecords({patients,toast}){const [sort,setSort]=useState('recent');const [page,setPage]=useState(0);const sorted=[...patients].sort((a,b)=>sort==='priority'?queuePriority(a)-queuePriority(b):(b.wait||0)-(a.wait||0));return <><PageIntro eyebrow="PATIENT DIRECTORY" title="Patient records" description={apiConfigured?'Search and review registrations stored by the connected backend.':'Search and review browser demonstration records.'} action={<Link className="button primary" to="/register"><Plus size={16}/> Register patient</Link>}/><div className="card records-card"><div className="records-toolbar"><div className="records-count"><b>{patients.length}</b> patient records <Tag tone={apiConfigured?'green':'neutral'}>{apiConfigured?'LIVE DATA':'DEMO DATA'}</Tag></div><div className="head-actions"><label className="select-like"><ListFilter size={14}/><select value={sort} onChange={e=>setSort(e.target.value)}><option value="recent">Recently waiting</option><option value="priority">Priority first</option></select></label><Button variant="secondary" onClick={()=>toast(apiConfigured?'Patient records are stored in the SQLite backend.':'Records remain in React memory for this session only.')}>Export list <Download size={14}/></Button></div></div><PatientTable patients={sorted.slice(page*5,page*5+5)} onAction={()=>toast(apiConfigured?'Backend patient details are available in this record view.':'Record detail view is a demo-only view.')}/><div className="pagination"><span>Showing {patients.length? page*5+1:0}–{Math.min(page*5+5,patients.length)} of {patients.length}</span><div><button disabled={!page} onClick={()=>setPage(Math.max(0,page-1))}><ChevronLeft size={15}/></button><button disabled={(page+1)*5>=patients.length} onClick={()=>setPage(page+1)}><ChevronRight size={15}/></button></div></div></div><div className="dashboard-note"><AlertCircle size={15}/> {apiConfigured?'Patient records are persisted in the MedQ SQLite backend.':'Records created here are held in React memory for this session only.'}</div></>}

function Queue({patients,toast,refreshKey}){
 const [acuityFilter,setAcuity]=useState('All levels'),[live,setLive]=useState(patients),[reviewLive,setReviewLive]=useState([]),[loading,setLoading]=useState(apiConfigured),[queueError,setQueueError]=useState(''),[updatingStatus,setUpdatingStatus]=useState('');
 const refresh=useCallback(async(notify=false)=>{
  if(!apiConfigured){setLoading(false);setQueueError('');if(notify)toast('Showing the current demo queue.');return}
  setLoading(true);
  try{
   const queueResponse=await queueService.list();
   setLive(queueResponse.data);
   let reviewRows=queueResponse.data.filter(needsNurseReview);
   let reviewError='';
   try{
    const reviewResponse=await queueService.nurseReview();
    reviewRows=reviewResponse.data;
   }catch(error){reviewError=`Nurse-review endpoint unavailable: ${error.message}. Showing review cases from the general queue.`}
   setReviewLive(reviewRows);
   setQueueError(reviewError);
   if(notify)toast(reviewError?'Live queue refreshed; nurse-review cases came from the general queue.':'Live queue refreshed from the backend.');
  }catch(error){
   setQueueError(`Queue could not be refreshed: ${error.message}`);
   if(notify)toast('Backend queue unavailable. Showing the most recent available queue.');
  }finally{setLoading(false)}
 },[toast]);
 const updateStatus=async(patientId,status)=>{
  if(!apiConfigured)return;
  setUpdatingStatus(patientId);
  setQueueError('');
  try{
   await patientService.updateStatus(patientId,status);
   await refresh();
  }catch(error){
   setQueueError(`Patient status could not be updated: ${error.message}`);
  }finally{
   setUpdatingStatus('');
  }
 };
 useEffect(()=>{void refresh()},[refresh,refreshKey]);
 const allPatients=apiConfigured?live:patients.filter(hasQueuePresence);
 const nurseReviewPatients=apiConfigured?reviewLive:allPatients.filter(needsNurseReview);
 const queueSource=acuityFilter==='Nurse review / ABSTAIN'?nurseReviewPatients:allPatients;
 const filteredRows=queueSource.filter(patient=>acuityFilter==='All levels'||acuityFilter==='Nurse review / ABSTAIN'||`Level ${patient.triage_level??patient.level}`===acuityFilter);
 const rows=[...filteredRows].sort(compareQueuePriorityAndArrival);
 return <>
  <PageIntro eyebrow="OPD OPERATIONS" title="Live patient queue" description={apiConfigured?'Priority-aware queue synchronized with the MedQ backend.':'Priority-aware demo queue.'} action={<Button variant="secondary" onClick={()=>void refresh(true)}><Activity size={15}/> Refresh</Button>}/>
  <div className="notice-banner"><ShieldCheck size={18}/><span><b>Priority-aware view</b><small>Patients are ordered by clinical priority, then arrival time. Clinical priority must be confirmed by staff.</small></span><Tag tone={apiConfigured?'blue':'orange'}>{apiConfigured?'LIVE API':'DEMO QUEUE'}</Tag></div>
  {queueError&&<div className="form-error" role="alert">{queueError}</div>}
  {loading&&<div className="dashboard-note" role="status">Loading queue from the backend…</div>}
  <section className="card queue-card"><div className="records-toolbar"><div className="records-count"><b>{rows.length}</b> patients <span className="muted-dot">·</span>{loading?' loading':' current queue'}</div><div className="head-actions"><label className="select-like"><ListFilter size={14}/><select value={acuityFilter} onChange={e=>setAcuity(e.target.value)}><option>All levels</option>{[1,2,3,4,5].map(n=><option key={n}>Level {n}</option>)}<option>Nurse review / ABSTAIN</option></select></label></div></div>
   <div className="workspace-queue-list">{rows.map((p,i)=><article className={`workspace-queue-row q-${p.triage_level??p.level}`} key={p.id}>
    <div className="queue-rank">{String(i+1).padStart(2,'0')}</div>
    <div className="patient-cell"><span className={`patient-avatar pa-${i%4}`}>{p.name.charAt(0)}</span><span><b>{p.name}</b><small>{p.id}{p.age!=null?` · ${p.age} yrs`:''}</small></span></div>
    <div className="queue-info queue-token"><small>TOKEN</small><b>{p.token||'Not generated'}</b></div>
    <div className="queue-info queue-complaint-field"><small>CHIEF COMPLAINT</small><b>{p.complaint||p.chief_complaint||'Not recorded'}</b></div>
    <div className="queue-info queue-priority"><small>PRIORITY</small><PatientPriority patient={p}/></div>
    <div className="queue-info queue-department"><small>DEPARTMENT</small><b>{p.department||'Not assigned'}</b></div>
    <div className="queue-info queue-arrival"><small>ARRIVAL</small><b>{p.arrival||formatArrival(p.arrived_at||p.created_at)||'Not recorded'}</b></div>
    <div className="queue-info queue-status"><small>STATUS</small>{apiConfigured?<select aria-label={`Update status for ${p.name}`} value={p.status} disabled={updatingStatus===p.id} onChange={event=>void updateStatus(p.id,event.target.value)}>{['Waiting','Called','In consultation','Completed','Escalated','Discharged'].map(status=><option key={status}>{status}</option>)}</select>:<Tag tone={patientStatusTone(p.status)}>{p.status||'Waiting'}</Tag>}</div>
    <div className="queue-info queue-doctor"><small>ASSIGNED DOCTOR</small><b>{p.assigned_doctor||'Not assigned'}</b></div>
   </article>)}
   {!rows.length&&!loading&&<div className="empty-state"><Search size={21}/><b>No patients in this queue</b><span>Try another priority filter or refresh the queue.</span></div>}
  </div>
  </section>
  <div className="dashboard-note"><Clock3 size={15}/> Queue ordering is clinical priority first, followed by arrival time within each priority band. Unassigned priority remains behind classified urgency levels.</div>
 </>
}

function LegacyTriage({toast}){const [complaint,setComplaint]=useState(''),[state,setState]=useState('idle'),[error,setError]=useState('');const run=async()=>{if(!complaint.trim()){setError('Add a chief complaint before requesting assessment.');return}setError('');setState('loading');try{await triageService.assess({chief_complaint:complaint});setState('result')}catch(e){setState('unavailable');setError(e.message)}};return <><PageIntro eyebrow="CLINICAL DECISION SUPPORT" title="AI triage assessment" description="Submit patient intake data to the configured triage API for decision support."/><div className="notice-banner safety-banner"><ShieldCheck size={19}/><span><b>Clinician review required</b><small>AI predictions do not replace professional clinical judgement. Escalate immediate concerns to clinical staff.</small></span></div><div className="triage-layout"><section className="card triage-input"><div className="form-heading"><span className="form-icon lavender"><Sparkles size={18}/></span><div><h2>Assessment input</h2><p>Use observed measurements and reported symptoms.</p></div></div><label className="field"><span>Patient ID</span><input placeholder="Select a patient record"/></label><label className="field"><span>Chief complaint</span><textarea rows="4" value={complaint} onChange={e=>setComplaint(e.target.value)} placeholder="Enter the patient’s reported complaint"/></label><div className="form-grid">{[['Age','years'],['Blood pressure','mmHg'],['Heart rate','bpm'],['Temperature','°C'],['SpO₂','%'],['Respiratory rate','/min']].map(([l,u])=><label className="field" key={l}><span>{l}</span><div className="input-wrap"><input placeholder="Not recorded"/><small>{u}</small></div></label>)}</div>{error&&<div className="form-error"><AlertCircle size={15}/>{error}</div>}<Button onClick={run} disabled={state==='loading'}><Sparkles size={15}/>{state==='loading'?'Connecting…':'Run assessment'}</Button></section><section className="card result-card"><span className="result-orb"><Sparkles size={20}/></span><h2>{state==='unavailable'?'Assessment unavailable':state==='result'?'Assessment response':'Triage assessment'}</h2><p>{state==='unavailable'?'No triage API is configured. No prediction was generated.':state==='result'?'The API response is available for clinician review.':'Enter patient data and connect the triage API to view an assessment.'}</p>{state==='unavailable'&&<div className="api-error"><AlertCircle size={16}/><span>{error}</span></div>}{state==='result'&&<div className="api-error"><AlertCircle size={16}/><span>Review the connected service output with clinical staff before taking action.</span></div>}<div className="result-divider"/><div className="missing-list"><b>Assessment data</b><span><i/>API endpoint <em>Not connected</em></span><span><i/>Prediction confidence <em>Unavailable</em></span><span><i/>Department recommendation <em>Unavailable</em></span></div><small className="result-disclaimer">AI predictions support clinical staff and do not replace professional judgement.</small></section></div></>}

const historyFields=['hx_hypertension','hx_copd','hx_heart_failure','hx_atrial_fibrillation','hx_ckd','hx_liver_disease','hx_malignancy','hx_obesity','hx_depression','hx_anxiety','hx_dementia','hx_epilepsy','hx_immunosuppressed','hx_pregnant','hx_substance_use','hx_peripheral_vascular_disease'];
const humanize=(key)=>key.replace(/^hx_/,'').replaceAll('_',' ').replace(/\b\w/g,c=>c.toUpperCase());
function Triage({patients,toast,onAlertCreated,onAssessmentReceived,onQueueRefresh,onPatientRefresh,initialPatientId}){
 const [searchParams]=useSearchParams();
 const linkedPatientId=searchParams.get('patientId');
 const empty={visit_id:'',age_years:'',age_months:'',pregnant:'',sex:'',language:'',insurance_type:'',arrival_mode:'',arrival_day:'',transport_origin:'',pain_location:'',mental_status_triage:'',chief_complaint_system:'',chief_complaint:'',bp_systolic:'',bp_diastolic:'',pulse_bpm:'',temp_c:'',spo2_pct:'',respiratory_rate:'',pain_score:'',...Object.fromEntries(historyFields.map(k=>[k,null]))};
 const [form,setForm]=useState(empty),[state,setState]=useState('idle'),[errors,setErrors]=useState({}),[result,setResult]=useState(null);
 const assessmentRequest=useRef(null);
 const set=(key,value)=>{setForm(v=>({...v,[key]:value}));setErrors(v=>({...v,[key]:''}));if(state!=='idle')setState('idle');setResult(null)};
 const selectPatient=(id)=>{const patient=patients.find(p=>p.id===id);if(!patient){setForm(empty);setErrors({});return}const data=patient.latestVisit||patient.payload||patient;const bp=data.bp||patient.bp||'';const [bpSystolic='',bpDiastolic='']=bp.split('/');setForm(v=>({...empty,visit_id:data.visit_id??patient.id,age_years:data.age_years??patient.age??'',age_months:data.age_months??'',chief_complaint:data.chief_complaint??data.complaint??patient.complaint??patient.chief_complaint??'',sex:data.sex??patient.sex??'',pregnant:data.pregnant??'',bp_systolic:data.bp_systolic??patient.bp_systolic??bpSystolic,bp_diastolic:data.bp_diastolic??patient.bp_diastolic??bpDiastolic,pulse_bpm:data.pulse_bpm??data.heart_rate??data.pulse??patient.pulse_bpm??patient.pulse??'',temp_c:data.temp_c??data.temperature??data.temp??patient.temp_c??patient.temp??'',spo2_pct:data.spo2_pct??data.oxygen_saturation??data.spo2??patient.spo2_pct??patient.spo2??'',respiratory_rate:data.respiratory_rate??data.resp??patient.respiratory_rate??patient.resp??'',pain_score:data.pain_score??data.pain??patient.pain_score??patient.pain??''}));setErrors({});setState('idle');setResult(null)};
 useEffect(()=>{if(linkedPatientId)selectPatient(linkedPatientId);else if(initialPatientId)selectPatient(initialPatientId)},[linkedPatientId,initialPatientId]);
 const validate=()=>{const e={};if(!form.chief_complaint.trim())e.chief_complaint='Enter the patient’s reported complaint.';if(form.age_years!==''&&(Number(form.age_years)<0||Number(form.age_years)>120))e.age_years='Enter an age between 0 and 120 years.';if(form.age_months!==''&&(Number(form.age_months)<0||Number(form.age_months)>24))e.age_months='Enter an infant/child age from 0 to 24 months.';const hasS=Boolean(form.bp_systolic),hasD=Boolean(form.bp_diastolic);if(hasS!==hasD)e.bp_systolic='Enter both blood pressure values, or leave both blank.';setErrors(e);return !Object.keys(e).length};
 const numberOrNull=(v)=>v===''?null:Number(v);
 const run=async()=>{
  if(!validate())return;
  setState('loading');setResult(null);
  try{
   const payload={...form,age_years:numberOrNull(form.age_years),age_months:numberOrNull(form.age_months),pregnant:form.pregnant==='Y'?'Y':'N',hx_pregnant:form.pregnant==='Y'?1:0,bp_systolic:numberOrNull(form.bp_systolic),bp_diastolic:numberOrNull(form.bp_diastolic),pulse_bpm:numberOrNull(form.pulse_bpm),temp_c:numberOrNull(form.temp_c),respiratory_rate:numberOrNull(form.respiratory_rate),spo2_pct:numberOrNull(form.spo2_pct),pain_score:numberOrNull(form.pain_score)};
   const fingerprint=JSON.stringify(payload);
   if(!assessmentRequest.current||assessmentRequest.current.fingerprint!==fingerprint)assessmentRequest.current={fingerprint,id:crypto.randomUUID()};
   const response=await triageService.assess(payload,assessmentRequest.current.id);
   assessmentRequest.current=null;
   const assessment=response.data;
   setResult(assessment);setState('result');onAssessmentReceived?.(assessment,{form:{...form},patientId:initialPatientId||null});onQueueRefresh?.();
   if(form.visit_id)onPatientRefresh?.();
   if(assessment.nurse_alert)onAlertCreated?.(assessment.nurse_alert);
   if(assessment.triage_level==='ABSTAIN'){
    if(!assessment.nurse_alert)toast('ABSTAIN returned without a persisted alert. Contact a nurse immediately.');
    return;
   }
  }catch(error){setState('unavailable');setErrors(v=>({...v,api:error.message}));}
 }
 const input=(label,key,{type='text',unit,options,placeholder='Not recorded',wide=false}={})=><label className={`field ${wide?'wide':''}`}><span>{label}</span>{options?<select value={form[key]} onChange={e=>set(key,e.target.value)}><option value="">Select...</option>{options.map(opt=><option key={opt}>{opt}</option>)}</select>:<div className="input-wrap"><input type={type} value={form[key]} onChange={e=>set(key,e.target.value)} placeholder={placeholder} aria-invalid={Boolean(errors[key])}/>{unit&&<small>{unit}</small>}</div>}{errors[key]&&<em className="field-error">{errors[key]}</em>}</label>;
 const level=result?.triage_level??result?.predicted_level;const department=result?.department??result?.recommended_department;const probabilities=result?.class_probabilities??result?.probabilities;const redFlags=result?.red_flags??[];const isEmergency=level==='ABSTAIN'||(Number(level)>0&&Number(level)<=2)||redFlags.length>0;const isUrgent=Number(level)===3&&!isEmergency;
 return <><PageIntro eyebrow="CLINICAL DECISION SUPPORT" title="AI triage assessment" description="Capture the full patient presentation, vital signs, and history to generate a structured triage report." action={<Link className="button secondary" to="/voice-assistant"><MessageCircle size={15}/> Open AI Voice Assistant</Link>}/><div className="notice-banner safety-banner"><ShieldCheck size={19}/><span><b>Clinician review required</b><small>AI predictions do not replace professional clinical judgement. Escalate immediate concerns to clinical staff.</small></span><Tag tone={apiConfigured?'blue':'orange'}>{apiConfigured?'API CONFIGURED':'DEMO MODE'}</Tag></div>  <details className="card" style={{padding:'14px 18px',marginBottom:'14px'}}><summary style={{cursor:'pointer',fontWeight:700}}>Mandatory hard-coded escalation rules</summary><p style={{margin:'10px 0 4px',fontSize:'13px',lineHeight:'1.7'}}>Level 1: SpO2 &lt;85% (or &lt;90% with severe respiratory distress), age-specific PALS hypotension, child heart rate &lt;60 below age 8, or critical complaint indicators. Level 2: SpO2 &lt;92%, temperature &lt;=35°C or infant temperature outside 36–38°C, age-specific heart-rate danger thresholds, systolic BP &lt;=90 mmHg at age 10+, systolic BP &gt;=220 mmHg at age 16+, pregnancy severe-range BP, or any detected red flag. Implausible SpO2 and BP pairs are flagged and escalated for verification. Fahrenheit temperatures are converted before clinical rules. This hard override runs before lower-priority keyword/rule logic.</p></details>
  <div className="triage-layout triage-layout-rich"><section className="card triage-input"><div className="form-heading"><span className="form-icon lavender"><Sparkles size={18}/></span><div><h2>Assessment input</h2><p>Measured values are sent as entered. Unknown fields remain empty.</p></div><Tag tone="neutral">{Object.values(form).filter(v=>v!==''&&v!==0&&v!==null).length} fields entered</Tag></div>
   <label className="field triage-patient-select"><span>Load saved patient (optional)</span><select value={form.visit_id} onChange={e=>selectPatient(e.target.value)}><option value="">Start a new assessment</option>{patients.map(p=><option key={p.id} value={p.id}>{p.id} · {p.name}</option>)}</select></label>
   <div className="triage-section-title"><span>01</span><div><b>Visit context</b><small>Patient identity and arrival information</small></div></div><div className="form-grid triage-grid">{input('Patient / visit ID','visit_id',{placeholder:'Enter ID'})}{input('Age','age_years',{type:'number',unit:'years'})}{input('Age in months','age_months',{type:'number',unit:'months'})}{input('Pregnancy status','pregnant',{options:['Y','N','unknown']})}{input('Sex','sex',{options:['Female','Male','Other','Unknown']})}{input('Language','language',{options:['English','Hindi','Hinglish','Bengali','Tamil','Telugu','Marathi','Other','Unknown']})}{input('Insurance type','insurance_type',{options:['Public','Private','Self-pay','Unknown']})}{input('Arrival mode','arrival_mode',{options:['walk-in','brought by family','ambulance-referred','other']})}{input('Arrival day','arrival_day',{options:['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']})}{input('Transport origin','transport_origin',{options:['Home','Other facility','Public place','Unknown']})}</div>
   <div className="triage-section-title"><span>02</span><div><b>Symptoms & history</b><small>Record the patient’s words and known history</small></div></div><div className="form-grid triage-grid">{input('Complaint system','chief_complaint_system',{options:['Cardiovascular','Respiratory','Neurological','Gastrointestinal','Musculoskeletal','Genitourinary','Skin','Mental health','General / systemic','Other','Unknown']})}{input('Pain location','pain_location',{options:['Chest','Abdomen','Head','Back','Limbs','Multiple sites','Other','No pain','Unknown']})}{input('Mental status at triage','mental_status_triage',{options:['Alert','Confused','Drowsy','Unresponsive','Agitated','Unknown']})}<label className="field wide"><span>Chief complaint in patient’s words <i>*</i></span><textarea rows="3" value={form.chief_complaint} onChange={e=>set('chief_complaint',e.target.value)} placeholder="Type the complaint as reported. Keep original language when possible." aria-invalid={Boolean(errors.chief_complaint)}/>{errors.chief_complaint&&<em className="field-error">{errors.chief_complaint}</em>}</label></div>
   <div className="history-panel"><div><b>Known history</b><small>Check only conditions reported or confirmed in the record. Unchecked remains unknown; it is not sent as “no history”.</small></div><div className="history-checks">{historyFields.map(k=><label key={k}><input type="checkbox" checked={form[k]===1} onChange={e=>set(k,e.target.checked?1:null)}/><span>{humanize(k)}</span></label>)}</div></div>
   <div className="triage-section-title"><span>03</span><div><b>Vital signs</b><small>Do not estimate or auto-correct missing or unusual measurements.</small></div></div><div className="form-grid triage-grid">{input('Systolic blood pressure','bp_systolic',{type:'number',unit:'mmHg'})}{input('Diastolic blood pressure','bp_diastolic',{type:'number',unit:'mmHg'})}{input('Heart rate','pulse_bpm',{type:'number',unit:'bpm'})}{input('Temperature','temp_c',{type:'number',unit:'°C'})}{input('Oxygen saturation','spo2_pct',{type:'number',unit:'%'})}{input('Respiratory rate','respiratory_rate',{type:'number',unit:'/min'})}{input('Pain score','pain_score',{type:'number',unit:'/10'})}</div>
   <div className="triage-submit-row"><small><i>*</i> required to run. Missing measurements are not invented.</small><Button type="button" onClick={run} disabled={state==='loading'}><Sparkles size={15}/>{state==='loading'?'Connecting to assessment service…':'Run AI assessment'} <ArrowRight size={14}/></Button></div>
  </section><section className={`card result-card result-card-rich ${state==='result'?'has-result':''} ${isEmergency?'result-emergency':''}`}><span className="result-orb"><Sparkles size={20}/></span><h2>{state==='unavailable'?'Service unavailable':state==='result'?'Assessment report':'Assessment results'}</h2><p>{state==='unavailable'?'Input is preserved. No prediction was generated because the assessment service did not respond.':state==='result'?'Review this structured result with qualified clinical staff.':'Complete the intake and run an assessment to generate the report.'}</p>
   {state==='unavailable'&&<div className="api-error"><AlertCircle size={16}/><span>{errors.api}</span></div>}
   {state==='result'&&<div className="prediction-result">
    <div className="result-source"><Check size={13}/> Received from configured API</div>
    {result?.association_status==='unlinked'&&<div className="triage-urgent-callout" role="status"><AlertCircle size={25}/><div><strong>UNLINKED ASSESSMENT</strong><p>No patient record was attached. Any generated nurse alert remains visible to authorized staff. Assessment ID: {result.assessment_id}</p></div></div>}
    {isEmergency&&<div className="triage-emergency-callout" role="alert" aria-live="assertive"><AlertTriangle size={32}/><div><strong>{level==='ABSTAIN'?'CANNOT ASSESS — NURSE REVIEW REQUIRED':'EMERGENCY — IMMEDIATE CLINICAL REVIEW'}</strong><p>{level==='ABSTAIN'?'Available information is insufficient to assess safely. Send to a nurse for clarification.':`Triage level ${level} · ${department||'Emergency/Casualty'}. Alert clinical staff now.`}</p></div></div>}
    {isUrgent&&<div className="triage-urgent-callout" role="alert"><AlertCircle size={25}/><div><strong>URGENT — PRIORITIZE CLINICAL REVIEW</strong><p>Level 3 · {department||'Department review recommended'}</p></div></div>}
    {level!=null&&<div className={`predicted-level ${isEmergency?'predicted-level-emergency':''}`}><small>{level==='ABSTAIN'?'ASSESSMENT DECISION':'TRIAGE PRIORITY'}</small><b>{level==='ABSTAIN'?'ABSTAIN — SEND TO NURSE':'LEVEL '+level}</b><span>{level==='ABSTAIN'?'Cannot assess safely':result?.safety_status==='EMERGENCY'?'Emergency escalation':result?.safety_status==='URGENT'?'Urgent review':'Clinician review required'}</span></div>}
    {redFlags.length>0&&<div className="triage-red-flags" role="alert"><div className="triage-red-flags-heading"><AlertTriangle size={23}/><div><strong>RED FLAGS DETECTED</strong><span>{redFlags.length} warning {redFlags.length===1?'sign':'signs'} — review immediately</span></div></div><ul>{redFlags.map(flag=><li key={flag}>{flag.replace(/^RF_/,'').replaceAll('_',' ').toLowerCase().replace(/\b\w/g,char=>char.toUpperCase())}</li>)}</ul></div>}
    {department&&<div className="result-data-row"><span>Department</span><b>{department}</b></div>}
    {result?.safety_status&&<div className="result-data-row"><span>Safety status</span><b>{result.safety_status}</b></div>}
    {result?.assessment_method&&<div className="result-data-row"><span>Assessment method</span><b>Deterministic rules + keyword matching</b></div>}
    {result?.confidence_status==='not_calibrated'&&<div className="result-data-row"><span>Confidence</span><b>Not calibrated</b><small>{result.confidence_disclaimer}</small></div>}
    {result?.data_quality&&<div className="result-data-row"><span>Usable vitals ({result.data_quality.usable_vitals})</span><b>{result.data_quality.usable_vital_names?.length?result.data_quality.usable_vital_names.join(', '):'None'}</b></div>}
    {result?.data_quality?.assessment_sufficiency&&<div className="result-data-row"><span>Assessment information</span><b>{result.data_quality.assessment_sufficiency.replaceAll('_',' ')}</b></div>}
    {result?.data_quality?.invalid_vitals?.length>0&&<div className="result-data-row"><span>Excluded measurements</span><b>{result.data_quality.invalid_vitals.map(v=>`${v.name}: ${v.reason}`).join('; ')}</b></div>}
    {result?.data_quality?.measurement_verification_required&&<div className="result-data-row"><span>Measurement verification</span><b>Required immediately</b></div>}
    {result?.data_quality?.age_verification_required&&<div className="result-data-row"><span>Age verification</span><b>Required before applying age-dependent rules</b></div>}
    {probabilities&&<div className="class-probabilities"><b>Class probabilities</b>{Object.entries(probabilities).map(([k,v])=><div key={k}><span>Level {k}</span><span>{typeof v==='number'?`${(v*100).toFixed(1)}%`:v}</span></div>)}</div>}
    {result?.red_flags?.length>0&&<div className="result-data-row"><span>Detected red flags</span><b>{result.red_flags.join(', ')}</b></div>}
    {result?.override_reasons?.length>0&&<div className="result-data-row"><span>Hard-rule / override reasons</span><b>{result.override_reasons.join('; ')}</b></div>}
    {result?.warnings?.length>0&&<div className="result-data-row"><span>Safety warnings</span><b>{result.warnings.join('; ')}</b></div>}
    {result?.decision_policy&&<div className="result-data-row"><span>Missed-emergency penalty</span><b>{result.decision_policy.missed_emergency_cost_multiplier}× (evaluation policy)</b></div>}
    <details className="result-json"><summary>View complete API response</summary><pre>{JSON.stringify(result,null,2)}</pre></details>
   </div>}
   {state==='idle'&&<div className="triage-api-state"><span className={apiConfigured?'api-configured':'api-missing'}>{apiConfigured?'Protected API configured':apiUrlConfigured?'OIDC setup required':'Backend not configured'}</span><p>{apiConfigured?'The service URL and frontend OIDC settings are present. API calls require a valid organization sign-in.':apiUrlConfigured?'Set up OIDC in the frontend and backend before using protected triage endpoints.':'AI assessment unavailable — backend integration pending. No clinical prediction is shown.'}</p></div>}
   <div className="result-divider"/><div className="missing-list"><b>Input completeness</b><span><i/>{form.chief_complaint.trim()?'Chief complaint':'Chief complaint'} <em>{form.chief_complaint.trim()?'Entered':'Required'}</em></span><span><i/>Age <em>{form.age_years||'Not recorded'}</em></span><span><i/>Vital signs <em>{[form.bp_systolic,form.pulse_bpm,form.temp_c,form.spo2_pct,form.respiratory_rate].filter(Boolean).length} recorded</em></span><span><i/>Known conditions <em>{historyFields.filter(k=>form[k]).length} selected</em></span></div><small className="result-disclaimer">This tool supports clinicians. It does not replace professional judgement.</small></section></div></>}

function Departments(){return <><PageIntro eyebrow="CARE DELIVERY" title="Department overview" description="Workload summaries from the clearly labelled demonstration dataset."/><div className="demo-strip"><AlertCircle size={15}/> Department availability is not connected to a hospital system. Counts below are illustrative demo values.</div><div className="department-grid">{departments.map((d,i)=><section className="card department-card" key={d.name}><div className={`dept-icon dept-${i}`}><Stethoscope size={18}/></div><div className="dept-meta"><Tag tone="green">Demo workload</Tag><MoreHorizontal size={17} aria-hidden="true"/></div><h2>{d.name}</h2><p>Patients in today’s sample</p><div className="dept-count">{d.count}<span>patients</span></div><div className="progress-track"><i style={{width:`${Math.min(d.count*2.7,100)}%`}}/></div><div className="dept-foot"><span>Current sample load</span><b>{Math.min(d.count*2,74)}%</b></div></section>)}</div></>}

function Analytics({toast}){const [live,setLive]=useState(null);useEffect(()=>{if(apiConfigured)analyticsService.get().then(r=>setLive(r.data)).catch(()=>setLive(null))},[]);const liveDepartments=live?.department_workload?Object.entries(live.department_workload).map(([name,count])=>({name,count})):(departments);const liveAcuity=live?.triage_distribution?Object.entries(live.triage_distribution).map(([name,count])=>({name:`Level ${name}`,count})):acuity.map(a=>({name:a.name,count:a.value}));return <><PageIntro eyebrow="OPD PERFORMANCE" title="Analytics & reports" description={live?'Backend patient totals and live triage distribution.':'Explore the sample activity profile; no live backend totals are available.'} action={<Button variant="secondary" onClick={()=>{const csv='time,patients\n'+arrivals.map(r=>`${r.time},${r.patients}`).join('\n');const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='medq-arrivals.csv';a.click();URL.revokeObjectURL(a.href);toast('Arrival series exported as CSV.')}}><Download size={15}/> Export CSV</Button>}/><div className="demo-strip"><AlertCircle size={15}/> {live?'Backend totals are live; arrival and some historical charts remain labelled demonstration data.':'All charts use labelled demonstration data. No live hospital statistics are available.'}</div><div className="kpi-grid"><div className="card kpi-card"><div className="kpi-top"><span>Patient records</span><span className="kpi-icon blue"><Users size={17}/></span></div><strong>{live?.patient_count??'—'}</strong><div className="kpi-foot"><span>Backend store</span></div></div><div className="card kpi-card"><div className="kpi-top"><span>Waiting</span><span className="kpi-icon amber"><Clock3 size={17}/></span></div><strong>{live?.waiting??'—'}</strong><div className="kpi-foot"><span>Not discharged</span></div></div></div><div className="analytics-grid"><section className="card chart-card"><div className="section-head"><div><h2>Triage distribution</h2><p>Backend assessment totals</p></div><Tag tone={live?'green':'neutral'}>{live?'LIVE':'DEMO'}</Tag></div><div className="analytics-chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={liveAcuity}><CartesianGrid stroke="#edf1f4" vertical={false}/><XAxis dataKey="name" axisLine={false} tickLine={false}/><YAxis axisLine={false} tickLine={false}/><Tooltip/><Bar dataKey="count" fill="#258f91" radius={[6,6,0,0]}/></BarChart></ResponsiveContainer></div></section><section className="card chart-card"><div className="section-head"><div><h2>Department workload</h2><p>{live?'Backend totals':'Illustrative sample visits'}</p></div><Tag tone={live?'green':'neutral'}>{live?'LIVE':'DEMO'}</Tag></div><div className="analytics-chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={liveDepartments} layout="vertical" margin={{left:16}}><CartesianGrid stroke="#edf1f4" horizontal={false}/><XAxis type="number" axisLine={false} tickLine={false}/><YAxis dataKey="name" type="category" width={125} axisLine={false} tickLine={false} tick={{fontSize:11}}/><Tooltip/><Bar dataKey="count" fill="#8fc9e8" radius={[0,6,6,0]}/></BarChart></ResponsiveContainer></div></section></div><section className="card analytics-info"><div className="form-icon amber"><FileBarChart2 size={18}/></div><div><h2>Data provenance</h2><p>Live totals come from the SQLite-backed patient API. Historical arrival patterns and other fictional interface values are clearly labelled demonstration data.</p></div></section></>}

function Insights(){
 const [evaluation,setEvaluation]=useState(null);
 const [policy,setPolicy]=useState(null);
 useEffect(()=>{
  if(apiConfigured){
   evaluationService.get().then(r=>setEvaluation(r.data)).catch(()=>setEvaluation(null));
   safetyPolicyService.get().then(r=>setPolicy(r.data)).catch(()=>setPolicy(null));
  }
 },[]);
 const holdoutReport=evaluation?.rule_engine_holdout;
 const liveScore=holdoutReport?.metrics||evaluation?.baseline||baselineScore;
 const isRuleEngineHoldout=Boolean(holdoutReport?.metrics);
 const recallPct=(liveScore.emergency_recall*100).toFixed(1);
 return <>
  <PageIntro eyebrow="RULE ENGINE TRANSPARENCY" title="Model insights" description="Emergency safety, labelled evaluation metrics and synthetic wait-time evidence."/>
  <div className="notice-banner"><ShieldCheck size={18}/><span><b>{isRuleEngineHoldout?'Updated rule-engine holdout':'Synthetic benchmark context'}</b><small>{isRuleEngineHoldout?`${holdoutReport.evaluation_protocol} Scores are not evidence of clinical validation or hidden-test performance.`:'Bundled baseline scores are not measurements of the updated live rule engine or hidden-test performance.'}</small></span><Tag tone="blue">{isRuleEngineHoldout?'LABELLED HOLDOUT':'RESEARCH DEMO'}</Tag></div>
  <div className="kpi-grid">
   <div className="card kpi-card"><div className="kpi-top"><span>Emergency recall</span><span className="kpi-icon amber"><AlertCircle size={17}/></span></div><strong>{recallPct}%</strong><div className="kpi-foot"><span>{liveScore.n_missed_emergencies} missed of {liveScore.n_true_emergencies} labelled emergencies</span></div></div>
   <div className="card kpi-card"><div className="kpi-top"><span>Primary score</span><span className="kpi-icon lavender"><ActivitySquare size={17}/></span></div><strong>{liveScore.primary_score.toFixed(4)}</strong><div className="kpi-foot"><span>Safety-weighted training score</span></div></div>
   <div className="card kpi-card"><div className="kpi-top"><span>Department accuracy</span><span className="kpi-icon blue"><Stethoscope size={17}/></span></div><strong>{(liveScore.department_accuracy*100).toFixed(1)}%</strong><div className="kpi-foot"><span>On non-abstained assessable cases</span></div></div>
   <div className="card kpi-card"><div className="kpi-top"><span>Red-flag F1</span><span className="kpi-icon green"><ShieldCheck size={17}/></span></div><strong>{(liveScore.red_flag_micro_f1*100).toFixed(1)}%</strong><div className="kpi-foot"><span>Micro-averaged benchmark</span></div></div>
  </div>
  <section className="card insight-card">
   <span className="form-icon amber"><Activity size={18}/></span>
   <div>
    <h2>Asymmetric safety cost</h2>
    <p>{isRuleEngineHoldout?`The updated rule engine was evaluated on ${holdoutReport.holdout_visits} later-arriving labelled visits.`:`These bundled results describe the earlier baseline, not the updated rule engine.`} The official evaluator charges 20 cost points for each missed true emergency.</p>
    <div className="insight-meta"><span>Missed emergencies</span><b>{liveScore.n_missed_emergencies} / {liveScore.n_true_emergencies}</b></div>
    <div className="insight-meta"><span>Missed emergency cost</span><b>{liveScore.cost_breakdown.missed_emergencies}</b></div>
    <div className="insight-meta"><span>Under-triage cost</span><b>{liveScore.cost_breakdown.under_triage_non_emergency}</b></div>
    <div className="insight-meta"><span>Over-triage cost</span><b>{liveScore.cost_breakdown.over_triage}</b></div>
    <div className="insight-meta"><span>Abstention cost</span><b>{liveScore.cost_breakdown.abstain}</b></div>
    <div className="insight-meta"><span>Team cost vs level-4 reference</span><b>{liveScore.team_cost} vs {liveScore.reference_cost_all_level4}</b></div>
    <div className="insight-meta"><span>Emergency recall (labelled holdout)</span><b>{recallPct}%</b></div>
    <div className="insight-meta"><span>Hidden-test recall</span><b>Not available locally</b></div>
    <div className="insight-meta"><span>Hard vital override</span><b>{policy?.hard_override?'Enabled':'Backend policy unavailable'}</b></div>
   </div>
  </section>
  <section className="card insight-card">
   <span className="form-icon lavender"><Clock3 size={18}/></span>
   <div>
    <h2>Synthetic wait-time estimate</h2>
    <p>This synthetic two-doctor estimate uses earlier baseline predictions; it is not measured performance of the updated rules or the live queue, and is not a real-hospital wait-time claim.</p>
    <div className="insight-meta"><span>Current FCFS mean wait</span><b>{waitReport.current_fcfs_mean_wait_minutes} min</b></div>
    <div className="insight-meta"><span>Priority mean wait</span><b>{waitReport.priority_scheduling_mean_wait_minutes} min</b></div>
    <div className="insight-meta"><span>Estimated reduction</span><b>{waitReport.estimated_mean_wait_reduction_minutes} min ({waitReport.estimated_mean_wait_reduction_percent}%)</b></div>
    <Tag tone="orange">Synthetic estimate only</Tag>
   </div>
  </section>
 </>
}

function System({health,onRefresh}){
 const backendReachable=health==='connected'||health==='auth-required';
 const serviceTitle=health==='connected'?'Connected':health==='checking'?'Checking…':health==='auth-required'?'Authentication required':health==='demo'?'Demo mode':'Unavailable';
 const serviceDescription=health==='connected'?'Health and OIDC configuration endpoints responded.':health==='auth-required'?'The backend responds, but protected API use requires matching OIDC configuration.':health==='demo'?'No backend URL is configured; this workspace uses demonstration data.':health==='checking'?'Checking backend health and authentication configuration.':'No health endpoint responded at the configured API URL.';
 return <>
  <PageIntro eyebrow="PLATFORM HEALTH" title="System monitoring" description="Connection checks for the configured service and this frontend session." action={<Button variant="secondary" onClick={onRefresh}><Activity size={15}/> Check connection</Button>}/>
  <div className="system-grid">
   <div className="card system-card">
    <div className="system-icon"><Activity size={18}/></div>
    <div><small>BACKEND API</small><h2>{serviceTitle}</h2><p>{serviceDescription}</p></div>
    <Tag tone={health==='connected'?'green':health==='auth-required'||health==='offline'?'orange':'neutral'}>{health==='connected'?'ONLINE':health==='auth-required'?'OIDC REQUIRED':health==='demo'?'DEMO MODE':health==='checking'?'CHECKING':'OFFLINE'}</Tag>
   </div>
   <div className="card system-card">
    <div className="system-icon lavender"><Sparkles size={18}/></div>
    <div><small>TRIAGE ENGINE</small><h2>{health==='connected'?'Rules + NLP active':backendReachable?'Running; protected API locked':'Unavailable'}</h2><p>{health==='connected'?'Deterministic keyword rules and hard-coded safety escalation are served by the backend.':backendReachable?'The service responds, but authenticated access is not ready.':'Backend is not responding.'}</p></div>
    <Tag tone={health==='connected'?'green':health==='auth-required'?'orange':'neutral'}>{health==='connected'?'ACTIVE':health==='auth-required'?'API LOCKED':'OFFLINE'}</Tag>
   </div>
   <div className="card system-card"><div className="system-icon green"><ShieldCheck size={18}/></div><div><small>DATA VALIDATION</small><h2>Frontend checks active</h2><p>Basic required-field and input-range checks run in the registration form.</p></div><Tag tone="green">ACTIVE</Tag></div>
   <div className="card system-card"><div className="system-icon amber"><Clock3 size={18}/></div><div><small>LAST PREDICTION</small><h2>None recorded</h2><p>A successful model prediction has not been received in this session.</p></div><Tag tone="neutral">NO DATA</Tag></div>
  </div>
  <section className="card activity-log">
   <div className="section-head"><div><h2>Activity log</h2><p>Frontend session events</p></div><Tag tone="neutral">LOCAL SESSION</Tag></div>
   <div className="log-row"><span className="log-dot green-dot"/><div><b>Frontend ready</b><small>MedQ interface started in demo mode</small></div><time>Current session</time></div>
   <div className="log-row"><span className={`log-dot ${backendReachable?'green-dot':'amber-dot'}`}/><div><b>Backend connection</b><small>{serviceDescription}</small></div><time>Most recent check</time></div>
  </section>
 </>;
}

function SettingsPage({toast}){const [saved,setSaved]=useState(false);return <><PageIntro eyebrow="PREFERENCES" title="Settings" description="Configure presentation preferences for this browser session."/><section className="card settings-card"><div className="section-head"><div><h2>Workspace preferences</h2><p>These options are stored only in the current browser.</p></div></div><label className="settings-row"><span><b>Demonstration data</b><small>Show clearly labelled sample records and metrics.</small></span><input type="checkbox" defaultChecked/></label><label className="settings-row"><span><b>Compact patient list</b><small>Use denser rows in patient tables.</small></span><input type="checkbox"/></label><label className="settings-row"><span><b>API base URL</b><small>Set VITE_API_BASE_URL before starting the frontend to connect an API.</small></span><code>http://localhost:8001</code></label><div className="settings-actions"><Button onClick={()=>{setSaved(true);toast('Preferences saved for this session.')}}>{saved?'Saved':'Save preferences'}</Button></div></section><div className="dashboard-note"><ShieldCheck size={15}/> This application is an academic interface demonstration and is not for clinical use.</div></>}

export default App;
