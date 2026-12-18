import { useEffect, useRef, useState } from 'react';
import { AlertTriangle, Languages, MessageCircle, Mic, MicOff, Send, ShieldAlert, UserRound, Volume2 } from 'lucide-react';
import { apiConfigured, assessmentSessionService } from '../services/api.js';
import './ConversationalTriage.css';

const languageOptions = [['en', 'English'], ['ta', 'தமிழ் (Tamil)'], ['te', 'తెలుగు (Telugu)']];
const speechLocales = { en: 'en-IN', ta: 'ta-IN', te: 'te-IN' };
const CONVERSATION_STORAGE_KEY = 'medq-assessment-session-v1';
const greeting = {
  en: 'What problem are you experiencing today? Please describe it in your own words.',
  ta: 'இன்று உங்களுக்கு என்ன பிரச்சனை உள்ளது? உங்கள் சொற்களில் விவரிக்கவும்.',
  te: 'ఈ రోజు మీకు ఏ సమస్య ఉంది? మీ మాటల్లో వివరించండి.',
};
const questionCopy = {
  severity: {
    en: 'How severe is it: mild, moderate, or severe? If there is pain, give a score from 0 to 10.',
    ta: 'இதன் தீவிரம் குறைவா, மிதமா அல்லது அதிகமா? வலி இருந்தால் 0 முதல் 10 வரை மதிப்பிடவும்.',
    te: 'ఇది ఎంత తీవ్రంగా ఉంది: తక్కువ, మధ్యస్థం లేదా ఎక్కువ? నొప్పి ఉంటే 0 నుంచి 10 వరకు చెప్పండి.',
  },
  onset: { en: 'When did it begin? Did it start suddenly or gradually?', ta: 'இது எப்போது தொடங்கியது? திடீரெனவா அல்லது மெதுவாகவா?', te: 'ఇది ఎప్పుడు ప్రారంభమైంది? అకస్మాత్తుగా లేదా క్రమంగా ప్రారంభమైందా?' },
  duration: { en: 'How long have you had these symptoms?', ta: 'இந்த அறிகுறிகள் எவ்வளவு நேரமாக அல்லது நாட்களாக உள்ளன?', te: 'ఈ లక్షణాలు ఎంతసేపటి నుంచి లేదా ఎన్ని రోజులుగా ఉన్నాయి?' },
  breathing: { en: 'Are you having difficulty breathing right now?', ta: 'இப்போது உங்களுக்கு மூச்சு விடுவதில் சிரமம் உள்ளதா?', te: 'ఇప్పుడు మీకు శ్వాస తీసుకోవడంలో ఇబ్బంది ఉందా?' },
  location: { en: 'Where exactly do you feel the discomfort?', ta: 'அசௌகரியம் சரியாக எந்த இடத்தில் உள்ளது?', te: 'అసౌకర్యం ఖచ్చితంగా ఎక్కడ ఉంది?' },
  spreading: { en: 'Does the discomfort spread to another area?', ta: 'இந்த அசௌகரியம் வேறு பகுதிக்கு பரவுகிறதா?', te: 'ఈ అసౌకర్యం మరొక ప్రాంతానికి వ్యాపిస్తుందా?' },
  faint: { en: 'Have you felt faint, unusually dizzy, or lost consciousness?', ta: 'மயக்கம், அதிகமான தலைச்சுற்றல் அல்லது சுயநினைவு இழப்பு ஏற்பட்டதா?', te: 'మూర్ఛ, అసాధారణ తలతిరగడం లేదా స్పృహ కోల్పోవడం జరిగిందా?' },
  sweating: { en: 'Have you noticed sweating or nausea with this problem?', ta: 'இந்த பிரச்சனையுடன் வியர்வை அல்லது குமட்டல் உள்ளதா?', te: 'ఈ సమస్యతో పాటు చెమటలు లేదా వికారం ఉన్నాయా?' },
  chills: { en: 'Are you having chills?', ta: 'உங்களுக்கு குளிர் நடுக்கம் உள்ளதா?', te: 'మీకు చలి వణుకు ఉందా?' },
  vomiting: { en: 'Have you had vomiting or diarrhoea?', ta: 'வாந்தி அல்லது வயிற்றுப்போக்கு உள்ளதா?', te: 'వాంతులు లేదా విరేచనాలు ఉన్నాయా?' },
  confusion: { en: 'Have you felt unusually confused, very drowsy, or difficult to wake?', ta: 'அசாதாரண குழப்பம், அதிக தூக்கம் அல்லது எழுப்புவதில் சிரமம் உள்ளதா?', te: 'అసాధారణ గందరగోళం, అధిక నిద్ర లేదా లేపడం కష్టంగా ఉందా?' },
  weakness: { en: 'Have you noticed new weakness, numbness, or difficulty speaking?', ta: 'புதிய பலவீனம், உணர்வின்மை அல்லது பேசுவதில் சிரமம் உள்ளதா?', te: 'కొత్త బలహీనత, తిమ్మిరి లేదా మాట్లాడటంలో ఇబ్బంది ఉందా?' },
  sudden: { en: 'Did the headache begin suddenly or gradually?', ta: 'தலைவலி திடீரெனவா அல்லது மெதுவாகவா தொடங்கியது?', te: 'తలనొప్పి అకస్మాత్తుగా లేదా క్రమంగా ప్రారంభమైందా?' },
  vision: { en: 'Have you noticed any change in your vision?', ta: 'உங்கள் பார்வையில் ஏதேனும் மாற்றம் உள்ளதா?', te: 'మీ చూపులో ఏదైనా మార్పు గమనించారా?' },
  fever: { en: 'Have you noticed a fever?', ta: 'உங்களுக்கு காய்ச்சல் உள்ளதா?', te: 'మీకు జ్వరం ఉందా?' },
  worsening: { en: 'Is the pain getting worse, improving, or staying about the same?', ta: 'வலி அதிகரிக்கிறதா, குறைகிறதா அல்லது அதேபடி உள்ளதா?', te: 'నొప్పి పెరుగుతోందా, తగ్గుతోందా లేదా అలాగే ఉందా?' },
  bowel: { en: 'Have you noticed any change in bowel movements?', ta: 'மலச்செயலில் ஏதேனும் மாற்றம் உள்ளதா?', te: 'మల విసర్జనలో ఏదైనా మార్పు గమనించారా?' },
  associated: { en: 'What other symptoms, if any, are you experiencing?', ta: 'வேறு ஏதேனும் அறிகுறிகள் இருந்தால், அவை என்ன?', te: 'ఇతర లక్షణాలు ఏమైనా ఉంటే, అవి ఏమిటి?' },
  hydration: { en: 'Are you able to drink and pass urine as usual?', ta: 'வழக்கம்போல் தண்ணீர் குடிக்கவும் சிறுநீர் கழிக்கவும் முடிகிறதா?', te: 'సాధారణంగా నీరు తాగడం, మూత్ర విసర్జన చేయడం జరుగుతున్నాయా?' },
  can_speak: { en: 'Can you speak a full sentence without stopping for breath?', ta: 'மூச்சுக்காக நிற்காமல் ஒரு முழு வாக்கியத்தைப் பேச முடியுமா?', te: 'శ్వాస కోసం ఆగకుండా పూర్తి వాక్యం మాట్లాడగలరా?' },
  blue_lips: { en: 'Do your lips or face look blue or grey?', ta: 'உதடுகள் அல்லது முகம் நீலமாக அல்லது சாம்பல் நிறமாக உள்ளதா?', te: 'మీ పెదాలు లేదా ముఖం నీలంగా లేదా బూడిద రంగులో కనిపిస్తున్నాయా?' },
  radiating: { en: 'Does the chest discomfort spread to your arm, jaw, back, or shoulder?', ta: 'மார்பு அசௌகரியம் கை, தாடை, முதுகு அல்லது தோளுக்கு பரவுகிறதா?', te: 'ఛాతి అసౌకర్యం చేయి, దవడ, వీపు లేదా భుజానికి వ్యాపిస్తుందా?' },
  heart_history: { en: 'Have you ever been told you have a heart condition?', ta: 'உங்களுக்கு இதய நோய் இருப்பதாக முன்பு கூறப்பட்டதா?', te: 'మీకు గుండె సంబంధిత వ్యాధి ఉందని ఎప్పుడైనా చెప్పారా?' },
  heart_condition: { en: 'Do you have any ongoing medical conditions?', ta: 'தொடர்ந்து உள்ள வேறு உடல்நலப் பிரச்சனைகள் உள்ளனவா?', te: 'మీకు ప్రస్తుతం ఏవైనా దీర్ఘకాలిక ఆరోగ్య సమస్యలు ఉన్నాయా?' },
  medicines: { en: 'What medicines do you currently take, if any?', ta: 'தற்போது ஏதேனும் மருந்துகள் எடுத்துக்கொள்கிறீர்களா? அவை என்ன?', te: 'ప్రస్తుతం ఏవైనా మందులు వాడుతున్నారా? అవి ఏమిటి?' },
  age: { en: 'How old are you? If this is for a child, please give their age.', ta: 'உங்கள் வயது என்ன? குழந்தைக்காக என்றால் அதன் வயதைக் கூறவும்.', te: 'మీ వయస్సు ఎంత? పిల్లల కోసం అయితే వారి వయస్సు చెప్పండి.' },
};
function localizedQuestion(key, language) {
  return questionCopy[key]?.[language] || questionCopy[key]?.en || questionCopy.severity[language];
}

const questionSets = {
  chest: ['location', 'onset', 'duration', 'breathing', 'spreading', 'faint', 'sweating', 'severity', 'associated'],
  fever: ['onset', 'duration', 'chills', 'vomiting', 'breathing', 'confusion', 'weakness', 'hydration', 'associated'],
  headache: ['onset', 'sudden', 'location', 'duration', 'vomiting', 'vision', 'weakness', 'confusion', 'fever'],
  abdomen: ['location', 'onset', 'duration', 'worsening', 'vomiting', 'fever', 'bowel', 'severity', 'associated'],
  general: ['onset', 'duration', 'severity', 'worsening', 'breathing', 'fever', 'vomiting', 'associated'],
};

function complaintCategory(complaint, language) {
  const value = complaint.toLowerCase();
  const terms = language === 'ta'
    ? { chest: ['மார்பு', 'நெஞ்சு'], fever: ['காய்ச்சல்'], headache: ['தலைவலி', 'தலை வலி'], abdomen: ['வயிறு', 'வயிற்று'] }
    : language === 'te'
      ? { chest: ['ఛాతి', 'గుండె'], fever: ['జ్వరం'], headache: ['తలనొప్పి', 'తల నొప్పి'], abdomen: ['కడుపు', 'ఉదరం'] }
      : { chest: ['chest', 'heart'], fever: ['fever', 'temperature'], headache: ['headache', 'head pain', 'migraine'], abdomen: ['stomach', 'abdominal', 'tummy', 'belly'] };
  for (const [category, words] of Object.entries(terms)) {
    if (words.some(word => value.includes(word))) return category;
  }
  return 'general';
}

function questionAlreadyCovered(key, transcript) {
  const patterns = {
    onset: ['started', 'began', 'since', 'ago', 'நேற்று', 'மணி', 'நாள்', 'முதல்', 'నుంచి', 'గంట', 'రోజు'],
    duration: ['hours', 'days', 'weeks', 'since', 'நேரமாக', 'நாட்களாக', 'வாரமாக', 'గంటలుగా', 'రోజులుగా', 'వారాలుగా'],
    location: ['left side', 'right side', 'upper', 'lower', 'centre', 'center', 'மார்பில்', 'வயிற்றில்', 'இடது', 'வலது', 'ఛాతిలో', 'కడుపులో', 'ఎడమ', 'కుడి'],
    breathing: ['breath', 'breathing', 'short of breath', 'மூச்சு', 'சுவாசம்', 'శ్వాస'],
    spreading: ['spread', 'radiat', 'arm', 'jaw', 'shoulder', 'பரவ', 'கை', 'தோள்', 'చేయి', 'భుజం'],
    faint: ['faint', 'dizz', 'unconscious', 'மயக்கம்', 'தலைச்சுற்றல்', 'మూర్ఛ', 'తలతిరగ'],
    sweating: ['sweat', 'nausea', 'வியர்வை', 'குமட்டல்', 'చెమట', 'వికారం'],
    chills: ['chill', 'shiver', 'நடுக்கம்', 'குளிர்', 'వణుకు', 'చలి'],
    vomiting: ['vomit', 'diarrh', 'nausea', 'வாந்தி', 'வயிற்றுப்போக்கு', 'వాంతి', 'విరేచన'],
    confusion: ['confus', 'drowsy', 'hard to wake', 'குழப்பம்', 'தூக்கம்', 'మత్తు', 'గందరగోళం'],
    weakness: ['weak', 'numb', 'speak', 'பலவீனம்', 'உணர்வின்மை', 'பேசுவதில்', 'బలహీన', 'తిమ్మిరి', 'మాట్లాడట'],
    sudden: ['sudden', 'thunderclap', 'திடீரென', 'அకస్మాత్తు'],
    vision: ['vision', 'blur', 'பார்வை', 'கண்', 'చూపు', 'కంటి'],
    fever: ['fever', 'temperature', 'காய்ச்சல்', 'జ్వరం'],
    worsening: ['worse', 'worsen', 'improv', 'அதிகரிக்க', 'குறைகிற', 'పెరుగుత', 'తగ్గుత'],
    bowel: ['bowel', 'stool', 'constipat', 'மலச்செயல்', 'మల విసర్జన'],
    severity: ['mild', 'moderate', 'severe', 'out of 10', 'தீவிரம்', 'తీవ్రత'],
    associated: ['also', 'along with', 'மற்றும்', 'உடன்', 'తో పాటు', 'అలాగే'],
    hydration: ['drink', 'urine', 'water', 'தண்ணீர்', 'சிறுநீர்', 'నీరు', 'మూత్రం'],
  };
  return (patterns[key] || []).some(value => transcript.toLowerCase().includes(value.toLowerCase()));
}

function nextDemoQuestion(complaint, answers, language) {
  const category = complaintCategory(complaint, language);
  const transcript = [complaint, ...answers.map(item => item.answer)].filter(Boolean).join(' ');
  const answered = new Set(answers.map(item => item.key));
  const next = questionSets[category].find(key => !answered.has(key) && !questionAlreadyCovered(key, transcript));
  return next ? { key: next, text: localizedQuestion(next, language) } : null;
}

function newSessionCredentials() {
  const tokenBytes = new Uint8Array(32);
  window.crypto.getRandomValues(tokenBytes);
  const token = Array.from(tokenBytes, value => value.toString(16).padStart(2, '0')).join('');
  let requestId;
  if (typeof window.crypto.randomUUID === 'function') {
    requestId = window.crypto.randomUUID();
  } else {
    const bytes = new Uint8Array(16);
    window.crypto.getRandomValues(bytes);
    bytes[6] = (bytes[6] & 0x0f) | 0x40;
    bytes[8] = (bytes[8] & 0x3f) | 0x80;
    const hex = Array.from(bytes, value => value.toString(16).padStart(2, '0')).join('');
    requestId = `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
  }
  return { request_id: requestId, token };
}

export default function ConversationalTriage({
  onAlertCreated, onQueueRefresh, onConversationComplete, onAssessmentReceived,
  patients = [], user,
}) {
  const [language, setLanguage] = useState('en');
  const [selectedPatientId, setSelectedPatientId] = useState(user?.patientId || '');
  const [messages, setMessages] = useState([]);
  const [answer, setAnswer] = useState('');
  const [currentQuestion, setCurrentQuestion] = useState(null);
  const [sessionAccess, setSessionAccess] = useState(null);
  const [sessionStatus, setSessionStatus] = useState('idle');
  const [questionCount, setQuestionCount] = useState(0);
  const [assessment, setAssessment] = useState(null);
  const [assessmentError, setAssessmentError] = useState('');
  const [nurseAlert, setNurseAlert] = useState(null);
  const [demoMode, setDemoMode] = useState(false);
  const [demoComplaint, setDemoComplaint] = useState('');
  const [demoAnswers, setDemoAnswers] = useState([]);
  const [speechVoices, setSpeechVoices] = useState(() => (
    typeof window !== 'undefined' && window.speechSynthesis ? window.speechSynthesis.getVoices() : []
  ));
  const [busy, setBusy] = useState(false);
  const [voiceMode, setVoiceMode] = useState(false);
  const [voiceState, setVoiceState] = useState('idle');
  const [voiceError, setVoiceError] = useState('');
  const [voicePackMissing, setVoicePackMissing] = useState(false);
  const [installingVoicePack, setInstallingVoicePack] = useState(false);
  const voiceModeRef = useRef(false);
  const recognitionRef = useRef(null);
  const speakRef = useRef(null);
  const listenRef = useRef(null);
  const conversationEnded = useRef(false);
  const [voiceSupported] = useState(() => {
    if (typeof window === 'undefined') return false;
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognition || !window.speechSynthesis || !window.SpeechSynthesisUtterance) return false;
    try {
      return 'processLocally' in new Recognition();
    } catch {
      return false;
    }
  });
  const selectedPatient = patients.find(patient => patient.id === selectedPatientId);
  const patientChoices = user?.role === 'patient'
    ? patients.filter(patient => patient.id === user.patientId || patient.email?.toLowerCase() === user.email?.toLowerCase())
    : patients;
  useEffect(() => {
    if (!selectedPatientId && user?.role === 'patient' && patientChoices.length === 1) {
      setSelectedPatientId(patientChoices[0].id);
    }
  }, [patientChoices, selectedPatientId, user?.role]);
  const languageLabel = languageOptions.find(([code]) => code === language)?.[1] || 'Unknown';
  const matchingSpeechVoice = speechVoices.some(voice => (
    voice.lang?.toLowerCase().startsWith((speechLocales[language] || '').slice(0, 2))
  ));
  const canStartVoice = voiceSupported && matchingSpeechVoice;

  const message = (role, text) => setMessages(items => [...items, { role, text, id: `${Date.now()}-${items.length}` }]);
  const assistantReply = (text) => {
    message('assistant', text);
    if (voiceModeRef.current) speakRef.current?.(text);
  };
  const questionFor = (key, chosenLanguage) => localizedQuestion(key, chosenLanguage);
  const isChiefComplaint = currentQuestion?.key === 'chief_complaint';

  useEffect(() => {
    if (!window.speechSynthesis) return undefined;
    const updateVoices = () => setSpeechVoices(window.speechSynthesis.getVoices());
    window.speechSynthesis.addEventListener?.('voiceschanged', updateVoices);
    updateVoices();
    return () => window.speechSynthesis.removeEventListener?.('voiceschanged', updateVoices);
  }, []);

  useEffect(() => {
    if (!apiConfigured) return undefined;
    const stored = window.sessionStorage.getItem(CONVERSATION_STORAGE_KEY);
    if (!stored) return undefined;

    let access;
    try {
      access = JSON.parse(stored);
    } catch (error) {
      setAssessmentError(`Saved conversation credentials could not be read: ${error.message}`);
      return undefined;
    }
    if (!access?.id && access?.request_id && access?.token) return undefined;
    if (!access?.id || !access?.token) {
      setAssessmentError('Saved conversation credentials are incomplete. Start a new assessment.');
      return undefined;
    }
    let cancelled = false;
    assessmentSessionService.get(access.id, access.token).then(({ data }) => {
      if (cancelled) return;
      const timeline = [];
      data.questions.forEach((question, index) => {
        timeline.push({
          role: 'assistant',
          text: question.key === 'chief_complaint'
            ? question.text
            : questionFor(question.key, data.language),
          id: `restore-q-${index}`,
        });
        if (question.response) {
          timeline.push({
            role: 'patient',
            text: question.response.skipped ? '[Skipped]' : question.response.answer,
            id: `restore-a-${index}`,
          });
        }
      });
      if (!data.questions.length && data.interruption_reason) {
        timeline.push({ role: 'assistant', text: data.interruption_reason, id: 'restore-language-review' });
      } else if (data.status !== 'active' && data.interruption_reason) {
        timeline.push({ role: 'assistant', text: data.interruption_reason, id: 'restore-status' });
      }
      setSessionAccess(access);
      setSessionStatus(data.status);
      setQuestionCount(data.question_count);
      setLanguage(data.language);
      setCurrentQuestion(data.current_question);
      setAssessment(data.assessment);
      setNurseAlert(data.nurse_alert);
      setMessages(timeline);
      conversationEnded.current = data.status !== 'active';
      if (data.nurse_alert) onAlertCreated?.(data.nurse_alert);
      if (data.assessment) onAssessmentReceived?.(data.assessment, { language: data.language, sessionId: data.id });
    }).catch(error => {
      if (!cancelled) {
        setAssessmentError(`Saved assessment could not be restored: ${error.message}. Contact a nurse if urgent.`);
      }
    });
    return () => { cancelled = true; };
  }, []);

  useEffect(() => () => {
    voiceModeRef.current = false;
    recognitionRef.current?.abort();
    window.speechSynthesis?.cancel();
  }, []);

  const start = async (startVoice = false) => {
    if (busy) return;
    recognitionRef.current?.abort();
    window.speechSynthesis?.cancel();
    const languageSupported = ['en', 'ta', 'te'].includes(language);
    const hello = greeting[language] || greeting.en;
    if (!apiConfigured) {
      setDemoMode(true);
      setDemoComplaint('');
      setDemoAnswers([]);
      setMessages([{ role: 'assistant', text: hello, id: `demo-greeting-${Date.now()}` }]);
      setAnswer('');
      setCurrentQuestion({ key: 'chief_complaint', text: hello });
      setSessionAccess(null);
      setSessionStatus('active');
      setQuestionCount(1);
      setAssessment(null);
      setAssessmentError('');
      setNurseAlert(null);
      setVoiceState('idle');
      setVoiceError('');
      setVoicePackMissing(false);
      conversationEnded.current = false;
      voiceModeRef.current = Boolean(startVoice && canStartVoice && languageSupported);
      setVoiceMode(voiceModeRef.current);
      if (startVoice && !canStartVoice) {
        voiceModeRef.current = false;
        setVoiceMode(false);
        setVoiceError(matchingSpeechVoice
          ? 'On-device speech recognition is not available in this browser. Use text input instead.'
          : `A speech voice for ${languageLabel} is not available in this browser. Use text input instead.`);
      } else if (voiceModeRef.current) {
        setVoiceState('speaking');
        speakRef.current?.(hello);
      }
      return;
    }
    setDemoMode(false);
    voiceModeRef.current = startVoice && languageSupported;
    setBusy(true);
    setVoiceMode(false);
    setVoiceState('idle');
    setVoiceError('');
    setVoicePackMissing(false);
    setInstallingVoicePack(false);
    conversationEnded.current = false;
    setMessages([]);
    setCurrentQuestion(null);
    setSessionAccess(null);
    setSessionStatus('idle');
    setQuestionCount(0);
    setAssessment(null);
    setAssessmentError('');
    setNurseAlert(null);
    try {
      let credentials;
      const saved = window.sessionStorage.getItem(CONVERSATION_STORAGE_KEY);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (!parsed.id && parsed.request_id && parsed.token) credentials = parsed;
      }
      credentials ||= newSessionCredentials();
      window.sessionStorage.setItem(CONVERSATION_STORAGE_KEY, JSON.stringify(credentials));
      const { data } = await assessmentSessionService.create({
        language,
        first_question_text: hello,
        request_id: credentials.request_id,
        access_token: credentials.token,
      });
      const access = { id: data.id, token: credentials.token };
      window.sessionStorage.setItem(CONVERSATION_STORAGE_KEY, JSON.stringify(access));
      setSessionAccess(access);
      setSessionStatus(data.status);
      setQuestionCount(data.question_count);
      setCurrentQuestion(data.current_question);
      setNurseAlert(data.nurse_alert);
      setMessages([{ role: 'assistant', text: hello, id: `greeting-${Date.now()}` }]);
      conversationEnded.current = data.status !== 'active';
      if (data.nurse_alert) onAlertCreated?.(data.nurse_alert);
      if (voiceModeRef.current && data.status === 'active') {
        setVoiceMode(true);
        setVoiceState('speaking');
        speakRef.current?.(hello);
      }
    } catch (error) {
      setAssessmentError(`Could not start a persistent assessment session: ${error.message}. Contact a nurse if urgent.`);
      voiceModeRef.current = false;
      setVoiceMode(false);
      setSessionStatus('idle');
    } finally {
      setBusy(false);
    }
  };

  const createConversationReview = (answers, status, emergencyRequested) => ({
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    patientId: selectedPatient?.id || null,
    patientName: selectedPatient?.name || (user?.role === 'patient' ? user.name : null) || null,
    visitId: selectedPatient?.latestVisit?.id || selectedPatient?.latestVisit?.visit_id || null,
    language,
    languageLabel,
    originalComplaint: demoComplaint || answers.find(item => item.key === 'chief_complaint')?.answer || messages.find(item => item.role === 'patient')?.text || '',
    answers,
    completionStatus: status,
    emergencyRequested,
    needsNurseReview: true,
    createdAt: new Date().toISOString(),
    source: 'Frontend demonstration; not a clinical assessment',
  });

  const finishDemo = (status, answers = demoAnswers, emergencyRequested = false) => {
    conversationEnded.current = true;
    voiceModeRef.current = false;
    recognitionRef.current?.abort();
    recognitionRef.current = null;
    window.speechSynthesis?.cancel();
    setVoiceMode(false);
    setVoiceState('idle');
    setCurrentQuestion(null);
    setSessionStatus(status);
    setAnswer('');
    assistantReply(status === 'interrupted'
      ? 'Questions stopped. Please alert hospital staff immediately; this demonstration cannot send a real notification or assess clinical risk.'
      : 'The interview is complete. Your reported answers are available for nurse review; this interface has not made a clinical assessment.');
    onConversationComplete?.(createConversationReview(answers, status, emergencyRequested));
  };

  const finishEarly = () => {
    const answers = currentQuestion && !isChiefComplaint
      ? [...demoAnswers, {
        key: currentQuestion.key,
        question: currentQuestion.text || localizedQuestion(currentQuestion.key, language),
        answer: '',
        unanswered: true,
      }]
      : demoAnswers;
    finishDemo('completed', answers);
  };

  const requestImmediateReview = () => {
    if (sessionStatus !== 'active') return;
    const currentComplaint = demoComplaint || messages.find(item => item.role === 'patient')?.text || '';
    const alert = {
      id: `voice-request-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
      urgency: 'urgent',
      source: 'Patient-requested · demonstration',
      reason: 'Patient requested immediate staff review during the voice assessment.',
      complaint: currentComplaint || 'Patient-reported concern not yet recorded',
      patient_id: selectedPatient?.id || null,
      patient_name: selectedPatient?.name || (user?.role === 'patient' ? user.name : null) || null,
      visit_id: selectedPatient?.latestVisit?.id || selectedPatient?.latestVisit?.visit_id || null,
      localOnly: true,
      created_at: new Date().toISOString(),
    };
    setNurseAlert(alert);
    onAlertCreated?.(alert);
    if (demoMode) {
      finishDemo('interrupted', demoAnswers, true);
      return;
    }
    const transcript = messages.filter(item => item.role === 'assistant' || item.role === 'patient').map(item => ({
      key: item.role,
      question: item.role === 'assistant' ? item.text : 'Patient response',
      answer: item.role === 'patient' ? item.text : '',
      skipped: false,
    }));
    conversationEnded.current = true;
    voiceModeRef.current = false;
    recognitionRef.current?.abort();
    recognitionRef.current = null;
    window.speechSynthesis?.cancel();
    setVoiceMode(false);
    setVoiceState('idle');
    setCurrentQuestion(null);
    setSessionStatus('interrupted');
    assistantReply('Questions stopped. Please alert hospital staff immediately; the local request does not replace the connected clinical service.');
    onConversationComplete?.(createConversationReview(transcript, 'interrupted', true));
  };

  const submitAnswer = async (skipped = false, spokenAnswer = null) => {
    const currentText = spokenAnswer === null ? answer.trim() : spokenAnswer.trim();
    if (busy || (!isChiefComplaint && !skipped && !currentText)) return;
    if (demoMode) {
      if (!currentQuestion) {
        setAssessmentError('No unanswered question is available. Start a new assessment or contact a nurse.');
        return;
      }
      if (isChiefComplaint && !currentText) return;
      setAssessmentError('');
      setAnswer('');
      if (isChiefComplaint) {
        const complaintEntry = {
          key: 'chief_complaint',
          question: currentQuestion.text,
          answer: currentText,
          skipped: false,
        };
        const nextAnswers = [complaintEntry];
        setDemoComplaint(currentText);
        setDemoAnswers(nextAnswers);
        message('patient', currentText);
        const next = nextDemoQuestion(currentText, nextAnswers, language);
        if (!next) {
          finishDemo('completed', nextAnswers);
          return;
        }
        setQuestionCount(2);
        setCurrentQuestion(next);
        assistantReply(next.text);
        return;
      }
      const currentEntry = {
        key: currentQuestion.key,
        question: currentQuestion.text || localizedQuestion(currentQuestion.key, language),
        answer: skipped ? '' : currentText,
        skipped,
      };
      const nextAnswers = [...demoAnswers, currentEntry];
      setDemoAnswers(nextAnswers);
      message('patient', skipped ? '[Skipped]' : currentText);
      const next = questionCount < 10
        ? nextDemoQuestion(demoComplaint, nextAnswers, language)
        : null;
      if (!next) {
        finishDemo('completed', nextAnswers);
        return;
      }
      setQuestionCount(count => count + 1);
      setCurrentQuestion(next);
      assistantReply(next.text);
      return;
    }
    if (!sessionAccess) {
      setAssessmentError('No persistent assessment session is available. Start a new session or contact a nurse.');
      return;
    }
    if (!currentQuestion) {
      setAssessmentError('No unanswered question is available. Start a new session or contact a nurse.');
      return;
    }
    setBusy(true);
    setAssessmentError('');
    const isInitialComplaint = isChiefComplaint;
    if (isInitialComplaint && !currentText) {
      setBusy(false);
      return;
    }
    try {
      const { data } = await assessmentSessionService.answer(
        sessionAccess.id,
        sessionAccess.token,
        {
          question_key: currentQuestion.key,
          answer: skipped ? null : currentText,
          skipped,
        },
      );
      const submittedText = skipped ? '[Skipped]' : currentText;
      message('patient', submittedText);
      setAnswer('');
      setQuestionCount(data.question_count);
      setSessionStatus(data.status);
      setCurrentQuestion(data.current_question);
      setAssessment(data.assessment);
      setNurseAlert(data.nurse_alert);
      if (data.nurse_alert) onAlertCreated?.(data.nurse_alert);
      if (data.assessment) onAssessmentReceived?.(data.assessment, { language, sessionId: sessionAccess.id });
      onQueueRefresh?.();
      if (data.status === 'active' && data.current_question) {
        assistantReply(
          data.current_question.key === 'chief_complaint'
            ? data.current_question.text
            : questionFor(data.current_question.key, language),
        );
      } else {
        conversationEnded.current = true;
        assistantReply(
          data.interruption_reason
          || (data.status === 'completed'
            ? 'The assessment questions are complete. A clinician must review the rule-based result.'
            : 'Routine questions have stopped. Please contact a nurse for immediate review.'),
        );
      }
    } catch (error) {
      setAnswer(currentText);
      setAssessmentError(`The answer could not be saved or assessed: ${error.message}. Do not rely on this chat; contact a nurse.`);
    } finally {
      setBusy(false);
    }
  };

  const speakAssistant = (text) => {
    if (!window.speechSynthesis || !voiceModeRef.current) return;
    const locale = speechLocales[language] || 'en-IN';
    const selectedVoice = speechVoices.find(voice => voice.lang?.toLowerCase().startsWith(locale.slice(0, 2)));
    if (!selectedVoice) {
      voiceModeRef.current = false;
      setVoiceMode(false);
      setVoiceError(`Speech output for ${languageLabel} is unavailable in this browser. Continue using text.`);
      setVoiceState('error');
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new window.SpeechSynthesisUtterance(text);
    utterance.lang = locale;
    utterance.voice = selectedVoice;
    utterance.onstart = () => setVoiceState('speaking');
    utterance.onend = () => {
      if (voiceModeRef.current && !conversationEnded.current) {
        window.setTimeout(() => listenRef.current?.(), 300);
      } else {
        setVoiceState('idle');
      }
    };
    utterance.onerror = () => {
      setVoiceError('Speech output is unavailable. Switch to text or read the prompt on screen.');
      setVoiceState('error');
    };
    window.speechSynthesis.speak(utterance);
  };
  speakRef.current = speakAssistant;

  const listenForPatient = async () => {
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognition || !voiceModeRef.current || conversationEnded.current) return;
    const locale = speechLocales[language] || 'en-IN';
    if (typeof Recognition.available === 'function') {
      try {
        const availability = await Recognition.available({ langs: [locale], processLocally: true });
        if (availability !== 'available') {
          setVoicePackMissing(typeof Recognition.install === 'function');
          setVoiceError(`On-device speech for ${languageOptions.find(([code]) => code === language)?.[1] || 'this language'} is not installed.`);
          setVoiceState('error');
          return;
        }
      } catch (error) {
        setVoiceError(`Could not check on-device speech availability: ${error.message}`);
        setVoiceState('error');
        return;
      }
    }
    if (!voiceModeRef.current || conversationEnded.current) return;
    let recognition;
    try {
      recognition = new Recognition();
      if (!('processLocally' in recognition)) {
        setVoiceError('This browser cannot confirm on-device speech recognition. Use text input to protect patient privacy.');
        voiceModeRef.current = false;
        setVoiceMode(false);
        setVoiceState('error');
        return;
      }
      recognition.processLocally = true;
      recognition.lang = locale;
      recognition.interimResults = false;
      recognition.continuous = false;
      recognitionRef.current = recognition;
      setVoiceState('listening');
      setVoiceError('');
      recognition.onresult = event => {
        const transcript = event.results?.[0]?.[0]?.transcript?.trim();
        if (!transcript) {
          setVoiceError('I did not catch that. Tap “Speak now” and try again, or switch to text.');
          setVoiceState('idle');
          return;
        }
        setAnswer(transcript);
      };
      recognition.onerror = event => {
        const message = event.error === 'language-not-supported'
          ? 'On-device speech recognition is not installed for this language.'
          : event.error === 'not-allowed' || event.error === 'service-not-allowed'
            ? 'Microphone access was not allowed. Enable it in the browser or switch to text.'
            : `Speech recognition stopped (${event.error}). Tap “Speak now” to try again, or switch to text.`;
        setVoiceError(message);
        if (event.error === 'language-not-supported') setVoicePackMissing(typeof Recognition.install === 'function');
        setVoiceState('error');
        if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
          voiceModeRef.current = false;
          setVoiceMode(false);
        }
      };
      recognition.onend = () => {
        if (recognitionRef.current === recognition) recognitionRef.current = null;
        setVoiceState(current => current === 'listening' ? 'idle' : current);
      };
      recognition.start();
    } catch (error) {
      recognitionRef.current = null;
      setVoiceError(`Could not start on-device speech recognition: ${error.message}`);
      setVoiceState('error');
    }
  };
  listenRef.current = listenForPatient;

  const installVoicePack = async () => {
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognition || typeof Recognition.install !== 'function') return;
    setInstallingVoicePack(true);
    setVoiceError('');
    try {
      const installed = await Recognition.install({
        langs: [speechLocales[language] || 'en-IN'],
        processLocally: true,
      });
      if (!installed) {
        setVoiceError('The browser could not install this on-device speech language. Use text input instead.');
        return;
      }
      setVoicePackMissing(false);
      setVoiceState('idle');
      setVoiceError('On-device speech is ready. Tap “Speak now” to continue.');
    } catch (error) {
      setVoiceError(`Could not install on-device speech: ${error.message}. Use text input instead.`);
    } finally {
      setInstallingVoicePack(false);
    }
  };

  const stopVoice = () => {
    voiceModeRef.current = false;
    setVoiceMode(false);
    setVoiceState('idle');
    recognitionRef.current?.abort();
    recognitionRef.current = null;
    window.speechSynthesis?.cancel();
  };

  const dictate = () => {
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognition) {
      setAssessmentError('Speech recognition is not available in this browser. Type the patient’s answer or use a supported browser.');
      return;
    }
    const recognition = new Recognition();
    if (!('processLocally' in recognition)) {
      setAssessmentError('This browser cannot confirm on-device speech recognition. Type the patient’s answer to protect privacy.');
      return;
    }
    recognition.processLocally = true;
    recognition.lang = speechLocales[language] || 'en-IN';
    recognition.interimResults = false;
    recognition.onresult = event => setAnswer(event.results[0][0].transcript);
    recognition.onerror = event => setAssessmentError(`Speech recognition failed: ${event.error}. Type the answer instead.`);
    recognition.start();
  };

  const activeQuestion = Boolean(currentQuestion && !isChiefComplaint);
  const emergency = nurseAlert?.urgency === 'emergency';
  const alertLanguage = languageOptions.find(([code]) => code === nurseAlert?.language)?.[1] || nurseAlert?.language || 'Unknown';
  const conversationComplete = ['completed', 'interrupted', 'nurse_review'].includes(sessionStatus);
  const voiceStatus = {
    speaking: 'MedQ is speaking. You can listen to the question.',
    listening: 'Listening. Please speak naturally after the question.',
    processing: 'MedQ is checking your answer.',
    error: 'Voice is paused. Review the message below, then try again or switch to typing.',
    idle: 'Voice conversation is ready.',
  }[voiceState] || 'Voice conversation is ready.';
  const demoSummary = demoAnswers;

  return (
    <div className="conversation-page">
      <div className="page-intro"><div><div className="eyebrow">PATIENT VOICE INTAKE</div><h1>AI Voice Assistant</h1><p>Structured, complaint-guided questions in English, Tamil, or Telugu, with text fallback and nurse review.</p></div></div>
      <div className="notice-banner safety-banner"><ShieldAlert size={20}/><span><b>{apiConfigured?'Connected assessment service · clinician review required':'Demonstration conversation · no clinical assessment'}</b><small>{apiConfigured?'The existing assessment service controls question flow and safety escalation. Voice runs on-device only where supported.':'This is scripted adaptive intake, not an AI diagnostic system. Answers remain in this page session; no real alert, translation service, or backend assessment is connected.'} If you need immediate help, alert hospital staff in person now.</small></span><span className={`tag ${apiConfigured?'green':'orange'}`}>{apiConfigured?'BACKEND CONNECTED':'DEMO ONLY'}</span></div>

      <section className={`conversation-alert ${emergency ? 'is-emergency' : ''}`} aria-live="assertive">
        {nurseAlert ? <>
          <div className="conversation-alert-icon"><AlertTriangle size={32}/></div>
          <div className="conversation-alert-copy">
            <strong>{emergency ? 'EMERGENCY — NURSE NOW' : nurseAlert.urgency === 'urgent' ? 'URGENT — CLINICAL REVIEW' : 'NURSE REVIEW REQUIRED'}</strong>
            <p>{nurseAlert.reason}</p>
            <small>{nurseAlert.localOnly ? 'Local demonstration event only; staff on another device were not notified.' : `Alert returned by the connected service · ${alertLanguage}`}</small>
          </div>
        </> : <div className="conversation-safe-note"><MessageCircle size={20}/><span>Ask one question at a time. Skipped answers remain unanswered; they are never treated as “no.”</span></div>}
      </section>

      <section className="card conversation-card">
        <div className="conversation-toolbar">
          <div><h2>AI Voice Assistant</h2><p>{apiConfigured?'Responses use the connected assessment session.':'Responses and nurse-review summaries remain in React memory for this page session only.'}</p></div>
          <div className="conversation-controls">
            {patientChoices.length>0&&<label className="conversation-language"><UserRound size={16}/><select value={selectedPatientId} disabled={sessionStatus==='active'||busy} onChange={event=>setSelectedPatientId(event.target.value)} aria-label="Demonstration patient"><option value="">No patient selected</option>{patientChoices.map(patient=><option key={patient.id} value={patient.id}>{patient.id} · {patient.name}</option>)}</select></label>}
            <label className="conversation-language"><Languages size={16}/><select value={language} disabled={sessionStatus==='active'||busy} onChange={event => setLanguage(event.target.value)} aria-label="Conversation language">{languageOptions.map(([code, label])=><option key={code} value={code}>{label}</option>)}</select></label>
          </div>
        </div>
        {!messages.length ? <div className="conversation-start"><p>Select a language and start the structured interview. Browser speech is available only when both an on-device recognition language and a matching speech voice are available; text entry always remains available.</p><div className="conversation-start-actions">{voiceSupported&&<button className="button primary" type="button" disabled={busy||!canStartVoice} title={!canStartVoice?`Speech voice for ${languageLabel} is unavailable`:''} onClick={()=>void start(true)}><Mic size={16}/> Start talking</button>}<button className={`button ${canStartVoice?'secondary':'primary'}`} type="button" disabled={busy} onClick={()=>void start(false)}><MessageCircle size={16}/> {canStartVoice?'Use text instead':'Start with text'}</button></div>{voiceSupported&&!canStartVoice&&<small className="conversation-capability-note">Voice output for {languageLabel} is unavailable in this browser. You can continue by typing.</small>}{!voiceSupported&&<small className="conversation-capability-note">On-device speech recognition is not supported here. Use text input.</small>}</div> : <>
          <div className="conversation-messages" aria-live="polite">
            {messages.map(item=><div key={item.id} className={`conversation-message ${item.role}`}><span>{item.role==='assistant'?'MedQ':'You'}</span><p>{item.text}</p></div>)}
            {busy&&<div className="conversation-thinking">Checking the connected safety rules…</div>}
          </div>
        {sessionStatus === 'active' && questionCount > 0 && <div className="conversation-question-progress" role="status">Question {questionCount} of 10</div>}
        {sessionStatus === 'active'&&<div className="conversation-immediate-help" role="note"><span><b>Need immediate help?</b> Stop the interview and alert hospital staff in person. The button below creates only a local review request; it does not detect emergencies.</span><button type="button" className="button danger" onClick={requestImmediateReview}><AlertTriangle size={15}/> Request immediate staff review</button></div>}
        {voiceMode ? <div className={`voice-panel voice-${voiceState}`} aria-live="polite">
            <div className="voice-status-icon">{voiceState==='listening'?<Mic size={22}/>:voiceState==='speaking'?<Volume2 size={22}/>:voiceState==='error'?<MicOff size={22}/>:<MessageCircle size={22}/>}</div>
            <div className="voice-status-copy"><strong>{conversationComplete?'Conversation complete':voiceState==='listening'?'Listening to you':voiceState==='speaking'?'MedQ is speaking':voiceState==='processing'?'Working on your answer':'Talk directly to MedQ'}</strong><p>{conversationComplete?'MedQ has stopped listening. Call a nurse if you are concerned.':voiceStatus}</p>{voiceError&&<small>{voiceError}</small>}</div>
            {voicePackMissing&&<div className="voice-pack-notice"><span>On-device speech needs a language pack on this browser. You can install it locally or continue by typing.</span><button type="button" className="button secondary" onClick={installVoicePack} disabled={installingVoicePack}>{installingVoicePack?'Installing on-device speech…':'Install on-device speech'}</button></div>}
          {!conversationComplete&&voiceState!=='speaking'&&voiceState!=='listening'&&<form className="conversation-reply" onSubmit={event=>{event.preventDefault();void submitAnswer();}}>
            <input value={answer} onChange={event=>setAnswer(event.target.value)} placeholder={isChiefComplaint?'Type or correct your complaint…':'Review or correct the recognized answer…'} aria-label="Review your response" disabled={busy}/>
            <button type="submit" className="button primary" disabled={busy||!answer.trim()}><Send size={15}/> Confirm answer</button>
            {!isChiefComplaint&&<button type="button" className="button secondary" disabled={busy} onClick={()=>void submitAnswer(true)}>Skip</button>}
          </form>}
            {!conversationComplete&&voiceState!=='speaking'&&voiceState!=='processing'&&voiceState!=='listening'&&<button type="button" className="button primary" onClick={()=>listenRef.current?.()}><Mic size={15}/> Speak now</button>}
            <button type="button" className="button secondary" onClick={stopVoice}>Switch to text</button>
            {conversationComplete&&<button type="button" className="button primary" onClick={()=>void start(canStartVoice)}>Start another conversation</button>}
          </div> : activeQuestion || isChiefComplaint ? <form className="conversation-reply" onSubmit={event=>{event.preventDefault();void submitAnswer();}}>
            <input value={answer} onChange={event=>setAnswer(event.target.value)} placeholder={isChiefComplaint?'Type your complaint…':'Type your answer…'} aria-label="Your response" disabled={busy}/>
              <button type="button" className="icon-button" disabled={!voiceSupported} onClick={dictate} aria-label="Speak your response" title={voiceSupported?'Dictate response using on-device recognition':'On-device speech recognition is not supported'}><Mic size={18}/></button>
            <button type="submit" className="button primary" disabled={busy||!answer.trim()}><Send size={15}/> Send</button>
            {!isChiefComplaint&&<button type="button" className="button secondary" disabled={busy} onClick={()=>void submitAnswer(true)}>Skip</button>}
            </form> : <div className="conversation-finish-actions">{demoMode&&sessionStatus==='active'&&<button className="button secondary" type="button" onClick={finishEarly}>Finish and send to nurse review</button>}<button className="button secondary conversation-restart" type="button" onClick={()=>void start(false)}>Start another conversation</button></div>}
        {demoMode&&sessionStatus==='active'&&!isChiefComplaint&&<div className="conversation-early-finish"><button className="button secondary" type="button" onClick={finishEarly}>Finish interview early</button></div>}
        </>}
      </section>

      {demoMode&&conversationComplete&&<section className="card conversation-summary">
        <div><h2>Conversation summary · nurse review required</h2><p>Patient-reported information only. No diagnosis or clinical priority was generated.</p></div>
        <dl><div><dt>Original complaint</dt><dd>{demoComplaint||'Not provided'}</dd></div><div><dt>Selected language</dt><dd>{languageLabel}</dd></div><div><dt>Interview status</dt><dd>{sessionStatus==='interrupted'?'Interrupted for immediate staff review':'Completed'}</dd></div><div><dt>Emergency indicator</dt><dd>{nurseAlert?'Patient-requested staff review':'No automated emergency assessment is available'}</dd></div></dl>
        <ol>{demoSummary.map((item,index)=><li key={`${item.key}-${index}`}><b>{item.question}</b><span>{item.skipped?'Not answered · skipped':item.answer||'Not answered'}</span></li>)}</ol>
      </section>}

      {(assessment || assessmentError) && <section className={`card conversation-result ${Number(assessment?.triage_level)<=2?'danger':''}`}>
        <h2>{Number(assessment?.triage_level)<=2?'Emergency escalation':assessment?'Rule-engine assessment':'Assessment unavailable'}</h2>
        {assessment&&<p><b>{assessment.triage_level==='ABSTAIN'?'Send to nurse — cannot assess':`Triage level ${assessment.triage_level}`}</b>{assessment.department?` · ${assessment.department}`:''}. This is an uncalibrated rule-based result and must be confirmed by clinical staff.</p>}
        {assessmentError&&<p className="alert-delivery-error">{assessmentError}</p>}
        {assessment?.override_reasons?.length>0&&<p>{assessment.override_reasons.join('; ')}</p>}
      </section>}
    </div>
  );
}
