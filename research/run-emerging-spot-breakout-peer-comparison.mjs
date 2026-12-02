import {loadRecordedInput} from "../scripts/emerging-spot-paper/recorded.mjs";
import {compareBreakoutPeers} from "../scripts/emerging-spot-paper/peer-comparison.mjs";

const manifestPath = process.argv[2] ?? "research/data/emerging-spot-recorded/manifest.json";
if (process.argv.length > 3) {
  throw new Error("Usage: node research/run-emerging-spot-breakout-peer-comparison.mjs [manifest.json]");
}

const input = await loadRecordedInput(manifestPath);
console.log(JSON.stringify(compareBreakoutPeers(input), null, 2));
