import {readFileSync} from "node:fs";
import {compareSpotVenues} from "./compare.mjs";

// Read one recorded observation pair per invocation. No provider or wallet access.
const {request, observations} = JSON.parse(readFileSync(process.argv[2] ?? 0, "utf8"));
console.log(JSON.stringify(compareSpotVenues(request, observations), null, 2));
