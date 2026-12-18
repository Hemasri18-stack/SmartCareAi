import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Eye, EyeOff, HeartPulse, LockKeyhole, Mail, ShieldCheck } from 'lucide-react';
import ClinicalHero from '../components/ClinicalHero.jsx';
import './auth-screen.css';

export default function AuthScreen({ onDemoLogin }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [visible, setVisible] = useState(false);
  const [role, setRole] = useState('patient');
  const [error, setError] = useState('');
  const submit = event => {
    event.preventDefault();
    if (!email.trim() || !password) { setError('Enter your email and password to continue.'); return; }
    onDemoLogin({ id: 'demo-user', name: email.trim().split('@')[0] || 'Demo User', email: email.trim(), role, authType: 'demo' });
  };
  return <main className="auth-page"><section className="auth-frame">
    <aside className="auth-story"><Link className="auth-brand" to="/login"><span><HeartPulse size={22}/></span><b>MedQ</b></Link>
      <div className="auth-story-copy"><div className="auth-eyebrow"><i/> CARE, CONNECTED</div><h1>Better care starts with a clearer connection.</h1><p>A thoughtful workspace for patients and care teams, built around the moments that matter.</p><div className="auth-benefits"><span><ShieldCheck size={17}/> Care team workspace</span><span><HeartPulse size={17}/> People-first healthcare</span></div></div>
      <ClinicalHero/><div className="auth-story-foot">MEDQ <span>·</span> CARE, IN GOOD HANDS</div>
    </aside>
    <section className="auth-panel"><div className="auth-panel-top"><span className="lock-badge"><LockKeyhole size={17}/></span><span>DEMONSTRATION ACCESS</span></div>
      <div className="auth-heading"><h2>Welcome to MedQ</h2><p>Enter any email and password to open the demonstration.</p></div>
      <form className="auth-form" onSubmit={submit}>
        <fieldset className="auth-account-type"><legend>Demonstration role</legend><div className="auth-role-picker">{[['patient','Patient / User'],['nurse','Nurse'],['doctor','Doctor']].map(([key,label])=><button key={key} type="button" className={role===key?'selected':''} aria-pressed={role===key} onClick={()=>setRole(key)}>{label}</button>)}</div></fieldset>
        <label className="auth-field"><span>Email address</span><div><Mail size={17}/><input type="email" autoComplete="username" value={email} onChange={e=>{setEmail(e.target.value);setError('')}} placeholder="you@example.com"/></div></label>
        <label className="auth-field"><span>Password</span><div><LockKeyhole size={17}/><input type={visible?'text':'password'} autoComplete="current-password" value={password} onChange={e=>{setPassword(e.target.value);setError('')}} placeholder="Enter any password"/><button className="auth-link-button" type="button" aria-label={visible?'Hide password':'Show password'} onClick={()=>setVisible(v=>!v)}>{visible?<EyeOff size={16}/>:<Eye size={16}/>}</button></div></label>
        {error&&<div className="auth-error" role="alert">{error}</div>}
        <button className="auth-submit" type="submit">Sign in <ArrowRight size={16}/></button>
      </form>
      <div className="auth-honesty"><ShieldCheck size={16}/><p><b>Demonstration only.</b> This page does not verify credentials or provide secure authentication. Do not enter a real password.</p></div>
      <div className="auth-legal">AI is decision support for qualified clinical staff. Not for standalone diagnosis or treatment.</div>
    </section>
  </section><div className="auth-bottom-note">MEDQ · DEMONSTRATION MODE</div></main>;
}
