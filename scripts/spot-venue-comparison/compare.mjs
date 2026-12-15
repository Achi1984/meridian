const VENUES = ["okx-eea-spot", "jupiter-solana"];
const MAX_AGE_MS = 15_000;
const MAX_SPAN_MS = 5_000;

function atoms(value) {
  return typeof value === "string" && /^(?:0|[1-9][0-9]{0,39})$/.test(value);
}

function timestamp(value) {
  return Number.isSafeInteger(value) && value >= 0;
}

function identity(record) {
  return record && ["assetId", "numeraireId"].every(key =>
    typeof record[key] === "string" && record[key].trim() === record[key] && record[key].length > 0) &&
    record.assetId !== record.numeraireId &&
    ["assetDecimals", "numeraireDecimals"].every(key =>
      Number.isInteger(record[key]) && record[key] >= 0 && record[key] <= 18);
}

function evaluate(request, quote) {
  const fail = reason => ({available: false, reason});
  if (!quote) return fail("missing_observation");
  if (quote.status === "unlisted") return fail("unlisted");
  if (quote.status !== "quoted") return fail("unavailable_market");
  if (!identity(quote) || ["assetId", "numeraireId", "assetDecimals", "numeraireDecimals"]
    .some(key => quote[key] !== request[key])) return fail("identity_mismatch");
  const {buy, sell} = quote;
  for (const [side, leg] of [["buy", buy], ["sell", sell]]) {
    if (!leg) return fail("missing_" + side);
    if (!timestamp(leg.observedAt) || leg.observedAt > request.asOf) return fail("invalid_timestamp");
    if (request.asOf - leg.observedAt > MAX_AGE_MS) return fail("stale_quote");
    if (leg.fullSize !== true) return fail("insufficient_" + side + "_depth");
    if (!atoms(leg.extraCostAtoms)) return fail("unknown_cost");
    if (!atoms(leg.inputAtoms) || !atoms(leg.netOutputAtoms) ||
        leg.inputAtoms === "0" || leg.netOutputAtoms === "0") return fail("invalid_amount");
  }
  if (sell.observedAt < buy.observedAt || sell.observedAt - buy.observedAt > MAX_SPAN_MS)
    return fail("unpaired_timestamps");
  const budget = BigInt(request.budgetAtoms);
  if (BigInt(buy.inputAtoms) + BigInt(buy.extraCostAtoms) !== budget) return fail("budget_mismatch");
  if (sell.inputAtoms !== buy.netOutputAtoms) return fail("incomplete_resale");
  const proceeds = BigInt(sell.netOutputAtoms) - BigInt(sell.extraCostAtoms);
  return {available: true, boughtAtoms: buy.netOutputAtoms, netProceedsAtoms: String(proceeds),
    roundTripCostAtoms: String(budget - proceeds), buyObservedAt: buy.observedAt,
    sellObservedAt: sell.observedAt};
}

// Normalized ExactIn inputs represent one market per venue. Net output already
// includes all embedded fees / spread / impact. Extra cost is ONLY the known
// external debit in the numeraire; missing conversions must remain unknown.
export function compareSpotVenues(request, observations) {
  if (!identity(request) || !timestamp(request.asOf) || !atoms(request.budgetAtoms) ||
      request.budgetAtoms === "0") throw new TypeError("Invalid comparison request");
  const venues = Object.fromEntries(VENUES.map(venue =>
    [venue, evaluate(request, observations?.[venue])]));
  const [a, b] = VENUES.map(venue => venues[venue]);
  let status = "insufficient_coverage";
  let preferredVenue = null;
  if (a.available && b.available) {
    const span = Math.max(a.sellObservedAt, b.sellObservedAt) - Math.min(a.buyObservedAt, b.buyObservedAt);
    if (span > MAX_SPAN_MS) {
      status = "venues_not_contemporaneous";
    } else {
      const difference = BigInt(a.netProceedsAtoms) - BigInt(b.netProceedsAtoms);
      status = difference === 0n ? "tie" : "compared";
      if (difference !== 0n) preferredVenue = difference > 0n ? VENUES[0] : VENUES[1];
    }
  }
  return {status, preferredVenue, venues};
}
