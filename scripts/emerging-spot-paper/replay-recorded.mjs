import {readFile} from "node:fs/promises";
import {pathToFileURL} from "node:url";
import {decodeRecordedDepthArchive, replayRecordedDepth} from "./recorded-replay.mjs";

export async function replayRecordedArchives(paths) {
  if (!Array.isArray(paths) || !paths.length) throw new Error("RECORDED_DEPTH_ARCHIVES_REQUIRED");
  let state;
  let result;
  for (const path of paths) {
    const compressed = await readFile(path);
    const manifest = decodeRecordedDepthArchive(compressed, path.split(/[\\/]/).at(-1));
    result = replayRecordedDepth(manifest, state);
    state = result.state;
  }
  return result;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const result = await replayRecordedArchives(process.argv.slice(2));
    console.log(JSON.stringify(result.report, null, 2));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
