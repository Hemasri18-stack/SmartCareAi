import { useEffect, useRef, useState } from 'react';
import { AlertTriangle, Languages, MessageCircle, Mic, MicOff, Send, ShieldAlert, Volume2 } from 'lucide-react';
import { apiConfigured, nurseAlertService, triageService } from '../services/api.js';
import './ConversationalTriage.css';

const languageOptions = [
  ['en', 'English'], ['hi', 'Hindi'], ['hinglish', 'Hinglish'],
  ['bn', 'Bengali'], ['ta', 'Tamil'], ['te', 'Telugu'], ['mr', 'Marathi'], ['other', 'Other / interpreter'],
];
const speechLocales = { en: 'en-IN', hi: 'hi-IN', hinglish: 'hi-IN', bn: 'bn-IN', ta: 'ta-IN', te: 'te-IN', mr: 'mr-IN' };
const greeting = {
  en: 'What is bothering you most today? Please describe it in your own words in English. If you need another language, ask a nurse for an interpreter.',
  hi: 'आज आपको सबसे ज़्यादा क्या परेशानी हो रही है? कृपया हिंदी में बताइए। दूसरी भाषा चाहिए तो नर्स से दुभाषिए के लिए कहें।',
  hinglish: 'Aaj aapko sabse zyada kya takleef ho rahi hai? Hindi ya Hinglish mein batayein. Doosri bhasha chahiye to nurse se interpreter maangein.',
};
const questionCopy = {
  severity: ['How severe is it: mild, moderate, or severe? If there is pain, give a score from 0 to 10.', 'यह कितनी तकलीफ़ है: हल्की, मध्यम या गंभीर? दर्द हो तो 0 से 10 तक बताइए।', 'Takleef halki, madhyam ya bahut zyada hai? Dard ho to 0 se 10 tak batayein.'],
  onset: ['When did it start? Did it begin suddenly or gradually?', 'यह कब शुरू हुआ? अचानक या धीरे-धीरे?', 'Yeh kab shuru hua? Achanak ya dheere-dheere?'],
  breathing: ['Are you short of breath now, or finding it hard to breathe?', 'क्या अभी सांस फूल रही है या सांस लेने में कठिनाई है?', 'Kya abhi saans phool rahi hai ya saans lene mein dikkat hai?'],
  can_speak: ['Can you speak a full sentence without stopping for breath?', 'क्या आप बिना सांस रोके पूरा वाक्य बोल पा रहे हैं?', 'Kya aap bina saans roke poora vakya bol pa rahe hain?'],
  blue_lips: ['Do your lips or face look blue or grey?', 'क्या होंठ या चेहरा नीला या धूसर दिख रहा है?', 'Kya hoth ya chehra neela ya grey dikh raha hai?'],
  radiating: ['Does the chest discomfort spread to your arm, jaw, back, or shoulder?', 'क्या सीने की तकलीफ़ बांह, जबड़े, पीठ या कंधे तक जाती है?', 'Kya seene ki takleef baazu, jabde, peeth ya kandhe tak jaati hai?'],
  faint: ['Have you fainted, nearly fainted, or become unusually dizzy?', 'क्या आप बेहोश हुए, बेहोशी जैसा लगा, या बहुत चक्कर आए?', 'Kya aap behosh hue, behoshi jaisa laga, ya bahut chakkar aaye?'],
  sweating: ['Are you having cold sweats or nausea with the chest discomfort?', 'क्या सीने की तकलीफ़ के साथ ठंडा पसीना या मतली है?', 'Kya seene ki takleef ke saath thanda paseena ya ulti jaisa lag raha hai?'],
  heart_history: ['Have you ever been told you have a heart condition or had a heart attack?', 'क्या आपको कभी दिल की बीमारी या हार्ट अटैक होने की बात बताई गई है?', 'Kya aapko kabhi dil ki bimari ya heart attack hua hai?'],
  sudden: ['Did this severe headache start suddenly, like a thunderclap?', 'क्या यह तेज़ सिरदर्द अचानक शुरू हुआ?', 'Kya yeh tez sir dard achanak shuru hua?'],
  weakness: ['Do you have new weakness or numbness on one side, or trouble speaking?', 'क्या शरीर के एक तरफ नई कमजोरी/सुन्नपन या बोलने में कठिनाई है?', 'Kya sharir ke ek taraf nayi kamzori/sunnpan ya bolne mein dikkat hai?'],
  confusion: ['Are you unusually confused, very drowsy, or difficult to wake?', 'क्या असामान्य उलझन, बहुत नींद, या जगाने में कठिनाई है?', 'Kya asamanya uljhan, bahut neend, ya jagane mein dikkat hai?'],
  fever: ['Do you have a fever, stiff neck, or a new rash?', 'क्या बुखार, गर्दन में अकड़न या नया चकत्ता है?', 'Kya bukhar, gardan mein akad ya naya rash hai?'],
  hydration: ['Are you able to drink and pass urine as usual?', 'क्या आप सामान्य रूप से पानी पी पा रहे हैं और पेशाब हो रहा है?', 'Kya aap saamanya roop se paani pee aur peshab kar pa rahe hain?'],
  duration: ['How long have you had the fever or other symptoms?', 'बुखार या अन्य लक्षण कितने समय से हैं?', 'Bukhar ya doosre lakshan kitne samay se hain?'],
  heart_condition: ['Do you have any ongoing medical conditions, such as heart disease, diabetes, or asthma?', 'क्या आपको दिल की बीमारी, मधुमेह या अस्थमा जैसी कोई पुरानी बीमारी है?', 'Kya aapko dil ki bimari, diabetes ya asthma jaisi koi purani bimari hai?'],
  medicines: ['What medicines do you currently take, if any?', 'अगर कोई दवा लेते हैं, तो उसका नाम बताइए।', 'Agar koi dawa lete hain, to uska naam batayein.'],
  age: ['How old are you? If this is for a child, please give their age.', 'आपकी उम्र क्या है? बच्चे के लिए पूछ रहे हैं तो उसकी उम्र बताइए।', 'Aapki umar kya hai? Bachche ke liye pooch rahe hain to uski umar batayein.'],
};
const dangerKeys = new Set(['breathing', 'can_speak', 'blue_lips', 'radiating', 'faint', 'sweating', 'sudden', 'weakness', 'confusion', 'hydration']);

function chooseQuestions(text) {
  const complaint = text.toLowerCase();
  const chest = /chest|heart pain|seene|सीने|छाती|chhati/.test(complaint);
  const breathing = /breath|breathing|saans|सांस|दम घुट|asthma/.test(complaint);
  const head = /headache|head pain|sir dard|सिर दर्द|सर दर्द|migraine/.test(complaint);
  const fever = /fever|bukhar|बुखार|temperature/.test(complaint);
  const keys = chest
    ? ['severity', 'onset', 'breathing', 'radiating', 'faint', 'sweating', 'heart_history', 'age']
    : breathing
      ? ['severity', 'onset', 'can_speak', 'blue_lips', 'chest', 'heart_condition', 'age']
      : head
        ? ['severity', 'sudden', 'weakness', 'confusion', 'fever', 'age']
        : fever
          ? ['duration', 'severity', 'breathing', 'confusion', 'hydration', 'heart_condition', 'age']
          : ['severity', 'onset', 'breathing', 'faint', 'heart_condition', 'medicines', 'age'];
  return keys.filter(key => key !== 'chest').map(key => ({ key }));
}

function localizedQuestion(key, language) {
  const copy = questionCopy[key] || questionCopy.severity;
  const languageIndex = language === 'hi' ? 1 : language === 'hinglish' ? 2 : 0;
  return copy[languageIndex];
}

function positiveAnswer(answer) {
  return /^(yes|yeah|y|haan|han|ji|हां|हाँ|जी हां|जी हाँ|bilkul|sí|sim|oui|ja|是|是的|はい|네)([\s.!?,]|$)/i.test(answer.trim());
}

export default function ConversationalTriage({ onAlertCreated, onQueueRefresh }) {
  const [language, setLanguage] = useState('en');
  const [messages, setMessages] = useState([]);
  const [answer, setAnswer] = useState('');
  const [questions, setQuestions] = useState([]);
  const [questionIndex, setQuestionIndex] = useState(-1);
  const [complaint, setComplaint] = useState('');
  const [age, setAge] = useState('');
  const [assessment, setAssessment] = useState(null);
  const [assessmentError, setAssessmentError] = useState('');
  const [nurseAlert, setNurseAlert] = useState(null);
  const [alertError, setAlertError] = useState('');
  const [busy, setBusy] = useState(false);
  const [voiceMode, setVoiceMode] = useState(false);
  const [voiceState, setVoiceState] = useState('idle');
  const [voiceError, setVoiceError] = useState('');
  const [voicePackMissing, setVoicePackMissing] = useState(false);
  const [installingVoicePack, setInstallingVoicePack] = useState(false);
  const alertUrgency = useRef(null);
  const pendingAlert = useRef(null);
  const persistedAlertId = useRef(null);
  const positiveSymptomsRef = useRef([]);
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

  const message = (role, text) => setMessages(items => [...items, { role, text, id: `${Date.now()}-${items.length}` }]);
  const assistantReply = (text) => {
    message('assistant', text);
    if (voiceModeRef.current) speakRef.current?.(text);
  };
  const questionFor = (key, chosenLanguage) => localizedQuestion(key, chosenLanguage);

  useEffect(() => () => {
    voiceModeRef.current = false;
    recognitionRef.current?.abort();
    window.speechSynthesis?.cancel();
  }, []);

  const raiseAlert = async (urgency, reason, reportedComplaint = complaint) => {
    const rank = { emergency: 0, urgent: 1, review: 2 };
    if (alertUrgency.current && rank[urgency] >= rank[alertUrgency.current]) return;
    alertUrgency.current = urgency;
    const payload = {
      urgency,
      complaint: reportedComplaint || 'No complaint was captured',
      reason,
      language: languageOptions.find(([code]) => code === language)?.[1] || 'Unknown',
    };
    if (persistedAlertId.current) payload.alert_id = persistedAlertId.current;
    pendingAlert.current = payload;
    setNurseAlert({ ...payload, id: `local-${Date.now()}`, created_at: new Date().toISOString(), localOnly: !apiConfigured });
    if (!apiConfigured) {
      setAlertError('Backend is not connected. This warning is on-screen only; contact a nurse directly.');
      return;
    }
    try {
      const response = await nurseAlertService.create(payload);
      setNurseAlert(response.data);
      persistedAlertId.current = response.data.id;
      setAlertError('');
      onAlertCreated?.(response.data);
    } catch (error) {
      setAlertError(`Nurse alert could not be delivered: ${error.message}. Contact a nurse directly.`);
    }
  };

  const assessCurrentComplaint = async (text, positiveSymptoms = [], ageValue = age) => {
    if (!apiConfigured) {
      setAssessmentError('Backend is not connected; no clinical assessment or live alert can be generated.');
      return;
    }
    positiveSymptomsRef.current = [...new Set([
      ...positiveSymptomsRef.current,
      ...positiveSymptoms.filter(Boolean),
    ])];
    const enrichedComplaint = [text, ...positiveSymptomsRef.current].filter(Boolean).join('. ');
    try {
      const assessmentPayload = {
        chief_complaint: enrichedComplaint,
        age_years: ageValue === '' ? null : Number(ageValue),
      };
      if (persistedAlertId.current) assessmentPayload.nurse_alert_id = persistedAlertId.current;
      const response = await triageService.assess(assessmentPayload);
      setAssessment(response.data);
      setAssessmentError('');
      onQueueRefresh?.();
      const level = Number(response.data.triage_level);
      if (level <= 2 || response.data.safety_status === 'EMERGENCY') {
        await raiseAlert('emergency', `Safety-rule assessment indicates emergency escalation (level ${level}). Nurse review is needed immediately.`, text);
      } else if (level === 3) {
        await raiseAlert('urgent', 'Safety-rule assessment indicates urgent clinical review (level 3).', text);
      } else if (response.data.triage_level === 'ABSTAIN') {
        const alert = response.data.nurse_alert;
        if (alert) {
          setNurseAlert(alert);
          persistedAlertId.current = alert.id;
          alertUrgency.current = alert.urgency;
          pendingAlert.current = null;
          setAlertError('');
          onAlertCreated?.(alert);
        } else {
          setAlertError('The assessment abstained but no persisted nurse alert was returned. Contact a nurse immediately.');
        }
      }
    } catch (error) {
      setAssessmentError(`Assessment failed: ${error.message}. Do not rely on this chat; ask a nurse to assess the patient.`);
    }
  };

  const start = (startVoice = false) => {
    recognitionRef.current?.abort();
    window.speechSynthesis?.cancel();
    const languageSupported = ['en', 'hi', 'hinglish'].includes(language);
    const hello = languageSupported
      ? greeting[language] || greeting.en
      : 'I cannot safely continue this automated conversation in the selected language. Please wait for a nurse or interpreter.';
    voiceModeRef.current = startVoice && languageSupported;
    setVoiceMode(voiceModeRef.current);
    setVoiceState(voiceModeRef.current ? 'speaking' : 'idle');
    setVoiceError('');
    setVoicePackMissing(false);
    setInstallingVoicePack(false);
    conversationEnded.current = !languageSupported;
    setMessages([{ role: 'assistant', text: hello, id: `greeting-${Date.now()}` }]);
    setQuestions([]);
    setQuestionIndex(languageSupported ? -1 : 0);
    setComplaint('');
    setAge('');
    setAssessment(null);
    setAssessmentError('');
    setNurseAlert(null);
    setAlertError('');
    alertUrgency.current = null;
    pendingAlert.current = null;
    persistedAlertId.current = null;
    positiveSymptomsRef.current = [];
    if (!languageSupported) {
      void raiseAlert('review', 'The selected language does not have verified automated question translations. A human interpreter or nurse is required.', '');
    }
    if (voiceModeRef.current) speakRef.current?.(hello);
  };

  const submitAnswer = async (skipped = false, spokenAnswer = null) => {
    const currentText = spokenAnswer === null ? answer.trim() : spokenAnswer.trim();
    if (busy || (questionIndex >= 0 && !skipped && !currentText)) return;
    setBusy(true);
    setAnswer('');
    if (questionIndex < 0) {
      if (!currentText) { setBusy(false); return; }
      setComplaint(currentText);
      message('patient', currentText);
      const followUps = chooseQuestions(currentText).map(item => ({ ...item, text: questionFor(item.key, language) }));
      setQuestions(followUps);
      setQuestionIndex(0);
      await assessCurrentComplaint(currentText);
      if (followUps.length) assistantReply(followUps[0].text);
      setBusy(false);
      return;
    }

    const current = questions[questionIndex];
    if (skipped) {
      message('patient', '[Skipped]');
      await raiseAlert('review', `Patient skipped an important follow-up question: "${current.text}"`);
    } else {
      message('patient', currentText);
      let answeredAge = age;
      if (current.key === 'age') {
        const found = currentText.match(/\b(\d{1,3})\s*(?:years?|yrs?|yo|years old)?\b/i);
        if (found && Number(found[1]) <= 120) {
          answeredAge = found[1];
          setAge(answeredAge);
        }
      }
      if (dangerKeys.has(current.key) && positiveAnswer(currentText)) {
        await raiseAlert('emergency', `Patient reported a possible danger sign in response to: "${current.text}". Arrange immediate nurse assessment.`);
      }
      const positives = dangerKeys.has(current.key) && positiveAnswer(currentText)
        ? [{ breathing: 'shortness of breath', can_speak: 'unable to speak full sentences due to breathlessness', blue_lips: 'blue lips or face', radiating: 'chest pain spreading to arm, jaw, back or shoulder', faint: 'fainting or near-fainting', sweating: 'cold sweats with symptoms', sudden: 'sudden severe headache', weakness: 'new one-sided weakness or speech difficulty', confusion: 'new confusion or difficulty waking', hydration: 'unable to drink or pass urine normally' }[current.key]]
        : [];
      await assessCurrentComplaint(complaint, positives, answeredAge);
    }
    const nextIndex = questionIndex + 1;
    setQuestionIndex(nextIndex);
    if (nextIndex < questions.length) assistantReply(questions[nextIndex].text);
    else {
      setQuestionIndex(questions.length);
      conversationEnded.current = true;
      assistantReply(language === 'hi'
        ? 'धन्यवाद। जानकारी नर्स की समीक्षा के लिए भेजी गई है। अगर हालत बिगड़ रही है, अभी नर्स को बुलाएं।'
        : language === 'hinglish'
          ? 'Shukriya. Details nurse review ke liye bheji gayi hain. Agar halat bigad rahi hai, abhi nurse ko bulayein.'
          : 'Thank you. The information is ready for nurse review. If the patient is getting worse, call a nurse now.');
    }
    setBusy(false);
  };

  const retryAlert = async () => {
    if (!pendingAlert.current || !apiConfigured) return;
    try {
      const response = await nurseAlertService.create(pendingAlert.current);
      setNurseAlert(response.data);
      persistedAlertId.current = response.data.id;
      setAlertError('');
      onAlertCreated?.(response.data);
    } catch (error) {
      setAlertError(`Nurse alert could not be delivered: ${error.message}. Contact a nurse directly.`);
    }
  };

  const speakAssistant = (text) => {
    if (!window.speechSynthesis || !voiceModeRef.current) return;
    window.speechSynthesis.cancel();
    const utterance = new window.SpeechSynthesisUtterance(text);
    utterance.lang = speechLocales[language] || 'en-IN';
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
        setVoiceState('processing');
        void submitAnswer(false, transcript);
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

  const activeQuestion = questionIndex >= 0 && questionIndex < questions.length;
  const emergency = nurseAlert?.urgency === 'emergency';
  const conversationComplete = questionIndex >= questions.length && questions.length > 0;
  const voiceStatus = {
    speaking: 'MedQ is speaking. You can listen to the question.',
    listening: 'Listening. Please speak naturally after the question.',
    processing: 'MedQ is checking your answer.',
    error: 'Voice is paused. Review the message below, then try again or switch to typing.',
    idle: 'Voice conversation is ready.',
  }[voiceState] || 'Voice conversation is ready.';

  return (
    <div className="conversation-page">
      <div className="page-intro"><div><div className="eyebrow">PATIENT VOICE INTAKE</div><h1>Talk directly to MedQ</h1><p>Speak to the computer. MedQ will ask follow-up questions out loud and listen for your answers.</p></div></div>
      <div className="notice-banner safety-banner"><ShieldAlert size={20}/><span><b>Voice interface with local safety rules — not a diagnostic AI</b><small>Voice recognition is set to on-device mode where supported. Prompts are scripted; this is not a generative AI model or clinically validated service. Stop and call a nurse for urgent symptoms.</small></span><span className={`tag ${apiConfigured?'green':'orange'}`}>{apiConfigured?'BACKEND CONNECTED':'NO LIVE ALERT SERVICE'}</span></div>

      <section className={`conversation-alert ${emergency ? 'is-emergency' : ''}`} aria-live="assertive">
        {nurseAlert ? <>
          <div className="conversation-alert-icon"><AlertTriangle size={32}/></div>
          <div className="conversation-alert-copy">
            <strong>{emergency ? 'EMERGENCY — NURSE NOW' : nurseAlert.urgency === 'urgent' ? 'URGENT — CLINICAL REVIEW' : 'NURSE REVIEW REQUIRED'}</strong>
            <p>{nurseAlert.reason}</p>
            <small>{nurseAlert.localOnly ? 'Local display only; no nurse was notified.' : `Alert sent · ${nurseAlert.language}`}</small>
          </div>
          {alertError && <div className="alert-delivery-error">{alertError}{apiConfigured&&<button type="button" onClick={retryAlert}>Retry alert</button>}</div>}
        </> : <div className="conversation-safe-note"><MessageCircle size={20}/><span>Ask one question at a time. Any skipped follow-up is flagged for nurse review.</span></div>}
      </section>

      <section className="card conversation-card">
        <div className="conversation-toolbar">
          <div><h2>Talk to MedQ</h2><p>Your answers stay in this browser session; nurse alerts are stored by the backend when connected.</p></div>
          <label className="conversation-language"><Languages size={16}/><select value={language} disabled={messages.length>0} onChange={event => setLanguage(event.target.value)} aria-label="Conversation language">{languageOptions.map(([code, label])=><option key={code} value={code}>{label}</option>)}</select></label>
        </div>
        {!messages.length ? <div className="conversation-start"><p>Choose a supported language, then talk to the computer. MedQ will speak each question and listen in that language. The browser needs its on-device speech pack; otherwise use the text option. For other languages, ask a nurse for an interpreter.</p><div className="conversation-start-actions">{voiceSupported&&<button className="button primary" type="button" onClick={()=>start(true)}><Mic size={16}/> Start talking</button>}<button className={`button ${voiceSupported?'secondary':'primary'}`} type="button" onClick={()=>start(false)}><MessageCircle size={16}/> {voiceSupported?'Use text instead':'Start with text'}</button></div></div> : <>
          <div className="conversation-messages" aria-live="polite">
            {messages.map(item=><div key={item.id} className={`conversation-message ${item.role}`}><span>{item.role==='assistant'?'MedQ':'You'}</span><p>{item.text}</p></div>)}
            {busy&&<div className="conversation-thinking">Checking the connected safety rules…</div>}
          </div>
          {voiceMode ? <div className={`voice-panel voice-${voiceState}`} aria-live="polite">
            <div className="voice-status-icon">{voiceState==='listening'?<Mic size={22}/>:voiceState==='speaking'?<Volume2 size={22}/>:voiceState==='error'?<MicOff size={22}/>:<MessageCircle size={22}/>}</div>
            <div className="voice-status-copy"><strong>{conversationComplete?'Conversation complete':voiceState==='listening'?'Listening to you':voiceState==='speaking'?'MedQ is speaking':voiceState==='processing'?'Working on your answer':'Talk directly to MedQ'}</strong><p>{conversationComplete?'MedQ has stopped listening. Call a nurse if you are concerned.':voiceStatus}</p>{voiceError&&<small>{voiceError}</small>}</div>
            {voicePackMissing&&<div className="voice-pack-notice"><span>On-device speech needs a language pack on this browser. You can install it locally or continue by typing.</span><button type="button" className="button secondary" onClick={installVoicePack} disabled={installingVoicePack}>{installingVoicePack?'Installing on-device speech…':'Install on-device speech'}</button></div>}
            {!conversationComplete&&voiceState!=='speaking'&&voiceState!=='processing'&&voiceState!=='listening'&&<button type="button" className="button primary" onClick={()=>listenRef.current?.()}><Mic size={15}/> Speak now</button>}
            <button type="button" className="button secondary" onClick={stopVoice}>Switch to text</button>
            {conversationComplete&&<button type="button" className="button primary" onClick={()=>start(true)}>Start another voice conversation</button>}
          </div> : activeQuestion || questionIndex < 0 ? <form className="conversation-reply" onSubmit={event=>{event.preventDefault();void submitAnswer();}}>
            <input value={answer} onChange={event=>setAnswer(event.target.value)} placeholder={questionIndex<0?'Type your complaint…':'Type your answer…'} aria-label="Your response" disabled={busy}/>
            <button type="button" className="icon-button" onClick={dictate} aria-label="Speak your response" title="Speak your response"><Mic size={18}/></button>
            <button type="submit" className="button primary" disabled={busy||!answer.trim()}><Send size={15}/> Send</button>
            {questionIndex>=0&&<button type="button" className="button secondary" disabled={busy} onClick={()=>void submitAnswer(true)}>Skip</button>}
          </form> : <button className="button secondary conversation-restart" type="button" onClick={()=>start(false)}>Start another conversation</button>}
        </>}
      </section>

      {(assessment || assessmentError) && <section className={`card conversation-result ${Number(assessment?.triage_level)<=2?'danger':''}`}>
        <h2>{Number(assessment?.triage_level)<=2?'Emergency escalation':assessment?'Rule-engine assessment':'Assessment unavailable'}</h2>
        {assessment&&<p><b>{assessment.triage_level==='ABSTAIN'?'Send to nurse — cannot assess':`Triage level ${assessment.triage_level}`}</b>{assessment.department?` · ${assessment.department}`:''}. This is an uncalibrated rule-based result and must be confirmed by clinical staff.</p>}
        {assessmentError&&<p className="alert-delivery-error">{assessmentError}</p>}
        {assessment?.override_reasons?.length>0&&<p>{assessment.override_reasons.join('; ')}</p>}
      </section>}
    </div>
  );
}
