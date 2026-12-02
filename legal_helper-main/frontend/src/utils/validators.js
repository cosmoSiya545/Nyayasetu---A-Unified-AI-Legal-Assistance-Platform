export function isEmail(value) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(value || "").trim());
}

export function passwordIssues(value) {
  const v = String(value || "");
  const issues = [];
  if (v.length < 8) issues.push("at least 8 characters");
  if (!/[A-Za-z]/.test(v)) issues.push("a letter");
  if (!/[0-9]/.test(v)) issues.push("a number");
  return issues;
}

export function required(value) {
  return String(value || "").trim().length > 0;
}
