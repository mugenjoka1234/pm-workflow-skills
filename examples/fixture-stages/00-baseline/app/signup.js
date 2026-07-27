import { track } from './analytics.js';

// Two-step signup wizard: account details, then password confirmation.
export function startSignup(method) {
  track('signup_started', {method});
}

export function submitStepOne(email) {
  track('signup_step_completed', {step: 1});
}

export function submitStepTwo(password) {
  track('signup_step_completed', {step: 2});
  track('signup_completed', {steps: 2});
}
