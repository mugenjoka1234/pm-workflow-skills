import { track } from './analytics.js';

export function saveTastingNote(text) {
  const chars = text.length;
  track('tasting_note_added', {chars});
  return {text, chars};
}
