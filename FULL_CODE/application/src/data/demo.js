// Explicitly fictional UI seed data. Do not use for clinical decisions.
export const patients = [
 {id:'OPD-2609-041',name:'Aarav S. · Demo',age:34,arrival:'09:42',complaint:'Fever and body ache, 3 days',level:3,department:'General Medicine',status:'Waiting',wait:18},
 {id:'OPD-2609-038',name:'Meera K. · Demo',age:52,arrival:'09:31',complaint:'Dizziness since morning',level:2,department:'Emergency',status:'Clinical review',wait:29},
 {id:'OPD-2609-036',name:'Patient 036 · Demo',age:8,arrival:'09:25',complaint:'Cough and mild fever',level:4,department:'Paediatrics',status:'Waiting',wait:35},
 {id:'OPD-2609-033',name:'Patient 033 · Demo',age:27,arrival:'09:12',complaint:'Abdominal discomfort',level:3,department:'General Medicine',status:'In consultation',wait:48},
 {id:'OPD-2609-029',name:'Patient 029 · Demo',age:63,arrival:'08:57',complaint:'Follow-up visit',level:5,department:'General Medicine',status:'Waiting',wait:63},
 {id:'OPD-2609-024',name:'Patient 024 · Demo',age:41,arrival:'08:44',complaint:'Headache since yesterday',level:3,department:'Neurology',status:'Waiting',wait:76},
];
export const acuity = [{name:'Level 1',value:3,color:'#d9757d'},{name:'Level 2',value:11,color:'#e9a06d'},{name:'Level 3',value:36,color:'#e7c36d'},{name:'Level 4',value:31,color:'#7abca5'},{name:'Level 5',value:19,color:'#83bada'}];
export const arrivals = [{time:'08:00',patients:18},{time:'09:00',patients:32},{time:'10:00',patients:45},{time:'11:00',patients:37},{time:'12:00',patients:29},{time:'13:00',patients:16}];
export const departments = [{name:'General Medicine',count:34},{name:'Paediatrics',count:18},{name:'Emergency',count:12},{name:'Orthopaedics',count:9},{name:'Other',count:21}];
export const stages = [{label:'Registration',count:24,icon:'user'},{label:'Data validation',count:21,icon:'check'},{label:'AI triage',count:18,icon:'spark'},{label:'Clinical review',count:7,icon:'stethoscope'},{label:'Department queue',count:14,icon:'list'}];
