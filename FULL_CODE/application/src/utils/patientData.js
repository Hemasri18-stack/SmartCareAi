const supportedDocumentExtensions = new Set(['pdf', 'jpg', 'jpeg', 'png']);

export function calculateAge(dateOfBirth, today = new Date()) {
  if (!dateOfBirth) return null;
  const [year, month, day] = dateOfBirth.split('-').map(Number);
  if (!year || !month || !day) return null;
  let age = today.getFullYear() - year;
  const birthdayHasPassed = today.getMonth() + 1 > month
    || (today.getMonth() + 1 === month && today.getDate() >= day);
  if (!birthdayHasPassed) age -= 1;
  return age >= 0 ? age : null;
}

export function medicalDocumentExtension(fileName) {
  return fileName.split('.').pop()?.toLowerCase() || '';
}

export function isSupportedMedicalDocument(file) {
  return supportedDocumentExtensions.has(medicalDocumentExtension(file.name));
}

export function documentMetadata(file) {
  const extension = medicalDocumentExtension(file.name);
  return {
    id: crypto.randomUUID(),
    name: file.name,
    type: extension.toUpperCase(),
    size: file.size,
    status: 'Selected — not uploaded',
    selectedAt: new Date().toISOString(),
  };
}
