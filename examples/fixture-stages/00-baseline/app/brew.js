import { track } from './analytics.js';

let timerStart = null;
let lastDuration = null;

export function startTimer() {
  timerStart = Date.now();
}

// BUG: firing here AND in save() double-logs any timed brew that
// the user then also saves.
export function onTimerEnd() {
  lastDuration = Math.round((Date.now() - timerStart) / 1000);
  track('brew_logged', {method: 'timer', duration_s: lastDuration});
}

export function save(method = 'manual', duration_s = null) {
  const duration = duration_s ?? lastDuration ?? 0;
  track('brew_logged', {method, duration_s: duration});
}
