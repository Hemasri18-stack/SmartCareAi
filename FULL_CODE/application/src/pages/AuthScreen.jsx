import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, Eye, EyeOff, HeartPulse, LockKeyhole, Mail, ShieldCheck, Stethoscope, UserRound, Users } from 'lucide-react';
import { motion } from 'framer-motion';
import ClinicalHero from '../components/ClinicalHero.jsx';

const roleOptions=[{id:'patient',label:'Patient',icon:UserRound,detail:'My visits & care updates'},{id:'doctor',label:'Doctor',icon:Stethoscope,detail:'Clinical workspace'},{id:'admin',label:'Admin',icon:Users,detail:'Operations workspace'}];
export default function AuthScreen({mode='login',onDemoSession}){
 const signup=mode==='signup',navigate=useNavigate();
 const [role,setRole]=useState('doctor'),[name,setName]=useState(''),[email,setEmail]=useState(''),[password,setPassword]=useState(''),[showPassword,setShowPassword]=useState(false),[error,setError]=useState('');
 const submit=(event)=>{event.preventDefault();setError('');if(!email.trim()){setError('Enter an email address to continue.');return}if(signup&&!name.trim()){setError('Enter a display name for this demo profile.');return}if(!signup&&!password){setError('Enter a password, or choose demo access below.');return}setError('Real account authentication is not connected. Use the clearly labelled demo access button below.');};
 const demo=()=>{if(signup&&!name.trim()){setError('Add a display name to create a demo profile.');return}onDemoSession({role,name:name.trim()||(role==='patient'?'Demo patient':role==='doctor'?'Demo doctor':'Demo administrator'),email:email.trim()||`${role}@medq.demo`});};
 return <main className="auth-page"><section className="auth-frame"><div className="auth-story"><Link className="auth-brand" to="/"><span><HeartPulse size={22}/></span><b>MedQ</b></Link><div className="auth-story-copy"><div className="auth-eyebrow"><i/> CLINICAL OPERATIONS <span>·</span> HUMAN-CENTRED CARE</div><h1>{signup?'Care starts with a better connection.':'Thoughtful care, clearer at every step.'}</h1><p>One connected workspace for patients, care teams, and the people who keep the OPD moving.</p><div className="auth-benefits"><span><ShieldCheck size={16}/> Clinician-led decisions</span><span><ActivityIcon/> Clearer patient flow</span><span><HeartPulse size={16}/> Care with context</span></div></div><ClinicalHero/><div className="auth-story-foot">MEDQ <span>·</span> CLINICAL DECISION SUPPORT</div></div>
  <div className="auth-panel"><div className="auth-panel-top"><span className="lock-badge"><LockKeyhole size={17}/></span><span>SECURE WORKSPACE</span></div><div className="auth-heading"><h2>{signup?'Create your profile':'Welcome to MedQ'}</h2><p>{signup?'Choose a role to preview the right workspace.':'Sign in to continue to your care workspace.'}</p></div>
   <form className="auth-form" onSubmit={submit}>
    <div className="role-picker" aria-label="Choose demo role">{roleOptions.map(opt=><button type="button" key={opt.id} className={role===opt.id?'selected':''} onClick={()=>setRole(opt.id)}><opt.icon size={16}/><span>{opt.label}</span></button>)}</div>
    <div className="role-caption"><span>{roleOptions.find(r=>r.id===role)?.detail}</span><span className="auth-demo-tag"><i/> Demo access</span></div>
    {signup&&<label className="auth-field"><span>Display name</span><div><UserRound size={17}/><input autoComplete="name" value={name} onChange={e=>setName(e.target.value)} placeholder="Your name"/></div></label>}
    <label className="auth-field"><span>Email</span><div><Mail size={17}/><input type="email" autoComplete="email" value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@example.com"/></div></label>
    {!signup&&<label className="auth-field"><span>Password</span><div><LockKeyhole size={17}/><input type={showPassword?'text':'password'} autoComplete="current-password" value={password} onChange={e=>setPassword(e.target.value)} placeholder="Your password"/><button type="button" className="show-password" aria-label={showPassword?'Hide password':'Show password'} onClick={()=>setShowPassword(!showPassword)}>{showPassword?<EyeOff size={16}/>:<Eye size={16}/>}</button></div></label>}
    {error&&<div className="auth-error" role="alert">{error}</div>}
    <button className="auth-submit" type="submit">{signup?'Create account':'Sign in'} <ArrowRight size={16}/></button>
   </form>
   <div className="auth-or"><span/>DEMO PREVIEW<span/></div>
   <button className="auth-demo-button" type="button" onClick={demo}>{signup?`Create demo ${role} profile`:`Continue as ${role} demo`}<ArrowRight size={15}/></button>
   <div className="auth-honesty"><ShieldCheck size={16}/><p><b>Demo mode only.</b> Secure sign-in and account creation need a connected authentication backend. Demo profiles are kept in this browser session; passwords are never stored.</p></div>
   <div className="auth-switch">{signup?'Already have a profile?':'New to MedQ?'} <Link to={signup?'/login':'/create-account'}>{signup?'Sign in':'Create demo profile'}</Link></div>
   <div className="auth-legal">AI is decision support for qualified clinical staff. Not for standalone diagnosis or treatment.</div>
  </div></section><div className="auth-bottom-note">MEDQ · RESPONSIVE OPD TRIAGE DEMONSTRATION</div></main>
}
function ActivityIcon(){return <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M3 12h4l3-8 4 16 3-8h4"/></svg>}
