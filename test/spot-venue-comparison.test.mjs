import test from "node:test";
import assert from "node:assert/strict";
import {compareSpotVenues} from "../scripts/spot-venue-comparison/compare.mjs";

const identity = {assetId:"solana:example", numeraireId:"asset:USDC", assetDecimals:9, numeraireDecimals:6};
const request = {...identity, asOf:30_000, budgetAtoms:"100000000"};
function quote() {
  return {...identity, status:"quoted",
    buy:{observedAt:29_000, fullSize:true, inputAtoms:"99990000", netOutputAtoms:"700", extraCostAtoms:"10000"},
    sell:{observedAt:29_500, fullSize:true, inputAtoms:"700", netOutputAtoms:"98600000", extraCostAtoms:"10000"}};
}
function compare(a, b) { return compareSpotVenues(request, {"okx-eea-spot":a,"jupiter-solana":b}); }

test("compares whole positions with identical budgets and explicit external fees", () => {
  const a = quote(), b = quote();
  b.sell.netOutputAtoms = "98500000";
  const result = compare(a,b);
  assert.equal(result.preferredVenue,"okx-eea-spot");
  assert.equal(result.venues["okx-eea-spot"].roundTripCostAtoms,"1410000");
  assert.equal(compare(b,a).preferredVenue,"jupiter-solana");
  assert.equal(compare(a,a).status,"tie");
});

for (const [reason, change] of [
  ["missing_buy", q=>delete q.buy], ["missing_sell", q=>delete q.sell],
  ["unlisted", q=>q.status="unlisted"], ["identity_mismatch", q=>q.assetId="solana:lookalike"],
  ["identity_mismatch", q=>q.numeraireId="asset:USD"], ["identity_mismatch", q=>q.assetDecimals=6],
  ["unknown_cost", q=>delete q.buy.extraCostAtoms], ["invalid_amount", q=>q.sell.netOutputAtoms="1.5"],
  ["insufficient_sell_depth", q=>q.sell.fullSize=false], ["incomplete_resale", q=>q.sell.inputAtoms="699"],
  ["budget_mismatch", q=>q.buy.extraCostAtoms="0"], ["stale_quote", q=>q.buy.observedAt=14000],
  ["invalid_timestamp", q=>q.sell.observedAt=31000], ["unpaired_timestamps", q=>q.sell.observedAt=28500],
]) test(reason, () => {
  const b = quote(); change(b);
  const result = compare(quote(),b);
  assert.equal(result.status,"insufficient_coverage");
  assert.equal(result.preferredVenue,null);
  assert.equal(result.venues["jupiter-solana"].reason,reason);
});

test("individually fresh venues observed too far apart cannot be ranked", () => {
  const b = quote(); b.buy.observedAt=20_000; b.sell.observedAt=20_001;
  assert.equal(compare(quote(),b).status,"venues_not_contemporaneous");
});
test("rejects malformed comparison without rounding, imputing or substituting USD", () => {
  assert.throws(()=>compareSpotVenues({...request,budgetAtoms:100000000},{}),TypeError);
  assert.equal(compare(null,null).venues["okx-eea-spot"].reason,"missing_observation");
});

test("existing unavailable Jupiter evidence stays unavailable", () => {
  const b = {...quote(),status:"UNAVAILABLE"};
  assert.equal(compare(quote(),b).venues["jupiter-solana"].available,false);
});

test("CLI reads recorded observations without making network calls", async () => {
  const {spawnSync} = await import("node:child_process");
  const {fileURLToPath} = await import("node:url");
  const cli = fileURLToPath(new URL("../scripts/spot-venue-comparison/run.mjs", import.meta.url));
  const result = spawnSync(process.execPath,[cli],{
    input:JSON.stringify({request,observations:{"okx-eea-spot":quote()}}),encoding:"utf8"
  });
  assert.equal(result.status,0,result.stderr);
  assert.equal(JSON.parse(result.stdout).venues["okx-eea-spot"].netProceedsAtoms,"98590000");
});
