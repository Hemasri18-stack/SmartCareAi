import { motion, useReducedMotion } from 'framer-motion';
import { Activity, HeartPulse, Stethoscope, UserRound } from 'lucide-react';

export default function ClinicalHero(){
  const reduce=useReducedMotion();
  const float=(delay=0)=>reduce?{}:{y:[0,-9,0],transition:{duration:4.5,delay,repeat:Infinity,ease:'easeInOut'}};
  return <div className="clinical-hero" aria-label="Illustration of a doctor caring for a patient">
    <div className="hero-glow"/><div className="hero-orbit orbit-one"/><div className="hero-orbit orbit-two"/>
    <motion.div className="hero-doctor" animate={reduce?{}:{y:[0,-5,0]}} transition={{duration:3.6,repeat:Infinity,ease:'easeInOut'}}>
      <svg viewBox="0 0 280 290" role="img" aria-label="Doctor with stethoscope">
        <defs><linearGradient id="coat" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#fff"/><stop offset="1" stopColor="#dcecf6"/></linearGradient><linearGradient id="scrub" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#258f91"/><stop offset="1" stopColor="#55b7b2"/></linearGradient></defs>
        <ellipse cx="140" cy="270" rx="78" ry="13" fill="#183f5440"/>
        <path d="M71 274c4-43 18-74 50-82h39c33 8 47 39 50 82" fill="url(#coat)" stroke="#c7dce8" strokeWidth="3"/>
        <path d="M119 194l21 29 21-29-7-20h-29z" fill="url(#scrub)"/>
        <path d="M122 211l18 19-20 27-20-42 13-17zM158 211l-18 19 20 27 20-42-13-17z" fill="#f7fcff" stroke="#d3e4eb" strokeWidth="2"/>
        <path d="M122 127c0-30 8-47 18-47s18 17 18 47v49h-36z" fill="#e6a77e"/>
        <ellipse cx="140" cy="118" rx="42" ry="51" fill="#efbc98"/>
        <path d="M98 119c-4-47 12-70 46-70 30 0 46 22 41 60l-11-25c-18 2-35-7-46-17-5 16-15 28-30 34z" fill="#34404f"/>
        <path d="M109 115q9-8 18 0M153 115q9-8 18 0" fill="none" stroke="#744d44" strokeWidth="3" strokeLinecap="round"/>
        <path d="M132 139q8 7 16 0" fill="none" stroke="#b96b68" strokeWidth="3" strokeLinecap="round"/>
        <path d="M125 190q15 16 30 0" fill="none" stroke="#258f91" strokeWidth="5" strokeLinecap="round"/>
        <path d="M125 190v36q0 18 15 18t15-18v-18" fill="none" stroke="#258f91" strokeWidth="5" strokeLinecap="round"/>
        <circle cx="155" cy="208" r="7" fill="#e4b35d" stroke="#fff" strokeWidth="3"/>
        <path d="M111 208l-15 57M169 208l14 57" stroke="#fff" strokeWidth="7" strokeLinecap="round"/>
        <rect x="166" y="225" width="16" height="23" rx="4" fill="#8fc9e8"/>
      </svg>
    </motion.div>
    <motion.div className="float-card float-steth" animate={float(.2)}><Stethoscope size={17}/><span>Care team</span></motion.div>
    <motion.div className="float-card float-heart" animate={float(.8)}><HeartPulse size={18}/><span>Patient first</span></motion.div>
    <motion.div className="float-card float-patient" animate={float(.5)}><UserRound size={17}/><span>Clinical review</span></motion.div>
    <motion.div className="float-card float-pulse" animate={float(1.1)}><Activity size={17}/><span>Safer flow</span></motion.div>
  </div>
}
