import { track } from './analytics.js';

let timerStart = null;
let lastDuration = null;
let loggedByTimer = false;

export function startTimer() {
  timerStart = Date.now();
  loggedByTimer = false;
}

export function onTimerEnd() {
  lastDuration = Math.round((Date.now() - timerStart) / 1000);
  track('brew_logged', {method: 'timer', duration_s: lastDuration});
  loggedByTimer = true;
}

// Dedupe guard: if the timer already logged this brew, saving it
// afterward should not log a second event.
export function save(method = 'manual', duration_s = null) {
  const duration = duration_s ?? lastDuration ?? 0;
  if (loggedByTimer) {
    loggedByTimer = false;
    return;
  }
  track('brew_logged', {method, duration_s: duration});
}
