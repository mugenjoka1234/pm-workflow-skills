import { track } from './analytics.js';

// Collapsed to a single step: one form, one submit, one event.
export function startSignup(method) {
  track('signup_started', {method});
}

export function submit(email, password) {
  track('signup_completed', {steps: 1});
}
