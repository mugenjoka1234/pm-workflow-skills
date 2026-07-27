import { track } from './analytics.js';

// Weekly digest opt-in. Note: not yet added to signals/tracking-plan.yaml.
export function optIntoDigest(source) {
  track('digest_opt_in', {source});
  return true;
}
